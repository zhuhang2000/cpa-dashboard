"""Christmas check-in for signed-in users."""

from fastapi import APIRouter, Depends

from api.dependencies import get_connection, get_runtime, json_body, require_admin, require_user
from services import accounts, christmas

router = APIRouter(tags=["christmas"])


@router.get("/api/christmas/status")
def christmas_status(
    user=Depends(require_user), conn=Depends(get_connection), runtime=Depends(get_runtime)
):
    """查看站点当天日期、七日签到进度和全勤勋章状态。"""
    return christmas.get_status(conn, user["id"], runtime.cfg["tz_offset_minutes"])


@router.post("/api/christmas/claim")
def claim_christmas_gift(
    user=Depends(require_user),
    body=Depends(json_body),
    conn=Depends(get_connection),
    runtime=Depends(get_runtime),
):
    """提交日历返回的 event_id 和 gift_id（日期）。重复领取返回原记录。"""
    result = christmas.claim(conn, user["id"], body, runtime.cfg["tz_offset_minutes"])
    if "balance" in result:
        runtime.worker.trigger()
    return result


@router.get("/api/admin/users/{user_id:int}/christmas", dependencies=[Depends(require_admin)])
def admin_status(user_id: int, conn=Depends(get_connection), runtime=Depends(get_runtime)):
    accounts.get(conn, user_id)
    return christmas.get_status(conn, user_id, runtime.cfg["tz_offset_minutes"])
