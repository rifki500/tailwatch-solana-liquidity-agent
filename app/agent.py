"""The TailWatch agent loop: perceive -> analyse -> decide -> evaluate.

State is explicit and serialisable. Each ``step()`` consumes one snapshot,
first *grades the predictions journaled on the previous step* against what
actually happened, then scores every asset, decides, and journals a new
falsifiable prediction per asset. That closed loop — not the chart — is the
product: an agent that keeps score on itself in public, so its alerts earn
(or lose) trust with a number attached.

The agent is read-only by construction. It has no keys, no signing code and
no trade path; REDUCE_RISK is advice for a human, never an order.
"""
from __future__ import annotations

from . import scoring


class TailWatchAgent:
    def __init__(self, dataset: dict, source_label: str):
        self.dataset = dataset
        self.source_label = source_label
        self.tokens = {t["id"]: t for t in dataset["tokens"]}
        self.reset()

    def reset(self) -> None:
        self.cursor = -1                # index of last consumed snapshot
        self.journal: list[dict] = []   # predictions, graded when possible
        self.timeline: list[dict] = []  # human-readable loop events
        self.current: dict | None = None

    # -- loop -------------------------------------------------------------
    def step(self) -> dict:
        snaps = self.dataset["snapshots"]
        if self.cursor + 1 >= len(snaps):
            return self.state(finished=True)
        self.cursor += 1
        snap = snaps[self.cursor]
        self._evaluate_pending(snap)          # grade yesterday first
        self.current = self._analyse_and_decide(snap)
        return self.state()

    def replay_all(self) -> dict:
        while self.cursor + 1 < len(self.dataset["snapshots"]):
            self.step()
        return self.state(finished=True)

    def _weights(self, snap: dict) -> dict[str, float]:
        """Current portfolio weights: t0 notional marked by price path."""
        start = self.dataset["snapshots"][0]["assets"]
        holdings = self.dataset["portfolio"]["holdings_usd_at_start"]
        marked = {}
        for tid, usd in holdings.items():
            p0, p1 = start[tid]["price_usd"], snap["assets"][tid]["price_usd"]
            marked[tid] = usd * (p1 / p0 if p0 else 1)
        total = sum(marked.values()) or 1
        return {k: v / total for k, v in marked.items()}

    def _analyse_and_decide(self, snap: dict) -> dict:
        weights = self._weights(snap)
        assets = []
        for tid, token in self.tokens.items():
            history = [s["assets"][tid]
                       for s in self.dataset["snapshots"][: self.cursor + 1]]
            scored = scoring.score_asset(history, weights.get(tid, 0.0))
            decision = scoring.decide(scored)
            entry = {
                "snapshot": snap["index"], "timestamp": snap["timestamp"],
                "token_id": tid, "symbol": token["symbol"],
                "action": decision["action"], "risk_score": scored["risk_score"],
                "prediction": decision["prediction"],
                "liquidity_usd": snap["assets"][tid]["liquidity_usd"],
                "outcome": None,  # filled by _evaluate_pending next step
            }
            self.journal.append(entry)
            assets.append({**token, "market": snap["assets"][tid],
                           "weight": round(weights.get(tid, 0), 4),
                           **scored, "decision": decision})
            if decision["action"] in ("INVESTIGATE", "REDUCE_RISK"):
                self.timeline.append({
                    "snapshot": snap["index"], "timestamp": snap["timestamp"],
                    "kind": "decision", "symbol": token["symbol"],
                    "text": f"{decision['action']} {token['symbol']} "
                            f"(risk {scored['risk_score']:.0f}/100) — {decision['reason']}"})
        assets.sort(key=lambda a: -a["risk_score"])
        stats = scoring.portfolio_stats(
            weights, {a["id"]: a["risk_score"] for a in assets})
        self.timeline.append({
            "snapshot": snap["index"], "timestamp": snap["timestamp"],
            "kind": "perceive", "symbol": None,
            "text": f"Snapshot {snap['index'] + 1}/{len(self.dataset['snapshots'])}: "
                    f"{len(assets)} pools scored, book risk {stats['weighted_risk']:.0f}/100, "
                    f"HHI {stats['hhi']:.2f} ({stats['effective_positions']} effective positions)"})
        return {"snapshot": snap["index"], "timestamp": snap["timestamp"],
                "assets": assets, "portfolio": stats}

    def _evaluate_pending(self, snap: dict) -> None:
        for entry in self.journal:
            if entry["outcome"] is not None or entry["snapshot"] >= snap["index"]:
                continue
            now_liq = snap["assets"][entry["token_id"]]["liquidity_usd"]
            change = scoring.pct_change(now_liq, entry["liquidity_usd"])
            happened = change <= -0.10
            p = entry["prediction"]["probability"]
            entry["outcome"] = {
                "graded_at_snapshot": snap["index"],
                "liquidity_change": round(change, 4),
                "event_happened": happened,
                "brier": round((p - (1.0 if happened else 0.0)) ** 2, 4),
                "alert_was_right": (entry["action"] in ("INVESTIGATE", "REDUCE_RISK"))
                                   == happened or (entry["action"] == "WATCH"),
            }
            if happened:
                self.timeline.append({
                    "snapshot": snap["index"], "timestamp": snap["timestamp"],
                    "kind": "evaluation", "symbol": entry["symbol"],
                    "text": f"Graded {entry['symbol']}: liquidity {change:+.0%} — agent had said "
                            f"{entry['action']} with P(drop>=10%)={p:.0%}"})

    # -- reporting ----------------------------------------------------------
    def evaluation(self) -> dict:
        graded = [j for j in self.journal if j["outcome"]]
        if not graded:
            return {"graded": 0, "brier": None, "baseline_brier": None,
                    "alerts": 0, "alert_hits": 0, "missed_drops": 0,
                    "note": "step the agent at least twice to grade predictions"}
        base_rate = sum(j["outcome"]["event_happened"] for j in graded) / len(graded)
        alerts = [j for j in graded if j["action"] in ("INVESTIGATE", "REDUCE_RISK")]
        return {
            "graded": len(graded),
            "brier": round(sum(j["outcome"]["brier"] for j in graded) / len(graded), 4),
            # Brier of always predicting the base rate: beat this or be quiet.
            "baseline_brier": round(base_rate * (1 - base_rate), 4),
            "event_base_rate": round(base_rate, 3),
            "alerts": len(alerts),
            "alert_hits": sum(j["outcome"]["event_happened"] for j in alerts),
            "missed_drops": sum(1 for j in graded if j["outcome"]["event_happened"]
                                and j["action"] == "HOLD"),
            "note": "lower Brier is better; baseline = always guessing the base rate",
        }

    def state(self, finished: bool = False) -> dict:
        total = len(self.dataset["snapshots"])
        return {
            "source": self.source_label,
            "synthetic": bool(self.dataset["meta"].get("synthetic")),
            "data_label": self.dataset["meta"]["label"],
            "portfolio_label": self.dataset["portfolio"]["label"],
            "cursor": self.cursor, "snapshot_count": total,
            "finished": finished or self.cursor + 1 >= total,
            "current": self.current,
            "evaluation": self.evaluation(),
            "journal": self.journal[-40:],
            "timeline": list(reversed(self.timeline[-60:])),
        }
