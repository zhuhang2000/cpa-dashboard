"""Exercise business endpoints through FastAPI with real temporary databases."""

import sqlite3
from copy import deepcopy
from datetime import datetime

from fastapi.testclient import TestClient

from core.config import load_config
from core.db import now_ms
from core.security import sha256_hex
from runtime.app import Runtime, create_app

EXPECTED_ROUTES = {
    ("GET", "/api/status"),
    ("GET", "/api/prices"),
    ("POST", "/api/auth/register"),
    ("POST", "/api/auth/login"),
    ("POST", "/api/auth/logout"),
    ("GET", "/api/user/me"),
    ("POST", "/api/user/invite-code"),
    ("GET", "/api/user/invites"),
    ("GET", "/api/user/honors"),
    ("PUT", "/api/user/honors"),
    ("PUT", "/api/user/profile"),
    ("POST", "/api/user/password"),
    ("GET", "/api/keys"),
    ("POST", "/api/keys"),
    ("PATCH", "/api/keys/{key_id}"),
    ("DELETE", "/api/keys/{key_id}"),
    ("POST", "/api/keys/{key_id}/reveal"),
    ("GET", "/api/usage/summary"),
    ("GET", "/api/usage/logs"),
    ("GET", "/api/usage/export"),
    ("GET", "/api/billing/transactions"),
    ("POST", "/api/billing/redeem"),
    ("GET", "/api/events/{event_id}/status"),
    ("POST", "/api/events/{event_id}/claim"),
    ("GET", "/api/admin/users/{user_id}/events/{event_id}"),
    ("GET", "/api/admin/overview"),
    ("GET", "/api/admin/users"),
    ("POST", "/api/admin/users/archive"),
    ("POST", "/api/admin/users/tag"),
    ("GET", "/api/admin/tags"),
    ("PUT", "/api/admin/users/{user_id}/status"),
    ("PUT", "/api/admin/users/{user_id}/alias"),
    ("GET", "/api/admin/users/{user_id}/keys"),
    ("GET", "/api/admin/users/{user_id}/invites"),
    ("DELETE", "/api/admin/users/{user_id}/keys/{key_id}"),
    ("POST", "/api/admin/users/{user_id}/balance"),
    ("POST", "/api/admin/users/{user_id}/password"),
    ("GET", "/api/admin/users/{user_id}/billing/transactions"),
    ("GET", "/api/admin/billing/transactions"),
    ("GET", "/api/admin/users/{user_id}/usage/logs"),
    ("GET", "/api/admin/codes"),
    ("POST", "/api/admin/codes"),
    ("DELETE", "/api/admin/codes/{code}"),
    ("GET", "/api/admin/prices"),
    ("PUT", "/api/admin/prices"),
    ("POST", "/api/admin/prices/discount"),
    ("POST", "/api/admin/prices/visibility"),
    ("GET", "/api/admin/settings"),
    ("PUT", "/api/admin/settings"),
    ("GET", "/api/notices"),
    ("POST", "/api/notices/{notice_id}/read"),
    ("GET", "/api/admin/notices/{notice_id}/readers"),
    ("POST", "/api/admin/notices"),
    ("PUT", "/api/admin/notices/{notice_id}"),
    ("DELETE", "/api/admin/notices/{notice_id}"),
    ("POST", "/api/admin/sync"),
    ("GET", "/api/admin/routing"),
}


class FakeCPA:
    """Only the external management transport is fake; sync and accounting are real."""

    configured = True
    base = "https://cpa.example.test"

    def __init__(self):
        self.keys = ["foreign-key"]

    def list_api_keys(self):
        return list(self.keys)

    def add_api_key(self, key):
        if key not in self.keys:
            self.keys.append(key)

    def remove_api_key(self, key):
        self.keys.remove(key)

    def put_api_keys(self, keys):
        self.keys = list(keys)


def run_portal_scenario(admin, user, bootstrap_admin, append_usage):
    """Reusable HTTP scenario; setup callbacks keep it independent of app internals.

    Clients need request(), headers and their own cookie jars. The returned
    response records can also be normalized for comparison with a legacy server.
    """
    covered, records = set(), []
    for client in (admin, user):
        client.headers["X-Requested-With"] = "portal"

    def call(client, method, path, expected=200, route=None, **kwargs):
        response = client.request(method, path, **kwargs)
        assert response.status_code == expected, (method, path, response.status_code, response.text)
        payload = (
            response.json()
            if "application/json" in response.headers.get("content-type", "")
            else response.text
        )
        covered.add((method, route or path))
        records.append(
            {
                "method": method,
                "route": route or path,
                "status": response.status_code,
                "body": payload,
                "location": response.headers.get("location"),
            }
        )
        return payload, response

    status, _ = call(admin, "GET", "/api/status")
    assert "payment" not in status and status["credit_ratio"] == 1.0
    call(admin, "GET", "/api/prices")
    registered, _ = call(
        admin,
        "POST",
        "/api/auth/register",
        json={
            "username": "scenario-admin",
            "password": "admin-password",
            "email": "admin@example.test",
        },
    )
    bootstrap_admin(registered["user"]["id"])
    call(admin, "POST", "/api/auth/logout", json={})
    logged_in, _ = call(
        admin,
        "POST",
        "/api/auth/login",
        json={
            "username": "scenario-admin",
            "password": "admin-password",
        },
    )
    assert logged_in["user"]["role"] == "admin"

    registered, _ = call(
        user,
        "POST",
        "/api/auth/register",
        json={
            "username": "scenario-user",
            "password": "user-password",
            "email": "user@example.test",
        },
    )
    user_id = registered["user"]["id"]
    invitation, _ = call(user, "POST", "/api/user/invite-code")
    invites, _ = call(user, "GET", "/api/user/invites")
    assert invites["items"] == [] and invites["total"] == invites["total_rebate"] == 0
    me, _ = call(user, "GET", "/api/user/me")
    assert me["user"]["id"] == user_id and me["user"]["balance"] == 0
    assert me["user"]["invite_code"] == invitation["invite_code"]
    honors, _ = call(user, "GET", "/api/user/honors")
    assert honors == {"items": [], "equipped_badge": None, "equipped_title": None}
    call(user, "PUT", "/api/user/honors", expected=403, json={"equipped_badge": "tree"})
    cleared, _ = call(user, "PUT", "/api/user/honors", json={"equipped_title": None})
    assert cleared == honors
    profile, _ = call(user, "PUT", "/api/user/profile", json={"email": "updated@example.test"})
    assert profile["user"]["email"] == "updated@example.test"
    call(
        user,
        "POST",
        "/api/user/password",
        json={
            "old_password": "user-password",
            "new_password": "new-user-password",
        },
    )
    call(user, "GET", "/api/admin/overview", expected=403)

    keys, _ = call(user, "GET", "/api/keys")
    assert keys["items"] == []
    created, _ = call(user, "POST", "/api/keys", json={"name": "original", "quota": 20})
    key_id, secret = created["item"]["id"], created["key"]
    updated, _ = call(
        user,
        "PATCH",
        f"/api/keys/{key_id}",
        route="/api/keys/{key_id}",
        json={"name": "production", "quota": 40},
    )
    assert updated["item"]["name"] == "production" and updated["item"]["quota"] == 40
    revealed, _ = call(
        user, "POST", f"/api/keys/{key_id}/reveal", route="/api/keys/{key_id}/reveal", json={}
    )
    assert revealed["key"] == secret
    temporary, _ = call(user, "POST", "/api/keys", json={"name": "temporary"})
    temporary_id = temporary["item"]["id"]
    call(user, "DELETE", f"/api/keys/{temporary_id}", route="/api/keys/{key_id}")

    users, _ = call(admin, "GET", "/api/admin/users", params={"q": "scenario-user"})
    assert users["total"] == 1 and users["items"][0]["key_count"] == 1
    for archived in (True, False):
        moved, _ = call(
            admin, "POST", "/api/admin/users/archive", json={"ids": [user_id], "archived": archived}
        )
        assert moved == {"updated": 1}
        hidden, _ = call(
            admin, "GET", "/api/admin/users", params={"q": "scenario-user", "archived": 1}
        )
        assert hidden["total"] == int(archived)
        users, _ = call(admin, "GET", "/api/admin/users", params={"q": "scenario-user"})
        assert users["total"] == int(not archived)
    me, _ = call(user, "GET", "/api/user/me")
    assert "archived_at" not in me["user"]
    tagged, _ = call(
        admin, "POST", "/api/admin/users/tag", json={"ids": [user_id], "tags": ["VIP", "Beta"]}
    )
    assert tagged == {"updated": 1}
    tags, _ = call(admin, "GET", "/api/admin/tags")
    assert tags == {
        "items": [
            {"tag": "Beta", "users": 1},
            {"tag": "VIP", "users": 1},
        ]
    }
    by_tag, _ = call(admin, "GET", "/api/admin/users", params={"tag": "Beta"})
    assert [item["id"] for item in by_tag["items"]] == [user_id]
    assert by_tag["items"][0]["tags"] == ["Beta", "VIP"]
    aliased, _ = call(
        admin,
        "PUT",
        f"/api/admin/users/{user_id}/alias",
        route="/api/admin/users/{user_id}/alias",
        json={"alias": "场景用户"},
    )
    assert aliased == {"ok": True}
    users, _ = call(admin, "GET", "/api/admin/users", params={"q": "场景"})
    assert [item["id"] for item in users["items"]] == [user_id]
    managed_invites, _ = call(
        admin,
        "GET",
        f"/api/admin/users/{user_id}/invites",
        route="/api/admin/users/{user_id}/invites",
    )
    assert managed_invites["items"] == [] and managed_invites["total"] == 0
    extra, _ = call(user, "POST", "/api/keys", json={"name": "unused-admin-cleanup"})
    managed, _ = call(
        admin, "GET", f"/api/admin/users/{user_id}/keys", route="/api/admin/users/{user_id}/keys"
    )
    assert {item["key"] for item in managed["items"]} == {secret, extra["key"]}
    call(
        admin,
        "DELETE",
        f"/api/admin/users/{user_id}/keys/{extra['item']['id']}",
        route="/api/admin/users/{user_id}/keys/{key_id}",
    )
    call(
        admin,
        "PUT",
        f"/api/admin/users/{user_id}/status",
        route="/api/admin/users/{user_id}/status",
        json={"status": "active"},
    )
    balance, _ = call(
        admin,
        "POST",
        f"/api/admin/users/{user_id}/balance",
        route="/api/admin/users/{user_id}/balance",
        json={"amount": 10, "type": "recharge", "note": "initial credit"},
    )
    assert balance["balance"] == 10
    generated, _ = call(
        admin,
        "POST",
        "/api/admin/codes",
        json={"amount": 5, "count": 2, "batch": "scenario", "type": "recharge"},
    )
    codes = generated["codes"]
    listed, _ = call(
        admin, "GET", "/api/admin/codes", params={"batch": "scenario", "status": "unused"}
    )
    assert listed["total"] == 2
    call(admin, "DELETE", "/api/admin/codes/" + codes[1], route="/api/admin/codes/{code}")
    redeemed, _ = call(
        user, "POST", "/api/billing/redeem", json={"code": codes[0].replace("-", "").lower()}
    )
    assert redeemed == {"amount": 5, "balance": 15}
    call(user, "POST", "/api/billing/redeem", expected=400, json={"code": codes[0]})

    call(admin, "GET", "/api/admin/settings")
    settings, _ = call(
        admin,
        "PUT",
        "/api/admin/settings",
        json={
            "site_name": "Scenario portal",
        },
    )
    assert settings["settings"]["site_name"] == "Scenario portal"
    assert "cpamp_price_discount" not in settings["settings"]
    status, _ = call(user, "GET", "/api/status")
    assert status["site_name"] == "Scenario portal"
    assert status["redeem_shop_url"] == "https://wzyp.cn/shop/TYQVB48P"
    assert status["notice_latest_at"] is None

    call(
        admin,
        "PUT",
        "/api/admin/settings",
        expected=400,
        json={"redeem_shop_url": "javascript:alert(1)"},
    )
    updated, _ = call(
        admin,
        "PUT",
        "/api/admin/settings",
        json={"redeem_shop_url": "https://shop.example.test/demo"},
    )
    assert updated["settings"]["redeem_shop_url"] == "https://shop.example.test/demo"
    status, _ = call(user, "GET", "/api/status")
    assert status["redeem_shop_url"] == "https://shop.example.test/demo"
    cleared, _ = call(admin, "PUT", "/api/admin/settings", json={"redeem_shop_url": "  "})
    assert cleared["settings"]["redeem_shop_url"] == ""
    status, _ = call(user, "GET", "/api/status")
    assert status["redeem_shop_url"] == ""

    call(user, "POST", "/api/admin/notices", expected=403, json={"content": "not an admin"})
    published, _ = call(admin, "POST", "/api/admin/notices", json={"content": "系统维护通知"})
    notice = published["notice"]
    read_path = f"/api/notices/{notice['id']}/read"
    read_route = "/api/notices/{notice_id}/read"
    assert notice["version"] == 1
    initial, _ = call(admin, "GET", "/api/notices")
    assert initial["items"][0]["is_read"] is False
    for _ in range(2):
        result, _ = call(user, "POST", read_path, route=read_route, json={"version": 1})
        assert result == {"ok": True}
    result, _ = call(admin, "POST", read_path, route=read_route, json={"version": 1})
    assert result == {"ok": True, "read_count": 2}
    readers_path = f"/api/admin/notices/{notice['id']}/readers"
    readers_route = "/api/admin/notices/{notice_id}/readers"
    call(user, "GET", readers_path, route=readers_route, expected=403, params={"version": 1})
    readers, _ = call(admin, "GET", readers_path, route=readers_route, params={"version": 1})
    assert {r["username"] for r in readers["items"]} == {"scenario-admin", "scenario-user"}
    assert len(readers["items"]) == 2
    assert all(r["first_read_at"] >= notice["created_at"] for r in readers["items"])
    notice_route = "/api/admin/notices/{notice_id}"
    edited, _ = call(
        admin,
        "PUT",
        f"/api/admin/notices/{notice['id']}",
        route=notice_route,
        json={"content": "系统维护通知（时间已调整）"},
    )
    assert edited["notice"]["created_at"] == notice["created_at"]
    assert edited["notice"]["version"] == 2
    listed_notices, _ = call(user, "GET", "/api/notices")
    assert [item["content"] for item in listed_notices["items"]] == ["系统维护通知（时间已调整）"]
    assert listed_notices["items"][0]["is_read"] is False
    call(admin, "GET", readers_path, route=readers_route, expected=409, params={"version": 1})
    readers, _ = call(admin, "GET", readers_path, route=readers_route, params={"version": 2})
    assert readers["items"] == []
    call(user, "POST", read_path, route=read_route, expected=409, json={"version": 1})
    result, _ = call(admin, "POST", read_path, route=read_route, json={"version": 2})
    assert result["read_count"] == 1
    status, _ = call(user, "GET", "/api/status")
    assert status["notice_latest_at"] == edited["notice"]["updated_at"]
    call(admin, "DELETE", f"/api/admin/notices/{notice['id']}", route=notice_route)
    listed_notices, _ = call(user, "GET", "/api/notices")
    assert listed_notices["items"] == []
    call(
        admin,
        "PUT",
        "/api/admin/prices",
        json={"model": "demo-model", "discount": 0.5, "note": "test price"},
    )
    prices, _ = call(admin, "GET", "/api/admin/prices")
    assert prices["items"][0]["source"] == "discount" and prices["items"][0]["discount"] == 0.5
    public, _ = call(user, "GET", "/api/prices")
    assert (
        public["items"][0]["input"] == 2
        and public["items"][0]["discount"] == 0.5
        and public["items"][0]["official"]["input"] == 4
    )
    call(
        admin, "POST", "/api/admin/prices/visibility", json={"model": "demo-model", "hidden": True}
    )
    public, _ = call(user, "GET", "/api/prices")
    assert public["items"] == []
    call(
        admin, "POST", "/api/admin/prices/visibility", json={"model": "demo-model", "hidden": False}
    )

    append_usage(secret)
    synced, _ = call(admin, "POST", "/api/admin/sync", json={})
    assert synced["nodes"][0]["cpamp"]["ok"] is True
    assert synced["nodes"][0]["cpamp"]["billed_events"] == 2
    call(admin, "POST", "/api/admin/sync", json={})
    routed, _ = call(admin, "GET", "/api/admin/routing")
    assert "routing" not in routed
    assert routed["nginx"] == {"configured": False, "error": None, "nodes": {}}
    assert routed["nodes"][0]["cpamp"]["ok"] is True
    call(user, "GET", "/api/admin/routing", expected=403)
    summary, _ = call(user, "GET", "/api/usage/summary", params={"days": 7})
    assert summary["total"] == {"requests": 2, "cost": 3}
    assert summary["balance"] == 12 and len(summary["daily"]) == 7
    logs, _ = call(user, "GET", "/api/usage/logs", params={"key_id": key_id, "model": "demo-model"})
    assert logs["total"] == 2 and logs["sum_cost"] == 3
    failed, _ = call(user, "GET", "/api/usage/logs", params={"status": "failed"})
    assert failed["total"] == 1 and failed["sum_cost"] == 0
    exported, response = call(user, "GET", "/api/usage/export")
    assert "text/csv" in response.headers["content-type"]
    assert (
        "demo-model" in exported
        and "3.000000" in exported
        and "attachment" in response.headers["content-disposition"]
    )
    keys, _ = call(user, "GET", "/api/keys")
    assert len(keys["items"]) == 1 and keys["items"][0]["used"] == 3
    assert keys["items"][0]["request_count"] == 2
    ranked, _ = call(admin, "GET", "/api/admin/users", params={"sort": "last_used", "order": "asc"})
    assert ranked["items"][0]["last_used_at"] is None
    assert ranked["items"][-1]["id"] == user_id and ranked["items"][-1]["last_used_at"]
    admin_logs, _ = call(
        admin,
        "GET",
        f"/api/admin/users/{user_id}/usage/logs",
        route="/api/admin/users/{user_id}/usage/logs",
        params={"key_id": key_id},
    )
    assert admin_logs["total"] == 2 and admin_logs["sum_cost"] == 3

    ledger, _ = call(user, "GET", "/api/billing/transactions")
    assert ledger["total"] == 2
    assert {entry["type"] for entry in ledger["items"]} == {"admin", "redeem"}
    assert all("****" in entry["ref"] for entry in ledger["items"] if entry["type"] == "redeem")
    admin_ledger, _ = call(
        admin,
        "GET",
        f"/api/admin/users/{user_id}/billing/transactions",
        route="/api/admin/users/{user_id}/billing/transactions",
    )
    by_type = {entry["type"]: entry for entry in admin_ledger["items"]}
    assert admin_ledger["total"] == 2 and by_type["redeem"]["ref"] == codes[0]
    assert by_type["admin"]["operator"] == "scenario-admin"
    tagged_ledger, _ = call(
        admin, "GET", "/api/admin/billing/transactions", params={"tag": "VIP", "q": "scenario-user"}
    )
    assert (tagged_ledger["total"], tagged_ledger["sum_amount"]) == (2, 15)
    assert {entry["username"] for entry in tagged_ledger["items"]} == {"scenario-user"}
    assert all(entry["tags"] == ["Beta", "VIP"] for entry in tagged_ledger["items"])
    operator = tagged_ledger["operators"][0]
    assert operator["username"] == "scenario-admin"
    by_operator, _ = call(
        admin,
        "GET",
        "/api/admin/billing/transactions",
        params={"operator": operator["id"], "start": now_ms() - 3600000},
    )
    assert (by_operator["total"], by_operator["sum_credit"], by_operator["sum_debit"]) == (1, 10, 0)
    me, _ = call(user, "GET", "/api/user/me")
    assert me["user"]["balance"] == 12 and me["user"]["total_spent"] == 3
    assert me["user"]["total_recharge"] == 15

    event_id = next(event["event_id"] for event in status["checkin"]["events"] if event["active"])
    event_route = "/api/events/{event_id}"
    event_path = event_route.format(event_id=event_id)
    calendar, _ = call(user, "GET", f"{event_path}/status", route=f"{event_route}/status")
    assert calendar["active"] and len(calendar["days"]) == 7
    gift = {"gift_id": calendar["days"][0]["gift_id"]}
    claim, _ = call(user, "POST", f"{event_path}/claim", route=f"{event_route}/claim", json=gift)
    assert not claim["already_claimed"] and claim["amount"] == 2.88 and claim["balance"] == 14.88
    retry, _ = call(user, "POST", f"{event_path}/claim", route=f"{event_route}/claim", json=gift)
    assert retry["already_claimed"] and retry["amount"] == claim["amount"]
    route = "/api/admin/users/{user_id}/events/{event_id}"
    activity = route.format(user_id=user_id, event_id=event_id)
    call(user, "GET", activity, expected=403, route=route)
    official, _ = call(admin, "GET", activity, route=route)
    assert official["claimed_days"] == 1 and official["total_amount"] == 2.88

    overview, _ = call(admin, "GET", "/api/admin/overview")
    assert overview["users"]["total"] == 2
    assert overview["usage"]["today"] == {"requests": 2, "cost": 3}
    assert overview["recharge"]["today"] == 15
    res, _ = call(
        admin,
        "POST",
        "/api/admin/prices/discount",
        json={"models": ["demo-model"], "discount": 0.8},
    )
    assert res["updated"] == 1
    public, _ = call(user, "GET", "/api/prices")
    listed = public["items"][0]
    assert (
        listed["source"] == "discount"
        and listed["input"] == 3.2
        and listed["discount"] == 0.8
        and listed["official"]["input"] == 4
        and listed["note"] == "test price"
    )
    res, _ = call(
        admin,
        "POST",
        "/api/admin/prices/discount",
        json={"models": ["demo-model"], "discount": None},
    )
    assert res["updated"] == 1
    public, _ = call(user, "GET", "/api/prices")
    listed = public["items"][0]
    assert (
        listed["source"] == "cpamp"
        and listed["input"] == 4
        and listed["discount"] is None
        and listed["official"] is None
        and listed["note"] == "test price"
    )

    call(user, "POST", "/api/auth/logout", json={})
    call(
        user,
        "POST",
        "/api/auth/login",
        json={"username": "updated@example.test", "password": "new-user-password"},
    )
    call(
        admin,
        "PUT",
        f"/api/admin/users/{user_id}/status",
        route="/api/admin/users/{user_id}/status",
        json={"status": "banned"},
    )
    logged_out, _ = call(user, "GET", "/api/user/me")
    assert logged_out == {"user": None, "key_count": 0}
    call(user, "GET", "/api/keys", expected=401)
    call(
        user,
        "POST",
        "/api/auth/login",
        expected=403,
        json={"username": "scenario-user", "password": "new-user-password"},
    )
    # Reset last, as it signs the user out; the banned user still cannot sign in with it.
    call(
        admin,
        "POST",
        f"/api/admin/users/{user_id}/password",
        route="/api/admin/users/{user_id}/password",
        json={"password": "reset-password"},
    )
    call(
        user,
        "POST",
        "/api/auth/login",
        expected=403,
        json={"username": "scenario-user", "password": "reset-password"},
    )
    call(admin, "POST", "/api/admin/sync", json={})
    return covered, records


def test_all_business_endpoints_through_fastapi(tmp_path, monkeypatch):
    cfg = deepcopy(load_config())
    local_day = datetime.fromisoformat("2026-12-19T12:00:00+00:00")
    timestamp = int(local_day.timestamp() * 1000) - cfg["tz_offset_minutes"] * 60000
    monkeypatch.setattr("services.events.checkin.now_ms", lambda: timestamp)
    cfg["data_dir"] = str(tmp_path / "portal")
    cfg["frontend_dir"] = str(tmp_path)
    usage_db = str(tmp_path / "cpamp.sqlite")
    cfg["nodes"] = [
        {**cfg["nodes"][0], "usage_db": usage_db, "cpamp_base_url": "", "cpamp_admin_key": ""}
    ]
    cfg["router"] = {"control_url": "", "control_token": ""}
    source = sqlite3.connect(usage_db)
    source.executescript("""
        CREATE TABLE usage_events (
            id INTEGER PRIMARY KEY, event_hash TEXT, timestamp_ms INTEGER, model TEXT,
            api_key_hash TEXT, input_tokens INTEGER, output_tokens INTEGER, failed INTEGER
        );
        CREATE TABLE model_prices (model TEXT, prompt_per_1m REAL, completion_per_1m REAL);
        INSERT INTO model_prices VALUES ('demo-model', 4, 8);
    """)
    source.close()
    runtime = Runtime(cfg)
    runtime.nodes[0].cpa = FakeCPA()

    def bootstrap_admin(user_id):
        conn = runtime.db()
        try:
            conn.execute("UPDATE users SET role = 'admin' WHERE id = ?", (user_id,))
        finally:
            conn.close()

    def append_usage(secret):
        source = sqlite3.connect(usage_db)
        try:
            timestamp = now_ms()
            source.executemany(
                "INSERT INTO usage_events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        1,
                        "scenario-success",
                        timestamp,
                        "demo-model",
                        sha256_hex(secret),
                        1000000,
                        250000,
                        0,
                    ),
                    (
                        2,
                        "scenario-failed",
                        timestamp + 1,
                        "demo-model",
                        sha256_hex(secret),
                        1000,
                        10,
                        1,
                    ),
                ],
            )
            source.commit()
        finally:
            source.close()

    app = create_app(runtime=runtime, start_worker=False)
    with TestClient(app) as admin, TestClient(app) as user:
        covered, records = run_portal_scenario(admin, user, bootstrap_admin, append_usage)
        actual_routes = {
            (method.upper(), path)
            for path, operations in app.openapi()["paths"].items()
            for method in operations
            if method in {"get", "post", "put", "patch", "delete"}
        }
    assert len(EXPECTED_ROUTES) == 57
    assert covered == EXPECTED_ROUTES
    assert actual_routes == EXPECTED_ROUTES
    assert len(records) > 39
    assert runtime.nodes[0].cpa.keys == ["foreign-key"]
    conn = runtime.db()
    try:
        user = conn.execute("SELECT * FROM users WHERE username = 'scenario-user'").fetchone()
        assert (user["balance_micro"], user["total_spent_micro"], user["status"]) == (
            14880000,
            3000000,
            "banned",
        )
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM sessions WHERE user_id = ?", (user["id"],)
            ).fetchone()[0]
            == 0
        )
        assert conn.execute("SELECT COUNT(*) FROM usage_logs").fetchone()[0] == 2
        assert conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 3
    finally:
        conn.close()
