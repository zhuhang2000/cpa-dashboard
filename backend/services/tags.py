"""User tag groups stored in user_tags."""

from core.constants import Role
from core.db import transaction
from core.errors import ApiError

MAX_TAG_LEN = 20
MAX_USER_TAGS = 20


def for_users(conn, user_ids):
    """Return {user_id: [tag, ...]} sorted by tag for the given user ids."""
    ids = list(dict.fromkeys(user_ids))
    if not ids:
        return {}
    placeholders = ", ".join("?" * len(ids))
    result = {}
    for row in conn.execute(
        f"SELECT user_id, tag FROM user_tags WHERE user_id IN ({placeholders}) ORDER BY tag",
        ids,
    ):
        result.setdefault(row["user_id"], []).append(row["tag"])
    return result


def list_all(conn):
    """Tags in use, each with how many users carry it."""
    return conn.execute(
        "SELECT tag, COUNT(*) AS users FROM user_tags GROUP BY tag ORDER BY tag"
    ).fetchall()


def set_tags(conn, user_ids, add=None, remove=None):
    """Add and/or remove multiple tags on regular users inside one transaction.

    Removals apply before additions so a user at MAX_USER_TAGS can swap tags atomically.
    If the same tag (case-insensitive) appears in both add and remove, add wins.
    """
    if not isinstance(user_ids, (list, tuple)) or any(
        not isinstance(uid, int) or isinstance(uid, bool) for uid in user_ids
    ):
        raise ApiError(400, "用户列表格式不正确")
    unique_ids = list(dict.fromkeys(user_ids))
    if not unique_ids:
        return 0
    add_tags = _normalize(add)
    remove_tags = _normalize(remove)
    if add_tags and remove_tags:
        add_lower = {tag.lower() for tag in add_tags}
        remove_tags = [tag for tag in remove_tags if tag.lower() not in add_lower]
    if not add_tags and not remove_tags:
        return 0

    with transaction(conn):
        id_placeholders = ", ".join("?" * len(unique_ids))
        target_ids = [
            row["id"]
            for row in conn.execute(
                f"SELECT id FROM users WHERE role = ? AND id IN ({id_placeholders})",
                [Role.USER] + unique_ids,
            )
        ]
        if not target_ids:
            return 0
        target_placeholders = ", ".join("?" * len(target_ids))

        if remove_tags:
            remove_placeholders = ", ".join("?" * len(remove_tags))
            conn.execute(
                f"DELETE FROM user_tags WHERE user_id IN ({target_placeholders}) "
                f"AND tag IN ({remove_placeholders})",
                target_ids + remove_tags,
            )
        if add_tags:
            conn.executemany(
                "INSERT OR IGNORE INTO user_tags (user_id, tag) VALUES (?, ?)",
                [(uid, tag) for uid in target_ids for tag in add_tags],
            )
            too_many = conn.execute(
                f"SELECT 1 FROM user_tags WHERE user_id IN ({target_placeholders}) "
                "GROUP BY user_id HAVING COUNT(*) > ?",
                target_ids + [MAX_USER_TAGS],
            ).fetchone()
            if too_many is not None:
                raise ApiError(400, f"单个用户最多设置 {MAX_USER_TAGS} 个标签")
    return len(target_ids)


def _normalize(tags):
    if tags is None:
        return []
    if not isinstance(tags, (list, tuple)) or any(not isinstance(item, str) for item in tags):
        raise ApiError(400, "标签格式不正确")
    seen = set()
    cleaned = []
    for item in tags:
        tag = " ".join(item.split())
        if not tag:
            continue
        if len(tag) > MAX_TAG_LEN:
            raise ApiError(400, f"单个标签最多 {MAX_TAG_LEN} 个字符")
        key = tag.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(tag)
    return cleaned
