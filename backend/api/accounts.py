"""Account, authentication and administrator user endpoints."""

from fastapi import APIRouter, Depends, Request, Response

from api.dependencies import (
    clear_session_cookie,
    client_ip,
    current_user,
    get_connection,
    get_runtime,
    json_body,
    pagination,
    require_admin,
    require_user,
    set_session_cookie,
)
from services import accounts, api_keys, honors
from services.billing import money

router = APIRouter(tags=["accounts"])


def user_public(row):
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"] or "",
        "role": row["role"],
        "status": row["status"],
        "balance": money(row["balance_micro"]),
        "total_recharge": money(row["total_recharge_micro"]),
        "total_spent": money(row["total_spent_micro"]),
        "created_at": row["created_at"],
        "last_active_at": row["last_active_at"],
    }


def _session_user(row):
    return {
        **user_public(row),
        "invite_code": row["invite_code"],
        "equipped_badge": row["equipped_badge"],
        "equipped_title": row["equipped_title"],
    }


# ---- User endpoints ----


@router.post("/api/auth/register")
def register(
    request: Request,
    response: Response,
    data: dict = Depends(json_body),
    conn=Depends(get_connection),
    runtime=Depends(get_runtime),
):
    row, token, max_age = accounts.register(
        conn,
        data,
        client_ip(request),
        runtime.limiter,
        runtime.settings.get("allow_register"),
        runtime.cfg["session_days"],
        request.headers.get("User-Agent", ""),
        tz_offset_minutes=runtime.cfg["tz_offset_minutes"],
    )
    if row["invited_by"] is not None:
        runtime.worker.trigger()
    set_session_cookie(request, response, token, max_age)
    return {"user": _session_user(row)}


@router.post("/api/auth/login")
def login(
    request: Request,
    response: Response,
    data: dict = Depends(json_body),
    conn=Depends(get_connection),
    runtime=Depends(get_runtime),
):
    row, token, max_age = accounts.login(
        conn,
        data,
        client_ip(request),
        runtime.limiter,
        runtime.cfg["session_days"],
        request.headers.get("User-Agent", ""),
    )
    set_session_cookie(request, response, token, max_age)
    return {"user": _session_user(row)}


@router.post("/api/auth/logout")
def logout(request: Request, response: Response, conn=Depends(get_connection)):
    accounts.logout(conn, getattr(request.state, "session_hash", None))
    clear_session_cookie(response)
    return {"ok": True}


@router.get("/api/user/me")
def get_me(user=Depends(current_user), conn=Depends(get_connection)):
    if user is None:
        return {"user": None, "key_count": 0}
    return {"user": _session_user(user), "key_count": api_keys.count_live(conn, user["id"])}


@router.post("/api/user/invite-code")
def generate_invite_code(user=Depends(require_user), conn=Depends(get_connection)):
    return {"invite_code": accounts.generate_invite_code(conn, user["id"])}


@router.get("/api/user/invites")
def list_invites(request: Request, user=Depends(require_user), conn=Depends(get_connection)):
    return accounts.list_invites(conn, user["id"], *pagination(request))


@router.put("/api/user/profile")
def update_profile(
    user=Depends(require_user), data: dict = Depends(json_body), conn=Depends(get_connection)
):
    return {"user": _session_user(accounts.update_profile(conn, user["id"], data))}


@router.get("/api/user/honors")
def get_honors(user=Depends(require_user), conn=Depends(get_connection)):
    """查看已获得的勋章、称号及当前佩戴状态。"""
    return honors.get_status(conn, user["id"])


@router.put("/api/user/honors")
def update_honors(
    user=Depends(require_user), data: dict = Depends(json_body), conn=Depends(get_connection)
):
    """传入 equipped_badge 或 equipped_title，使用对应标识佩戴，null 卸下，省略则保留。"""
    return honors.equip(conn, user["id"], data)


@router.post("/api/user/password")
def change_password(
    request: Request,
    user=Depends(require_user),
    data: dict = Depends(json_body),
    conn=Depends(get_connection),
):
    accounts.change_password(conn, user, data, request.state.session_hash)
    return {"ok": True}


# ---- Administrator endpoints ----


@router.get("/api/admin/users", dependencies=[Depends(require_admin)])
def admin_list_users(request: Request, conn=Depends(get_connection)):
    page, size, offset = pagination(request)
    q = (request.query_params.get("q") or "").strip()
    archived = request.query_params.get("archived") == "1"
    sort = request.query_params.get("sort") or "last_used"
    desc = request.query_params.get("order") != "asc"
    tag = (request.query_params.get("tag") or "").strip()
    total, rows = accounts.search(conn, q, size, offset, archived, sort, desc, tag=tag)
    key_counts = api_keys.live_counts(conn, [row["id"] for row in rows])
    tags_by_user = accounts.tags_for_users(conn, [row["id"] for row in rows])
    items = []
    for row in rows:
        item = user_public(row)
        item.update(
            alias=row["alias"] or "",
            key_count=key_counts.get(row["id"], 0),
            last_used_at=row["last_used_at"],
            tags=tags_by_user.get(row["id"], []),
        )
        items.append(item)
    return {"items": items, "total": total, "page": page, "page_size": size}


@router.get("/api/admin/users/{user_id:int}/invites", dependencies=[Depends(require_admin)])
def admin_list_invites(user_id: int, request: Request, conn=Depends(get_connection)):
    return accounts.list_admin_invites(conn, user_id, *pagination(request))


@router.post("/api/admin/users/archive")
def admin_archive_users(
    admin=Depends(require_admin), data: dict = Depends(json_body), conn=Depends(get_connection)
):
    return {"updated": accounts.set_archived(conn, data.get("ids"), data.get("archived"))}


@router.post("/api/admin/users/tag")
def admin_tag_users(
    admin=Depends(require_admin), data: dict = Depends(json_body), conn=Depends(get_connection)
):
    if "tags" in data:
        tags = data.get("tags")
    else:
        single = data.get("tag")
        tags = [single] if single else []
    mode = data.get("mode") or "replace"
    updated = accounts.set_tags(conn, data.get("ids"), tags, mode=mode)
    return {"updated": updated}


@router.get("/api/admin/tags", dependencies=[Depends(require_admin)])
def admin_list_tags(conn=Depends(get_connection)):
    return {
        "items": [{"tag": row["tag"], "users": row["users"]} for row in accounts.list_tags(conn)]
    }


@router.put("/api/admin/users/{user_id:int}/status")
def admin_set_user_status(
    user_id: int,
    admin=Depends(require_admin),
    data: dict = Depends(json_body),
    conn=Depends(get_connection),
    runtime=Depends(get_runtime),
):
    accounts.set_status(conn, user_id, data.get("status"))
    # Key availability follows the account status, so sync CPA now.
    runtime.worker.trigger()
    return {"ok": True}


@router.put("/api/admin/users/{user_id:int}/alias")
def admin_set_user_alias(
    user_id: int,
    admin=Depends(require_admin),
    data: dict = Depends(json_body),
    conn=Depends(get_connection),
):
    accounts.set_alias(conn, user_id, data.get("alias"))
    return {"ok": True}


@router.post("/api/admin/users/{user_id:int}/password")
def admin_reset_password(
    user_id: int,
    admin=Depends(require_admin),
    data: dict = Depends(json_body),
    conn=Depends(get_connection),
):
    accounts.reset_password(conn, user_id, data.get("password"))
    return {"ok": True}
