"""Financial operations keep their transaction and pricing contracts after extraction."""

from copy import deepcopy

import pytest

from core.config import load_config
from core.constants import OrderStatus, RedeemType, TxType
from core.db import MIGRATIONS, connect, init_db, transaction
from core.security import RateLimiter
from integrations import epay
from services import billing, pricing


@pytest.fixture
def billing_conn(tmp_path):
    path = str(tmp_path / "billing.sqlite")
    init_db(path)
    conn = connect(path)
    conn.execute(
        "INSERT INTO users(id, username, password_hash, balance_micro, created_at) "
        "VALUES (1, 'customer', 'unused', 10000000, 1)"
    )
    try:
        yield conn
    finally:
        conn.close()


def payment_config():
    cfg = deepcopy(load_config())
    cfg["payment"]["epay"].update(
        enabled=True,
        gateway="https://pay.example.test",
        pid="merchant",
        key="test-key",
        site_url="https://portal.example.test",
    )
    return cfg


def signed_callback(cfg, order_no, **changes):
    params = {
        "pid": "merchant",
        "out_trade_no": order_no,
        "trade_no": "gateway-trade",
        "trade_status": "TRADE_SUCCESS",
        "money": "12.34",
    }
    params.update(changes)
    params["sign"] = epay.sign(params, cfg["payment"]["epay"]["key"])
    return params


def test_payment_callback_credits_once_and_reports_changed(billing_conn):
    cfg = payment_config()
    order = billing.create_order(
        billing_conn,
        cfg,
        lambda _: "Test portal",
        RateLimiter(),
        1,
        {"channel": "alipay", "amount": "12.349"},
        "https://fallback.example.test",
    )
    order_no = order["order_no"]
    assert billing.settle_epay(billing_conn, cfg, signed_callback(cfg, order_no, money="99")) == (
        False,
        order_no,
        False,
    )
    params = signed_callback(cfg, order_no)
    assert billing.settle_epay(billing_conn, cfg, params) == (True, order_no, True)
    assert billing.settle_epay(billing_conn, cfg, params) == (True, order_no, False)
    user = billing_conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
    assert user["balance_micro"] == 22340000
    assert user["total_recharge_micro"] == 12340000
    assert billing_conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 1
    saved = billing_conn.execute("SELECT * FROM orders WHERE order_no = ?", (order_no,)).fetchone()
    assert saved["status"] == OrderStatus.PAID
    assert saved["pay_amount"] == "12.34"
    assert saved["trade_no"] == "gateway-trade"


def test_payment_callback_rejects_bad_signature_without_writing(billing_conn):
    cfg = payment_config()
    order = billing.create_order(
        billing_conn,
        cfg,
        lambda _: "Test portal",
        RateLimiter(),
        1,
        {"channel": "alipay", "amount": "12.34"},
        "https://fallback.example.test",
    )
    params = signed_callback(cfg, order["order_no"])
    params["sign"] = "invalid"
    assert billing.settle_epay(billing_conn, cfg, params) == (False, order["order_no"], False)
    assert billing_conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 0
    assert billing_conn.execute("SELECT balance_micro FROM users").fetchone()[0] == 10000000


def test_create_codes_supports_cli_and_retries_collisions(billing_conn, monkeypatch):
    values = iter(["AAAA-BBBB-CCCC-DDDD", "AAAA-BBBB-CCCC-DDDD", "1111-2222-3333-4444"])
    monkeypatch.setattr(billing, "new_redeem_code", lambda: next(values))
    data = {"amount": "5", "count": 2, "batch": "cli-batch", "type": RedeemType.RECHARGE}
    codes = billing.create_codes(billing_conn, None, data)["codes"]
    assert codes == ["AAAA-BBBB-CCCC-DDDD", "1111-2222-3333-4444"]
    rows = billing_conn.execute("SELECT * FROM redeem_codes ORDER BY code").fetchall()
    assert len(rows) == 2
    assert all(row["amount_micro"] == 5000000 and row["created_by"] is None for row in rows)
    assert all(row["batch"] == "cli-batch" and row["expires_at"] is None for row in rows)
    result = billing.redeem(billing_conn, 1, "aaaabbbbccccdddd", RateLimiter(), "127.0.0.1")
    assert result == {"amount": 5, "balance": 15}


def test_code_generation_rolls_back_partial_batch(billing_conn, monkeypatch):
    values = iter(["AAAA-BBBB-CCCC-DDDD"])
    monkeypatch.setattr(billing, "new_redeem_code", lambda: next(values))
    with pytest.raises(StopIteration):
        billing.create_codes(
            billing_conn, None, {"amount": 5, "count": 2, "type": RedeemType.RECHARGE}
        )
    assert billing_conn.execute("SELECT COUNT(*) FROM redeem_codes").fetchone()[0] == 0


def test_usage_charge_rolls_back_with_its_caller(billing_conn):
    with pytest.raises(RuntimeError):
        with transaction(billing_conn):
            billing.charge_usage(billing_conn, 1, 2500000)
            raise RuntimeError("usage insertion failed")
    user = billing_conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
    assert (user["balance_micro"], user["total_spent_micro"]) == (10000000, 0)
    with transaction(billing_conn):
        billing.charge_usage(billing_conn, 1, 2500000)
    user = billing_conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
    assert (user["balance_micro"], user["total_spent_micro"]) == (7500000, 2500000)


def test_admin_balance_gift_recharge_and_deduction_statistics(admin_client, runtime):
    client = admin_client
    user_id = client.get("/api/user/me").json()["user"]["id"]
    url = f"/api/admin/users/{user_id}/balance"
    for payload, balance, recharge, tx_type, note in (
        ({"amount": 7, "type": "gift"}, 7, 0, "bonus", "管理员赠送"),
        ({"amount": 5, "type": "recharge", "note": "线下收款"}, 12, 5, "admin", "线下收款"),
        ({"amount": -3}, 9, 5, "admin", "管理员扣款"),
    ):
        response = client.post(url, json=payload)
        assert response.status_code == 200
        assert response.json() == {"balance": balance}
        user = client.get("/api/user/me").json()["user"]
        assert user["total_recharge"] == recharge and user["total_spent"] == 0
        overview = client.get("/api/admin/overview").json()
        assert overview["recharge"] == {"today": recharge, "month": recharge}
        assert sum(row["recharge"] for row in overview["daily"]) == recharge
        latest = client.get("/api/billing/transactions").json()["items"][0]
        assert latest["type"] == tx_type and latest["note"] == note
        assert latest["amount"] == payload["amount"] and latest["balance_after"] == balance
    conn = runtime.db()
    try:
        assert [row[0] for row in conn.execute("SELECT operator_id FROM transactions")] == [
            user_id,
            user_id,
            user_id,
        ]
    finally:
        conn.close()


def test_admin_positive_adjustment_requires_type(admin_client):
    client = admin_client
    user_id = client.get("/api/user/me").json()["user"]["id"]
    for payload in ({"amount": 5}, *({"amount": 5, "type": t} for t in (None, "", "bonus", []))):
        assert client.post(f"/api/admin/users/{user_id}/balance", json=payload).status_code == 400
    assert client.get("/api/user/me").json()["user"]["balance"] == 0
    assert client.get("/api/billing/transactions").json()["total"] == 0


def test_all_transactions_filters_combine_and_the_totals_follow_them(billing_conn):
    conn = billing_conn
    conn.execute(
        "INSERT INTO users(id, username, email, password_hash, role, tag, created_at) VALUES "
        "(2, 'member', 'member@example.test', 'unused', 'user', 'VIP', 1), "
        "(3, 'keeper', NULL, 'unused', 'manager', 'VIP', 1), "
        "(4, 'root', NULL, 'unused', 'admin', NULL, 1)"
    )
    with transaction(conn):
        billing.apply_credit(conn, 2, 5000000, TxType.ADMIN, note="线下收款", operator_id=3)
        billing.apply_credit(conn, 2, -1000000, TxType.ADMIN, note="纠正", operator_id=3)
        billing.apply_credit(conn, 2, 2000000, TxType.REDEEM_GIFT, ref="AAAA-BBBB-CCCC-DDDD")
        billing.apply_credit(conn, 1, 3000000, TxType.BONUS, note="管理员赠送", operator_id=4)
    # Entry n is written at n seconds.
    conn.execute("UPDATE transactions SET created_at = id * 1000")

    def listed(**filters):
        return billing.list_all_transactions(conn, 1, 20, 0, filters)

    every = listed()
    totals = (every["total"], every["sum_credit"], every["sum_debit"], every["sum_amount"])
    assert totals == (4, 10, -1, 9)
    assert every["operators"] == [
        {"id": 3, "username": "keeper", "role": "manager"},
        {"id": 4, "username": "root", "role": "admin"},
    ]
    newest = every["items"][0]
    assert (newest["username"], newest["tag"], newest["operator"]) == ("customer", "", "root")
    vip = listed(tag="vip")
    assert (vip["total"], vip["sum_amount"]) == (3, 6)
    # Administrators see full redeem codes and who adjusted the balance.
    assert [(item["ref"], item["operator"]) for item in vip["items"]] == [
        ("AAAA-BBBB-CCCC-DDDD", ""),
        ("", "keeper"),
        ("", "keeper"),
    ]
    # The filters combine, and every total covers exactly the entries they keep.
    by_keeper = listed(operator=3, type=TxType.ADMIN, tag="VIP")
    assert [item["amount"] for item in by_keeper["items"]] == [-1, 5]
    assert (by_keeper["sum_credit"], by_keeper["sum_debit"], by_keeper["sum_amount"]) == (5, -1, 4)
    in_range = listed(start=2000, end=4000)
    assert [item["amount"] for item in in_range["items"]] == [2, -1]
    assert (in_range["sum_credit"], in_range["sum_debit"]) == (2, -1)
    assert listed(operator=4, tag="VIP")["total"] == 0
    # q finds the user by any part of the name or email, ignoring case.
    by_user = listed(q="MEM")
    assert (by_user["total"], by_user["sum_credit"], by_user["sum_debit"]) == (3, 7, -1)
    assert listed(q="example.test")["total"] == 3
    assert listed(q="cust", operator=4)["sum_amount"] == 3
    assert listed(q="%")["total"] == 0
    nothing = {"items": [], "total": 0, "sum_amount": 0, "sum_credit": 0, "sum_debit": 0}
    assert listed(tag="Other") == {**every, **nothing}
    # Entries follow their user, so moving the user to another tag moves its history too.
    conn.execute("UPDATE users SET tag = 'Other' WHERE id = 2")
    assert listed(tag="Other")["total"] == 3


def test_pricing_precedence_aliases_and_public_visibility(billing_conn):
    external = pricing.prices_from_external(
        {
            "Demo": {"input": 2, "output": 4, "cache_read": 0.2, "cache_write": 2.5},
            "Other": {"input": 4, "output": 8, "cache_read": 0.4, "cache_write": 5},
        }
    )
    pricing.upsert_price(billing_conn, {"model": "Demo", "discount": 0.5, "note": "半价促销"})
    book = pricing.build_price_book(billing_conn, external)
    discounted, source = book.resolve("Demo")
    assert source == "discount"
    assert discounted.cost_micro(1000000, 0, 0, 0) == 1000000
    alias, source = book.resolve("vendor/demo")
    assert source == "discount"
    assert alias.as_dict() == {
        "input": 1,
        "output": 2,
        "cache_read": 0.1,
        "cache_write": 1.25,
        "tiers": [],
    }
    full, source = book.resolve("vendor/other")
    assert source == "cpamp"
    assert full.input == 4
    assert book.resolve("unknown-model") == (None, "none")

    assert pricing.set_discounts(billing_conn, {"models": ["Other"], "discount": 0}) == {
        "updated": 1
    }
    free_book = pricing.build_price_book(billing_conn, external)
    free, source = free_book.resolve("Other")
    assert source == "discount" and free.cost_micro(1000000, 1000000, 0, 500000) == 0

    assert pricing.set_discounts(billing_conn, {"models": ["Demo", "Other"], "discount": 0.8}) == {
        "updated": 2
    }
    assert pricing.set_discounts(billing_conn, {"models": ["Demo", "Other"], "discount": None}) == {
        "updated": 2
    }
    reset_book = pricing.build_price_book(billing_conn, external)
    assert reset_book.resolve("Demo")[1] == "cpamp"
    assert reset_book.resolve("Other")[1] == "cpamp"
    assert [row["model"] for row in billing_conn.execute("SELECT model FROM model_prices")] == [
        "Demo"
    ]

    pricing.set_visibility(billing_conn, {"model": "Demo", "hidden": True})
    public_models = [m["model"] for m in pricing.list_prices(billing_conn, external, "$")["items"]]
    assert "Demo" not in public_models and "Other" in public_models
    admin_items = {
        m["model"]: m for m in pricing.admin_list_prices(billing_conn, external)["items"]
    }
    assert admin_items["Demo"]["hidden"] is True and admin_items["Demo"]["note"] == "半价促销"


def test_long_context_tier_prices_the_whole_request_and_takes_the_discount(billing_conn):
    tier = {"threshold": 272000, "input": 8, "output": 30, "cache_read": 0.8, "cache_write": 10}
    base = {"input": 4, "output": 20, "cache_read": 0.4, "cache_write": 5, "tiers": [tier]}
    external = pricing.prices_from_external({"Discounted": base, "Full": base})
    pricing.upsert_price(billing_conn, {"model": "Discounted", "discount": 0.8})
    book = pricing.build_price_book(billing_conn, external)
    discounted, source = book.resolve("Discounted")
    assert source == "discount"
    # Input exactly at the threshold stays on the base price; one token more moves every token.
    assert discounted.cost_micro(72000, 200000, 0, 10000) == 454400
    assert discounted.cost_micro(100000, 200000, 0, 10000) == 1008000
    full, source = book.resolve("Full")
    assert source == "cpamp"
    assert full.cost_micro(100000, 200000, 0, 10000) == 1260000
    # Both price pages list the discounted tier for Discounted and full official tier for Full.
    selling = {
        "threshold": 272000,
        "input": 6.4,
        "output": 24,
        "cache_read": 0.64,
        "cache_write": 8,
    }
    listed = {m["model"]: m for m in pricing.list_prices(billing_conn, external, "$")["items"]}
    assert (listed["Discounted"]["tiers"], listed["Full"]["tiers"]) == ([selling], [tier])
    admin = {m["model"]: m for m in pricing.admin_list_prices(billing_conn, external)["items"]}
    assert (admin["Discounted"]["price"]["tiers"], admin["Full"]["price"]["tiers"]) == (
        [selling],
        [tier],
    )
    assert admin["Discounted"]["cpamp"]["tiers"] == [tier]


def test_public_prices_carry_the_discount_and_official_prices(billing_conn):
    official = {"input": 10, "output": 20, "cache_read": 1, "cache_write": 12.5}
    external = pricing.prices_from_external({"Discounted": official, "Official": official})
    pricing.upsert_price(billing_conn, {"model": "Discounted", "discount": 0.8})
    listing = pricing.list_prices(billing_conn, external, "$")
    discounted, full = listing["items"]
    assert "discount" not in listing
    assert (
        discounted["input"],
        discounted["output"],
        discounted["discount"],
        discounted["official"],
    ) == (8, 16, 0.8, {**official, "tiers": []})
    assert (full["input"], full["output"], full["discount"], full["official"]) == (
        10,
        20,
        None,
        None,
    )


def test_schema_v9_migrates_legacy_model_prices(tmp_path):
    path = str(tmp_path / "legacy.sqlite")
    conn = connect(path)
    try:
        conn.executescript("\n".join(MIGRATIONS[:8]) + "\nPRAGMA user_version = 8;")
        conn.execute(
            "INSERT INTO model_prices "
            "(model, input_price, output_price, cache_read_price, cache_write_price, note, updated_at) "
            "VALUES ('no-note', 1, 2, NULL, NULL, NULL, 1)"
        )
        conn.execute(
            "INSERT INTO model_prices "
            "(model, input_price, output_price, cache_read_price, cache_write_price, note, updated_at) "
            "VALUES ('with-note', 3, 4, NULL, NULL, '  支持 1M  ', 1)"
        )
    finally:
        conn.close()

    init_db(path)
    conn = connect(path)
    try:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
        rows = [
            tuple(r)
            for r in conn.execute("SELECT model, discount, note FROM model_prices").fetchall()
        ]
        assert rows == [("with-note", None, "  支持 1M  ")]
    finally:
        conn.close()
