"""User model discounts for price display and historical usage billing."""

from datetime import datetime, time, timedelta, timezone

from services.events.definitions import EVENTS, ModelDiscount


def load_model_discounts(conn, tz_offset_minutes, start_ms, end_ms, *, user_id=None):
    """Load relevant claims once for a batch or a single user's price lookup.

    Use original request timestamps even if usage arrives after an event ends.
    """
    site_tz = timezone(timedelta(minutes=tz_offset_minutes))
    offers = {}
    for event in EVENTS.values():
        end = datetime.combine(event.end + timedelta(days=1), time.min, site_tz)
        expires_at = int(end.timestamp() * 1000)
        if start_ms >= expires_at:
            continue
        for gift_id, gift in event.daily_gifts():
            if not isinstance(gift.reward, ModelDiscount):
                continue
            first = datetime.fromisoformat(gift_id).replace(tzinfo=site_tz)
            if end_ms < int(first.timestamp() * 1000):
                continue
            sql = "SELECT user_id, claimed_at FROM event_claims WHERE event_id = ? AND gift_id = ?"
            params = (event.id, gift_id)
            if user_id is not None:
                sql += " AND user_id = ?"
                params += (user_id,)
            for owner, claimed_at in conn.execute(sql, params):
                offers.setdefault(owner, []).append((claimed_at, expires_at, gift.reward.rate))

    def discount(owner, timestamp):
        return min(
            (rate for start, end, rate in offers.get(owner, ()) if start <= timestamp < end),
            default=None,
        )

    return discount
