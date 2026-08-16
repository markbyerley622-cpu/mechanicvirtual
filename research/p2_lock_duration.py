"""Actual LP lock duration = matureAt - lpCreatedAt, per agent.

Tests the platform's "LP locked for 10 years" claim against contract state.
"""
import csv, json, os
from collections import Counter
from datetime import datetime, timezone
from p2_rpc import balance_of, total_supply

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "analysis")
CACHE = os.path.join(ROOT, "cache", "raw")


def parse(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def detail(vid):
    p = os.path.join(CACHE, f"v_{vid}.json")
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8")).get("data") or {}
        except json.JSONDecodeError:
            return {}
    return {}


def main():
    risk = json.load(open(os.path.join(OUT, "lp_risk.json"), encoding="utf-8"))
    rows = []
    buckets = Counter()
    for a in risk["agents"]:
        if not a.get("mature_at_unix"):
            continue
        dd = detail(a["virtual_id"])
        lpc = parse(dd.get("lpCreatedAt")) or parse(dd.get("launchedAt"))
        if not lpc:
            continue
        days = (a["mature_at_unix"] - lpc.timestamp()) / 86400.0
        yrs = days / 365.25
        if days <= 1: b = "0 - no lock (matureAt == graduation)"
        elif days <= 40: b = "<= 40 days"
        elif days <= 200: b = "41-200 days"
        elif days <= 400: b = "~1 year"
        elif yrs <= 5.5: b = "2-5 years"
        else: b = "~10 years"
        buckets[b] += 1
        rows.append({
            "symbol": a["symbol"], "project": a["project"], "app_url": a["app_url"],
            "chain": a["chain"], "factory": a["factory"],
            "lp_created_at": lpc.isoformat(), "mature_at": a["mature_at_iso"],
            "lock_days": round(days, 2), "lock_years": round(yrs, 3),
            "liquidity_usd": a["liquidity_usd"],
            "pct_lp_in_lock": a.get("pct_lp_in_lock"),
            "already_matured": a.get("already_matured"),
        })

    rows.sort(key=lambda r: r["lock_days"])
    nolock = [r for r in rows if r["lock_days"] <= 1]
    tenyr = [r for r in rows if r["lock_years"] > 5.5]
    liq_nolock = sum(r["liquidity_usd"] or 0 for r in nolock)
    liq_all = sum(r["liquidity_usd"] or 0 for r in rows)

    summary = {
        "agents_with_both_timestamps": len(rows),
        "lock_duration_buckets": buckets.most_common(),
        "zero_lock_count": len(nolock),
        "zero_lock_pct": round(len(nolock) / len(rows) * 100, 1) if rows else None,
        "ten_year_lock_count": len(tenyr),
        "ten_year_lock_pct": round(len(tenyr) / len(rows) * 100, 1) if rows else None,
        "liquidity_usd_with_zero_lock": round(liq_nolock, 2),
        "liquidity_usd_total": round(liq_all, 2),
        "pct_liquidity_with_zero_lock": round(liq_nolock / liq_all * 100, 1) if liq_all else None,
        "median_lock_years": None,
    }
    ys = sorted(r["lock_years"] for r in rows)
    if ys:
        summary["median_lock_years"] = round(ys[len(ys) // 2], 3)

    print(json.dumps(summary, indent=2))
    print("\n=== shortest locks ===")
    for r in rows[:14]:
        print(f"  {r['symbol'][:11]:11s} {r['factory'][:14]:14s} lock={r['lock_days']:>9.2f}d "
              f"liq=${r['liquidity_usd'] or 0:>11,.0f} inLock={str(r['pct_lp_in_lock']):>8s}%  {r['app_url']}")
    print("\n=== longest locks ===")
    for r in rows[-6:]:
        print(f"  {r['symbol'][:11]:11s} {r['factory'][:14]:14s} lock={r['lock_years']:>7.2f}y "
              f"liq=${r['liquidity_usd'] or 0:>11,.0f}  {r['app_url']}")

    json.dump({"summary": summary, "agents": rows},
              open(os.path.join(OUT, "lock_duration.json"), "w", encoding="utf-8"), indent=2)
    print("\nwrote analysis/lock_duration.json")


if __name__ == "__main__":
    main()
