"""Cached administrator overrides for settings loaded from core/.env."""

import threading

from core.db import get_setting, set_setting
from core.errors import ApiError

EDITABLE_SETTINGS = ("site_name", "public_api_base", "redeem_shop_url", "allow_register")


class RuntimeSettings:
    def __init__(self, cfg, connect):
        self.cfg = cfg
        self.connect = connect
        self._runtime = None
        self._runtime_lock = threading.Lock()

    def _runtime_settings(self):
        with self._runtime_lock:
            if self._runtime is None:
                conn = self.connect()
                try:
                    self._runtime = get_setting(conn, "runtime_settings", {}) or {}
                finally:
                    conn.close()
            return self._runtime

    def get(self, name):
        if name not in EDITABLE_SETTINGS:
            raise KeyError(name)
        return self._runtime_settings().get(name, self.cfg[name])

    def all(self):
        return {name: self.get(name) for name in EDITABLE_SETTINGS}

    def update(self, values):
        updates = dict(values)
        if "redeem_shop_url" in updates:
            url = str(updates["redeem_shop_url"] or "").strip()
            if len(url) > 300:
                raise ApiError(400, "购买链接过长")
            if url and not url.lower().startswith(("http://", "https://")):
                raise ApiError(400, "购买链接必须以 http:// 或 https:// 开头")
            updates["redeem_shop_url"] = url
        with self._runtime_lock:
            conn = self.connect()
            try:
                current = get_setting(conn, "runtime_settings", {}) or {}
                current.update(updates)
                set_setting(conn, "runtime_settings", current)
            finally:
                conn.close()
            self._runtime = current
        return self.all()
