"""CoinGecko adapter — the intended core data source in live mode.

Isolated on purpose: the agent consumes normalised snapshots and never
knows which endpoint produced them, so plan differences (Demo vs Analyst/
Pro, onchain/GeckoTerminal endpoints) are contained in this one file.

STATUS / HONESTY: this adapter is written against CoinGecko's public API
documentation shape and unit-tested with an injected fake transport. It has
NOT been verified against a live key in this workspace — no key was
available when the MVP was built, and none is bundled. Before claiming
"live", run ``python3 -m app.coingecko --ping`` with your own key and check
which of the endpoints below your plan actually includes (see README,
"Live mode checklist"). Endpoint paths marked PLAN-DEPENDENT especially
need that check.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"


class CoinGeckoError(RuntimeError):
    pass


class PlanUnavailable(CoinGeckoError):
    """Error 10005: endpoint not on this plan. Callers degrade, never crash."""


def _urllib_transport(method, url, headers, body, timeout):
    req = urllib.request.Request(url, method=method, headers=headers,
                                 data=body.encode() if body else None)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")
    except (urllib.error.URLError, TimeoutError) as e:
        raise CoinGeckoError(f"network error calling CoinGecko: {e}") from e


class CoinGeckoClient:
    """Env-configured, cached, timeout-bound CoinGecko client.

    COINGECKO_API_KEY   optional; without it only keyless calls are attempted
    COINGECKO_PLAN      "demo" (default) or "pro" — picks header + base URL
    COINGECKO_BASE_URL  explicit override (wins over plan)
    """

    def __init__(self, api_key=None, plan=None, base_url=None, timeout=15,
                 cache_ttl=60, transport=None, clock=time.monotonic):
        self.api_key = api_key if api_key is not None else os.getenv("COINGECKO_API_KEY", "")
        self.plan = (plan or os.getenv("COINGECKO_PLAN", "demo")).lower()
        self.base = (base_url or os.getenv("COINGECKO_BASE_URL")
                     or (PRO_BASE if self.plan == "pro" else DEFAULT_BASE)).rstrip("/")
        self.timeout, self.cache_ttl = timeout, cache_ttl
        self.transport = transport or _urllib_transport
        self.clock = clock
        self._cache: dict[str, tuple[float, object]] = {}

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def _headers(self) -> dict:
        h = {"Accept": "application/json", "User-Agent": "TailWatch/0.1 (hackathon MVP)"}
        if self.api_key:
            h["x-cg-pro-api-key" if self.plan == "pro" else "x-cg-demo-api-key"] = self.api_key
        return h

    def get(self, path: str, params: dict | None = None):
        qs = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None})
        url = f"{self.base}/{path.lstrip('/')}" + (f"?{qs}" if qs else "")
        hit = self._cache.get(url)
        if hit and self.clock() - hit[0] < self.cache_ttl:
            return hit[1]
        status, text = self.transport("GET", url, self._headers(), None, self.timeout)
        if status == 429:
            raise CoinGeckoError("CoinGecko rate limit (429) — slow down or upgrade plan")
        if status != 200:
            # Documented error codes: 10002 key missing, 10005 endpoint not
            # on plan, 10010/10011 demo/pro key sent to the wrong root URL.
            if "10005" in text:
                raise PlanUnavailable(f"{path} needs a paid CoinGecko plan (10005)")
            hint = ("demo/pro key sent to the wrong root URL — check COINGECKO_PLAN"
                    if ("10010" in text or "10011" in text) else
                    "API key missing (10002)" if "10002" in text else text[:200])
            raise CoinGeckoError(f"CoinGecko {status} for {path}: {hint}")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise CoinGeckoError(f"CoinGecko returned non-JSON for {path}") from e
        self._cache[url] = (self.clock(), data)
        return data

    # -- endpoints the agent is designed around -----------------------------
    def ping(self):
        return self.get("ping")

    def solana_markets(self, per_page=100, page=1):
        """Long-tail discovery: Solana-ecosystem coins by market cap.

        The interesting part for TailWatch is page 2+, where liquidity gets
        thin — the head of the list does not need a sentinel.
        """
        return self.get("coins/markets", {
            "vs_currency": "usd", "category": "solana-ecosystem",
            "order": "market_cap_desc", "per_page": per_page, "page": page,
            "price_change_percentage": "1h,24h,7d"})

    def coin(self, coin_id: str):
        return self.get(f"coins/{urllib.parse.quote(coin_id)}", {
            "localization": "false", "tickers": "true", "community_data": "false",
            "developer_data": "false", "sparkline": "false"})

    # Onchain (GeckoTerminal) endpoints — the core of live mode. Network id
    # for Solana is "solana"; identifiers are mint/pool addresses, not coin ids.
    def token_prices(self, addresses: list[str]):
        """Batch USD prices for many Solana mints in one call."""
        joined = ",".join(addresses)
        return self.get(f"onchain/simple/networks/solana/token_price/{joined}")

    def tokens_multi(self, addresses: list[str]):
        """Liquidity / volume / FDV for many Solana tokens at once."""
        return self.get(f"onchain/networks/solana/tokens/multi/{','.join(addresses)}")

    def token(self, address: str):
        return self.get(f"onchain/networks/solana/tokens/{urllib.parse.quote(address)}",
                        {"include": "top_pools"})

    def token_info(self, address: str):
        """gt_score, holders, mint/freeze authority, honeypot flag (top-N only:
        do not fan this out over dust)."""
        return self.get(f"onchain/networks/solana/tokens/{urllib.parse.quote(address)}/info")

    def token_pools(self, token_address: str):
        addr = urllib.parse.quote(token_address)
        return self.get(f"onchain/networks/solana/tokens/{addr}/pools")

    def new_pools(self, page=1):
        return self.get("onchain/networks/solana/new_pools", {"page": page})

    def trending_pools(self, page=1):
        return self.get("onchain/networks/solana/trending_pools", {"page": page})

    def sol_price(self):
        return self.get("simple/price", {"ids": "solana", "vs_currencies": "usd"})

    def key_usage(self):
        """Plan / rate limit / credits. Paid plans only (Basic+); on Demo this
        raises PlanUnavailable and callers simply skip the panel."""
        return self.get("key")

    def megafilter(self, **filters):
        """OPTIONAL paid-plan pool screening. Never a foundation: the hackathon
        Analyst access ends 2026-12-31, so every caller must catch
        PlanUnavailable and fall back to new_pools/trending_pools."""
        return self.get("onchain/pools/megafilter",
                        {"networks": "solana", **filters})

    def scout_pools(self):
        """Megafilter when the plan allows it, new pools when it does not."""
        try:
            return {"source": "onchain/pools/megafilter", "data": self.megafilter()}
        except PlanUnavailable:
            return {"source": "onchain/networks/solana/new_pools",
                    "degraded": "megafilter needs a paid plan (10005); showing new pools",
                    "data": self.new_pools()}

def normalise_market_row(row: dict, pool: dict | None = None) -> dict:
    """Map a CoinGecko markets row (+ optional pool) to an agent snapshot asset.

    Missing pool data stays missing (liquidity None) rather than being
    invented — the caller must decide whether to skip or enrich the asset.
    """
    attrs = (pool or {}).get("attributes", {}) if pool else {}
    def num(v):
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None
    return {
        "id": row.get("id"), "symbol": (row.get("symbol") or "").upper(),
        "name": row.get("name"),
        "price_usd": num(row.get("current_price")),
        "market_cap_usd": num(row.get("market_cap")),
        "volume_24h_usd": num(attrs.get("volume_usd", {}).get("h24")
                              if isinstance(attrs.get("volume_usd"), dict)
                              else row.get("total_volume")),
        "liquidity_usd": num(attrs.get("reserve_in_usd")),
        "pool_created_at": attrs.get("pool_created_at"),
    }


if __name__ == "__main__":  # manual live check, only with YOUR key in env
    import sys
    c = CoinGeckoClient()
    if "--ping" in sys.argv:
        print(f"base={c.base} plan={c.plan} key_configured={c.configured}")
        print(c.ping())
    else:
        print(__doc__)
