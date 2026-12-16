"""Client for the nginx routing monitor endpoint (deploy/cpa-router/cpa_route.lua).

nginx serves it on a loopback-only port. GET returns the live node status and needs
the shared token header.
"""

import json
import urllib.error
import urllib.request


class RouterError(Exception):
    pass


class RouterClient:
    def __init__(self, control_url, token, timeout=3):
        self.base = (control_url or "").strip().rstrip("/")
        self.token = (token or "").strip()
        self.timeout = timeout
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    @property
    def configured(self):
        return bool(self.base and self.token)

    def status(self):
        """Return nginx's live node state."""
        request = urllib.request.Request(self.base + "/routing", method="GET")
        request.add_header("X-Router-Token", self.token)
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read()[:200].decode("utf-8", "replace")
            raise RouterError("nginx 分流接口返回 HTTP %d: %s" % (exc.code, detail))
        except (urllib.error.URLError, OSError) as exc:
            raise RouterError("无法连接 nginx 分流接口: %s" % getattr(exc, "reason", exc))
        try:
            data = json.loads(raw.decode("utf-8"))
        except ValueError:
            raise RouterError("nginx 分流接口返回了非 JSON 内容")
        if not isinstance(data, dict) or not isinstance(data.get("nodes"), list):
            raise RouterError("nginx 分流接口返回的数据格式不正确")
        return data
