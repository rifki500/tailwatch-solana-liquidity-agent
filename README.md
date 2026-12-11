# TailWatch — a Solana long-tail liquidity sentinel agent

**TailWatch guards the exit, not the entry.**

Every price dashboard tells you what a long-tail token is *worth*. Almost
nothing tells you whether you can still *get out* tomorrow — whether the
pool is quietly bleeding liquidity, whether that exciting volume is wash
trading against a $40k pool, or whether a third of your book sits in one
pool that a single seller can halve. In the Solana long tail, people rarely
lose money because the chart surprised them. They lose it because the exit
disappeared while they weren't looking.

TailWatch is a **read-only AI agent** that watches that exit. It runs a real
closed loop — **perceive → analyse → decide → evaluate** — explains every
point of every score, journals a falsifiable prediction with each decision,
and then **grades itself in public** on the next snapshot. It never trades,
holds no keys, and cannot sign anything. `REDUCE_RISK` is advice for a
human, never an order.

Built from scratch in December 2026 for the Superteam Earn
*Long Tail: AI Agents with Coingecko Data* hackathon. Market data by
[CoinGecko](https://www.coingecko.com) in live mode (see attribution below).

> **Honest status.** The offline demo, agent loop, scoring, UI and tests run
> end to end today with zero dependencies and no API key, on
> clearly-labelled **synthetic** data. The CoinGecko and Solana live
> adapters are implemented against the official documentation and
> unit-tested with injected fake transports, but were **not yet verified
> against a live CoinGecko key** when this MVP was built — no key was
> available in the build environment, and none is bundled. The
> [live-mode checklist](#live-mode-checklist-before-claiming-live) below is
> the exact verification pass still to run. Nothing in this repo presents
> synthetic numbers as live market data or as trading performance.

## Run it (30 seconds, nothing to install)

Requires Python 3.10+. Standard library only — no `pip install`, no build step.

```bash
python3 run.py
# open http://127.0.0.1:8765
```

Press **Run one agent step** repeatedly, or **Replay all snapshots**.
Each step consumes one 6-hour snapshot, first grades the previous step's
predictions against what actually happened, then scores every pool and
decides again.

```bash
python3 -m unittest discover -s tests -v   # 20 offline tests
python3 tools/generate_demo.py             # regenerate demo data (byte-identical)
```

## The agent loop

| Stage | What happens |
|---|---|
| **1. Perceive** | One snapshot of pool liquidity, 24h volume, price, pool age, holders (CoinGecko onchain in live mode; synthetic snapshots in demo), plus wallet holdings from Solana RPC. |
| **2. Analyse** | Six explainable signals, 0–100 risk score. Every point carries a human-readable evidence string — click any pool in the UI. |
| **3. Decide** | `HOLD` / `WATCH` / `INVESTIGATE` / `REDUCE_RISK`, with hard rules for liquidity cliffs, plus a journaled prediction: *P(pool loses ≥10% more liquidity by the next snapshot)*. |
| **4. Evaluate** | Next snapshot grades every open prediction: Brier score vs. the base-rate baseline, alert hit rate, drops missed while on `HOLD`. An agent that can't beat "always guess the base rate" should be quiet — TailWatch shows you that number itself. |

### Scoring (all weights on screen, no black box)

| Signal | Max | Why |
|---|---:|---|
| Liquidity trend | 30 | The exit is shrinking; a one-step cliff counts extra |
| Liquidity depth | 18 | Log scale: a $25k pool vs. a $2M pool |
| Volume anomaly | 16 | Volume ≫ liquidity = wash/spike; volume ≈ 0 = dead pool |
| Concentration | 16 | How much of *your* book sits in this one name (plus book-level HHI) |
| Pool age | 10 | Newborn pools die young |
| Volatility | 10 | Step-return whipsaw vs. its own history |

Hard rules override the score: liquidity −35% in one step, or −35% over the
window, is `REDUCE_RISK` regardless of how calm everything else looks.

### Demo story (synthetic, deterministic)

Eight invented Solana pools over 12 snapshots: a slow liquidity **bleed**
the agent escalates `HOLD → WATCH → REDUCE_RISK`, a **wash-volume** spike
(4.9× volume/liquidity), a **thin newborn** pool that keeps flapping, a
sudden **liquidity cliff** caught by the hard rule, a dead pool, a recovery,
and two healthy controls the agent correctly leaves alone. Seeded and
scripted, so every replay — and every judge's run — tells the identical
story. The Brier number in demo mode measures the loop working, **not**
real-world predictive performance, and the UI labels it synthetic throughout.

## How Coingecko API is used

CoinGecko is the core market-data engine; without it TailWatch has no pool
liquidity, volume, authority or holder data to reason about. The adapter is
isolated in [`app/coingecko.py`](app/coingecko.py) and the live pipeline in
[`app/live.py`](app/live.py).

**Plans and auth** (per official docs, switched by `COINGECKO_PLAN`):

| Plan | Base URL | Header |
|---|---|---|
| Demo (free key) | `https://api.coingecko.com/api/v3` | `x-cg-demo-api-key` |
| Paid / Analyst / Pro | `https://pro-api.coingecko.com/api/v3` | `x-cg-pro-api-key` |

The key lives **only** in the backend process, is sent as a header (never a
query string, never to the browser, never logged), and `.env` is git-ignored.
Responses are TTL-cached and batch endpoints preferred, so a wallet report
is a handful of calls — comfortable inside the Demo rate limit. Documented
errors are handled explicitly: `429` rate limit, `10002` missing key,
`10010`/`10011` key sent to the wrong root URL, and **`10005` endpoint not
on plan degrades gracefully** (e.g. pool scouting falls back from
megafilter to new pools with an on-screen note, never a crash). The core
product deliberately does **not** depend on Analyst-only endpoints, so it
keeps working on a free Demo key after any hackathon plan expires.

**Endpoints the agent is built around** (onchain/GeckoTerminal, network id
`solana` — this is where true pool depth lives; `coins/markets` alone has none):

- `GET /onchain/networks/solana/tokens/multi/{addresses}` — liquidity
  (`total_reserve_in_usd`), 24h volume, price, FDV for every wallet mint in
  one call. This feeds the depth, volume-anomaly and position-vs-pool signals.
- `GET /onchain/simple/networks/solana/token_price/{addresses}` — batch pricing.
- `GET /onchain/networks/solana/tokens/{address}/info` — `gt_score`,
  holders and concentration, mint/freeze authority, honeypot flag. Called
  only for the top-N positions, never fanned out over dust.
- `GET /onchain/networks/solana/tokens/{token_address}/pools` — pool-level
  `reserve_in_usd` evidence behind a flag.
- `GET /onchain/networks/solana/new_pools` / `trending_pools` — long-tail
  discovery; `GET /onchain/pools/megafilter` is an optional paid-plan
  upgrade to the same scout, with the 10005 fallback above.
- `GET /coins/markets?category=solana-ecosystem`, `GET /simple/price`
  (SOL), `GET /ping`, and `GET /key` (paid plans) for context and health.

Mints with no CoinGecko market data are reported as **"no market data"**,
never silently dropped — in the long tail, absence of data is itself a
risk signal. Missing liquidity stays missing; the code never invents a number.

**Attribution:** market data by [CoinGecko](https://www.coingecko.com).
The UI footer and every live report payload carry this attribution.

## How Solana is used

Solana integration is direct JSON-RPC, read-only, in
[`app/solana_rpc.py`](app/solana_rpc.py) — holdings come from the chain
itself, CoinGecko supplies price and risk context. No wallet connection,
no signature, no funds: the user pastes any **public** address.

- `getBalance` + **two** `getTokenAccountsByOwner` calls — one for SPL
  Token (`Tokenkeg…`), one for Token-2022 (`TokenzQ…`), because one call
  covers one program and Token-2022 holdings would otherwise vanish
  silently. `jsonParsed`, `commitment: finalized`, and the response
  **`context.slot` is recorded** so every report can be audited back to a
  specific chain state.
- `getAccountInfo` (jsonParsed) on each top mint **cross-checks
  mint/freeze authority and supply directly on-chain** against what
  CoinGecko reports. Disagreement is surfaced, not hidden — that
  two-source grounding is the point.
- Addresses are base58-validated to exactly 32 bytes before any call;
  zero-balance dust is filtered, unknown mints are kept and labelled,
  huge wallets are capped with a `truncated` flag.
- The client enforces a **read-only method allowlist** — `sendTransaction`
  and friends are refused in code, and a test proves it. There is no
  keypair, signing or transaction-building code anywhere in this project.
- `SOLANA_RPC_URL` is configurable; the default public endpoint
  (`https://api.mainnet.solana.com`) is rate-limited and documented as not
  for production, which the `.env.example` says out loud.

## Architecture

```
run.py                  one-command start
app/
  agent.py              perceive → analyse → decide → evaluate, journal, Brier
  scoring.py            6 explainable signals, hard rules, HHI
  coingecko.py          CoinGecko adapter (demo/pro, cache, 10005 degrade)
  solana_rpc.py         read-only Solana JSON-RPC (allowlist, slot provenance)
  live.py               wallet report: RPC holdings × CoinGecko risk × on-chain check
  demo_data.py          seeded SYNTHETIC archetypes
  server.py             stdlib HTTP server; key stays server-side
  static/index.html     demo UI (no framework, no CDN)
data/demo_snapshots.json
tests/test_tailwatch.py 20 offline tests (fake transports, no network)
tools/generate_demo.py
VIDEO_SCRIPT.md         ≤3-minute demo storyboard
SUBMISSION_CHECKLIST.md
RESEARCH.md             endpoint/listing research this was built from
```

The agent consumes normalised snapshots and never knows which endpoint
produced them, so plan differences stay contained in one adapter file.
Scoring is deterministic rules, not an LLM guessing numbers: every figure
in a report traces to an endpoint, a slot, or an arithmetic step you can
read. (An LLM narrator over the fact JSON is a roadmap item — with a hard
rule that it may not introduce numbers.)

## Screenshots

Real captures of the local app. Every frame keeps the yellow **SYNTHETIC**
banner and the CoinGecko attribution footer visible; no key, `.env` or
personal address is shown. The optional live-wallet screenshot is deliberately
not included until the live-mode checklist below passes with the owner's key.

![Agent loop at snapshot 6, with BKS flagged INVESTIGATE](docs/screenshots/01-loop.png)

![SATE evidence panel at snapshot 9, with all six signals and the journaled prediction](docs/screenshots/02-evidence.png)

![Self-evaluation after the full synthetic replay, with Brier score and timeline](docs/screenshots/03-evaluation.png)

Watch the 2:40 captioned demo video, built from the real local UI, at
[https://youtu.be/Zb1jf5gG8N4](https://youtu.be/Zb1jf5gG8N4) (unlisted;
anyone with the link can view it). The same file is in this repository at
`docs/video/tailwatch-demo.mp4`. It is silent by design, labels the replay
synthetic throughout, and states that live mode is still waiting for
verification with the owner's key.

## Live-mode checklist (before claiming "live")

1. Put your own free Demo key in `.env` (`cp .env.example .env`), never in git.
2. `python3 -m app.coingecko --ping` — confirm root URL + header pairing.
3. Verify each onchain endpoint above against your plan; note any `10005`
   and confirm the degrade path in the UI. Field names in `app/live.py`
   follow the docs but must be confirmed against real payloads.
4. Run a wallet report for a public address you control the *viewing* of;
   check slot, Token-2022 holdings, unknown-mint handling, authority agreement.
5. Only then record the demo video's live segment and update this status.

## Safety and limits

- Read-only by construction; advice only, **not financial advice**.
- Demo data is synthetic and labelled in the data file, API and UI.
- Risk scores are transparent heuristics, not probabilities of loss; the
  journaled prediction is deliberately simple so its calibration means something.
- Public Solana RPC and CoinGecko Demo limits apply; caching and batching
  keep a report to a few calls, but this is an MVP, not production infra.
- Long-tail metadata can be unverified upstream (holders data is beta per
  CoinGecko docs); TailWatch shows provenance instead of pretending otherwise.

## Roadmap

1. Live verification pass above; scheduled snapshots so the journal grades
   real pools over days, with a public calibration page.
2. Alerts (Telegram/webhook) on decision *changes*, with the evidence attached.
3. New-pool scout rules (age/liquidity/authority filters) on `new_pools`,
   megafilter when the plan allows.
4. OHLCV-based liquidity history instead of self-collected snapshots only.
5. Optional LLM memo writer constrained to the fact JSON.

## License

MIT — see [LICENSE](LICENSE).
