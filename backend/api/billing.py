"""HTTP endpoints for balances and recharge codes."""

from fastapi import APIRouter, Depends, Request

from api.dependencies import (
    client_ip,
    get_connection,
    get_runtime,
    int_arg,
    json_body,
    pagination,
    query_arg,
    require_admin,
    require_user,
)
from services import accounts, billing

router = APIRouter(tags=["billing"])


def _ledger_filters(request):
    filters = {}
    for name in ("operator", "start", "end"):
        if query_arg(request, name):
            filters[name] = int_arg(request, name, 0)
    for name in ("q", "type", "tag"):
        if query_arg(request, name):
            filters[name] = query_arg(request, name)
    return filters


# ---- User endpoints ----


@router.get("/api/billing/transactions")
def list_transactions(request: Request, user=Depends(require_user), conn=Depends(get_connection)):
    return billing.list_transactions(conn, user["id"], *pagination(request))


@router.post("/api/billing/redeem")
def redeem(
    request: Request,
    user=Depends(require_user),
    body=Depends(json_body),
    conn=Depends(get_connection),
    runtime=Depends(get_runtime),
):
    result = billing.redeem(conn, user["id"], body.get("code"), runtime.limiter, client_ip(request))
    runtime.worker.trigger()
    return result


# ---- Administrator endpoints ----


@router.get(
    "/api/admin/users/{user_id:int}/billing/transactions", dependencies=[Depends(require_admin)]
)
def admin_list_transactions(user_id: int, request: Request, conn=Depends(get_connection)):
    user = accounts.get(conn, user_id)
    return billing.list_transactions(conn, user["id"], *pagination(request), admin=True)


@router.get("/api/admin/billing/transactions", dependencies=[Depends(require_admin)])
def admin_list_all_transactions(request: Request, conn=Depends(get_connection)):
    return billing.list_all_transactions(conn, *pagination(request), _ledger_filters(request))


@router.post("/api/admin/users/{user_id:int}/balance")
def admin_adjust_balance(
    user_id: int,
    admin=Depends(require_admin),
    body=Depends(json_body),
    conn=Depends(get_connection),
    runtime=Depends(get_runtime),
):
    user = accounts.get(conn, user_id)
    result = billing.adjust_balance(conn, user["id"], admin["id"], body)
    runtime.worker.trigger()
    return result


@router.get("/api/admin/codes")
def admin_list_codes(request: Request, admin=Depends(require_admin), conn=Depends(get_connection)):
    return billing.list_codes(
        conn,
        *pagination(request),
        status=query_arg(request, "status"),
        batch=query_arg(request, "batch") or "",
        query=query_arg(request, "q") or "",
    )


@router.post("/api/admin/codes")
def admin_create_codes(
    admin=Depends(require_admin), body=Depends(json_body), conn=Depends(get_connection)
):
    return billing.create_codes(conn, admin["id"], body)


@router.delete("/api/admin/codes/{code}")
def admin_delete_code(code: str, admin=Depends(require_admin), conn=Depends(get_connection)):
    billing.delete_code(conn, code)
    return {"ok": True}
