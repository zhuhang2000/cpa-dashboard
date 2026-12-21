"""Accounts and login sessions shared by the HTTP API and command line."""

import re
import secrets

from core.constants import DAY_MS, INVITE_BONUS, Role, TxType, UserStatus
from core.db import like_pattern, now_ms, transaction
from core.errors import ApiError
from core.security import (
    hash_password,
    new_invite_code,
    new_session_token,
    sha256_hex,
    verify_password,
)
from services import billing
from services.events.checkin import local_clock
from services.events.definitions import EVENTS

# last_active_at is written at most this often per user, keeping page loads read-only.
ACTIVE_TOUCH_MS = 10 * 60 * 1000
USER_SORTS = {
    "created": "u.id",
    "last_used": "last_used_at",
    "last_active": "u.last_active_at",
    "balance": "u.balance_micro",
    "recharge": "u.total_recharge_micro",
    "spent": "u.total_spent_micro",
}
USERNAME_RE = re.compile(r"^[A-Za-z0-9_\-]{3,32}$")
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,253}\.[^@\s.]{2,}$")
_DUMMY_HASH = []


# ---- Shared ----


def validate_username(username):
    if not USERNAME_RE.match(username):
        raise ApiError(400, "用户名需为 3-32 位字母、数字、下划线或短横线")


def validate_password(password):
    if len(password) < 8:
        raise ApiError(400, "密码至少 8 位")
    if len(password) > 128:
        raise ApiError(400, "密码过长")


def get(conn, user_id):
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise ApiError(404, "用户不存在")
    return row


def find_by_username(conn, username):
    return conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def authenticate_session(conn, token, session_days):
    """Return (active user, renewed cookie lifetime), without handling HTTP cookies."""
    if not token:
        return None, None
    token_hash = sha256_hex(token)
    row = conn.execute(
        "SELECT u.*, s.expires_at AS session_expires_at FROM sessions s "
        "JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?",
        (token_hash,),
    ).fetchone()
    now = now_ms()
    if row is None or row["session_expires_at"] <= now or row["status"] != UserStatus.ACTIVE:
        return None, None
    if now - (row["last_active_at"] or 0) >= ACTIVE_TOUCH_MS:
        conn.execute("UPDATE users SET last_active_at = ? WHERE id = ?", (now, row["id"]))
    lifetime = session_days * DAY_MS
    if row["session_expires_at"] - now < lifetime // 2:
        conn.execute(
            "UPDATE sessions SET expires_at = ? WHERE token_hash = ?", (now + lifetime, token_hash)
        )
        return row, lifetime // 1000
    return row, None


def reset_password(conn, user_id, password):
    """Set a new password and revoke every session (administrator reset and CLI)."""
    validate_password(password)
    with transaction(conn):
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(password), user_id)
        )
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))


# ---- User operations ----


def _dummy_hash():
    if not _DUMMY_HASH:
        _DUMMY_HASH.append(hash_password(secrets.token_hex(8)))
    return _DUMMY_HASH[0]


def start_session(conn, user_id, ip, session_days, user_agent=""):
    """Create a session in the caller's transaction and return (token, max_age)."""
    token = new_session_token()
    lifetime = session_days * DAY_MS
    now = now_ms()
    conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, created_at, expires_at, ip, user_agent) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (sha256_hex(token), user_id, now, now + lifetime, ip, (user_agent or "")[:200]),
    )
    return token, lifetime // 1000


def logout(conn, token_hash):
    if token_hash:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


def generate_invite_code(conn, user_id):
    """Allocate one permanent code per account, rechecking under the write lock."""
    with transaction(conn):
        code = get(conn, user_id)["invite_code"]
        if code:
            return code
        while True:
            code = new_invite_code()
            if not conn.execute("SELECT 1 FROM users WHERE invite_code = ?", (code,)).fetchone():
                conn.execute("UPDATE users SET invite_code = ? WHERE id = ?", (code, user_id))
                return code


def list_invites(conn, user_id, page, size, offset):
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
        "total_rebate": billing.money(totals["rebate"]),
        "page": page,
        "page_size": size,
    }


def _resolve_invite(conn, code, now, tz_offset_minutes):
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


def _credit_invite(conn, inviter_id, user_id, special):
    amount = billing.to_micro(INVITE_BONUS)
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


def register(
    conn, data, ip, limiter, allow_register, session_days, user_agent="", tz_offset_minutes=0
):
    """Create the account, credit both sides of an invitation and sign in atomically."""
    if not allow_register:
        raise ApiError(403, "当前未开放注册")
    username = str(data.get("username") or "").strip()
    email = str(data.get("email") or "").strip() or None
    password = str(data.get("password") or "")
    invite_code = str(data.get("invite_code") or "").strip()
    validate_username(username)
    if email is not None and not EMAIL_RE.match(email):
        raise ApiError(400, "邮箱格式不正确")
    validate_password(password)
    if not limiter.allow("register:" + ip, 10, 3600):
        raise ApiError(429, "注册过于频繁，请稍后再试")
    password_hash = hash_password(password)
    with transaction(conn):
        now = now_ms()
        if find_by_username(conn, username):
            raise ApiError(409, "用户名已被占用")
        if email and conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            raise ApiError(409, "该邮箱已注册")
        inviter_id, special = _resolve_invite(conn, invite_code, now, tz_offset_minutes)
        user_id = conn.execute(
            "INSERT INTO users (username, email, password_hash, created_at, last_active_at, invited_by) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (username, email, password_hash, now, now, inviter_id),
        ).lastrowid
        if inviter_id is not None:
            _credit_invite(conn, inviter_id, user_id, special)
        token, max_age = start_session(conn, user_id, ip, session_days, user_agent)
    return get(conn, user_id), token, max_age


def login(conn, data, ip, limiter, session_days, user_agent=""):
    account = str(data.get("username") or "").strip()
    password = str(data.get("password") or "")
    if not account or not password:
        raise ApiError(400, "请输入用户名和密码")
    ip_key = "login-ip:" + ip
    account_key = "login-account:" + account.lower()
    if limiter.count(ip_key, 600) >= 20 or limiter.count(account_key, 600) >= 10:
        raise ApiError(429, "登录失败次数过多，请 10 分钟后再试")
    row = conn.execute(
        "SELECT * FROM users WHERE username = ? OR email = ?", (account, account)
    ).fetchone()
    valid = verify_password(password, row["password_hash"] if row else _dummy_hash())
    if row is None or not valid:
        limiter.add(ip_key)
        limiter.add(account_key)
        raise ApiError(401, "用户名或密码错误")
    if row["status"] != UserStatus.ACTIVE:
        raise ApiError(403, "账号已被禁用，请联系管理员")
    limiter.reset(account_key)
    with transaction(conn):
        conn.execute("UPDATE users SET last_active_at = ? WHERE id = ?", (now_ms(), row["id"]))
        token, max_age = start_session(conn, row["id"], ip, session_days, user_agent)
    return get(conn, row["id"]), token, max_age


def update_profile(conn, user_id, data):
    email = str(data.get("email") or "").strip() or None
    if email is not None and not EMAIL_RE.match(email):
        raise ApiError(400, "邮箱格式不正确")
    with transaction(conn):
        if (
            email
            and conn.execute(
                "SELECT 1 FROM users WHERE email = ? AND id != ?", (email, user_id)
            ).fetchone()
        ):
            raise ApiError(409, "该邮箱已被其他账号使用")
        conn.execute("UPDATE users SET email = ? WHERE id = ?", (email, user_id))
    return get(conn, user_id)


def change_password(conn, user, data, keep_session):
    old = str(data.get("old_password") or "")
    new = str(data.get("new_password") or "")
    if not verify_password(old, user["password_hash"]):
        raise ApiError(400, "当前密码不正确")
    validate_password(new)
    password_hash = hash_password(new)
    with transaction(conn):
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user["id"]))
        conn.execute(
            "DELETE FROM sessions WHERE user_id = ? AND token_hash != ?", (user["id"], keep_session)
        )


# ---- Administrator operations ----


def list_admin_invites(conn, user_id, page, size, offset):
    """Direct invitees with their lifetime recharge totals, excluding gifts."""
    get(conn, user_id)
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
                "total_recharge": billing.money(row["total_recharge_micro"]),
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": size,
    }


def _managed_scope(operator):
    """SQL condition on users u for the accounts operator administers, with its arguments.

    The system administrator manages everyone; a manager only the regular users sharing
    its tag, which also keeps it from crediting itself or another manager.
    """
    if operator["role"] == Role.ADMIN:
        return "1", []
    if operator["role"] == Role.MANAGER:
        return "u.role = ? AND u.tag = ?", [Role.USER, operator["tag"]]
    return "0", []


def get_managed(conn, operator, user_id):
    """The account operator administers; one outside its scope reads as missing."""
    scope, args = _managed_scope(operator)
    row = conn.execute(
        "SELECT * FROM users u WHERE u.id = ? AND " + scope, [user_id] + args
    ).fetchone()
    if row is None:
        raise ApiError(404, "用户不存在")
    return row


def search(conn, operator, q, limit, offset, archived=False, sort="last_used", desc=True):
    """List the accounts operator administers; q matches usernames, emails and aliases."""
    where, args = _managed_scope(operator)
    columns = ["u.username", "u.email", "u.alias"]
    if operator["role"] == Role.ADMIN:
        where += " AND u.archived_at IS NOT NULL" if archived else " AND u.archived_at IS NULL"
        columns.append("u.tag")
    if q:
        where += " AND (%s)" % " OR ".join("%s LIKE ? ESCAPE '\\'" % name for name in columns)
        args += [like_pattern(q)] * len(columns)
    order = "%s %s, u.id DESC" % (
        USER_SORTS.get(sort, USER_SORTS["last_used"]),
        "DESC" if desc else "ASC",
    )
    total = conn.execute("SELECT COUNT(*) FROM users u WHERE " + where, args).fetchone()[0]
    rows = conn.execute(
        "SELECT u.*, (SELECT MAX(k.last_used_at) FROM api_keys k WHERE k.user_id = u.id) "
        "AS last_used_at FROM users u WHERE " + where + " ORDER BY " + order + " LIMIT ? OFFSET ?",
        args + [limit, offset],
    ).fetchall()
    return total, rows


def set_archived(conn, user_ids, archived):
    """Move accounts in or out of the inactive list; sign-in and keys are unaffected."""
    return conn.execute(
        "UPDATE users SET archived_at = CASE WHEN ? THEN COALESCE(archived_at, ?) END "
        "WHERE id IN (%s)" % ", ".join("?" * len(user_ids)),
        [archived, now_ms()] + user_ids,
    ).rowcount


def set_tags(conn, user_ids, tag, manager):
    """Put users into a tag group as members, or as managers serving it.

    A None tag takes members out of any group, while a manager always needs the group it serves.
    """
    return conn.execute(
        "UPDATE users SET role = ?, tag = ? WHERE role != ? AND id IN (%s)"
        % ", ".join("?" * len(user_ids)),
        [Role.MANAGER if manager else Role.USER, tag, Role.ADMIN] + user_ids,
    ).rowcount


def list_tags(conn):
    """Tags in use, each with how many regular users and managers carry it."""
    return conn.execute(
        "SELECT tag, SUM(role = ?) AS users, SUM(role = ?) AS managers FROM users "
        "WHERE tag IS NOT NULL GROUP BY tag ORDER BY tag",
        (Role.USER, Role.MANAGER),
    ).fetchall()


def set_status(conn, user_id, status):
    """Ban or re-enable an account; a ban also signs it out everywhere."""
    with transaction(conn):
        conn.execute("UPDATE users SET status = ? WHERE id = ?", (status, user_id))
        if status == UserStatus.BANNED:
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))


def set_alias(conn, operator, user_id, alias):
    """Name an account operator administers so staff can recognize it; None clears the name.

    All staff share one alias per account, and its owner never sees it.
    """
    row = get_managed(conn, operator, user_id)
    conn.execute("UPDATE users SET alias = ? WHERE id = ?", (alias, row["id"]))


def overview_counts(conn, today):
    return {
        "total": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "today": conn.execute(
            "SELECT COUNT(*) FROM users WHERE created_at >= ?", (today,)
        ).fetchone()[0],
        "balance_total_micro": conn.execute("SELECT SUM(balance_micro) FROM users").fetchone()[0]
        or 0,
    }


# ---- Sync worker and CLI ----


def create_admin(conn, username, password=None):
    """Return (user, created); an existing account is promoted without a password change."""
    validate_username(username)
    row = find_by_username(conn, username)
    if row:
        conn.execute(
            "UPDATE users SET role = ?, status = ?, tag = NULL WHERE id = ?",
            (Role.ADMIN, UserStatus.ACTIVE, row["id"]),
        )
        return get(conn, row["id"]), False
    if password is None:
        raise ValueError("password is required for a new administrator")
    validate_password(password)
    user_id = conn.execute(
        "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
        (username, hash_password(password), Role.ADMIN, now_ms()),
    ).lastrowid
    return get(conn, user_id), True
