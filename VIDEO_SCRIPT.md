# TailWatch demo video — storyboard (target 2:40, hard max 3:00)

Record at 1280x720+, app already running (`python3 run.py`), browser zoom so
text is readable. No API key, .env, wallet seed or private address on screen,
ever. Say "synthetic demo data" out loud in the first 20 seconds — judges
punish fabricated results, and honesty is the differentiator here.

| Time | Screen | Say (approx.) |
|---|---|---|
| 0:00-0:20 | Landing, banner visible | "Dashboards tell you what a long-tail token is worth. Nobody tells you if you can still get OUT tomorrow. TailWatch is a read-only agent that guards the exit. This replay uses clearly-labelled synthetic pools so you can see a full story in two minutes; live mode swaps in CoinGecko onchain data and Solana RPC." |
| 0:20-0:40 | Click step x3 | "Each step is a 6-hour snapshot. Perceive, analyse six signals, decide, and journal a falsifiable prediction. A thin newborn pool already flaps to reduce-risk; healthy pools stay on hold." |
| 0:40-1:10 | Step to ~6, click BKS then SATE | "Here's the evidence, not a vibe: wash volume at 4.9x the pool's liquidity. And SATE — liquidity bleeding every snapshot, and it's the biggest position in the book, so concentration adds points too. Every point of the score is on screen." |
| 1:10-1:35 | Step to 9 (cliff) | "Snapshot nine: SOTO loses over half its liquidity in one step. A hard rule fires reduce-risk regardless of score. Meanwhile the slow bleed crosses minus 35 percent and escalates too — two different failure shapes, both caught." |
| 1:35-2:00 | Replay all; point at Brier + timeline EVALUATION entries | "The part most agents skip: TailWatch grades itself. 88 journaled predictions, Brier score against the base-rate baseline, alert hit rate, drops it missed. In demo this proves the loop, not performance — live, this becomes a public calibration record." |
| 2:00-2:25 | Wallet panel (+ code: app/live.py briefly) | "Live: paste any public Solana address. Holdings straight from Solana RPC — SPL and Token-2022, finalized, slot recorded. CoinGecko onchain adds pool liquidity, authority and holder risk, then we cross-check mint authority back on-chain. No wallet connect, no keys, it cannot trade." (Only show a real report if the live checklist in README has been done; otherwise show the code path and say verification is pending.) |
| 2:25-2:40 | README / tests terminal | "Zero dependencies, twenty offline tests, runs from the README in thirty seconds, core works on a free CoinGecko Demo key. TailWatch: know if the exit is still there." |

Cuts if over time: shorten 0:20-0:40 first, never the evaluation segment.
