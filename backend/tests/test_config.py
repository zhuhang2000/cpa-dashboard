"""Exercise the .env configuration loading without touching a real deployment."""

from pathlib import Path

import pytest

from core import config

SAMPLE_ENV = """
LISTEN=127.0.0.1
PORT=18400
SITE_NAME=API 控制台
CURRENCY_SYMBOL=$
PUBLIC_API_BASE=
TZ_OFFSET_MINUTES=480
DATA_DIR=../data
FRONTEND_DIR=../../frontend/dist
TRUST_PROXY=false
COOKIE_SECURE=auto
SESSION_DAYS=7
ALLOW_REGISTER=true
MAX_KEYS_PER_USER=10
MIN_BALANCE_TO_CALL=0
KEY_PREFIX=sk-
CPA_SYNC_KEYS=true
CPA_TIMEOUT_SECONDS=8
CPAMP_SYNC_INTERVAL_SECONDS=15
CPAMP_BATCH_SIZE=1000
NODE1_CPA_BASE_URL=http://127.0.0.1:8317
NODE1_CPA_MANAGEMENT_KEY=
NODE1_CPAMP_USAGE_DB=/opt/services/cpa-manager-plus/data/usage.sqlite
BILL_FAILED_REQUESTS=false
PAYMENT_CREDIT_RATIO=1.0
"""


@pytest.fixture(autouse=True)
def config_path(tmp_path, monkeypatch):
    path = tmp_path / "backend" / "core" / ".env"
    path.parent.mkdir(parents=True)
    monkeypatch.setattr(config, "CONFIG_PATH", path)
    return path


def test_loading_reads_env_values(config_path):
    config_path.write_text(SAMPLE_ENV)
    cfg = config.load_config(config_path)
    assert cfg["site_name"] == "API 控制台"
    assert cfg["port"] == 18400
    assert cfg["pricing"] == {"bill_failed_requests": False}
    assert Path(cfg["data_dir"]) == config_path.parents[1] / "data"
    assert Path(cfg["frontend_dir"]) == config_path.parents[2] / "frontend" / "dist"


def test_legacy_pricing_env_keys_are_ignored(config_path):
    legacy = (
        SAMPLE_ENV
        + "USE_CPAMP_PRICES=false\nCPAMP_PRICE_DISCOUNT=0.8\n"
        + "DEFAULT_INPUT_PRICE=1\nDEFAULT_OUTPUT_PRICE=2\n"
    )
    config_path.write_text(legacy)
    cfg = config.load_config(config_path)
    assert cfg["pricing"] == {"bill_failed_requests": False}


def test_loading_preserves_user_edits(config_path):
    text = SAMPLE_ENV.replace("SITE_NAME=API 控制台", "SITE_NAME=User configured site")
    text = text.replace("PORT=18400", "PORT=19000")
    text = text.replace("BILL_FAILED_REQUESTS=false", "BILL_FAILED_REQUESTS=true")
    config_path.write_text(text)

    cfg = config.load_config(config_path)
    assert cfg["site_name"] == "User configured site"
    assert cfg["port"] == 19000
    assert cfg["pricing"]["bill_failed_requests"] is True


def test_relative_paths_are_based_on_env_directory(config_path):
    text = SAMPLE_ENV.replace("DATA_DIR=../data", "DATA_DIR=./custom_state")
    text = text.replace("FRONTEND_DIR=../../frontend/dist", "FRONTEND_DIR=../custom_web/dist")
    text = text.replace(
        "NODE1_CPAMP_USAGE_DB=/opt/services/cpa-manager-plus/data/usage.sqlite",
        "NODE1_CPAMP_USAGE_DB=./ext/usage.sqlite",
    )
    config_path.write_text(text)

    cfg = config.load_config(config_path)
    assert Path(cfg["data_dir"]) == config_path.parent / "custom_state"
    assert Path(cfg["frontend_dir"]) == config_path.parents[1] / "custom_web" / "dist"
    assert Path(cfg["nodes"][0]["usage_db"]) == config_path.parent / "ext" / "usage.sqlite"


def test_sync_settings_below_their_lower_bounds_are_refused(config_path):
    for old, new in (
        ("CPAMP_SYNC_INTERVAL_SECONDS=15", "CPAMP_SYNC_INTERVAL_SECONDS=2"),
        ("CPAMP_BATCH_SIZE=1000", "CPAMP_BATCH_SIZE=99"),
    ):
        config_path.write_text(SAMPLE_ENV.replace(old, new))
        with pytest.raises(ValueError):
            config.load_config(config_path)


def test_legacy_payment_env_keys_are_ignored_and_credit_ratio_defaults(config_path):
    legacy = (
        SAMPLE_ENV.replace("PAYMENT_CREDIT_RATIO=1.0\n", "")
        + "PAYMENT_PRESETS=10,30\nPAYMENT_MIN_AMOUNT=1\nPAYMENT_MAX_AMOUNT=100\n"
        + "EPAY_ENABLED=true\nEPAY_GATEWAY=https://pay.example.test\n"
        + "EPAY_PID=1001\nEPAY_KEY=k\nEPAY_CHANNELS=alipay,wxpay\nEPAY_SITE_URL=\n"
    )
    config_path.write_text(legacy)
    cfg = config.load_config(config_path)
    assert "payment" not in cfg
    assert cfg["credit_ratio"] == 1.0


def test_type_conversions(config_path):
    text = SAMPLE_ENV.replace("ALLOW_REGISTER=true", "ALLOW_REGISTER=false")
    text = text.replace("MAX_KEYS_PER_USER=10", "MAX_KEYS_PER_USER=20")
    text = text.replace("PAYMENT_CREDIT_RATIO=1.0", "PAYMENT_CREDIT_RATIO=2.5")
    text = text.replace("TRUST_PROXY=false", "TRUST_PROXY=true")
    config_path.write_text(text)

    cfg = config.load_config(config_path)
    assert cfg["allow_register"] is False
    assert cfg["max_keys_per_user"] == 20
    assert cfg["credit_ratio"] == 2.5
    assert cfg["trust_proxy"] is True


def test_redeem_shop_url_defaults_and_overrides(config_path):
    config_path.write_text(SAMPLE_ENV)
    assert config.load_config(config_path)["redeem_shop_url"] == "https://wzyp.cn/shop/TYQVB48P"

    config_path.write_text(SAMPLE_ENV + "REDEEM_SHOP_URL=https://shop.example.test/cards\n")
    assert config.load_config(config_path)["redeem_shop_url"] == "https://shop.example.test/cards"


NODE2 = """
NODE2_CPA_BASE_URL=http://10.0.0.2:8317
NODE2_CPA_MANAGEMENT_KEY=node2-key
NODE2_CPAMP_USAGE_DB=./node2/usage.sqlite
NODE2_CPAMP_BASE_URL=http://127.0.0.1:18318
NODE2_CPAMP_ADMIN_KEY=node2-admin
"""


def test_router_control_settings_are_optional(config_path):
    config_path.write_text(SAMPLE_ENV)
    assert config.load_config(config_path)["router"] == {"control_url": "", "control_token": ""}
    config_path.write_text(
        SAMPLE_ENV + "ROUTER_CONTROL_URL=http://127.0.0.1:18490\nROUTER_CONTROL_TOKEN=abc123\n"
    )
    assert config.load_config(config_path)["router"] == {
        "control_url": "http://127.0.0.1:18490",
        "control_token": "abc123",
    }


def test_nodes_are_loaded_uniformly_in_numeric_order(config_path):
    config_path.write_text(SAMPLE_ENV)
    nodes = config.load_config(config_path)["nodes"]
    assert [node["id"] for node in nodes] == ["node1"]
    assert nodes[0]["cpa_base_url"] == "http://127.0.0.1:8317"
    assert nodes[0]["cpamp_base_url"] == ""

    node3 = (
        NODE2.replace("NODE2", "NODE3").replace("10.0.0.2", "10.0.0.3").replace("node2", "node3")
    )
    config_path.write_text(SAMPLE_ENV + node3 + NODE2)
    nodes = config.load_config(config_path)["nodes"]
    assert [node["id"] for node in nodes] == ["node1", "node2", "node3"]
    assert nodes[1]["cpa_base_url"] == "http://10.0.0.2:8317"
    assert nodes[1]["cpa_management_key"] == "node2-key"
    assert Path(nodes[1]["usage_db"]) == config_path.parent / "node2" / "usage.sqlite"
    assert nodes[1]["cpamp_base_url"] == "http://127.0.0.1:18318"
    assert nodes[1]["cpamp_admin_key"] == "node2-admin"


def test_missing_nodes_or_shared_usage_db_is_refused(config_path):
    no_nodes = "\n".join(line for line in SAMPLE_ENV.splitlines() if not line.startswith("NODE1_"))
    shared_db = "/opt/services/cpa-manager-plus/data/usage.sqlite"
    for text in (
        no_nodes,
        SAMPLE_ENV + NODE2.replace("./node2/usage.sqlite", shared_db),
    ):
        config_path.write_text(text)
        with pytest.raises(ValueError):
            config.load_config(config_path)
