"""Live wallet report: Solana RPC holdings x CoinGecko onchain risk.

One auditable flow, no trading:
  public address -> RPC holdings (SPL + Token-2022, finalized, slot recorded)
  -> CoinGecko batch token data (liquidity/volume/price)
  -> deterministic risk flags per mint, top-N enriched with token info
  -> mint/freeze authority cross-checked back on-chain via getAccountInfo

Every figure carries provenance (endpoint + slot / fetch time). Mints with
no CoinGecko market data are reported as "no market data", never silently
dropped — in the long tail, absence of data is itself a risk signal.

NOT live-verified in this workspace (no API key was available at build
time); unit-tested end to end with fake clients. See README live checklist.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .coingecko import PlanUnavailable

ATTRIBUTION = "Market data by CoinGecko (https://www.coingecko.com)"
MAX_MINTS = 60      # cap dust/spam airdrops; batch endpoints stay 1-2 calls
ENRICH_TOP_N = 8    # token/info only for the biggest positions


def _num(v):
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def risk_flags(asset: dict) -> list[str]:
    flags = []
    liq, vol = asset.get("liquidity_usd"), asset.get("volume_24h_usd")
    if liq is None:
        flags.append("no CoinGecko pool liquidity found")
    elif liq < 25_000:
        flags.append(f"thin exit: total pool liquidity ${liq:,.0f}")
    elif liq < 150_000:
        flags.append(f"shallow pool liquidity ${liq:,.0f}")
    if liq and vol is not None:
        ratio = vol / liq
        if ratio > 2:
            flags.append(f"24h volume {ratio:.1f}x liquidity — wash/spike pattern")
        elif ratio < 0.02:
            flags.append("near-zero trading — possibly dead pool")
    info = asset.get("info") or {}
    if info.get("mint_authority"):
        flags.append("mint authority still live (supply can inflate)")
    if info.get("freeze_authority"):
        flags.append("freeze authority still live (transfers can be frozen)")
    if str(info.get("is_honeypot", "")).lower() in ("yes", "true"):
        flags.append("flagged honeypot")
    elif str(info.get("is_honeypot", "")).lower() == "unknown":
        flags.append("honeypot status unknown")
    top10 = _num((info.get("holders") or {}).get("distribution_percentage", {})
                 .get("top_10")) if isinstance(info.get("holders"), dict) else None
    if top10 and top10 > 50:
        flags.append(f"top 10 holders control {top10:.0f}%")
    if asset.get("value_usd") and liq and asset["value_usd"] > liq * 0.05:
        flags.append(f"your position is {asset['value_usd']/liq:.0%} of pool liquidity "
                     "— exiting moves the price")
    return flags


def wallet_report(address: str, rpc, cg) -> dict:
    wallet = rpc.wallet_snapshot(address)
    holdings = wallet["token_accounts"][:MAX_MINTS]
    mints = [h["mint"] for h in holdings if h.get("mint")]
    market: dict[str, dict] = {}
    provenance = [{"source": "Solana JSON-RPC getBalance + getTokenAccountsByOwner "
                             "(SPL Token, Token-2022)", "slot": wallet.get("slot"),
                   "commitment": "finalized"}]
    degraded = []
    if mints:
        try:
            data = cg.tokens_multi(mints)
            provenance.append({"source": "CoinGecko GET /onchain/networks/solana/tokens/multi/{addresses}",
                               "fetched_at": datetime.now(timezone.utc).isoformat()})
            for item in (data.get("data") or []) if isinstance(data, dict) else []:
                a = item.get("attributes", {})
                vol = a.get("volume_usd") if isinstance(a.get("volume_usd"), dict) else {}
                market[a.get("address")] = {
                    "symbol": a.get("symbol"), "name": a.get("name"),
                    "price_usd": _num(a.get("price_usd")),
                    "liquidity_usd": _num(a.get("total_reserve_in_usd")),
                    "volume_24h_usd": _num(vol.get("h24")),
                    "fdv_usd": _num(a.get("fdv_usd")),
                    "market_cap_usd": _num(a.get("market_cap_usd"))}
        except PlanUnavailable as e:
            degraded.append(str(e))
    assets = []
    for h in holdings:
        m = market.get(h["mint"], {})
        value = (h["ui_amount"] * m["price_usd"]) if m.get("price_usd") else None
        assets.append({"mint": h["mint"], "ui_amount": h["ui_amount"],
                       "program": h["program"], "value_usd": value,
                       "has_market_data": bool(m), **m})
    assets.sort(key=lambda a: -(a["value_usd"] or 0))
    for asset in assets[:ENRICH_TOP_N]:
        if not asset["has_market_data"]:
            continue
        try:
            info = cg.token_info(asset["mint"])
            attrs = ((info or {}).get("data") or {}).get("attributes", {})
            asset["info"] = {k: attrs.get(k) for k in
                             ("gt_score", "gt_verified", "mint_authority",
                              "freeze_authority", "is_honeypot", "holders",
                              "coingecko_coin_id")}
        except PlanUnavailable as e:
            degraded.append(str(e))
        onchain = rpc.mint_info(asset["mint"])   # trust, but verify
        asset["onchain_mint"] = onchain
        cg_info = asset.get("info") or {}
        asset["authority_agrees"] = (
            bool(cg_info.get("mint_authority")) == bool(onchain["mint_authority"])
            and bool(cg_info.get("freeze_authority")) == bool(onchain["freeze_authority"])
        ) if cg_info else None
    for asset in assets:
        asset["flags"] = risk_flags(asset)
    return {"address": wallet["address"], "sol": wallet["sol"],
            "slot": wallet.get("slot"), "assets": assets,
            "truncated": len(wallet["token_accounts"]) > MAX_MINTS,
            "provenance": provenance, "degraded": degraded,
            "attribution": ATTRIBUTION, "read_only": True}
