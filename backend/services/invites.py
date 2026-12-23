"""Invitation codes, invitee lists and registration bonuses."""

from core.constants import INVITE_BONUS, TxType, UserStatus
from core.db import transaction
from core.errors import ApiError
from core.money import money, to_micro
from core.security import new_invite_code
from services import billing
from services.events.checkin import local_clock
from services.events.definitions import EVENTS

# ---- Invite codes & invitees ----


def generate_code(conn, user_id):
    """Allocate one permanent code per account, rechecking under the write lock."""
    with transaction(conn):
        row = conn.execute("SELECT invite_code FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise ApiError(404, "用户不存在")
        if row["invite_code"]:
            return row["invite_code"]
        while True:
            code = new_invite_code()
            if not conn.execute("SELECT 1 FROM users WHERE invite_code = ?", (code,)).fetchone():
                conn.execute("UPDATE users SET invite_code = ? WHERE id = ?", (code, user_id))
                return code


def list_for_user(conn, user_id, page, size, offset):
    """List direct signups and sum only the rebates credited to this inviter."""
    totals = conn.execute(
        "SELECT (SELECT COUNT(*) FROM users WHERE invited_by = ?) AS invited, "
        "SUM(amount_micro) AS rebate FROM transactions WHERE user_id = ? AND type = ?",
        (user_id, user_id, TxType.REBATE),
    ).fetchone()
    rows = conn.execute(
        "SELECT username, created_at FROM users WHERE invited_by = ? "
        "ORDER BY id DESC LIMIT ? OFFSET ?",
        (user_id, size, offset),
    )
    return {
        "items": [dict(row) for row in rows],
        "total": totals["invited"],
        "total_rebate": money(totals["rebate"]),
        "page": page,
        "page_size": size,
    }


def list_for_admin(conn, user_id, page, size, offset):
    """Direct invitees with their lifetime recharge totals, excluding gifts."""
    if conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone() is None:
        raise ApiError(404, "用户不存在")
    total = conn.execute(
        "SELECT COUNT(*) AS total FROM users WHERE invited_by = ?", (user_id,)
    ).fetchone()["total"]
    rows = conn.execute(
        "SELECT username, created_at, total_recharge_micro FROM users WHERE invited_by = ? "
        "ORDER BY id DESC LIMIT ? OFFSET ?",
        (user_id, size, offset),
    )
    return {
        "items": [
            {
                "username": row["username"],
                "created_at": row["created_at"],
                "total_recharge": money(row["total_recharge_micro"]),
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": size,
    }


# ---- Registration settlement ----


def resolve(conn, code, now, tz_offset_minutes):
    """Resolve the owner and consume any event use inside the registration transaction."""
    if not code:
        return None, None
    is_event = "-" in code
    if is_event:
        invite = conn.execute(
            "SELECT c.user_id, c.event_id, c.gift_id, c.bonus_micro "
            "FROM event_invite_codes c JOIN users u ON u.id = c.user_id "
            "WHERE c.code = ? AND u.status = ?",
            (code, UserStatus.ACTIVE),
        ).fetchone()
    else:
        invite = conn.execute(
            "SELECT id AS user_id FROM users WHERE invite_code = ? AND status = ?",
            (code, UserStatus.ACTIVE),
        ).fetchone()
    if invite is None:
        raise ApiError(400, "邀请码无效，请检查或清空后重试")
    if not is_event:
        return invite["user_id"], None
    event = EVENTS.get(invite["event_id"])
    today = local_clock(now, tz_offset_minutes)["today"]
    if today < invite["gift_id"]:
        raise ApiError(400, "该活动邀请码尚未生效")
    if not event or today > event.end.isoformat():
        raise ApiError(400, "该活动邀请码已过期，请使用普通邀请码或清空后重试")
    updated = conn.execute(
        "UPDATE event_invite_codes SET used_count = used_count + 1 "
        "WHERE code = ? AND used_count < max_uses",
        (code,),
    )
    if updated.rowcount != 1:
        raise ApiError(400, "该活动邀请码已达使用上限，请使用普通邀请码或清空后重试")
    return invite["user_id"], invite


def credit(conn, inviter_id, user_id, special):
    """Credit both sides of an invitation inside the registration transaction."""
    amount = to_micro(INVITE_BONUS)
    billing.apply_credit(conn, inviter_id, amount, TxType.INVITE, note="邀请好友注册")
    billing.apply_credit(conn, user_id, amount, TxType.INVITE, note="使用邀请码注册")
    if special and special["bonus_micro"]:
        extra = special["bonus_micro"]
        ref = f"{special['event_id']}/{special['gift_id']}"
        billing.apply_credit(
            conn, inviter_id, extra, TxType.INVITE, ref=ref, note="圣诞特别邀请额外赠金"
        )
        billing.apply_credit(
            conn, user_id, extra, TxType.INVITE, ref=ref, note="使用圣诞特别邀请码额外赠金"
        )
