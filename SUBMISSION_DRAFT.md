# Superteam submission draft — TailWatch

> Draft only. Nothing has been submitted. Replace every placeholder only
> after the corresponding external step really exists, and re-check the
> live-mode status immediately before submitting.

## Links

- Main submission link: https://github.com/rifki500/tailwatch-solana-liquidity-agent
  (the Superteam form accepts a demo, website or GitHub repository; there is
  no separate deployment yet)
- Public GitHub repository: https://github.com/rifki500/tailwatch-solana-liquidity-agent
- Live app / demo: not deployed; use the public repository above as the main
  submission link
- Demo video (2:40, captions, synthetic replay, unlisted / anyone with the
  link): https://youtu.be/Zb1jf5gG8N4
- Screenshots: `docs/screenshots/01-loop.png`, `02-evidence.png`,
  `03-evaluation.png` in the repository

## Title

TailWatch — a Solana long-tail liquidity sentinel agent

## One-line summary

A read-only AI agent that guards the exit, not the entry: it watches Solana
long-tail pools for shrinking liquidity, wash volume and concentration,
explains every decision, journals a falsifiable prediction, then grades
itself on the next snapshot.

## The problem

Every price dashboard tells you what a long-tail token is worth. Almost
nothing tells you whether you can still get out tomorrow — whether the pool
is quietly bleeding liquidity, whether exciting volume is wash trading
against a shallow pool, or whether a large part of your book sits in one
pool that a single seller can halve. In the Solana long tail, people rarely
lose money because the chart surprised them. They lose it because the exit
disappeared while they were not looking.

TailWatch is built for Solana long-tail holders who need an auditable answer
to a narrower question: **is the exit still there, what evidence says so,
and how reliable has this agent's judgement been so far?**

## How the agent works

TailWatch runs a closed **perceive → analyse → decide → evaluate** loop:

1. **Perceive.** One snapshot of pool liquidity, 24h volume, price, pool
   age and holders, plus wallet holdings from Solana RPC in the live path.
2. **Analyse.** Six deterministic, explainable signals produce a 0–100 risk
   score: liquidity trend (30), liquidity depth (18), volume anomaly (16),
   concentration (16), pool age (10) and volatility (10). Every point
   carries a human-readable evidence string in the UI.
3. **Decide.** `HOLD`, `WATCH`, `INVESTIGATE` or `REDUCE_RISK`, with hard
   rules for liquidity cliffs and deep window bleeds. Each decision journals
   a falsifiable prediction: the probability that the pool loses at least
   10% more liquidity by the next snapshot.
4. **Evaluate.** The next snapshot grades every open prediction: Brier score
   against the base-rate baseline, alert hit rate, and drops missed while
   on `HOLD`. Misses stay visible.

It never trades, holds no keys and cannot sign anything. `REDUCE_RISK` is
advice for a human, never an order.

The included replay is **clearly labelled synthetic data**: eight invented
Solana pools over 12 deterministic snapshots, covering a slow liquidity
bleed, a 4.89× volume/liquidity wash-volume spike, a thin newborn pool, a
53% one-step liquidity cliff, a dead pool, a recovery and healthy controls.
In that synthetic replay, 88 predictions are graded (Brier 0.099 versus a
0.126 base-rate baseline, 6/12 alert hits, 1 drop missed while on `HOLD`).
Those numbers prove that the loop and self-grading work end to end; they are
**not** live market data and **not** real-world predictive performance.

## How Coingecko API is used

CoinGecko is the core market-data engine. Without it, TailWatch has no pool
liquidity, volume, authority or holder data to reason about. The adapter is
isolated in `app/coingecko.py`, and the live wallet pipeline is in
`app/live.py`.

Demo and paid/Analyst plans switch by configuration between the documented
CoinGecko roots and headers (`x-cg-demo-api-key` or `x-cg-pro-api-key`). The
key stays only in the backend process, is sent as a header, and never reaches
the browser, a URL or a log. Responses are TTL-cached and batch endpoints are
preferred. Documented errors are explicit: rate limits, a missing key, a key
sent to the wrong root, and `10005` endpoint-not-on-plan, which degrades
gracefully instead of crashing. The core does not depend on Analyst-only
endpoints, so it is designed to keep working with a free Demo key.

The agent is built around CoinGecko onchain/GeckoTerminal data for network
`solana`, because that is where true pool depth lives:

- token multi-data for liquidity (`total_reserve_in_usd`), 24h volume,
  price and FDV across wallet mints;
- batch onchain token pricing;
- token info for the top positions only: `gt_score`, holders and
  concentration, mint/freeze authority and honeypot status;
- token pools for pool-level `reserve_in_usd` evidence behind a flag;
- new/trending pools for long-tail discovery, with megafilter as an optional
  paid-plan upgrade and a documented fallback;
- Solana ecosystem market context, SOL price, ping and paid-plan key health.

Mints with no CoinGecko market data are reported as **“no market data”**,
never silently dropped. Missing liquidity stays missing; the code never
invents a number.

**Attribution:** market data by [CoinGecko](https://www.coingecko.com) in
live mode. The UI footer, README, video and live report payload carry this
attribution.

**Honest verification status:** the CoinGecko adapter is implemented against
the official documentation and unit-tested with injected fake transports,
but it was **not yet verified against a live CoinGecko key** when this draft
was prepared. No key is bundled. The README live-mode checklist must be run
with the owner's own key, field names confirmed against real payloads, and
this paragraph updated before anyone claims the live path is verified.

## How Solana is used

Solana integration is direct JSON-RPC and read-only in
`app/solana_rpc.py`. Holdings come from the chain itself; CoinGecko supplies
price and risk context. There is no wallet connection, signature or funds:
the user pastes any public address.

- `getBalance` plus two `getTokenAccountsByOwner` calls, one for SPL Token
  and one for Token-2022, so Token-2022 holdings do not vanish silently.
  Responses use `jsonParsed` and finalized commitment, and the response slot
  is recorded for auditability.
- `getAccountInfo` on each top mint cross-checks mint/freeze authority and
  supply directly on-chain against CoinGecko. Disagreement is surfaced.
- Addresses are base58-validated to exactly 32 bytes; zero-balance dust is
  filtered, unknown mints are kept and labelled, and huge wallets are capped
  with a `truncated` flag.
- The client enforces a read-only method allowlist. `sendTransaction` and
  related write methods are refused in code, and a test proves it. There is
  no keypair, signing or transaction-building code in the project.
- `SOLANA_RPC_URL` is configurable. The default public endpoint is
  rate-limited and documented as not for production.

## Evidence and tests

- One command, no installation: `python3 run.py`, then open the local UI.
  Python 3.10+ standard library only; no framework, CDN or build step.
- **20 offline tests pass** with fake transports and no network:
  `python3 -m unittest discover -s tests -v`.
- Tests cover reproducible replay, explainable scoring, liquidity-cliff hard
  rules, wash/dead-pool flags, concentration, CoinGecko demo/pro roots and
  headers, cache and `10005` degradation, missing-data handling, unknown
  mints, authority cross-checks, server endpoints, address validation,
  SPL + Token-2022 finalized holdings with slot provenance, and refusal of
  Solana write methods.
- Three real UI screenshots show the synthetic banner, CoinGecko attribution,
  evidence panel and self-evaluation. The 2:40 captioned video uses the real
  local product and real test output; it states in the opening and throughout
  that the replay is synthetic and live mode is pending owner-key verification.

## Limitations

- Read-only advice only; this is not financial advice and TailWatch cannot
  trade.
- The demo is synthetic and labelled in the data file, API, UI, screenshots
  and video. Its Brier score is a loop test, not a performance claim.
- Live CoinGecko field names and plan availability still need the README
  verification pass with the owner's key. Until then, live mode should be
  described as implemented and unit-tested, not live-verified.
- Risk scores are transparent heuristics, not probabilities of loss. The
  journaled prediction is deliberately simple so calibration is meaningful.
- Public Solana RPC and CoinGecko plan limits apply. Caching and batching
  keep reports small, but this is an MVP, not production infrastructure.
- Long-tail metadata can be unverified upstream; TailWatch shows provenance
  and missing data instead of pretending otherwise.

## Roadmap

1. Complete the live verification pass; collect scheduled real snapshots so
   the journal grades real pools over days, with a public calibration page.
2. Telegram/webhook alerts on decision changes, with evidence attached.
3. New-pool scout rules for age, liquidity and authority, using megafilter
   only when the plan allows it.
4. OHLCV-based liquidity history in addition to self-collected snapshots.
5. An optional LLM memo writer constrained to the fact JSON, with a hard rule
   that it may not introduce numbers.

## Built during the hackathon

TailWatch was built from scratch in December 2026 for the Superteam Earn
*Long Tail: AI Agents with Coingecko Data* hackathon. It is not a reskinned
starter or an old project: the agent loop, scoring, synthetic replay,
CoinGecko adapter, read-only Solana RPC client, UI, tests, screenshots and
captioned demo were created for this track.
