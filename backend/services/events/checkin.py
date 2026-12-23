"""Site-local check-in calendars and atomic, once-per-gift rewards."""

from datetime import datetime, timezone

from core.constants import DAY_MS, TxType
from core.db import now_ms, transaction
from core.errors import ApiError
from core.security import new_invite_code
from services import billing, honors
from services.events.definitions import (
    EVENTS,
    Credit,
    ModelDiscount,
    RechargeMatch,
    SpecialInvite,
)


def schedule(tz_offset_minutes):
    clock = local_clock(now_ms(), tz_offset_minutes)
    events = []
    for event in EVENTS.values():
        summary = _summary(event, clock["today"])
        for day, gift in event.daily_gifts():
            if isinstance(gift.reward, SpecialInvite):
                summary["special_invite"] = {
                    "prefix": gift.reward.prefix,
                    "valid_on": day,
                    "expires_on": summary["ends_on"],
                    "bonus": billing.money(billing.to_micro(gift.reward.bonus)),
                }
        events.append(summary)
    return {**clock, "events": events}


def get_status(conn, user_id, event, tz_offset_minutes):
    return _calendar(conn, user_id, event, local_clock(now_ms(), tz_offset_minutes))


def claim(conn, user_id, event, data, tz_offset_minutes):
    gift_id = data.get("gift_id")
    days = [day for day, _ in event.daily_gifts()]
    if set(data) != {"gift_id"} or gift_id not in days:
        raise ApiError(400, "请指定有效的礼物")
    index = days.index(gift_id)

    # Read the clock after acquiring the write lock, including on a midnight retry.
    with transaction(conn):
        now = now_ms()
        clock = local_clock(now, tz_offset_minutes)
        calendar = _calendar(conn, user_id, event, clock)
        gift = calendar["days"][index]
        if gift["status"] == "claimed":
            return {**gift, "already_claimed": True, "calendar": calendar}
        if gift["status"] != "available":
            raise ApiError(409, "只能领取当天的礼物")

        reward = event.gifts[index].reward
        amount = billing.to_micro(reward.amount) if isinstance(reward, Credit) else 0
        conn.execute(
            "INSERT INTO event_claims (user_id, event_id, gift_id, amount_micro, claimed_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, event.id, gift_id, amount, now),
        )
        if isinstance(reward, SpecialInvite):
            bonus = billing.to_micro(reward.bonus)
            while True:
                code = f"{reward.prefix}-{new_invite_code(6)}"
                inserted = conn.execute(
                    "INSERT INTO event_invite_codes "
                    "(code, user_id, event_id, gift_id, bonus_micro, max_uses) "
                    "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(code) DO NOTHING",
                    (code, user_id, event.id, gift_id, bonus, reward.max_uses),
                )
                if inserted.rowcount:
                    break
        calendar = _calendar(conn, user_id, event, clock)
        if calendar["completed"] and event.completion_honor:
            honors.grant(conn, user_id, event.completion_honor, now, event.id)
        result = {**calendar["days"][index], "already_claimed": False, "calendar": calendar}
        if amount:
            balance = billing.apply_credit(
                conn,
                user_id,
                amount,
                TxType.BONUS,
                ref=f"{event.id}/{gift_id}",
                note=f"{event.ledger_note} {gift_id}",
            )
            result["balance"] = billing.money(balance)
        return result


def local_clock(now, tz_offset_minutes):
    local_ms = now + tz_offset_minutes * 60000
    today = datetime.fromtimestamp(local_ms / 1000, tz=timezone.utc).date().isoformat()
    return {"today": today, "next_day_in_ms": DAY_MS - local_ms % DAY_MS}


def _calendar(conn, user_id, event, clock):
    today = clock["today"]
    claims = {
        row["gift_id"]: row
        for row in conn.execute(
            "SELECT gift_id, amount_micro, claimed_at, code, used_count, max_uses, bonus_micro "
            "FROM event_claims LEFT JOIN event_invite_codes USING (user_id, event_id, gift_id) "
            "WHERE user_id = ? AND event_id = ?",
            (user_id, event.id),
        )
    }
    days = []
    total = claimed = 0
    for day, gift in event.daily_gifts():
        row = claims.get(day)
        if row:
            total += row["amount_micro"]
            claimed += 1
        status = "available" if day == today else "missed" if day < today else "locked"
        days.append(
            {
                "gift_id": day,
                "name": gift.name,
                "art": gift.art,
                "wish": gift.wish,
                "reward": _reward_info(gift.reward, row),
                "status": "claimed" if row else status,
                "amount": billing.money(row["amount_micro"]) if row else None,
                "claimed_at": row["claimed_at"] if row else None,
            }
        )
    return {
        **_summary(event, today),
        **clock,
        "days": days,
        "completion_honor": event.completion_honor,
        "completed": claimed == len(days),
        "claimed_days": claimed,
        "total_amount": billing.money(total),
    }


def _summary(event, today):
    start, end = event.start.isoformat(), event.end.isoformat()
    return {
        "event_id": event.id,
        "name": event.name,
        "icon": event.icon,
        "theme": event.theme,
        "starts_on": start,
        "ends_on": end,
        "active": start <= today <= end,
    }


def _reward_info(reward, claim):
    if isinstance(reward, ModelDiscount):
        return {"type": "model_discount", "rate": reward.rate}
    if isinstance(reward, RechargeMatch):
        return {
            "type": "recharge_match",
            "limit": reward.limit,
            "percent": reward.percent,
            "expires_on": reward.expires_on.isoformat(),
        }
    if isinstance(reward, SpecialInvite):
        if not claim:
            return {"type": "special_invite"}
        return {
            "type": "special_invite",
            "bonus": billing.money(claim["bonus_micro"]),
            "max_uses": claim["max_uses"],
            "code": claim["code"],
            "used_count": claim["used_count"],
        }
    return {"type": "credit"}
