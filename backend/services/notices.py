"""Important notices that admins publish to every user, kept as a dated history."""

from core.constants import Role
from core.db import now_ms, transaction
from core.errors import ApiError

# ---- Shared ----


def _public(row):
    return {
        "id": row["id"],
        "content": row["content"],
        "version": row["version"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _require_version(conn, notice_id, version):
    row = conn.execute("SELECT version FROM notices WHERE id = ?", (notice_id,)).fetchone()
    if row is None:
        raise ApiError(404, "公告不存在")
    if version != row["version"]:
        raise ApiError(409, "公告已更新，请返回列表重新打开")


# ---- User operations ----


def list_notices(conn, user_id):
    rows = conn.execute(
        "SELECT n.*, r.user_id IS NOT NULL AS is_read FROM notices n "
        "LEFT JOIN notice_reads r ON r.notice_id = n.id AND r.notice_version = n.version "
        "AND r.user_id = ? ORDER BY n.created_at DESC, n.id DESC",
        (user_id,),
    )
    return {"items": [{**_public(row), "is_read": bool(row["is_read"])} for row in rows]}


def latest_at(conn):
    return conn.execute("SELECT MAX(updated_at) FROM notices").fetchone()[0]


def record_notice_read(conn, notice_id, user, version):
    """Check the displayed version, record its first open and count in one transaction."""
    if type(version) is not int or version < 1:
        raise ApiError(400, "公告版本无效")
    with transaction(conn):
        _require_version(conn, notice_id, version)
        conn.execute(
            "INSERT INTO notice_reads (notice_id, notice_version, user_id, first_read_at) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(notice_id, notice_version, user_id) DO NOTHING",
            (notice_id, version, user["id"], now_ms()),
        )
        result = {"ok": True}
        if user["role"] == Role.ADMIN:
            result["read_count"] = conn.execute(
                "SELECT COUNT(*) FROM notice_reads WHERE notice_id = ? AND notice_version = ?",
                (notice_id, version),
            ).fetchone()[0]
        return result


# ---- Administrator operations ----


def list_notice_readers(conn, notice_id, version):
    _require_version(conn, notice_id, version)
    rows = conn.execute(
        "SELECT u.username, r.first_read_at FROM notice_reads r "
        "JOIN users u ON u.id = r.user_id WHERE r.notice_id = ? AND r.notice_version = ? "
        "ORDER BY r.first_read_at DESC, r.user_id",
        (notice_id, version),
    )
    return {"items": [dict(row) for row in rows]}


def _get(conn, notice_id):
    row = conn.execute("SELECT * FROM notices WHERE id = ?", (notice_id,)).fetchone()
    if row is None:
        raise ApiError(404, "公告不存在")
    return {"notice": _public(row)}


def create_notice(conn, operator_id, data):
    with transaction(conn):
        now = now_ms()
        notice_id = conn.execute(
            "INSERT INTO notices (content, created_by, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (data["content"], operator_id, now, now),
        ).lastrowid
        return _get(conn, notice_id)


def update_notice(conn, notice_id, data):
    with transaction(conn):
        conn.execute(
            "UPDATE notices SET content = ?, updated_at = ?, version = version + 1 WHERE id = ?",
            (data["content"], now_ms(), notice_id),
        )
        return _get(conn, notice_id)


def delete_notice(conn, notice_id):
    conn.execute("DELETE FROM notices WHERE id = ?", (notice_id,))
    return {"ok": True}
