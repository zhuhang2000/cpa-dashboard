"""Daily Christmas gifts. The seven official claims also prove permanent medal ownership."""

from datetime import datetime, timedelta, timezone

from core.constants import TxType
from core.db import now_ms, transaction
from core.errors import ApiError
from services import billing

EVENT_ID = "christmas-2026"
DISCOUNT_DAY = "2026-12-20"
REWARDS = {
    "2026-12-19": "2.88",
    DISCOUNT_DAY: "0",  # All models at up to half the official rate.
    "2026-12-21": "3.88",
    "2026-12-22": "5.88",
    "2026-12-23": "0",  # Manual recharge match, displayed in the portal only.
    "2026-12-24": "5.20",
    "2026-12-25": "12.25",
}
DAYS = tuple(REWARDS)


def _claims(conn, user_id, event_id):
    return {
        row["gift_id"]: row
        for row in conn.execute(
            "SELECT gift_id, amount_micro, claimed_at FROM christmas_claims "
            "WHERE user_id = ? AND event_id = ?",
            (user_id, event_id),
        )
        if row["gift_id"] in REWARDS
    }


def has_tree(conn, user_id):
    return len(_claims(conn, user_id, EVENT_ID)) == len(DAYS)


def load_model_discounts(conn, tz_offset_minutes):
    """Read official claims once per batch. Late imports use the original request time."""
    site_tz = timezone(timedelta(minutes=tz_offset_minutes))
    end = datetime.fromisoformat(DAYS[-1]).replace(tzinfo=site_tz) + timedelta(days=1)
    expires_at = int(end.timestamp() * 1000)
    claims = dict(
        conn.execute(
            "SELECT user_id, claimed_at FROM christmas_claims WHERE event_id = ? AND gift_id = ?",
            (EVENT_ID, DISCOUNT_DAY),
        )
    )

    def discount(user_id, timestamp):
        start = claims.get(user_id)
        return 0.5 if start is not None and start <= timestamp < expires_at else None

    return discount


def get_status(conn, user_id, tz_offset_minutes, enabled):
    return _calendar(conn, user_id, tz_offset_minutes, enabled, now_ms())


def _calendar(conn, user_id, tz_offset_minutes, enabled, now):
    event_id = EVENT_ID if enabled else f"{EVENT_ID}-preview"
    local_ms = now + tz_offset_minutes * 60000
    today = datetime.fromtimestamp(local_ms / 1000, tz=timezone.utc).date().isoformat()
    claims = _claims(conn, user_id, event_id)
    days = []
    for day in DAYS:
        row = claims.get(day)
        status = "available" if day == today else "missed" if day < today else "locked"
        days.append(
            {
                "gift_id": day,
                "status": "claimed" if row else status,
                "amount": billing.money(row["amount_micro"]) if row else None,
                "claimed_at": row["claimed_at"] if row else None,
            }
        )
    return {
        "event_id": event_id,
        "simulated": not enabled,
        "today": today,
        "active": DAYS[0] <= today <= DAYS[-1],
        "next_day_in_ms": 86400000 - local_ms % 86400000,
        "days": days,
        "christmas_tree": len(claims) == len(DAYS),
        "claimed_days": len(claims),
        "total_amount": billing.money(sum(row["amount_micro"] for row in claims.values())),
    }


def claim(conn, user_id, data, tz_offset_minutes, enabled):
    gift_id = data.get("gift_id")
    if set(data) != {"event_id", "gift_id"} or gift_id not in DAYS:
        raise ApiError(400, "请指定活动和有效的礼物")

    # Check eligibility after acquiring the write lock, including on a midnight retry.
    with transaction(conn):
        now = now_ms()
        calendar = _calendar(conn, user_id, tz_offset_minutes, enabled, now)
        event_id = calendar["event_id"]
        if data["event_id"] != event_id:
            raise ApiError(409, "活动已更新，请刷新签到日历")
        index = DAYS.index(gift_id)
        gift = calendar["days"][index]
        if gift["status"] == "claimed":
            return {**gift, "simulated": not enabled, "already_claimed": True, "calendar": calendar}
        if gift["status"] != "available":
            raise ApiError(409, "只能领取当天的圣诞礼物")

        amount = billing.to_micro(REWARDS[gift_id])
        conn.execute(
            "INSERT INTO christmas_claims (user_id, event_id, gift_id, amount_micro, claimed_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, event_id, gift_id, amount, now),
        )
        calendar = _calendar(conn, user_id, tz_offset_minutes, enabled, now)
        result = {
            **calendar["days"][index],
            "simulated": not enabled,
            "already_claimed": False,
            "calendar": calendar,
        }
        if enabled and amount:
            balance = billing.apply_credit(
                conn,
                user_id,
                amount,
                TxType.BONUS,
                ref=f"{event_id}/{gift_id}",
                note=f"圣诞签到 {gift_id}",
            )
            result["balance"] = billing.money(balance)
        return result
