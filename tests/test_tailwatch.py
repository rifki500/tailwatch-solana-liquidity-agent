"""Offline tests: no network, no keys, no real addresses.
Run:  python3 -m unittest discover -s tests -v
"""
import json
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import demo_data, live, scoring
from app.agent import TailWatchAgent
from app.coingecko import CoinGeckoClient, CoinGeckoError, PlanUnavailable, normalise_market_row
from app.server import App, make_handler
from app.solana_rpc import SolanaError, SolanaRPC, validate_address

# Well-known public program ids (not anyone's wallet) used as valid pubkeys.
TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022 = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"


def snap(liq=500_000, price=1.0, vol=100_000, age=200):
    return {"liquidity_usd": liq, "price_usd": price, "volume_24h_usd": vol,
             "pool_age_days": age}


class Scoring(unittest.TestCase):
    def test_healthy_pool_scores_low_and_holds(self):
        s = scoring.score_asset([snap(1_800_000, vol=400_000)] * 5, 0.05)
        self.assertLess(s["risk_score"], 15)
        self.assertEqual(scoring.decide(s)["action"], "HOLD")

    def test_liquidity_cliff_is_hard_reduce_risk(self):
        hist = [snap(900_000)] * 4 + [snap(400_000, vol=800_000)]
        d = scoring.decide(scoring.score_asset(hist, 0.1))
        self.assertEqual(d["action"], "REDUCE_RISK")
        self.assertTrue(any("cliff" in o for o in d["overrides"]))

    def test_every_point_is_explained(self):
        s = scoring.score_asset([snap(), snap(300_000, vol=1_500_000, age=2)], 0.3)
        self.assertAlmostEqual(s["risk_score"],
                               round(sum(x["points"] for x in s["signals"]), 1))
        self.assertTrue(all(x["evidence"] for x in s["signals"]))
        self.assertEqual(sum(scoring.WEIGHTS.values()), 100)

    def test_wash_volume_and_dead_pool_both_flag(self):
        wash = scoring.score_asset([snap(200_000, vol=1_000_000)], 0)
        dead = scoring.score_asset([snap(200_000, vol=500)], 0)
        for s in (wash, dead):
            sig = next(x for x in s["signals"] if x["signal"] == "volume_anomaly")
            self.assertGreater(sig["points"], 5)

    def test_concentration_raises_score_and_prediction(self):
        small = scoring.score_asset([snap()] * 3, 0.02)
        big = scoring.score_asset([snap()] * 3, 0.35)
        self.assertGreater(big["risk_score"], small["risk_score"] + 10)
        self.assertGreater(scoring.decide(big)["prediction"]["probability"],
                           scoring.decide(small)["prediction"]["probability"])


class AgentLoop(unittest.TestCase):
    def setUp(self):
        self.agent = TailWatchAgent(demo_data.load(), "test")

    def test_demo_data_is_labelled_synthetic_and_deterministic(self):
        self.assertTrue(demo_data.generate()["meta"]["synthetic"])
        self.assertEqual(demo_data.generate(), demo_data.generate())
        self.assertEqual(demo_data.load(), demo_data.generate())

    def test_replay_closes_the_loop(self):
        s = self.agent.replay_all()
        self.assertTrue(s["finished"] and s["synthetic"])
        ev = s["evaluation"]
        self.assertEqual(ev["graded"], 88)          # 11 graded steps x 8 pools
        self.assertIsNotNone(ev["brier"])
        kinds = {t["kind"] for t in self.agent.timeline}
        self.assertEqual(kinds, {"perceive", "decision", "evaluation"})

    def test_bleed_and_cliff_end_in_reduce_risk_healthy_holds(self):
        final = {a["symbol"]: a for a in self.agent.replay_all()["current"]["assets"]}
        self.assertEqual(final["SATE"]["decision"]["action"], "REDUCE_RISK")
        self.assertEqual(final["SOTO"]["decision"]["action"], "REDUCE_RISK")
        self.assertEqual(final["KOPI"]["decision"]["action"], "HOLD")
        self.assertEqual(final["TMPE"]["decision"]["action"], "HOLD")

    def test_predictions_graded_against_next_snapshot_only(self):
        self.agent.step()
        self.assertTrue(all(j["outcome"] is None for j in self.agent.journal))
        self.agent.step()
        graded = [j for j in self.agent.journal if j["outcome"]]
        self.assertEqual(len(graded), 8)
        self.assertTrue(all(0 <= j["outcome"]["brier"] <= 1 for j in graded))

    def test_replay_is_reproducible(self):
        a = TailWatchAgent(demo_data.load(), "t").replay_all()
        b = TailWatchAgent(demo_data.load(), "t").replay_all()
        self.assertEqual(a, b)


class CoinGeckoAdapter(unittest.TestCase):
    def client(self, responses, **kw):
        calls = []
        def transport(method, url, headers, body, timeout):
            calls.append((url, headers))
            return responses.pop(0)
        return CoinGeckoClient(transport=transport, **kw), calls

    def test_demo_and_pro_roots_and_headers(self):
        demo, dc = self.client([(200, '{"gecko_says":"ok"}')], api_key="k", plan="demo")
        demo.ping()
        self.assertTrue(dc[0][0].startswith("https://api.coingecko.com/api/v3/ping"))
        self.assertEqual(dc[0][1]["x-cg-demo-api-key"], "k")
        self.assertNotIn("k", dc[0][0].split("?")[-1] if "?" in dc[0][0] else "")
        pro, pc = self.client([(200, "{}")], api_key="k", plan="pro")
        pro.ping()
        self.assertTrue(pc[0][0].startswith("https://pro-api.coingecko.com/api/v3/"))
        self.assertIn("x-cg-pro-api-key", pc[0][1])

    def test_onchain_solana_paths_and_cache(self):
        c, calls = self.client([(200, '{"data":[]}')], api_key="k")
        c.tokens_multi(["AAA", "BBB"]); c.tokens_multi(["AAA", "BBB"])
        self.assertEqual(len(calls), 1)             # second call served by cache
        self.assertIn("/onchain/networks/solana/tokens/multi/AAA,BBB", calls[0][0])

    def test_10005_degrades_and_429_is_clear(self):
        c, _ = self.client([(403, '{"status":{"error_code":10005}}'),
                            (200, '{"data":[{"id":"pool"}]}')], api_key="k")
        out = c.scout_pools()                        # megafilter denied -> new pools
        self.assertIn("new_pools", out["source"])
        self.assertIn("10005", out["degraded"])
        c2, _ = self.client([(429, "slow down")], api_key="k")
        with self.assertRaises(CoinGeckoError):
            c2.ping()
        c3, _ = self.client([(401, "10010")], api_key="k")
        with self.assertRaisesRegex(CoinGeckoError, "wrong root URL"):
            c3.ping()

    def test_normalise_keeps_missing_liquidity_missing(self):
        row = normalise_market_row({"id": "x", "symbol": "x", "current_price": 1.5,
                                    "market_cap": 10, "total_volume": 5})
        self.assertIsNone(row["liquidity_usd"])


class SolanaAdapter(unittest.TestCase):
    def test_address_validation(self):
        self.assertEqual(validate_address(TOKEN_PROGRAM), TOKEN_PROGRAM)
        for bad in ("", "not-base58-0OIl", "1111", "z" * 44, None):
            with self.assertRaises(SolanaError):
                validate_address(bad)

    def test_write_methods_are_refused(self):
        rpc = SolanaRPC(transport=lambda *a: (200, "{}"))
        for m in ("sendTransaction", "requestAirdrop", "simulateTransaction"):
            with self.assertRaises(SolanaError):
                rpc.call(m, [])

    def test_wallet_snapshot_two_programs_finalized_with_slot(self):
        seen = []
        def transport(method, url, headers, body, timeout):
            req = json.loads(body); seen.append(req)
            if req["method"] == "getBalance":
                result = {"context": {"slot": 123456}, "value": 2_500_000_000}
            else:
                prog = req["params"][1]["programId"]
                mint = TOKEN_PROGRAM if prog == TOKEN_PROGRAM else TOKEN_2022
                result = {"context": {"slot": 123456}, "value": [
                    {"account": {"data": {"parsed": {"info": {
                        "mint": mint, "tokenAmount": {"uiAmount": 10, "decimals": 6}}}}}},
                    {"account": {"data": {"parsed": {"info": {   # dust: filtered
                        "mint": mint, "tokenAmount": {"uiAmount": 0, "decimals": 6}}}}}}]}
            return 200, json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": result})
        w = SolanaRPC(transport=transport).wallet_snapshot(TOKEN_PROGRAM)
        self.assertEqual((w["sol"], w["slot"], len(w["token_accounts"])), (2.5, 123456, 2))
        programs = [r["params"][1]["programId"] for r in seen if r["method"] != "getBalance"]
        self.assertEqual(programs, [TOKEN_PROGRAM, TOKEN_2022])
        self.assertTrue(all(r["params"][-1]["commitment"] == "finalized" for r in seen))


class LiveReport(unittest.TestCase):
    def test_report_flags_unknown_mints_and_cross_checks_authority(self):
        class RPC:
            def wallet_snapshot(self, a):
                return {"address": a, "sol": 1.0, "slot": 999, "token_accounts": [
                    {"mint": "MINT_A", "ui_amount": 1000, "program": "spl"},
                    {"mint": "MINT_UNKNOWN", "ui_amount": 5, "program": "spl"}]}
            def mint_info(self, m):
                return {"mint": m, "slot": 999, "mint_authority": "SOMEONE",
                        "freeze_authority": None, "exists": True}
        class CG:
            def tokens_multi(self, mints):
                return {"data": [{"attributes": {
                    "address": "MINT_A", "symbol": "AAA", "price_usd": "2.0",
                    "total_reserve_in_usd": "18000", "volume_usd": {"h24": "90000"}}}]}
            def token_info(self, m):
                return {"data": {"attributes": {"gt_score": 41, "mint_authority": "SOMEONE",
                                                "freeze_authority": None,
                                                "is_honeypot": "unknown"}}}
        r = live.wallet_report(TOKEN_PROGRAM, RPC(), CG())
        a, unknown = r["assets"]
        self.assertEqual(r["slot"], 999)
        self.assertTrue(a["authority_agrees"])
        self.assertTrue(any("thin exit" in f for f in a["flags"]))
        self.assertTrue(any("mint authority" in f for f in a["flags"]))
        self.assertFalse(unknown["has_market_data"])   # kept, not dropped
        self.assertIn("CoinGecko", r["attribution"])


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(App()))
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def get(self, p):
        with urllib.request.urlopen(self.base + p, timeout=5) as r:
            return r.status, r.read().decode()

    def post(self, p, body=None):
        req = urllib.request.Request(self.base + p, method="POST",
            data=json.dumps(body or {}).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_ui_health_and_loop_endpoints(self):
        status, html = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("Tail", html); self.assertIn("CoinGecko", html)
        self.assertTrue(json.loads(self.get("/api/health")[1])["ok"])
        self.assertEqual(self.post("/api/reset")[0], 200)
        s = self.post("/api/step")[1]
        self.assertEqual(s["cursor"], 0); self.assertTrue(s["synthetic"])
        s = self.post("/api/replay")[1]
        self.assertTrue(s["finished"]); self.assertEqual(s["evaluation"]["graded"], 88)

    def test_invalid_wallet_address_rejected_without_network(self):
        status, body = self.post("/api/wallet-report", {"address": "0OIl-not-base58"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)


if __name__ == "__main__":
    unittest.main()
