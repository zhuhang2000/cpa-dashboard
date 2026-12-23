"""Daily check-in and administrator progress for configured events."""

from fastapi import APIRouter, Depends

from api.dependencies import get_connection, get_runtime, json_body, require_admin, require_user
from services import accounts
from services.events import checkin
from services.events.definitions import get_event

router = APIRouter(tags=["events"])


# ---- User endpoints ----


@router.get("/api/events/{event_id}/status")
def status(
    event_id: str,
    user=Depends(require_user),
    conn=Depends(get_connection),
    runtime=Depends(get_runtime),
):
    """查看站点当天日期、活动签到进度和全勤勋章状态。"""
    return checkin.get_status(
        conn, user["id"], get_event(event_id), runtime.cfg["tz_offset_minutes"]
    )


@router.post("/api/events/{event_id}/claim")
def claim(
    event_id: str,
    user=Depends(require_user),
    body=Depends(json_body),
    conn=Depends(get_connection),
    runtime=Depends(get_runtime),
):
    """提交活动日历返回的 gift_id（日期）。重复领取返回原记录。"""
    result = checkin.claim(
        conn, user["id"], get_event(event_id), body, runtime.cfg["tz_offset_minutes"]
    )
    if "balance" in result:
        runtime.worker.trigger()
    return result


# ---- Administrator endpoints ----


@router.get(
    "/api/admin/users/{user_id:int}/events/{event_id}", dependencies=[Depends(require_admin)]
)
def admin_status(
    user_id: int, event_id: str, conn=Depends(get_connection), runtime=Depends(get_runtime)
):
    accounts.get(conn, user_id)
    return checkin.get_status(conn, user_id, get_event(event_id), runtime.cfg["tz_offset_minutes"])
