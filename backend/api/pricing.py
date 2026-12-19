"""HTTP endpoints for public model pricing and administrator price settings."""

from fastapi import APIRouter, Depends

from api.dependencies import current_user, get_connection, get_runtime, json_body, require_admin
from core.db import now_ms
from services import pricing, promotions

router = APIRouter(tags=["pricing"])


# ---- User endpoints ----


@router.get("/api/prices")
def list_prices(
    conn=Depends(get_connection), runtime=Depends(get_runtime), user=Depends(current_user)
):
    user_discount = None
    if user is not None:
        now = now_ms()
        discount = promotions.load_model_discounts(
            conn, runtime.cfg["tz_offset_minutes"], now, now, user_id=user["id"]
        )
        user_discount = discount(user["id"], now)
    return pricing.list_prices(
        conn, runtime.worker.cpamp_prices(), runtime.cfg["currency_symbol"], user_discount
    )


# ---- Administrator endpoints ----


@router.get("/api/admin/prices")
def admin_list_prices(
    admin=Depends(require_admin), conn=Depends(get_connection), runtime=Depends(get_runtime)
):
    return pricing.admin_list_prices(conn, runtime.worker.cpamp_prices())


@router.put("/api/admin/prices")
def admin_upsert_price(
    admin=Depends(require_admin), body=Depends(json_body), conn=Depends(get_connection)
):
    return pricing.upsert_price(conn, body)


@router.post("/api/admin/prices/discount")
def admin_set_discounts(
    admin=Depends(require_admin), body=Depends(json_body), conn=Depends(get_connection)
):
    return pricing.set_discounts(conn, body)


@router.post("/api/admin/prices/visibility")
def admin_set_visibility(
    admin=Depends(require_admin), body=Depends(json_body), conn=Depends(get_connection)
):
    return pricing.set_visibility(conn, body)
