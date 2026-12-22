"""Public site information and administrator runtime settings/sync actions."""

from fastapi import APIRouter, Depends

from api.dependencies import get_connection, get_runtime, json_body, require_admin
from core.constants import INVITE_BONUS, INVITE_REBATE_PERCENT, VERSION
from services.events import checkin
from services.notices import latest_at

router = APIRouter(tags=["settings"])


# ---- User endpoints ----


@router.get("/api/status")
def get_status(runtime=Depends(get_runtime), conn=Depends(get_connection)):
    cfg, settings = runtime.cfg, runtime.settings
    return {
        "site_name": settings.get("site_name"),
        "public_api_base": settings.get("public_api_base"),
        "redeem_shop_url": settings.get("redeem_shop_url"),
        "notice_latest_at": latest_at(conn),
        "allow_register": settings.get("allow_register"),
        "invite_bonus": INVITE_BONUS,
        "invite_rebate_percent": INVITE_REBATE_PERCENT,
        "currency_symbol": cfg["currency_symbol"],
        "max_keys_per_user": cfg["max_keys_per_user"],
        "credit_ratio": cfg["credit_ratio"],
        "checkin": checkin.schedule(cfg["tz_offset_minutes"]),
        "version": VERSION,
    }


# ---- Administrator endpoints ----


@router.get("/api/admin/settings", dependencies=[Depends(require_admin)])
def admin_get_settings(runtime=Depends(get_runtime)):
    return {"settings": runtime.settings.all()}


@router.put("/api/admin/settings", dependencies=[Depends(require_admin)])
def admin_put_settings(data: dict = Depends(json_body), runtime=Depends(get_runtime)):
    return {"settings": runtime.settings.update(data)}


@router.post("/api/admin/sync", dependencies=[Depends(require_admin)])
def admin_run_sync(runtime=Depends(get_runtime)):
    runtime.worker.reset_backoff()
    runtime.worker.invalidate_prices()
    runtime.worker.run_once()
    return {"nodes": runtime.worker.status()}
