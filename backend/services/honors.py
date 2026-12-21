"""Permanent honors and independent badge/title selections."""

from core.db import transaction
from core.errors import ApiError


def grant(conn, user_id, honor_id, earned_at, source):
    """Award once in the caller's transaction, preserving any existing selection."""
    added = conn.execute(
        "INSERT OR IGNORE INTO user_honors (user_id, honor_id, earned_at, source) "
        "VALUES (?, ?, ?, ?)",
        (user_id, honor_id, earned_at, source),
    )
    if added.rowcount:
        conn.execute(
            "UPDATE users SET equipped_badge = COALESCE(equipped_badge, ?), "
            "equipped_title = COALESCE(equipped_title, ?) WHERE id = ?",
            (honor_id, honor_id, user_id),
        )


def get_status(conn, user_id):
    rows = conn.execute(
        "SELECT u.equipped_badge, u.equipped_title, h.honor_id, h.earned_at, h.source "
        "FROM users u LEFT JOIN user_honors h ON h.user_id = u.id "
        "WHERE u.id = ? ORDER BY h.earned_at DESC, h.honor_id",
        (user_id,),
    ).fetchall()
    if not rows:
        raise ApiError(404, "用户不存在")
    return {
        "items": [
            {"id": row["honor_id"], "earned_at": row["earned_at"], "source": row["source"]}
            for row in rows
            if row["honor_id"] is not None
        ],
        "equipped_badge": rows[0]["equipped_badge"],
        "equipped_title": rows[0]["equipped_title"],
    }


def equip(conn, user_id, data):
    if not data or set(data) - {"equipped_badge", "equipped_title"}:
        raise ApiError(400, "请指定要佩戴或卸下的勋章或称号")
    with transaction(conn):
        status = get_status(conn, user_id)
        owned = {item["id"] for item in status["items"]}
        for value in data.values():
            if value is None:
                continue
            if not isinstance(value, str) or not value.strip():
                raise ApiError(400, "勋章或称号标识无效")
            if value not in owned:
                raise ApiError(403, "只能佩戴已获得的勋章或称号")
        status.update(data)
        conn.execute(
            "UPDATE users SET equipped_badge = ?, equipped_title = ? WHERE id = ?",
            (status["equipped_badge"], status["equipped_title"], user_id),
        )
        return status
