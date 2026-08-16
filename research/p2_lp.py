"""Q1 + section 4: graduated LP forensics — who actually holds and controls the LP.

Two techniques, because Base has no free indexer:
  * ROBINHOOD chain: Blockscout `/tokens/{lp}/holders` returns labelled holders.
  * BASE: RPC-only. We test balanceOf(LP, candidate) against a candidate set
    built from the agent's own API fields plus every locker discovered on
    Robinhood — Virtuals deploys the same contracts on both chains.
"""
import csv, json, os, time, urllib.request
from collections import Counter
from datetime import datetime, timezone
from p2_rpc import call, words, balance_of, total_supply, get_code, SEL, addr_arg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
CACHE = os.path.join(ROOT, "cache", "raw")
H = {"accept": "application/json", "user-agent": "virtuals-launch-research/2.0"}

RH_BS = "https://robinhoodchain.blockscout.com/api/v2"
DEAD = ["0x000000000000000000000000000000000000dEaD",
        "0x0000000000000000000000000000000000000000"]
VIRTUAL_BASE = "0x0b3e328455c4059EEb9e3f84b5543f74E24e7E1b"
VIRTUAL_RH = "0xc6911796042b15d7fa4f6cde69e245ddcd3d9c31"


def http(url, key):
    path = os.path.join(CACHE, key + ".json")
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    try:
        req = urllib.request.Request(url, headers=H)
        with urllib.request.urlopen(req, timeout=40) as r:
            body = json.loads(r.read().decode())
    except Exception as exc:
        return {"_error": str(exc)}
    time.sleep(0.4)
    json.dump(body, open(path, "w", encoding="utf-8"), indent=1)
    return body


def rh_holders(lp):
    d = http(f"{RH_BS}/tokens/{lp}/holders", f"rh_holders_{lp.lower()}")
    out = []
    for it in (d.get("items") or []):
        a = it.get("address") or {}
        out.append({
            "holder": a.get("hash"),
            "name": a.get("name"),
            "is_contract": a.get("is_contract"),
            "is_verified": a.get("is_verified"),
            "balance": float(it.get("value", 0)) / 1e18,
        })
    return out, d.get("_error")


def main():
    rows = list(csv.DictReader(open(os.path.join(DATA, "launches.csv"),
                                    newline="", encoding="utf-8")))
    grads = [r for r in rows if r["status"] == "AVAILABLE" and r["lp_address"]
             and r["lp_address"] != r["token_address"]]

    rh = [r for r in grads if r["chain"] == "ROBINHOOD"][:14]
    base = [r for r in grads if r["chain"] == "BASE"][:16]

    result = {"checked_at": datetime.now(timezone.utc).isoformat(),
              "robinhood": [], "base": [], "locker_candidates": {}}

    # ---------------- ROBINHOOD: enumerate real holders -------------------
    locker_hits = Counter()
    locker_names = {}
    for r in rh:
        lp = r["lp_address"]
        holders, err = rh_holders(lp)
        ts = total_supply("ROBINHOOD", lp)
        tok = balance_of("ROBINHOOD", r["token_address"], lp) if r["token_address"] else None
        quote = balance_of("ROBINHOOD", VIRTUAL_RH, lp)
        top = sorted(holders, key=lambda h: -h["balance"])[:4]
        for h in top:
            if h["holder"] and h["balance"] > 0:
                locker_hits[h["holder"]] += 1
                if h.get("name"):
                    locker_names[h["holder"]] = h["name"]
        rec = {
            "project": r["project"], "symbol": r["symbol"], "app_url": r["app_url"],
            "lp": lp, "lp_total_supply": ts,
            "pool_agent_tokens": tok, "pool_virtual": quote,
            "liquidity_usd_api": r["liquidity_usd"],
            "holders": top, "error": err,
        }
        if ts and top:
            rec["top_holder_pct_of_lp"] = round(top[0]["balance"] / ts * 100, 3)
            rec["top_holder"] = top[0]["holder"]
            rec["top_holder_name"] = top[0].get("name")
        result["robinhood"].append(rec)
        print(f"RH  {r['symbol'][:12]:12s} lpSupply={ts}  top={rec.get('top_holder')} "
              f"({rec.get('top_holder_name')}) {rec.get('top_holder_pct_of_lp')}%")

    result["locker_candidates"] = {
        a: {"seen_as_top_holder": n, "name": locker_names.get(a)}
        for a, n in locker_hits.most_common(20)}

    # ---------------- BASE: probe candidates by balanceOf -----------------
    cands = [a for a, _ in locker_hits.most_common(12)] + DEAD
    print(f"\nprobing {len(cands)} candidate holders on Base...\n")
    for r in base:
        lp = r["lp_address"]
        ts = total_supply("BASE", lp)
        tok = balance_of("BASE", r["token_address"], lp) if r["token_address"] else None
        quote = balance_of("BASE", VIRTUAL_BASE, lp)
        found = []
        if ts:
            extra = [x for x in (r.get("creator_wallet"), r.get("unlocker_address")) if x]
            for c in cands + extra:
                b = balance_of("BASE", lp, c)
                if b and b > 0:
                    found.append({"holder": c, "balance": b,
                                  "pct_of_lp": round(b / ts * 100, 3),
                                  "name": locker_names.get(c),
                                  "is_contract": (get_code("BASE", c) or "0x") != "0x"})
        found.sort(key=lambda x: -x["balance"])
        accounted = sum(f["balance"] for f in found)
        rec = {
            "project": r["project"], "symbol": r["symbol"], "app_url": r["app_url"],
            "lp": lp, "lp_total_supply": ts,
            "pool_agent_tokens": tok, "pool_virtual": quote,
            "liquidity_usd_api": r["liquidity_usd"],
            "identified_holders": found,
            "pct_of_lp_identified": round(accounted / ts * 100, 3) if ts else None,
        }
        result["base"].append(rec)
        print(f"BASE {r['symbol'][:12]:12s} lpSupply={ts}  identified={rec['pct_of_lp_identified']}%  "
              f"top={found[0]['holder'] if found else None}")

    json.dump(result, open(os.path.join(OUT, "lp_forensics.json"), "w", encoding="utf-8"), indent=2)
    print("\n=== LOCKER CANDIDATES (top LP holders on Robinhood) ===")
    print(json.dumps(result["locker_candidates"], indent=2))
    print("\nwrote analysis/lp_forensics.json")


if __name__ == "__main__":
    main()
