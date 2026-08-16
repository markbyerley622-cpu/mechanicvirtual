"""Base LP custody: use each agent's own stakingAddress / veTokenAddress from the
API, then verify on-chain that it holds the LP. Confirms whether the Robinhood
pattern ('Staked <Agent>' contract holds 100% of LP) also holds on Base."""
import csv, glob, json, os
from datetime import datetime, timezone
from p2_rpc import balance_of, total_supply, get_code, call, words, SEL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
CACHE = os.path.join(ROOT, "cache", "raw")
OUT = os.path.join(ROOT, "analysis")
VIRTUAL_BASE = "0x0b3e328455c4059EEb9e3f84b5543f74E24e7E1b"
DEAD = "0x000000000000000000000000000000000000dEaD"


def detail(vid):
    p = os.path.join(CACHE, f"v_{vid}.json")
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8")).get("data") or {}
        except json.JSONDecodeError:
            return {}
    return {}


def main():
    rows = list(csv.DictReader(open(os.path.join(DATA, "launches.csv"),
                                    newline="", encoding="utf-8")))
    grads = [r for r in rows if r["status"] == "AVAILABLE" and r["chain"] == "BASE"
             and r["lp_address"] and r["lp_address"] != r["token_address"]]

    out = {"checked_at": datetime.now(timezone.utc).isoformat(), "samples": [],
           "field_coverage": {}, "summary": {}}
    have_staking = 0
    fully_staked = 0
    checked = 0

    for r in grads[:26]:
        d = detail(r["virtual_id"])
        lp = r["lp_address"]
        ts = total_supply("BASE", lp)
        if not ts:
            continue
        checked += 1
        cands = {}
        for f in ("stakingAddress", "agentStakingContract", "veTokenAddress",
                  "daoAddress", "tbaAddress", "walletAddress", "taxRecipient"):
            v = d.get(f)
            if v and isinstance(v, str) and v.startswith("0x"):
                cands[f] = v
        cands["burn_dead"] = DEAD
        if r.get("unlocker_address"):
            cands["unlocker"] = r["unlocker_address"]

        holders = []
        for label, a in cands.items():
            b = balance_of("BASE", lp, a)
            if b and b > 0:
                holders.append({"field": label, "address": a, "lp_balance": b,
                                "pct_of_lp": round(b / ts * 100, 4),
                                "is_contract": (get_code("BASE", a) or "0x") != "0x"})
        holders.sort(key=lambda x: -x["lp_balance"])
        if any(c in cands for c in ("stakingAddress", "agentStakingContract")):
            have_staking += 1
        pct = round(sum(h["lp_balance"] for h in holders) / ts * 100, 3)
        if pct >= 99.0:
            fully_staked += 1

        rec = {
            "project": r["project"], "symbol": r["symbol"], "app_url": r["app_url"],
            "lp": lp, "lp_total_supply": ts,
            "pool_virtual": balance_of("BASE", VIRTUAL_BASE, lp),
            "pool_agent_tokens": balance_of("BASE", r["token_address"], lp) if r["token_address"] else None,
            "api_fields_present": list(cands.keys()),
            "holders_found": holders,
            "pct_of_lp_identified": pct,
        }
        out["samples"].append(rec)
        top = holders[0] if holders else None
        print(f"{r['symbol'][:12]:12s} lpSupply={ts:>16,.2f} identified={pct:>7.2f}%  "
              f"{(top['field'] + ' ' + top['address']) if top else 'NONE'}")

    out["summary"] = {
        "checked": checked,
        "with_staking_field": have_staking,
        "lp_fully_accounted_by_staking": fully_staked,
    }
    print("\n" + json.dumps(out["summary"], indent=2))
    json.dump(out, open(os.path.join(OUT, "lp_base.json"), "w", encoding="utf-8"), indent=2)
    print("wrote analysis/lp_base.json")


if __name__ == "__main__":
    main()
