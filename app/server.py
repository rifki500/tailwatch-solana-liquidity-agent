"""TailWatch local web server (Python stdlib only, zero dependencies).

    python3 run.py            # http://127.0.0.1:8765

The CoinGecko key, when configured, lives only in this backend process and
is sent as a header — it never reaches the browser, a URL, or a log line.
Demo mode (default, no key needed) replays clearly-labelled synthetic data.
"""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import demo_data, live
from .agent import TailWatchAgent
from .coingecko import CoinGeckoClient, CoinGeckoError
from .solana_rpc import SolanaError, SolanaRPC

STATIC = Path(__file__).resolve().parent / "static"


def load_env(path: Path | None = None) -> None:
    """Tiny .env reader (KEY=VALUE), so judges need no pip install."""
    path = path or Path(__file__).resolve().parent.parent / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class App:
    def __init__(self, rpc=None, cg=None):
        self.agent = TailWatchAgent(demo_data.load(),
                                    "demo: synthetic snapshots (offline)")
        self.rpc = rpc or SolanaRPC()
        self.cg = cg or CoinGeckoClient()

    def sources(self) -> dict:
        return {
            "mode": "live-capable" if self.cg.configured else "demo",
            "coingecko": {"configured": self.cg.configured, "plan": self.cg.plan,
                          "base_url": self.cg.base,
                          "note": "key stays server-side; demo replay needs no key"},
            "solana_rpc": {"url": self.rpc.url, "read_only": True,
                           "commitment": "finalized"},
            "attribution": live.ATTRIBUTION,
        }


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # quiet; never log query secrets
            pass

        def _send(self, code, body, ctype="application/json"):
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                return self._send(200, (STATIC / "index.html").read_bytes(),
                                  "text/html; charset=utf-8")
            routes = {"/api/health": lambda: {"ok": True, "app": "TailWatch"},
                      "/api/state": app.agent.state,
                      "/api/sources": app.sources}
            if self.path in routes:
                return self._send(200, routes[self.path]())
            return self._send(404, {"error": "not found"})

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "invalid JSON"})
            if self.path == "/api/step":
                return self._send(200, app.agent.step())
            if self.path == "/api/replay":
                app.agent.reset()
                return self._send(200, app.agent.replay_all())
            if self.path == "/api/reset":
                app.agent.reset()
                return self._send(200, app.agent.state())
            if self.path == "/api/wallet-report":
                address = payload.get("address", "")
                try:
                    if not app.cg.configured:
                        # Honest partial: real RPC holdings, no invented prices.
                        report = app.rpc.wallet_snapshot(address)
                        report["note"] = ("COINGECKO_API_KEY not configured — showing "
                                          "read-only Solana holdings only, no market "
                                          "data invented. Add a free Demo key to .env "
                                          "for the full CoinGecko risk report.")
                        return self._send(200, report)
                    return self._send(200, live.wallet_report(address, app.rpc, app.cg))
                except (SolanaError, CoinGeckoError) as e:
                    return self._send(400, {"error": str(e)})
            return self._send(404, {"error": "not found"})
    return Handler


def main():
    load_env()
    host, port = os.getenv("HOST", "127.0.0.1"), int(os.getenv("PORT", "8765"))
    app = App()
    print(f"TailWatch  http://{host}:{port}   mode={app.sources()['mode']}  "
          f"(demo data is SYNTHETIC; Ctrl-C to stop)", flush=True)
    ThreadingHTTPServer((host, port), make_handler(app)).serve_forever()


if __name__ == "__main__":
    main()
