"""Read-only Solana JSON-RPC client.

Scope is deliberately tiny and safe: balance + SPL token accounts for a
PUBLIC address the user types in. There is no signing, no transaction
building, no keypair handling anywhere in this project — the address is
never stored, and nothing here can move funds even if misused.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

# Current documented public endpoint. Public RPC is rate-limited and "not
# for production" per Solana docs, so SOLANA_RPC_URL overrides it in .env.
DEFAULT_RPC = "https://api.mainnet.solana.com"
SPL_TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


class SolanaError(RuntimeError):
    pass


def validate_address(address: str) -> str:
    """Base58-decode and require exactly 32 bytes (a real Solana pubkey)."""
    if not isinstance(address, str) or not (32 <= len(address.strip()) <= 44):
        raise SolanaError("address must be a 32-44 character base58 Solana public key")
    address = address.strip()
    n = 0
    for ch in address:
        if ch not in _B58:
            raise SolanaError(f"invalid base58 character: {ch!r}")
        n = n * 58 + _B58.index(ch)
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    raw = b"\x00" * (len(address) - len(address.lstrip("1"))) + raw
    if len(raw) != 32:
        raise SolanaError(f"address decodes to {len(raw)} bytes, expected 32")
    return address


def _urllib_transport(method, url, headers, body, timeout):
    req = urllib.request.Request(url, method=method, headers=headers,
                                 data=body.encode() if body else None)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")
    except (urllib.error.URLError, TimeoutError) as e:
        raise SolanaError(f"network error calling Solana RPC: {e}") from e


class SolanaRPC:
    def __init__(self, url=None, timeout=15, transport=None):
        self.url = url or os.getenv("SOLANA_RPC_URL", DEFAULT_RPC)
        self.timeout = timeout
        self.transport = transport or _urllib_transport
        self._id = 0

    def call(self, method: str, params: list | None = None):
        if method not in ("getHealth", "getSlot", "getBalance",
                          "getTokenAccountsByOwner", "getAccountInfo",
                          "getTokenSupply", "getMultipleAccounts"):
            raise SolanaError(f"method {method!r} is not on the read-only allowlist")
        self._id += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self._id,
                           "method": method, "params": params or []})
        status, text = self.transport("POST", self.url,
                                      {"Content-Type": "application/json"},
                                      body, self.timeout)
        if status != 200:
            raise SolanaError(f"Solana RPC HTTP {status}: {text[:200]}")
        payload = json.loads(text)
        if "error" in payload:
            raise SolanaError(f"Solana RPC error: {payload['error']}")
        return payload.get("result")

    def wallet_snapshot(self, address: str) -> dict:
        """SOL balance + non-zero SPL / Token-2022 holdings for a public address."""
        address = validate_address(address)
        balance = self.call("getBalance", [address, {"commitment": "finalized"}]) or {}
        lamports = balance.get("value", 0)
        slot = (balance.get("context") or {}).get("slot")  # provenance: audit this read
        holdings = []
        for program, label in ((SPL_TOKEN_PROGRAM, "spl"), (TOKEN_2022_PROGRAM, "token-2022")):
            result = self.call("getTokenAccountsByOwner", [
                address, {"programId": program},
                {"encoding": "jsonParsed", "commitment": "finalized"}]) or {}
            slot = slot or (result.get("context") or {}).get("slot")
            for item in result.get("value", []):
                info = (item.get("account", {}).get("data", {})
                        .get("parsed", {}).get("info", {}))
                amount = info.get("tokenAmount", {})
                if amount.get("uiAmount"):
                    holdings.append({"mint": info.get("mint"),
                                     "ui_amount": amount["uiAmount"],
                                     "decimals": amount.get("decimals"),
                                     "program": label})
        return {"address": address, "sol": lamports / 1_000_000_000, "slot": slot,
                "commitment": "finalized",
                "token_accounts": sorted(holdings, key=lambda h: -h["ui_amount"]),
                "read_only": True,
                "note": "public on-chain data; address not stored, nothing signed"}


    def mint_info(self, mint: str) -> dict:
        """Cross-check a mint directly on-chain (getAccountInfo, jsonParsed).

        CoinGecko reports mint/freeze authority too; TailWatch shows both and
        surfaces any disagreement instead of trusting either source blindly.
        """
        mint = validate_address(mint)
        result = self.call("getAccountInfo", [mint, {
            "encoding": "jsonParsed", "commitment": "finalized"}]) or {}
        info = ((result.get("value") or {}).get("data", {})
                .get("parsed", {}).get("info", {}))
        return {"mint": mint, "slot": (result.get("context") or {}).get("slot"),
                "decimals": info.get("decimals"), "supply": info.get("supply"),
                "mint_authority": info.get("mintAuthority"),
                "freeze_authority": info.get("freezeAuthority"),
                "exists": result.get("value") is not None}
