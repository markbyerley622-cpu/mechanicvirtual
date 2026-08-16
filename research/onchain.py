"""On-chain verification of Virtuals bonding-curve + graduation params via public RPC.

Reads live FPair reserves for agents still on the curve, and probes the Bonding
factory for its graduation threshold / launch fee. Everything is eth_call on
public endpoints - read only.
"""
import json, os, sys, urllib.request, csv
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache", "raw")
os.makedirs(CACHE, exist_ok=True)

RPCS = {"BASE": ["https://base-rpc.publicnode.com", "https://1rpc.io/base", "https://mainnet.base.org"]}
UA = "virtuals-launch-research/1.0"
# keccak256 4-byte selectors (precomputed)
SEL = {
    "getReserves()": "0x0902f1ac",
    "gradThreshold()": "0xe9e2fd23",
    "assetToken()": "0x1ac3ddeb",
    "fee()": "0xddca3f43",
    "tokenA()": "0x0fc63d10",
    "tokenB()": "0x5f64b55b",
    "kLast()": "0x7464fc3d",
    "totalSupply()": "0x18160ddd",
    "decimals()": "0x313ce567",
    "symbol()": "0x95d89b41",
}

_id = [0]


def rpc(urls, method, params):
    """Try each RPC in turn; return first successful JSON-RPC response."""
    if isinstance(urls, str):
        urls = [urls]
    last = {"error": "no endpoints"}
    for url in urls:
        _id[0] += 1
        body = json.dumps({"jsonrpc": "2.0", "id": _id[0], "method": method, "params": params}).encode()
        req = urllib.request.Request(
            url, data=body,
            headers={"content-type": "application/json", "accept": "application/json", "user-agent": UA},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                out = json.loads(r.read().decode())
            if "result" in out:
                return out
            last = out
        except Exception as exc:
            last = {"error": f"{url}: {exc}"}
    return last


def call(url, to, selector):
    out = rpc(url, "eth_call", [{"to": to, "data": selector}, "latest"])
    return out.get("result")


def words(hexstr):
    if not hexstr or not hexstr.startswith("0x"):
        return []
    h = hexstr[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h) - 63, 64)]


def main():
    results = {"checked_at": datetime.now(timezone.utc).isoformat(), "pairs": [], "notes": []}
    url = RPCS["BASE"]

    # 1. live bonding pairs (agents still on the curve) - reserves tell us the curve state
    path = os.path.join(ROOT, "data", "virtuals", "launches.csv")
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    # Prefer agents STILL on the curve - their reserves are live curve state.
    live = [r for r in rows if r["chain"] == "BASE" and r["pre_token_pair"] and r["status"] == "UNDERGRAD"]
    grad = [r for r in rows if r["chain"] == "BASE" and r["pre_token_pair"] and r["status"] == "AVAILABLE"]
    cands = live[:20] + grad[:10]
    for r in cands:
        pair = r["pre_token_pair"]
        res = call(url, pair, SEL["getReserves()"])
        ta = call(url, pair, SEL["tokenA()"])
        tb = call(url, pair, SEL["tokenB()"])
        w = words(res)
        entry = {
            "project": r["project"], "symbol": r["symbol"], "virtual_id": r["virtual_id"],
            "status": r["status"], "factory": r["factory"], "pair": pair,
            "app_url": r["app_url"],
            "reserve0_raw": w[0] if len(w) > 0 else None,
            "reserve1_raw": w[1] if len(w) > 1 else None,
            "tokenA": "0x" + ta[-40:] if ta and len(ta) >= 42 else None,
            "tokenB": "0x" + tb[-40:] if tb and len(tb) >= 42 else None,
        }
        if entry["reserve0_raw"] is not None:
            entry["reserve_token"] = entry["reserve0_raw"] / 1e18
            entry["reserve_virtual"] = entry["reserve1_raw"] / 1e18
            if entry["reserve_token"]:
                entry["implied_price_virtual"] = entry["reserve_virtual"] / entry["reserve_token"]
                entry["implied_k"] = entry["reserve_token"] * entry["reserve_virtual"]
        results["pairs"].append(entry)
        print(json.dumps(entry, indent=1))

    with open(os.path.join(CACHE, "onchain_pairs.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2)
    print(f"\nwrote {os.path.join(CACHE,'onchain_pairs.json')}  pairs={len(results['pairs'])}")


if __name__ == "__main__":
    main()
