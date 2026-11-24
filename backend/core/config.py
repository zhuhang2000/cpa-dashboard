"""Directly load configuration from backend/core/.env."""

import os
import re
from pathlib import Path

CORE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = CORE_DIR / ".env"


def _read_env(path: Path) -> dict[str, str]:
    env = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip("'\"")
    return env


def initialize_config(path: Path = CONFIG_PATH) -> bool:
    if path.exists():
        return False
    path.touch()
    return True


def _load_nodes(env: dict[str, str], resolve) -> list[dict]:
    """Load NODE<N>_* entries in ascending numeric order."""
    numbers = sorted(
        {
            int(match.group(1))
            for name in env
            if (match := re.fullmatch(r"NODE([1-9][0-9]*)_(?:CPA|CPAMP)_.*", name))
        }
    )
    if not numbers:
        raise ValueError("至少需要配置一个节点（如 NODE1_CPA_BASE_URL / NODE1_CPAMP_USAGE_DB）")
    nodes = [
        {
            "id": "node%d" % number,
            "cpa_base_url": env.get("NODE%d_CPA_BASE_URL" % number, ""),
            "cpa_management_key": env.get("NODE%d_CPA_MANAGEMENT_KEY" % number, ""),
            "usage_db": resolve(env.get("NODE%d_CPAMP_USAGE_DB" % number, "")),
            "cpamp_base_url": env.get("NODE%d_CPAMP_BASE_URL" % number, ""),
            "cpamp_admin_key": env.get("NODE%d_CPAMP_ADMIN_KEY" % number, ""),
        }
        for number in numbers
    ]
    usage_dbs = [node["usage_db"] for node in nodes if node["usage_db"]]
    if len(set(usage_dbs)) != len(usage_dbs):
        raise ValueError("每个 CPA 节点必须使用各自的 CPAMP 用量库")
    return nodes


def load_config(config_path: Path | None = None) -> dict:
    path = Path(config_path) if config_path else CONFIG_PATH
    env = _read_env(path)
    base = path.parent

    def resolve(p: str) -> str:
        return os.path.normpath(os.path.join(base, p)) if p and not os.path.isabs(p) else p

    # Lower bounds that keep the usage sync from spinning (interval) or crawling (batch).
    interval = int(env["CPAMP_SYNC_INTERVAL_SECONDS"])
    batch_size = int(env["CPAMP_BATCH_SIZE"])
    if interval < 3:
        raise ValueError("CPAMP_SYNC_INTERVAL_SECONDS 不能小于 3")
    if batch_size < 100:
        raise ValueError("CPAMP_BATCH_SIZE 不能小于 100")
    # Online payment needs the gateway, merchant id and key as well as the switch.
    epay_enabled = env["EPAY_ENABLED"].lower() == "true" and all(
        env[name] for name in ("EPAY_GATEWAY", "EPAY_PID", "EPAY_KEY")
    )
    nodes = _load_nodes(env, resolve)

    return {
        "listen": env["LISTEN"],
        "port": int(env["PORT"]),
        "site_name": env["SITE_NAME"],
        "currency_symbol": env["CURRENCY_SYMBOL"],
        "public_api_base": env["PUBLIC_API_BASE"],
        "tz_offset_minutes": int(env["TZ_OFFSET_MINUTES"]),
        "data_dir": resolve(env["DATA_DIR"]),
        "frontend_dir": resolve(env["FRONTEND_DIR"]),
        "trust_proxy": env["TRUST_PROXY"].lower() == "true",
        "cookie_secure": env["COOKIE_SECURE"],
        "session_days": int(env["SESSION_DAYS"]),
        "allow_register": env["ALLOW_REGISTER"].lower() == "true",
        "max_keys_per_user": int(env["MAX_KEYS_PER_USER"]),
        "min_balance_to_call": float(env["MIN_BALANCE_TO_CALL"]),
        "key_prefix": env["KEY_PREFIX"],
        "cpa": {
            "sync_keys": env["CPA_SYNC_KEYS"].lower() == "true",
            "timeout_seconds": float(env["CPA_TIMEOUT_SECONDS"]),
        },
        "cpamp": {
            "sync_interval_seconds": interval,
            "batch_size": batch_size,
        },
        "nodes": nodes,
        # Optional, so an .env written before node routing existed still loads.
        "router": {
            "control_url": env.get("ROUTER_CONTROL_URL", ""),
            "control_token": env.get("ROUTER_CONTROL_TOKEN", ""),
        },
        "pricing": {
            "use_cpamp_prices": env["USE_CPAMP_PRICES"].lower() == "true",
            "cpamp_price_discount": float(env["CPAMP_PRICE_DISCOUNT"]),
            "default_input_price": float(env["DEFAULT_INPUT_PRICE"]),
            "default_output_price": float(env["DEFAULT_OUTPUT_PRICE"]),
            "bill_failed_requests": env["BILL_FAILED_REQUESTS"].lower() == "true",
        },
        "payment": {
            "presets": [int(x) for x in env["PAYMENT_PRESETS"].split(",") if x.strip()],
            "min_amount": float(env["PAYMENT_MIN_AMOUNT"]),
            "max_amount": float(env["PAYMENT_MAX_AMOUNT"]),
            "credit_ratio": float(env["PAYMENT_CREDIT_RATIO"]),
            "epay": {
                "enabled": epay_enabled,
                "gateway": env["EPAY_GATEWAY"],
                "pid": env["EPAY_PID"],
                "key": env["EPAY_KEY"],
                "channels": [x.strip() for x in env["EPAY_CHANNELS"].split(",") if x.strip()],
                "site_url": env["EPAY_SITE_URL"],
            },
        },
    }
