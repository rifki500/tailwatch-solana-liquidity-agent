"""Deterministic SYNTHETIC demo data for TailWatch.

Every token, price, pool and portfolio entry in here is invented for the
offline demo. Nothing in this module is live market data, and the payload
says so explicitly (``meta.synthetic = True``) so the UI can never present
it as real. The series are scripted archetypes (plus a seeded jitter) so a
replay always tells the same story: a slow liquidity bleed, a wash-volume
spike, a thin newborn pool, a sudden liquidity cliff, and healthy controls
the agent should leave alone.
"""
from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SNAPSHOT_COUNT = 12
STEP_HOURS = 6
START = datetime(2026, 12, 12, 0, 0, tzinfo=timezone.utc)

# id, symbol, name, archetype, pool age (days at t0), base liquidity USD,
# base price USD, holders, liquidity path (multiplier per snapshot),
# price path, volume/liquidity ratio path
_TOKENS = [
    ("synthetic-kopi", "KOPI", "Kopi Protocol (synthetic)", "healthy_growth",
     210, 1_850_000, 0.842, 18_400,
     [1, 1.02, 1.03, 1.06, 1.08, 1.07, 1.11, 1.14, 1.13, 1.17, 1.20, 1.22],
     [1, 1.03, 1.02, 1.07, 1.10, 1.08, 1.14, 1.18, 1.16, 1.21, 1.25, 1.27],
     [0.22, 0.24, 0.21, 0.26, 0.25, 0.20, 0.27, 0.26, 0.22, 0.25, 0.24, 0.23]),
    ("synthetic-sate", "SATE", "SateSwap (synthetic)", "liquidity_bleed",
     96, 640_000, 0.117, 6_900,
     [1, 0.97, 0.93, 0.88, 0.82, 0.75, 0.68, 0.60, 0.53, 0.47, 0.42, 0.38],
     [1, 0.99, 0.96, 0.94, 0.90, 0.86, 0.81, 0.76, 0.70, 0.65, 0.61, 0.58],
     [0.18, 0.20, 0.23, 0.26, 0.30, 0.34, 0.38, 0.42, 0.45, 0.48, 0.50, 0.52]),
    ("synthetic-bakso", "BKS", "Bakso Chain (synthetic)", "wash_volume_spike",
     41, 285_000, 0.0234, 3_100,
     [1, 1.01, 1.00, 1.02, 1.01, 0.99, 1.00, 0.97, 0.94, 0.90, 0.86, 0.83],
     [1, 1.08, 0.94, 1.15, 0.92, 1.20, 0.90, 1.12, 0.88, 0.95, 0.84, 0.88],
     [0.30, 1.40, 2.60, 3.80, 4.40, 4.90, 4.20, 3.10, 1.80, 0.90, 0.55, 0.40]),
    ("synthetic-rendang", "RNDG", "Rendang DAO (synthetic)", "thin_newborn_pool",
     2, 38_000, 0.0041, 420,
     [1, 1.15, 0.92, 1.30, 1.05, 0.78, 1.10, 0.85, 1.25, 1.40, 1.30, 1.55],
     [1, 1.35, 0.80, 1.60, 1.05, 0.62, 1.20, 0.85, 1.45, 1.70, 1.40, 1.85],
     [0.85, 1.30, 1.10, 1.60, 1.20, 0.95, 1.25, 1.05, 1.35, 1.15, 0.95, 1.05]),
    ("synthetic-soto", "SOTO", "Soto Finance (synthetic)", "liquidity_cliff",
     150, 920_000, 0.356, 9_800,
     [1, 1.01, 1.00, 0.99, 1.02, 0.98, 0.94, 0.88, 0.41, 0.33, 0.29, 0.27],
     [1, 1.02, 1.01, 0.99, 1.03, 0.98, 0.95, 0.90, 0.48, 0.39, 0.36, 0.34],
     [0.20, 0.19, 0.21, 0.20, 0.22, 0.26, 0.33, 0.45, 1.90, 0.80, 0.50, 0.38]),
    ("synthetic-tempe", "TMPE", "Tempe Labs (synthetic)", "quiet_long_tail",
     340, 410_000, 0.061, 5_200,
     [1, 1.00, 0.99, 1.01, 1.00, 1.01, 1.02, 1.01, 1.02, 1.03, 1.02, 1.04],
     [1, 1.01, 0.99, 1.02, 1.00, 1.01, 1.03, 1.02, 1.04, 1.05, 1.04, 1.06],
     [0.07, 0.06, 0.08, 0.07, 0.06, 0.07, 0.08, 0.07, 0.08, 0.07, 0.08, 0.07]),
    ("synthetic-gado", "GADO", "Gado Games (synthetic)", "dead_pool",
     480, 72_000, 0.0089, 1_750,
     [1, 0.99, 0.98, 0.97, 0.96, 0.95, 0.94, 0.93, 0.92, 0.91, 0.90, 0.89],
     [1, 0.99, 0.98, 0.98, 0.97, 0.96, 0.95, 0.95, 0.94, 0.93, 0.92, 0.91],
     [0.02, 0.015, 0.02, 0.012, 0.018, 0.01, 0.015, 0.012, 0.01, 0.014, 0.01, 0.012]),
    ("synthetic-nasi", "NASI", "Nasi Network (synthetic)", "recovery",
     68, 520_000, 0.193, 7_400,
     [1, 0.94, 0.87, 0.82, 0.80, 0.83, 0.89, 0.96, 1.04, 1.10, 1.15, 1.19],
     [1, 0.93, 0.86, 0.82, 0.81, 0.85, 0.92, 1.00, 1.08, 1.14, 1.18, 1.22],
     [0.28, 0.36, 0.42, 0.38, 0.30, 0.27, 0.29, 0.31, 0.30, 0.28, 0.26, 0.25]),
]

# Synthetic demo portfolio (USD notional at t0). Deliberately concentrated
# in the bleeding token so the concentration signal has something to say.
_PORTFOLIO_USD = {
    "synthetic-kopi": 4_200, "synthetic-sate": 6_800, "synthetic-bakso": 1_500,
    "synthetic-rendang": 900, "synthetic-soto": 3_600, "synthetic-tempe": 2_100,
    "synthetic-gado": 1_100, "synthetic-nasi": 1_800,
}


def generate() -> dict:
    tokens, snapshots = [], []
    for (tid, sym, name, arch, age, liq, price, holders, lp, pp, vp) in _TOKENS:
        assert len(lp) == len(pp) == len(vp) == SNAPSHOT_COUNT, tid
        tokens.append({
            "id": tid, "symbol": sym, "name": name, "archetype": arch,
            "pool_age_days_at_start": age, "chain": "solana",
            "coingecko_id": None,  # synthetic: no real CoinGecko id exists
        })
    for i in range(SNAPSHOT_COUNT):
        assets = {}
        for (tid, sym, name, arch, age, liq, price, holders, lp, pp, vp) in _TOKENS:
            rng = random.Random(f"tailwatch:{tid}:{i}")  # seeded => reproducible
            jitter = lambda scale=0.01: 1 + rng.uniform(-scale, scale)  # noqa: E731
            liquidity = round(liq * lp[i] * jitter(), 2)
            assets[tid] = {
                "price_usd": round(price * pp[i] * jitter(), 6),
                "liquidity_usd": liquidity,
                "volume_24h_usd": round(liquidity * vp[i] * jitter(0.05), 2),
                "market_cap_usd": round(liquidity * 6.5 * pp[i], 2),
                "txns_24h": int(max(3, liquidity * vp[i] / 900 * jitter(0.1))),
                "holders": int(holders * (0.97 + 0.01 * i) * jitter(0.01)),
                "pool_age_days": round(age + i * STEP_HOURS / 24, 2),
            }
        snapshots.append({
            "index": i,
            "timestamp": (START + timedelta(hours=STEP_HOURS * i)).isoformat().replace("+00:00", "Z"),
            "assets": assets,
        })
    return {
        "meta": {
            "synthetic": True,
            "label": "SYNTHETIC SAMPLE DATA — invented tokens, not live market data",
            "step_hours": STEP_HOURS,
            "generated_by": "tools/generate_demo.py (seeded, deterministic)",
        },
        "portfolio": {
            "label": "SYNTHETIC DEMO PORTFOLIO — not a real wallet",
            "holdings_usd_at_start": _PORTFOLIO_USD,
        },
        "tokens": tokens,
        "snapshots": snapshots,
    }


def load(path: Path | None = None) -> dict:
    """Load the committed demo JSON; fall back to regenerating it in memory."""
    path = path or Path(__file__).resolve().parent.parent / "data" / "demo_snapshots.json"
    if path.exists():
        return json.loads(path.read_text())
    return generate()
