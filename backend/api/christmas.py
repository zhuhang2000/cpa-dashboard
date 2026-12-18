"""Christmas check-in for signed-in users."""

from fastapi import APIRouter, Depends

from api.dependencies import get_connection, get_runtime, json_body, require_user
from services import christmas

router = APIRouter(tags=["christmas"])


@router.get("/api/christmas/status")
def christmas_status(
    user=Depends(require_user), conn=Depends(get_connection), runtime=Depends(get_runtime)
):
    """查看站点当天日期、七日签到进度和全勤勋章状态。simulated 为真时只记录模拟领取。"""
    cfg = runtime.cfg
    return christmas.get_status(
        conn, user["id"], cfg["tz_offset_minutes"], cfg["christmas_enabled"]
    )


@router.post("/api/christmas/claim")
def claim_christmas_gift(
    user=Depends(require_user),
    body=Depends(json_body),
    conn=Depends(get_connection),
    runtime=Depends(get_runtime),
):
    """提交日历返回的 event_id 和 gift_id（日期）。重复领取返回原记录。"""
    cfg = runtime.cfg
    result = christmas.claim(
        conn, user["id"], body, cfg["tz_offset_minutes"], cfg["christmas_enabled"]
    )
    if "balance" in result:
        runtime.worker.trigger()
    return result
