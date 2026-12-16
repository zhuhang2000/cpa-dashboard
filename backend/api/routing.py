"""Node routing page: nginx's live node state and node sync status."""

from fastapi import APIRouter, Depends

from api.dependencies import get_connection, get_runtime, require_admin
from integrations.router import RouterError
from services import api_keys

router = APIRouter(tags=["routing"])


def _view(conn, runtime):
    client = runtime.router
    nginx = {
        "configured": client.configured,
        "error": None,
        "nodes": {},
    }
    view = {"nginx": nginx, "nodes": runtime.worker.status()}
    if not client.configured:
        return view
    try:
        live = client.status()
    except RouterError as exc:
        nginx["error"] = str(exc)
        return view

    owners = {row["key_hash"]: row["username"] for row in api_keys.alias_owners(conn)}
    for node in live["nodes"]:
        hashes = node.pop("binding_hashes", ())
        node["usernames"] = sorted({owners[h] for h in hashes if h in owners})
        nginx["nodes"][node["id"]] = node
    return view


# ---- Administrator endpoints ----


@router.get("/api/admin/routing", dependencies=[Depends(require_admin)])
def admin_get_routing(conn=Depends(get_connection), runtime=Depends(get_runtime)):
    return _view(conn, runtime)
