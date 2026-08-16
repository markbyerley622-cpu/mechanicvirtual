"""Q3: resolve what `ROBINHOOD` actually is. On-chain, not from articles."""
import json, os, csv
from datetime import datetime, timezone
from p2_rpc import (rpc, call, words, chain_id, get_code, total_supply,
                    balance_of, SEL, RPCS)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "analysis")

VIRTUAL_BASE = "0x0b3e328455c4059EEb9e3f84b5543f74E24e7E1b"


def main():
    res = {"checked_at": datetime.now(timezone.utc).isoformat(), "rpc_tried": RPCS["ROBINHOOD"]}

    # 1. is the endpoint a real chain, and which one?
    res["chain_id"] = chain_id("ROBINHOOD")
    bn = rpc("ROBINHOOD", "eth_blockNumber", []).get("result")
    res["block_number"] = int(bn, 16) if bn else None
    cv = rpc("ROBINHOOD", "web3_clientVersion", []).get("result")
    res["client_version"] = cv

    # 2. do agent tokens labelled ROBINHOOD exist there but NOT on Base?
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "virtuals", "launches.csv"),
                                    newline="", encoding="utf-8")))
    rh = [r for r in rows if r["chain"] == "ROBINHOOD" and r["token_address"]][:8]
    base_rows = [r for r in rows if r["chain"] == "BASE" and r["token_address"]][:3]

    res["token_existence"] = []
    for r in rh:
        code_rh = get_code("ROBINHOOD", r["token_address"])
        code_base = get_code("BASE", r["token_address"])
        res["token_existence"].append({
            "project": r["project"], "symbol": r["symbol"],
            "app_url": r["app_url"], "token": r["token_address"],
            "exists_on_robinhood": bool(code_rh) and code_rh != "0x",
            "exists_on_base": bool(code_base) and code_base != "0x",
            "total_supply_robinhood": total_supply("ROBINHOOD", r["token_address"]),
        })

    # 3. cross-check: do BASE-labelled tokens exist on robinhood? (should be no)
    res["base_tokens_on_robinhood"] = []
    for r in base_rows:
        c = get_code("ROBINHOOD", r["token_address"])
        res["base_tokens_on_robinhood"].append({
            "symbol": r["symbol"], "token": r["token_address"],
            "exists_on_robinhood": bool(c) and c != "0x"})

    # 4. what is the quote asset there? read tokenB() of a robinhood bonding pair
    res["quote_asset"] = []
    for r in [x for x in rows if x["chain"] == "ROBINHOOD" and x["pre_token_pair"]][:5]:
        tb = call("ROBINHOOD", r["pre_token_pair"], SEL["tokenB()"])
        ta = call("ROBINHOOD", r["pre_token_pair"], SEL["tokenA()"])
        resv = words(call("ROBINHOOD", r["pre_token_pair"], SEL["getReserves()"]))
        entry = {
            "symbol": r["symbol"], "app_url": r["app_url"], "pair": r["pre_token_pair"],
            "tokenA": "0x" + ta[-40:] if ta and len(ta) >= 42 else None,
            "tokenB": "0x" + tb[-40:] if tb and len(tb) >= 42 else None,
        }
        if len(resv) >= 2:
            entry["reserve_token"] = resv[0] / 1e18
            entry["reserve_quote"] = resv[1] / 1e18
            entry["k"] = (resv[0] / 1e18) * (resv[1] / 1e18)
            entry["implied_y0"] = entry["k"] / 1e9
        res["quote_asset"].append(entry)

    # 5. is the quote asset the same VIRTUAL address as Base?
    quotes = {e.get("tokenB") for e in res["quote_asset"] if e.get("tokenB")}
    res["quote_addresses_seen"] = sorted(quotes)
    res["quote_matches_base_virtual"] = any(
        q and q.lower() == VIRTUAL_BASE.lower() for q in quotes)
    for q in quotes:
        if q:
            res.setdefault("quote_token_supply", {})[q] = total_supply("ROBINHOOD", q)

    print(json.dumps(res, indent=2)[:4000])
    with open(os.path.join(OUT, "robinhood.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
    print("\nwrote analysis/robinhood.json")


if __name__ == "__main__":
    main()
