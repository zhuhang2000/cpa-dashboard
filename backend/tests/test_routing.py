"""Node routing live monitor endpoint tests."""

import pytest

from core.security import RateLimiter
from integrations.router import RouterError
from services import accounts, api_keys


class FakeRouter:
    """Stands in for nginx's live node monitor endpoint."""

    configured = True

    def __init__(self, binding_hashes=None):
        self.binding_hashes = binding_hashes
        self.reachable = True

    def status(self):
        if not self.reachable:
            raise RouterError("无法连接 nginx 分流接口: Connection refused")
        nodes = [
            {"id": "node1", "users": 2, "inflight": 1, "today": 30, "down": False},
            {"id": "node2", "users": 1, "inflight": 0, "today": 9, "down": True},
        ]
        for node in nodes:
            node["binding_hashes"] = list((self.binding_hashes or {}).get(node["id"], ()))
        return {"nodes": nodes}


@pytest.fixture
def conn(runtime):
    conn = runtime.db()
    yield conn
    conn.close()


def test_routing_page_shows_live_state(admin_client, runtime):
    runtime.router = FakeRouter()
    page = admin_client.get("/api/admin/routing").json()
    assert "routing" not in page
    assert page["nginx"]["configured"] is True
    assert page["nginx"]["error"] is None
    assert page["nginx"]["nodes"]["node1"]["users"] == 2
    assert page["nginx"]["nodes"]["node2"]["down"] is True
    assert [node["id"] for node in page["nodes"]] == ["node1"]


def test_routing_page_when_unconfigured(admin_client, runtime):
    page = admin_client.get("/api/admin/routing").json()
    assert "routing" not in page
    assert page["nginx"] == {"configured": False, "error": None, "nodes": {}}


def test_routing_page_reports_an_unreachable_nginx(admin_client, runtime):
    runtime.router = FakeRouter()
    runtime.router.reachable = False
    page = admin_client.get("/api/admin/routing").json()
    assert page["nginx"]["configured"] is True
    assert "Connection refused" in page["nginx"]["error"]
    assert page["nginx"]["nodes"] == {}


def test_overview_only_names_the_nodes_with_sync_problems(admin_client):
    overview = admin_client.get("/api/admin/overview").json()
    assert "nodes" not in overview
    # The test runtime has no CPA management key, so node1 cannot receive keys.
    assert overview["sync_issues"] == ["node1"]


def test_routing_page_resolves_usernames_from_binding_hashes(admin_client, runtime, conn):
    limiter = RateLimiter()
    bob = accounts.register(
        conn, {"username": "bob", "password": "bob-password"}, "127.0.0.1", limiter, True, 7
    )[0]
    alice = accounts.register(
        conn, {"username": "alice", "password": "alice-password"}, "127.0.0.1", limiter, True, 7
    )[0]
    k_alice_1 = api_keys.create(conn, runtime.cfg, alice["id"], {"name": "a1"})
    k_alice_2 = api_keys.create(conn, runtime.cfg, alice["id"], {"name": "a2"})
    k_bob_deleted = api_keys.create(conn, runtime.cfg, bob["id"], {"name": "b1"})
    api_keys.soft_delete(conn, bob["id"], k_bob_deleted["id"])
    conn.commit()

    owners = api_keys.alias_owners(conn)
    assert owners
    assert all("key" not in row.keys() for row in owners)

    runtime.router = FakeRouter(
        binding_hashes={
            "node1": [
                k_alice_1["key_hash"],
                k_alice_2["key_hash"],
                k_bob_deleted["key_hash"],
                "0" * 64,
            ],
            "node2": [],
        },
    )
    page = admin_client.get("/api/admin/routing").json()
    node1 = page["nginx"]["nodes"]["node1"]
    node2 = page["nginx"]["nodes"]["node2"]
    assert "binding_hashes" not in node1
    assert "binding_hashes" not in node2
    assert node1["usernames"] == ["alice", "bob"]
    assert node2["usernames"] == []
