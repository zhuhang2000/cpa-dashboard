"""Important notices: every signed-in user reads them; admins publish, edit and delete."""

from fastapi import APIRouter, Depends

from api.dependencies import get_connection, json_body, require_admin, require_user
from services import notices

router = APIRouter(tags=["notices"])


# ---- User endpoints ----


@router.get("/api/notices")
def list_notices(user=Depends(require_user), conn=Depends(get_connection)):
    return notices.list_notices(conn, user["id"])


@router.post("/api/notices/{notice_id}/read")
def record_notice_read(
    notice_id: int,
    user=Depends(require_user),
    body=Depends(json_body),
    conn=Depends(get_connection),
):
    return notices.record_notice_read(conn, notice_id, user, body.get("version"))


# ---- Administrator endpoints ----


@router.get("/api/admin/notices/{notice_id}/readers", dependencies=[Depends(require_admin)])
def admin_list_notice_readers(notice_id: int, version: int, conn=Depends(get_connection)):
    return notices.list_notice_readers(conn, notice_id, version)


@router.post("/api/admin/notices")
def admin_create_notice(
    admin=Depends(require_admin), body=Depends(json_body), conn=Depends(get_connection)
):
    return notices.create_notice(conn, admin["id"], body)


@router.put("/api/admin/notices/{notice_id}", dependencies=[Depends(require_admin)])
def admin_update_notice(notice_id: int, body=Depends(json_body), conn=Depends(get_connection)):
    return notices.update_notice(conn, notice_id, body)


@router.delete("/api/admin/notices/{notice_id}", dependencies=[Depends(require_admin)])
def admin_delete_notice(notice_id: int, conn=Depends(get_connection)):
    return notices.delete_notice(conn, notice_id)
