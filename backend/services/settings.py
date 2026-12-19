"""Cached administrator overrides for settings loaded from core/.env."""

import threading

from core.db import get_setting, set_setting

EDITABLE_SETTINGS = ("site_name", "public_api_base", "allow_register")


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
        with self._runtime_lock:
            conn = self.connect()
            try:
                current = get_setting(conn, "runtime_settings", {}) or {}
                current.update(values)
                set_setting(conn, "runtime_settings", current)
            finally:
                conn.close()
            self._runtime = current
        return self.all()
