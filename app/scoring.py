"""Explainable long-tail risk scoring.

The question TailWatch answers is not "will the price go up?" — it is
"can I still get out of this pool tomorrow, and is anyone quietly removing
the exit?"  Every point of the 0-100 risk score comes from a named signal
with a human-readable evidence string, so a decision can always be audited
back to the numbers that produced it. No black box, no model weights we
cannot show on screen.
"""
from __future__ import annotations

import math
import statistics

# Max points per signal (sums to 100).
WEIGHTS = {
    "liquidity_trend": 30,     # exit is shrinking
    "liquidity_depth": 18,     # exit was never big
    "volume_anomaly": 16,      # wash volume, or a dead pool
    "pool_age": 10,            # newborn pools die young
    "volatility": 10,          # price whipsaw vs its own history
    "concentration": 16,       # how much of *your* book sits in it
}
assert sum(WEIGHTS.values()) == 100

DECISIONS = ("HOLD", "WATCH", "INVESTIGATE", "REDUCE_RISK")


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def pct_change(new: float, old: float) -> float:
    return 0.0 if old == 0 else (new - old) / old


def score_asset(history: list[dict], portfolio_weight: float,
                window: int = 4) -> dict:
    """Score one asset from its snapshot history (oldest..newest, >=1).

    ``window`` snapshots back is the trend horizon (4 x 6h = 24h in demo).
    Returns score, per-signal contributions with evidence, and raw features.
    """
    if not history:
        raise ValueError("history must contain at least one snapshot")
    now = history[-1]
    ref = history[max(0, len(history) - 1 - window)]
    prev = history[-2] if len(history) > 1 else now
    signals = []

    def add(name, fraction, evidence):
        pts = round(WEIGHTS[name] * _clamp(fraction), 1)
        signals.append({"signal": name, "points": pts,
                        "max_points": WEIGHTS[name], "evidence": evidence})
        return pts

    # 1. Liquidity trend: -40% over the window saturates the signal.
    liq_change = pct_change(now["liquidity_usd"], ref["liquidity_usd"])
    step_change = pct_change(now["liquidity_usd"], prev["liquidity_usd"])
    worst = min(liq_change, step_change * 1.6)  # a cliff in one step counts extra
    add("liquidity_trend", -worst / 0.40 if worst < 0 else 0.0,
        f"liquidity {liq_change:+.1%} over window, {step_change:+.1%} last step "
        f"(${ref['liquidity_usd']:,.0f} -> ${now['liquidity_usd']:,.0f})")

    # 2. Depth: log scale, $25k pool = max risk, $2M+ = ~none.
    liq = max(now["liquidity_usd"], 1.0)
    add("liquidity_depth",
        _clamp((math.log10(2_000_000) - math.log10(liq)) /
               (math.log10(2_000_000) - math.log10(25_000))),
        f"pool liquidity ${liq:,.0f} (a $5k exit moves it ~{5_000/liq:.1%})")

    # 3. Volume/liquidity: healthy long tail sits ~0.05-0.8. Above that the
    #    volume is probably not organic; near zero, nobody is left to sell to.
    ratio = now["volume_24h_usd"] / liq
    if ratio > 0.8:
        frac, why = _clamp((ratio - 0.8) / 3.2), "volume dwarfs the pool — wash/spike pattern"
    elif ratio < 0.05:
        frac, why = _clamp((0.05 - ratio) / 0.05) * 0.8, "almost no trading — dead pool"
    else:
        frac, why = 0.0, "in the healthy long-tail band"
    add("volume_anomaly", frac, f"24h volume / liquidity = {ratio:.2f}x ({why})")

    # 4. Pool age: <3 days max, fades to zero by 90 days.
    age = now.get("pool_age_days", 90)
    add("pool_age", _clamp((90 - age) / 87) if age < 90 else 0.0,
        f"pool is {age:.0f} days old")

    # 5. Volatility: stdev of step price returns; 25% steps saturate.
    prices = [h["price_usd"] for h in history[-(window + 2):]]
    returns = [pct_change(b, a) for a, b in zip(prices, prices[1:]) if a]
    vol = statistics.pstdev(returns) if len(returns) > 1 else 0.0
    add("volatility", vol / 0.25,
        f"step-return volatility {vol:.1%} over last {len(returns)} steps")

    # 6. Concentration: your weight in this one long-tail name; 35% saturates.
    add("concentration", portfolio_weight / 0.35,
        f"{portfolio_weight:.1%} of the tracked portfolio sits in this asset")

    score = round(sum(s["points"] for s in signals), 1)
    return {
        "risk_score": score,
        "signals": sorted(signals, key=lambda s: -s["points"]),
        "features": {
            "liquidity_change_window": round(liq_change, 4),
            "liquidity_change_step": round(step_change, 4),
            "volume_liquidity_ratio": round(ratio, 3),
            "pool_age_days": age,
            "volatility": round(vol, 4),
            "portfolio_weight": round(portfolio_weight, 4),
        },
    }


def decide(scored: dict) -> dict:
    """Map a score to an action. Recommendations only — TailWatch never trades."""
    score, f = scored["risk_score"], scored["features"]
    overrides = []
    if f["liquidity_change_step"] <= -0.35:
        action = "REDUCE_RISK"
        overrides.append(f"hard rule: liquidity fell {f['liquidity_change_step']:.0%} "
                         "in a single step (cliff, not drift)")
    elif f["liquidity_change_window"] <= -0.35:
        action = "REDUCE_RISK"
        overrides.append(f"hard rule: liquidity fell {f['liquidity_change_window']:.0%} "
                         "over the window")
    elif score >= 62:
        action = "REDUCE_RISK"
    elif score >= 45:
        action = "INVESTIGATE"
    elif score >= 30:
        action = "WATCH"
    else:
        action = "HOLD"
    top = [s for s in scored["signals"] if s["points"] >= 4][:3]
    reason = "; ".join(overrides + [f"{s['signal']} +{s['points']:.0f} ({s['evidence']})"
                                    for s in top]) or "no signal above noise level"
    # Falsifiable prediction journaled with every decision: probability the
    # pool loses >=10% more liquidity by the next snapshot. Logistic in the
    # score, nudged by the observed trend — deliberately simple so its
    # calibration (Brier) in the evaluation panel means something.
    z = (score - 55) / 12 + (-f["liquidity_change_window"]) * 2.5
    p_drop = round(1 / (1 + math.exp(-z)), 3)
    return {"action": action, "reason": reason, "overrides": overrides,
            "prediction": {"event": "liquidity drops >=10% by next snapshot",
                           "probability": p_drop}}


def portfolio_stats(weights: dict[str, float], scores: dict[str, float]) -> dict:
    """HHI concentration + weight-averaged risk for the whole book."""
    hhi = sum(w * w for w in weights.values())
    return {
        "hhi": round(hhi, 4),
        "effective_positions": round(1 / hhi, 1) if hhi else 0,
        "weighted_risk": round(sum(weights[k] * scores.get(k, 0) for k in weights), 1),
        "largest_weight": round(max(weights.values(), default=0), 4),
    }
