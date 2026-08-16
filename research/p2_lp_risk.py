"""Quantify LP lock risk across the whole graduated sample.

For every graduated agent with a veToken:
  matureAt, whether it has already passed, and whether the LP is still in the lock.
Also resolves the single `owner()` that can call removeLpLiquidity, and the
agentNft AccessControl contract that gates setMatureAt.
"""
import csv, json, os
from collections import Counter
from datetime import datetime, timezone
from keccak import selector
from p2_rpc import call, words, get_code, balance_of, total_supply

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
CACHE = os.path.join(ROOT, "cache", "raw")
VUSD = 0.559582

S = {n: selector(n) for n in ("matureAt()", "founder()", "owner()", "assetToken()",
                              "agentNft()", "initialLock()")}


def u(chain, a, sig):
    w = words(call(chain, a, S[sig]))
    return w[0] if w else None


def ad(chain, a, sig):
    r = call(chain, a, S[sig])
    return "0x" + r[-40:] if r and len(r) >= 42 else None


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
    grads = [r for r in rows if r["status"] == "AVAILABLE"
             and r["chain"] in ("BASE", "ROBINHOOD")
             and r["lp_address"] and r["lp_address"] != r["token_address"]]

    now = datetime.now(timezone.utc).timestamp()
    out, owners, nfts = [], Counter(), Counter()

    for r in grads:
        dd = detail(r["virtual_id"])
        ve = dd.get("veTokenAddress")
        ch = r["chain"]
        rec = {
            "virtual_id": r["virtual_id"], "project": r["project"], "symbol": r["symbol"],
            "app_url": r["app_url"], "chain": ch, "factory": r["factory"],
            "lp": r["lp_address"], "ve_token": ve,
            "liquidity_usd": float(r["liquidity_usd"]) if r["liquidity_usd"] else None,
            "has_ve_token": bool(ve),
        }
        if ve:
            m = u(ch, ve, "matureAt()")
            held = balance_of(ch, r["lp_address"], ve)
            lps = total_supply(ch, r["lp_address"])
            o = ad(ch, ve, "owner()")
            n = ad(ch, ve, "agentNft()")
            asset = ad(ch, ve, "assetToken()")
            if o:
                owners[o] += 1
            if n:
                nfts[n] += 1
            rec.update({
                "mature_at_unix": m,
                "mature_at_iso": datetime.fromtimestamp(m, tz=timezone.utc).isoformat() if m else None,
                "already_matured": (m is not None and m <= now),
                "years_to_maturity": round((m - now) / 31557600, 2) if m else None,
                "lp_total_supply": lps,
                "lp_held_by_ve": held,
                "pct_lp_in_lock": round(held / lps * 100, 3) if (held and lps) else (0.0 if lps else None),
                "ve_owner": o, "agent_nft": n,
                "asset_token_is_lp": (asset or "").lower() == (r["lp_address"] or "").lower(),
                "founder": ad(ch, ve, "founder()"),
            })
        out.append(rec)
        print(f"{r['symbol'][:12]:12s} {ch:9s} ve={'Y' if ve else 'N'} "
              f"mature={str(rec.get('mature_at_iso'))[:10]:>10s} "
              f"matured={str(rec.get('already_matured')):>5s} "
              f"inLock={str(rec.get('pct_lp_in_lock')):>8s}% liq=${rec['liquidity_usd'] or 0:,.0f}")

    withve = [r for r in out if r.get("has_ve_token") and r.get("mature_at_unix")]
    matured = [r for r in withve if r["already_matured"]]
    drained = [r for r in withve if (r.get("pct_lp_in_lock") is not None
                                     and r["pct_lp_in_lock"] < 50)]
    matured_drained = [r for r in matured if (r.get("pct_lp_in_lock") or 0) < 50]

    summary = {
        "graduated_checked": len(out),
        "without_ve_token": sum(1 for r in out if not r["has_ve_token"]),
        "with_ve_and_matureAt": len(withve),
        "already_matured": len(matured),
        "pct_already_matured": round(len(matured) / len(withve) * 100, 1) if withve else None,
        "lp_left_the_lock_lt50pct": len(drained),
        "matured_and_drained": len(matured_drained),
        "liquidity_usd_in_matured_agents": round(sum(r["liquidity_usd"] or 0 for r in matured), 2),
        "liquidity_usd_total_sample": round(sum(r["liquidity_usd"] or 0 for r in out), 2),
        "distinct_ve_owners": owners.most_common(6),
        "distinct_agent_nfts": nfts.most_common(6),
        "matured_agents": [{"symbol": r["symbol"], "app_url": r["app_url"],
                            "mature_at": r["mature_at_iso"], "pct_lp_in_lock": r["pct_lp_in_lock"],
                            "liquidity_usd": r["liquidity_usd"]} for r in matured],
        "drained_agents": [{"symbol": r["symbol"], "app_url": r["app_url"],
                            "mature_at": r["mature_at_iso"], "pct_lp_in_lock": r["pct_lp_in_lock"],
                            "liquidity_usd": r["liquidity_usd"]} for r in drained],
    }
    print("\n" + json.dumps(summary, indent=2)[:3500])
    json.dump({"checked_at": datetime.now(timezone.utc).isoformat(),
               "agents": out, "summary": summary},
              open(os.path.join(OUT, "lp_risk.json"), "w", encoding="utf-8"), indent=2)
    print("\nwrote analysis/lp_risk.json")


if __name__ == "__main__":
    main()
