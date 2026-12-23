"""Account and key behavior exercised without HTTP or external services."""

import sqlite3
from pathlib import Path

import pytest

from core.constants import Role, UserStatus
from core.db import connect, init_db
from core.errors import ApiError
from core.security import RateLimiter, sha256_hex, verify_password
from services import accounts, api_keys

NOW = 1700000000000
DAY_MS = 86400000
# The deployment settings the key operations read.
KEY_CONFIG = {"max_keys_per_user": 10, "key_prefix": "sk-", "min_balance_to_call": 0}
CLEANUP_SQL = Path(__file__).resolve().parents[1] / "tools" / "cleanup_legacy_schema.sql"


@pytest.fixture
def account_db(tmp_path, monkeypatch):
    path = str(tmp_path / "accounts.sqlite")
    init_db(path)
    conn = connect(path)
    monkeypatch.setattr(accounts, "now_ms", lambda: NOW)
    try:
        yield conn
    finally:
        conn.close()


def add_user(conn, username, *, role=Role.USER, tag=None, tags=None):
    user_id = conn.execute(
        "INSERT INTO users (username, password_hash, role, balance_micro, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (username, "unused-test-hash", role, 1000000, NOW),
    ).lastrowid
    all_tags = list(tags or [])
    if tag is not None:
        all_tags.append(tag)
    if all_tags:
        conn.executemany(
            "INSERT OR IGNORE INTO user_tags (user_id, tag) VALUES (?, ?)",
            [(user_id, item) for item in all_tags],
        )
    return accounts.get(conn, user_id)


def test_session_expiration_and_sliding_renewal(account_db):
    conn = account_db
    user = add_user(conn, "alice")
    token, age = accounts.start_session(conn, user["id"], "127.0.0.1", 7, "test-browser")
    authenticated, renewal = accounts.authenticate_session(conn, token, 7)
    assert authenticated["id"] == user["id"]
    assert renewal is None
    assert age == 7 * 86400
    assert conn.execute("SELECT user_agent FROM sessions").fetchone()[0] == "test-browser"

    token_hash = sha256_hex(token)
    conn.execute(
        "UPDATE sessions SET expires_at = ? WHERE token_hash = ?", (NOW + DAY_MS, token_hash)
    )
    authenticated, renewal = accounts.authenticate_session(conn, token, 7)
    assert authenticated["id"] == user["id"]
    assert renewal == age
    assert (
        conn.execute(
            "SELECT expires_at FROM sessions WHERE token_hash = ?", (token_hash,)
        ).fetchone()[0]
        == NOW + 7 * DAY_MS
    )

    conn.execute("UPDATE sessions SET expires_at = ? WHERE token_hash = ?", (NOW, token_hash))
    assert accounts.authenticate_session(conn, token, 7) == (None, None)
    assert accounts.authenticate_session(conn, "unknown-token", 7) == (None, None)


def test_authenticated_visits_record_activity_at_most_every_ten_minutes(account_db, monkeypatch):
    conn = account_db
    user = add_user(conn, "alice")
    token, _ = accounts.start_session(conn, user["id"], "127.0.0.1", 7)

    def active_at():
        return conn.execute(
            "SELECT last_active_at FROM users WHERE id = ?", (user["id"],)
        ).fetchone()[0]

    accounts.authenticate_session(conn, token, 7)
    assert active_at() == NOW

    monkeypatch.setattr(accounts, "now_ms", lambda: NOW + accounts.ACTIVE_TOUCH_MS - 1)
    accounts.authenticate_session(conn, token, 7)
    assert active_at() == NOW

    monkeypatch.setattr(accounts, "now_ms", lambda: NOW + accounts.ACTIVE_TOUCH_MS)
    accounts.authenticate_session(conn, token, 7)
    assert active_at() == NOW + accounts.ACTIVE_TOUCH_MS


def test_banning_user_revokes_sessions_and_blocks_authentication(account_db):
    conn = account_db
    user = add_user(conn, "alice", tag="VIP")
    first, _ = accounts.start_session(conn, user["id"], "127.0.0.1", 7)
    accounts.start_session(conn, user["id"], "127.0.0.2", 7)

    accounts.set_status(conn, user["id"], UserStatus.BANNED)
    changed = accounts.get(conn, user["id"])
    assert (
        changed["status"],
        changed["role"],
        accounts.tags_for_users(conn, [user["id"]]).get(user["id"], []),
    ) == (
        UserStatus.BANNED,
        Role.USER,
        ["VIP"],
    )
    assert (
        conn.execute("SELECT COUNT(*) FROM sessions WHERE user_id = ?", (user["id"],)).fetchone()[0]
        == 0
    )
    assert accounts.authenticate_session(conn, first, 7) == (None, None)

    # A stale session row must not bypass the account's banned status.
    stale, _ = accounts.start_session(conn, user["id"], "127.0.0.1", 7)
    assert accounts.authenticate_session(conn, stale, 7) == (None, None)


def test_archived_users_are_listed_separately_and_keep_access(account_db):
    conn = account_db
    add_user(conn, "operator", role=Role.ADMIN)
    alice = add_user(conn, "alice")
    add_user(conn, "alina")
    token, _ = accounts.start_session(conn, alice["id"], "127.0.0.1", 7)

    def listed(q="", archived=False):
        return [row["username"] for row in accounts.search(conn, q, 20, 0, archived)[1]]

    accounts.set_archived(conn, [alice["id"]], True)
    assert listed() == ["alina", "operator"]
    assert listed("ali") == ["alina"]
    assert listed(archived=True) == listed("ali", archived=True) == ["alice"]
    assert accounts.authenticate_session(conn, token, 7)[0]["id"] == alice["id"]

    accounts.set_archived(conn, [alice["id"]], False)
    assert listed() == ["alina", "alice", "operator"]
    assert listed(archived=True) == []


def test_batch_archive_keeps_the_first_archive_time(account_db):
    conn = account_db
    ids = [add_user(conn, name)["id"] for name in ("alice", "bob", "carol")]
    conn.execute("UPDATE users SET archived_at = 1 WHERE id = ?", (ids[0],))
    assert accounts.set_archived(conn, ids[:2] + [9999], True) == 2
    assert [accounts.get(conn, user_id)["archived_at"] for user_id in ids] == [1, NOW, None]
    assert accounts.set_archived(conn, ids, False) == 3
    assert [accounts.get(conn, user_id)["archived_at"] for user_id in ids] == [None] * 3


def test_user_list_sorts_by_latest_key_use_and_account_totals(account_db):
    conn = account_db
    recent = add_user(conn, "recent")
    old = add_user(conn, "old")
    add_user(conn, "idle")
    conn.execute("UPDATE users SET balance_micro = 5 WHERE id = ?", (old["id"],))
    for row, name, used in (
        (old, "main", NOW - 30 * DAY_MS),
        (recent, "main", NOW - 60 * DAY_MS),
        (recent, "retired", NOW - DAY_MS),
    ):
        key = api_keys.create(conn, KEY_CONFIG, row["id"], {"name": name})
        conn.execute("UPDATE api_keys SET last_used_at = ? WHERE id = ?", (used, key["id"]))
    # A deleted key's calls still belong to the account's history.
    api_keys.soft_delete(conn, recent["id"], api_keys.list_for_user(conn, recent["id"])[0]["id"])

    def listed(sort="last_used", desc=True):
        rows = accounts.search(conn, "", 20, 0, False, sort, desc)[1]
        return [(row["username"], row["last_used_at"]) for row in rows]

    default_rows = accounts.search(conn, "", 20, 0)[1]
    assert [(row["username"], row["last_used_at"]) for row in default_rows] == listed("last_used")
    assert listed("last_used") == [
        ("recent", NOW - DAY_MS),
        ("old", NOW - 30 * DAY_MS),
        ("idle", None),
    ]
    assert [name for name, _ in listed("last_used", desc=False)] == ["idle", "old", "recent"]
    assert [name for name, _ in listed("balance", desc=False)] == ["old", "idle", "recent"]
    assert [name for name, _ in listed("created")] == ["idle", "old", "recent"]
    assert listed("unknown") == listed("last_used")


def test_tags_assign_normalize_dedupe_and_clear(account_db):
    conn = account_db
    user = add_user(conn, "alice")

    def state():
        row = accounts.get(conn, user["id"])
        return row["role"], accounts.tags_for_users(conn, [user["id"]]).get(user["id"], [])

    accounts.set_tags(conn, [user["id"]], add=["  Team   A ", "team a", "VIP"])
    assert state() == (Role.USER, ["Team A", "VIP"])
    # Existing spelling wins regardless of typed case, and add wins over remove on overlap.
    accounts.set_tags(conn, [user["id"]], add=["team a", "Beta"], remove=["VIP", "BETA"])
    assert state() == (Role.USER, ["Beta", "Team A"])
    accounts.set_tags(conn, [user["id"]], remove=["team a", "beta"])
    assert state() == (Role.USER, [])

    with pytest.raises(ApiError, match="最多 20 个字符"):
        accounts.set_tags(conn, [user["id"]], add=["x" * 21])


def test_user_search_filters_and_matches_multiple_tags(account_db):
    conn = account_db
    alice = add_user(conn, "alice")
    bob = add_user(conn, "bob")
    carol = add_user(conn, "carol")
    accounts.set_tags(conn, [alice["id"]], add=["VIP", "Team B"])
    accounts.set_tags(conn, [carol["id"]], add=["Team B"])
    accounts.set_tags(conn, [bob["id"]], add=["Other"])
    accounts.set_archived(conn, [carol["id"]], True)

    def listed(q="", archived=False, tag=None):
        return [row["username"] for row in accounts.search(conn, q, 20, 0, archived, tag=tag)[1]]

    assert accounts.tags_for_users(conn, [alice["id"]]).get(alice["id"], []) == ["Team B", "VIP"]
    assert listed("vip") == ["alice"]
    assert listed(tag="team b") == ["alice"]
    assert listed(tag="team b", archived=True) == ["carol"]
    assert listed(tag="Other") == ["bob"]


def test_batch_tags_add_remove_and_skip_admin(account_db):
    conn = account_db
    admin = add_user(conn, "root", role=Role.ADMIN)
    alice = add_user(conn, "alice")
    bob = add_user(conn, "bob")
    ids = [alice["id"], bob["id"]]

    # The system administrator is passed over like an unknown id and keeps no tags.
    assert accounts.set_tags(conn, ids + [admin["id"], 9999], add=["VIP"]) == 2
    untouched = accounts.get(conn, admin["id"])
    assert (
        untouched["role"],
        accounts.tags_for_users(conn, [admin["id"]]).get(admin["id"], []),
    ) == (Role.ADMIN, [])

    assert [dict(row) for row in accounts.list_tags(conn)] == [{"tag": "VIP", "users": 2}]
    assert accounts.set_tags(conn, [alice["id"]], add=["vip", "Team A"]) == 1
    assert accounts.tags_for_users(conn, [alice["id"]]).get(alice["id"], []) == ["Team A", "VIP"]
    assert [dict(row) for row in accounts.list_tags(conn)] == [
        {"tag": "Team A", "users": 1},
        {"tag": "VIP", "users": 2},
    ]

    # At MAX_USER_TAGS, swapping one out and one in succeeds atomically.
    fill = [f"T{i}" for i in range(accounts.MAX_USER_TAGS - 2)]
    assert accounts.set_tags(conn, [alice["id"]], add=fill) == 1
    assert accounts.set_tags(conn, [alice["id"]], add=["NewOne"], remove=["VIP"]) == 1
    alice_tags = accounts.tags_for_users(conn, [alice["id"]]).get(alice["id"], [])
    assert len(alice_tags) == accounts.MAX_USER_TAGS
    assert "NewOne" in alice_tags and "VIP" not in alice_tags

    # Overflow rolls back both removals and additions atomically.
    with pytest.raises(ApiError, match=f"最多设置 {accounts.MAX_USER_TAGS} 个标签"):
        accounts.set_tags(conn, [alice["id"]], add=["Overflow1", "Overflow2"], remove=["Team A"])
    after_fail = accounts.tags_for_users(conn, [alice["id"]]).get(alice["id"], [])
    assert "Team A" in after_fail and "Overflow1" not in after_fail

    # Removing a tag from multiple users leaves each user's other tags untouched.
    assert accounts.set_tags(conn, [bob["id"]], add=["Keep"]) == 1
    assert accounts.set_tags(conn, ids, remove=["VIP"]) == 2
    assert accounts.tags_for_users(conn, [bob["id"]]).get(bob["id"], []) == ["Keep"]
    assert accounts.set_tags(conn, [], add=["VIP"]) == 0
    assert accounts.set_tags(conn, ids) == 0


def test_aliases_name_accounts_and_find_them(account_db):
    conn = account_db
    admin = add_user(conn, "root", role=Role.ADMIN)
    alice = add_user(conn, "alice", tag="VIP")
    bob = add_user(conn, "bob")

    def listed(q):
        return [row["username"] for row in accounts.search(conn, q, 20, 0)[1]]

    accounts.set_alias(conn, alice["id"], "张三 计科")
    accounts.set_alias(conn, admin["id"], "站长")
    aliases = [accounts.get(conn, row["id"])["alias"] for row in (alice, admin, bob)]
    assert aliases == ["张三 计科", "站长", None]
    assert listed("张三") == ["alice"]

    accounts.set_alias(conn, alice["id"], "小张")
    assert listed("小张") == ["alice"]
    accounts.set_alias(conn, alice["id"], None)
    assert listed("小张") == []
    with pytest.raises(ApiError) as exc:
        accounts.set_alias(conn, 9999, "x")
    assert exc.value.status == 404


def test_logout_revokes_only_the_selected_session(account_db):
    conn = account_db
    user = add_user(conn, "alice")
    first, _ = accounts.start_session(conn, user["id"], "127.0.0.1", 7)
    second, _ = accounts.start_session(conn, user["id"], "127.0.0.2", 7)
    accounts.logout(conn, sha256_hex(first))
    assert accounts.authenticate_session(conn, first, 7) == (None, None)
    assert accounts.authenticate_session(conn, second, 7)[0]["id"] == user["id"]
    accounts.logout(conn, None)


def test_users_cannot_read_or_change_another_users_key(account_db):
    conn = account_db
    alice = add_user(conn, "alice")
    bob = add_user(conn, "bob")
    key = api_keys.create(conn, KEY_CONFIG, alice["id"], {"name": "Alice's key"})

    with pytest.raises(ApiError) as exc:
        api_keys.get_owned(conn, bob["id"], key["id"])
    assert exc.value.status == 404
    assert api_keys.list_for_user(conn, bob["id"]) == []
    assert api_keys.get_owned(conn, alice["id"], key["id"])["name"] == "Alice's key"

    api_keys.soft_delete(conn, alice["id"], key["id"])
    with pytest.raises(ApiError) as exc:
        api_keys.get_owned(conn, alice["id"], key["id"])
    assert exc.value.status == 404
    desired, managed = api_keys.desired_and_managed(conn, KEY_CONFIG)
    assert key["key"] not in desired
    assert key["key"] in managed


def test_cli_admin_creation_promotion_and_password_reset(account_db):
    conn = account_db
    user, created = accounts.create_admin(conn, "alice", "initial-password")
    assert created is True
    assert user["role"] == Role.ADMIN
    assert verify_password("initial-password", user["password_hash"])
    first, _ = accounts.start_session(conn, user["id"], "127.0.0.1", 7)
    accounts.start_session(conn, user["id"], "127.0.0.2", 7)

    conn.execute(
        "UPDATE users SET role = ?, status = ? WHERE id = ?",
        (Role.USER, UserStatus.BANNED, user["id"]),
    )
    conn.execute("INSERT INTO user_tags (user_id, tag) VALUES (?, ?)", (user["id"], "VIP"))
    promoted, created = accounts.create_admin(conn, "alice")
    assert created is False
    assert promoted["role"] == Role.ADMIN
    assert promoted["status"] == UserStatus.ACTIVE
    assert accounts.tags_for_users(conn, [user["id"]]).get(user["id"], []) == []
    assert promoted["password_hash"] == user["password_hash"]

    with pytest.raises(ApiError):
        accounts.create_admin(conn, "bob", "short")
    accounts.reset_password(conn, user["id"], "replacement-password")
    updated = accounts.find_by_username(conn, "ALICE")
    assert verify_password("replacement-password", updated["password_hash"])
    assert not verify_password("initial-password", updated["password_hash"])
    assert (
        conn.execute("SELECT COUNT(*) FROM sessions WHERE user_id = ?", (user["id"],)).fetchone()[0]
        == 0
    )
    assert accounts.authenticate_session(conn, first, 7) == (None, None)


def test_password_change_keeps_current_session(account_db):
    conn = account_db
    user, _ = accounts.create_admin(conn, "alice", "initial-password")
    current, _ = accounts.start_session(conn, user["id"], "127.0.0.1", 7)
    other, _ = accounts.start_session(conn, user["id"], "127.0.0.2", 7)

    accounts.change_password(
        conn,
        user,
        {
            "old_password": "initial-password",
            "new_password": "replacement-password",
        },
        sha256_hex(current),
    )
    assert accounts.authenticate_session(conn, current, 7)[0]["id"] == user["id"]
    assert accounts.authenticate_session(conn, other, 7) == (None, None)


def test_password_reset_revokes_sessions(account_db):
    conn = account_db
    user = add_user(conn, "alice")
    session, _ = accounts.start_session(conn, user["id"], "127.0.0.1", 7)

    accounts.reset_password(conn, user["id"], "replacement")
    assert verify_password("replacement", accounts.get(conn, user["id"])["password_hash"])
    assert accounts.authenticate_session(conn, session, 7) == (None, None)


def test_registration_rolls_back_account_when_session_creation_fails(account_db):
    conn = account_db
    conn.execute(
        "CREATE TRIGGER reject_session BEFORE INSERT ON sessions "
        "BEGIN SELECT RAISE(ABORT, 'session write failed'); END"
    )

    with pytest.raises(sqlite3.IntegrityError, match="session write failed"):
        accounts.register(
            conn,
            {"username": "alice", "password": "valid-password"},
            "127.0.0.1",
            RateLimiter(),
            True,
            7,
        )

    assert accounts.find_by_username(conn, "alice") is None
    assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0


def _schema_signature(conn):
    tables = [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name != 'sqlite_sequence' ORDER BY name"
        )
    ]
    indexes = [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'index' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]
    columns = {
        table: [row[1] for row in conn.execute(f"PRAGMA table_info({table})")] for table in tables
    }
    return tables, indexes, columns


def test_cleanup_legacy_schema_sql_upgrades_v16_database(tmp_path):
    legacy_path = str(tmp_path / "legacy-v16.sqlite")
    fresh_path = str(tmp_path / "fresh.sqlite")
    init_db(fresh_path)

    conn = connect(legacy_path)
    try:
        conn.executescript(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                email TEXT COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                status TEXT NOT NULL DEFAULT 'active',
                balance_micro INTEGER NOT NULL DEFAULT 0,
                total_recharge_micro INTEGER NOT NULL DEFAULT 0,
                total_spent_micro INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL,
                last_login_at INTEGER,
                last_login_ip TEXT,
                archived_at INTEGER,
                tag TEXT COLLATE NOCASE,
                alias TEXT,
                last_active_at INTEGER,
                equipped_badge TEXT,
                equipped_title TEXT,
                invite_code TEXT COLLATE NOCASE,
                invited_by INTEGER REFERENCES users(id)
            );
            CREATE INDEX idx_users_tag ON users(tag);
            CREATE UNIQUE INDEX idx_users_invite_code ON users(invite_code) WHERE invite_code IS NOT NULL;
            CREATE INDEX idx_users_invited_by ON users(invited_by) WHERE invited_by IS NOT NULL;

            CREATE TABLE sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                ip TEXT,
                user_agent TEXT
            );
            CREATE INDEX idx_sessions_user ON sessions(user_id);

            CREATE TABLE api_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                name TEXT NOT NULL,
                key TEXT NOT NULL UNIQUE,
                key_hash TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'active',
                quota_micro INTEGER,
                used_micro INTEGER NOT NULL DEFAULT 0,
                request_count INTEGER NOT NULL DEFAULT 0,
                expires_at INTEGER,
                created_at INTEGER NOT NULL,
                last_used_at INTEGER,
                deleted_at INTEGER
            );
            CREATE INDEX idx_api_keys_user ON api_keys(user_id);

            CREATE TABLE usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_hash TEXT NOT NULL UNIQUE,
                source_id INTEGER,
                user_id INTEGER NOT NULL,
                key_id INTEGER NOT NULL,
                ts INTEGER NOT NULL,
                model TEXT NOT NULL,
                endpoint TEXT,
                input_tokens INTEGER NOT NULL DEFAULT 0,
                cache_read_tokens INTEGER NOT NULL DEFAULT 0,
                cache_write_tokens INTEGER NOT NULL DEFAULT 0,
                output_tokens INTEGER NOT NULL DEFAULT 0,
                reasoning_tokens INTEGER NOT NULL DEFAULT 0,
                total_tokens INTEGER NOT NULL DEFAULT 0,
                cost_micro INTEGER NOT NULL DEFAULT 0,
                failed INTEGER NOT NULL DEFAULT 0,
                latency_ms INTEGER,
                stream INTEGER,
                price_source TEXT
            );
            CREATE INDEX idx_usage_user_ts ON usage_logs(user_id, ts);
            CREATE INDEX idx_usage_key_ts ON usage_logs(key_id, ts);
            CREATE INDEX idx_usage_ts ON usage_logs(ts);

            CREATE TABLE transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                type TEXT NOT NULL,
                amount_micro INTEGER NOT NULL,
                balance_after_micro INTEGER NOT NULL,
                ref TEXT,
                note TEXT,
                operator_id INTEGER,
                created_at INTEGER NOT NULL
            );
            CREATE INDEX idx_transactions_user ON transactions(user_id, created_at);
            CREATE INDEX idx_transactions_created ON transactions(created_at);

            CREATE TABLE redeem_codes (
                code TEXT PRIMARY KEY,
                amount_micro INTEGER NOT NULL,
                batch TEXT,
                status TEXT NOT NULL DEFAULT 'unused',
                created_by INTEGER,
                created_at INTEGER NOT NULL,
                expires_at INTEGER,
                used_by INTEGER,
                used_at INTEGER,
                type TEXT NOT NULL DEFAULT 'recharge' CHECK (type IN ('recharge', 'gift'))
            );
            CREATE INDEX idx_redeem_codes_created ON redeem_codes(created_at);

            CREATE TABLE orders (
                order_no TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                channel TEXT NOT NULL,
                pay_amount TEXT NOT NULL,
                credit_micro INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                trade_no TEXT,
                created_at INTEGER NOT NULL,
                paid_at INTEGER
            );
            CREATE INDEX idx_orders_user ON orders(user_id, created_at);

            CREATE TABLE model_prices (
                model TEXT PRIMARY KEY,
                input_price REAL NOT NULL DEFAULT 0,
                output_price REAL NOT NULL DEFAULT 0,
                cache_read_price REAL,
                cache_write_price REAL,
                note TEXT,
                updated_at INTEGER NOT NULL,
                discount REAL
            );

            CREATE TABLE seen_models (
                model TEXT PRIMARY KEY,
                last_seen_ms INTEGER NOT NULL,
                calls INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at INTEGER NOT NULL
            );

            CREATE TABLE notices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_by INTEGER,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                version INTEGER NOT NULL DEFAULT 1
            );
            CREATE INDEX idx_notices_created ON notices(created_at);
            CREATE INDEX idx_notices_updated ON notices(updated_at);

            CREATE TABLE notice_reads (
                notice_id INTEGER NOT NULL REFERENCES notices(id) ON DELETE CASCADE,
                notice_version INTEGER NOT NULL,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                first_read_at INTEGER NOT NULL,
                PRIMARY KEY (notice_id, notice_version, user_id)
            );

            CREATE TABLE event_claims (
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                event_id TEXT NOT NULL,
                gift_id TEXT NOT NULL,
                amount_micro INTEGER NOT NULL CHECK (amount_micro >= 0),
                claimed_at INTEGER NOT NULL,
                PRIMARY KEY (user_id, event_id, gift_id)
            );
            CREATE INDEX idx_event_claims_gift ON event_claims(event_id, gift_id);

            CREATE TABLE user_honors (
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                honor_id TEXT NOT NULL,
                earned_at INTEGER NOT NULL,
                source TEXT NOT NULL,
                PRIMARY KEY (user_id, honor_id)
            );

            CREATE TABLE event_invite_codes (
                code TEXT PRIMARY KEY COLLATE NOCASE,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                event_id TEXT NOT NULL,
                gift_id TEXT NOT NULL,
                bonus_micro INTEGER NOT NULL CHECK (bonus_micro >= 0),
                max_uses INTEGER NOT NULL CHECK (max_uses > 0),
                used_count INTEGER NOT NULL DEFAULT 0 CHECK (used_count >= 0),
                UNIQUE (user_id, event_id, gift_id)
            );

            PRAGMA user_version = 16;
            """
        )
        conn.executemany(
            "INSERT INTO users (id, username, password_hash, role, tag, last_login_at, "
            "last_login_ip, last_active_at, invited_by, created_at) "
            "VALUES (?, ?, 'h', ?, ?, ?, '127.0.0.1', ?, ?, ?)",
            [
                (1, "root", Role.ADMIN, "LegacyAdmin", NOW, NOW, None, NOW),
                (2, "keeper", "manager", " VIP ", NOW, NOW, None, NOW),
                (3, "alice", Role.USER, "VIP", NOW, NOW, None, NOW),
                (4, "blank", Role.USER, "   ", NOW, NOW, None, NOW),
                (5, "plain", Role.USER, None, NOW, NOW, 3, NOW),
            ],
        )
        conn.execute(
            "INSERT INTO orders (order_no, user_id, channel, pay_amount, credit_micro, created_at) "
            "VALUES ('ORD-1', 3, 'epay', '10.00', 10000000, ?)",
            (NOW,),
        )
        conn.execute(
            "INSERT INTO model_prices (model, input_price, output_price, discount, note, updated_at) "
            "VALUES ('gpt-5', 1.0, 2.0, 0.8, 'promo', ?)",
            (NOW,),
        )
        conn.execute(
            "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES ('t1', 3, ?, ?)",
            (NOW, NOW + DAY_MS),
        )
        conn.execute(
            "INSERT INTO api_keys (user_id, name, key, key_hash, created_at) VALUES (3, 'k', 'sk-1', 'kh1', ?)",
            (NOW,),
        )
        conn.execute(
            "INSERT INTO transactions (user_id, type, amount_micro, balance_after_micro, operator_id, created_at) "
            "VALUES (3, 'admin', 1000000, 1000000, 2, ?)",
            (NOW,),
        )
        conn.execute(
            "INSERT INTO notices (id, content, created_at, updated_at) VALUES (1, 'hi', ?, ?)",
            (NOW, NOW),
        )
        conn.execute(
            "INSERT INTO notice_reads (notice_id, notice_version, user_id, first_read_at) VALUES (1, 1, 3, ?)",
            (NOW,),
        )
        conn.execute(
            "INSERT INTO event_claims (user_id, event_id, gift_id, amount_micro, claimed_at) "
            "VALUES (3, 'christmas-2026', '2026-12-19', 100, ?)",
            (NOW,),
        )
        conn.execute(
            "INSERT INTO user_honors (user_id, honor_id, earned_at, source) VALUES (3, 'tree', ?, 'christmas-2026')",
            (NOW,),
        )
        conn.execute(
            "INSERT INTO event_invite_codes (code, user_id, event_id, gift_id, bonus_micro, max_uses) "
            "VALUES ('XMAS-1', 3, 'christmas-2026', '2026-12-19', 100, 5)"
        )
        conn.executescript(CLEANUP_SQL.read_text(encoding="utf-8"))
    finally:
        conn.close()

    init_db(legacy_path)
    legacy_conn = connect(legacy_path)
    fresh_conn = connect(fresh_path)
    try:
        assert legacy_conn.execute("PRAGMA user_version").fetchone()[0] == 1
        assert legacy_conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert [tuple(r) for r in legacy_conn.execute("PRAGMA integrity_check").fetchall()] == [
            ("ok",)
        ]
        assert _schema_signature(legacy_conn) == _schema_signature(fresh_conn)

        rows = legacy_conn.execute(
            "SELECT id, username, role, invited_by FROM users ORDER BY id"
        ).fetchall()
        assert [(r["username"], r["role"], r["invited_by"]) for r in rows] == [
            ("root", Role.ADMIN, None),
            ("keeper", Role.USER, None),
            ("alice", Role.USER, None),
            ("blank", Role.USER, None),
            ("plain", Role.USER, 3),
        ]
        tags_by_user = accounts.tags_for_users(legacy_conn, [1, 2, 3, 4, 5])
        assert tags_by_user == {3: ["VIP"]}
        prices = [tuple(r) for r in legacy_conn.execute("SELECT * FROM model_prices").fetchall()]
        assert prices == [("gpt-5", 0.8, "promo", NOW)]
    finally:
        legacy_conn.close()
        fresh_conn.close()


def test_init_db_rejects_uncleaned_legacy_version(tmp_path):
    path = str(tmp_path / "uncleaned.sqlite")
    conn = connect(path)
    try:
        conn.execute("PRAGMA user_version = 16")
    finally:
        conn.close()

    with pytest.raises(RuntimeError, match="cleanup_legacy_schema.sql"):
        init_db(path)
