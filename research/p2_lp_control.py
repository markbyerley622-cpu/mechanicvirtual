"""Q1 definitive: who controls graduated LP, and when can it leave?

Reads the AgentVeToken implementation source, then queries live `matureAt`,
`founder`, `owner`, `canStake` on real agents on both chains.
"""
import csv, json, os, re, urllib.request
from datetime import datetime, timezone
from keccak import selector
from p2_rpc import call, words, get_code, balance_of, total_supply

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
CACHE = os.path.join(ROOT, "cache", "raw")
H = {"accept": "application/json", "user-agent": "virtuals-launch-research/2.0"}
RH_BS = "https://robinhoodchain.blockscout.com/api/v2"

SEL = {n: selector(n) for n in (
    "matureAt()", "founder()", "owner()", "canStake()", "initialLock()",
    "assetToken()", "agentNft()", "totalSupply()", "name()")}


def u256(chain, addr, sig):
    w = words(call(chain, addr, SEL[sig]))
    return w[0] if w else None


def addr_ret(chain, a, sig):
    r = call(chain, a, SEL[sig])
    return "0x" + r[-40:] if r and len(r) >= 42 else None


def detail(vid):
    p = os.path.join(CACHE, f"v_{vid}.json")
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8")).get("data") or {}
        except json.JSONDecodeError:
            return {}
    return {}


def impl_of(code):
    m = re.search(r"363d3d373d3d3d363d73([0-9a-f]{40})5af43d", code or "", re.I)
    return "0x" + m.group(1) if m else None


def fetch_src(addr):
    try:
        req = urllib.request.Request(f"{RH_BS}/smart-contracts/{addr}", headers=H)
        return json.loads(urllib.request.urlopen(req, timeout=45).read().decode())
    except Exception as exc:
        return {"_error": str(exc)}


def main():
    res = {"checked_at": datetime.now(timezone.utc).isoformat(), "agents": []}

    # ---- 1. the implementation contract + the functions that matter --------
    d = fetch_src("0xd851e9f4c40c7df6a2ce16065a4ecbc86c7321e7")
    src = d.get("source_code") or ""
    res["implementation"] = {
        "address": "0xd851e9f4c40c7df6a2ce16065a4ecbc86c7321e7",
        "name": d.get("name"), "verified": d.get("is_verified"),
        "source_chars": len(src),
    }
    for fn in ("withdraw", "removeLpLiquidity", "setMatureAt", "stake", "transfer"):
        m = re.search(r"function\s+" + fn + r"\s*\(", src)
        if m:
            body = src[m.start():m.start() + 900]
            depth, end = 0, None
            for i, ch in enumerate(body):
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            res["implementation"][fn] = re.sub(r"\s+", " ", body[:end or 500]).strip()
            print(f"\n--- {fn} ---\n{res['implementation'][fn][:700]}")

    # ---- 2. live values across real agents ---------------------------------
    rows = list(csv.DictReader(open(os.path.join(DATA, "launches.csv"),
                                    newline="", encoding="utf-8")))
    grads = [r for r in rows if r["status"] == "AVAILABLE" and r["lp_address"]
             and r["lp_address"] != r["token_address"]]
    print("\n" + "=" * 100)
    print(f"{'agent':13s} {'chain':10s} {'veToken':44s} {'matureAt':>12s} {'lock yrs':>9s} {'LP held':>14s}")
    print("=" * 100)

    now = datetime.now(timezone.utc).timestamp()
    for r in grads[:34]:
        ch = r["chain"]
        if ch not in ("BASE", "ROBINHOOD"):
            continue
        dd = detail(r["virtual_id"])
        ve = dd.get("veTokenAddress")
        if not ve:
            continue
        lp = r["lp_address"]
        mature = u256(ch, ve, "matureAt()")
        held = balance_of(ch, lp, ve)
        lps = total_supply(ch, lp)
        rec = {
            "project": r["project"], "symbol": r["symbol"], "app_url": r["app_url"],
            "chain": ch, "ve_token": ve, "lp": lp,
            "lp_total_supply": lps, "lp_held_by_ve": held,
            "pct_of_lp": round(held / lps * 100, 3) if (held and lps) else None,
            "mature_at_unix": mature,
            "mature_at_iso": (datetime.fromtimestamp(mature, tz=timezone.utc).isoformat()
                              if mature else None),
            "lock_years_from_now": round((mature - now) / 31557600, 2) if mature else None,
            "founder": addr_ret(ch, ve, "founder()"),
            "owner": addr_ret(ch, ve, "owner()"),
            "agent_nft": addr_ret(ch, ve, "agentNft()"),
            "can_stake": u256(ch, ve, "canStake()"),
            "initial_lock": u256(ch, ve, "initialLock()"),
            "launched_at": r["launched_at"],
        }
        res["agents"].append(rec)
        print(f"{r['symbol'][:12]:13s} {ch:10s} {ve:44s} "
              f"{str(rec['mature_at_iso'])[:10]:>12s} {str(rec['lock_years_from_now']):>9s} "
              f"{str(rec['pct_of_lp']):>13s}%")

    yrs = [a["lock_years_from_now"] for a in res["agents"] if a["lock_years_from_now"] is not None]
    res["summary"] = {
        "agents_checked": len(res["agents"]),
        "with_mature_at": len(yrs),
        "min_lock_years_remaining": min(yrs) if yrs else None,
        "max_lock_years_remaining": max(yrs) if yrs else None,
        "distinct_founders": len({a["founder"] for a in res["agents"] if a["founder"]}),
        "distinct_owners": len({a["owner"] for a in res["agents"] if a["owner"]}),
        "distinct_agent_nfts": sorted({a["agent_nft"] for a in res["agents"] if a["agent_nft"]}),
    }
    print("\n" + json.dumps(res["summary"], indent=2))
    json.dump(res, open(os.path.join(OUT, "lp_control.json"), "w", encoding="utf-8"), indent=2)
    print("wrote analysis/lp_control.json")


if __name__ == "__main__":
    main()
