"""Test the proposed ACE allocation against what the platform mechanically does.

Proposed:  Team 50% · Airdrop 5% (never distributed) · ACF 25% · Treasury 5%
           = 85% held.  15% for "liquidity and bonding", of which 5% through the
           curve and 10% left in the pool, funded by ~44,000 VIRTUAL (~$22k).
"""
import csv, json, os, statistics as st
from collections import Counter
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
CACHE = os.path.join(ROOT, "cache", "raw")
VUSD = 0.559582

L = list(csv.DictReader(open(os.path.join(DATA, "launches.csv"), newline="", encoding="utf-8")))
V = list(csv.DictReader(open(os.path.join(DATA, "vesting.csv"), newline="", encoding="utf-8")))


def f(r, k):
    v = r.get(k, "")
    if v in ("", None):
        return None
    try:
        return float(v)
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


res = {"generated_at": datetime.now(timezone.utc).isoformat()}

# ── 1. what does 44,000 VIRTUAL through the curve ACTUALLY produce? ──────────
def curve(v_in, x0=1e9, y0=8500.0, fee=0.01):
    k = x0 * y0
    y = y0 + v_in * (1 - fee)
    x = k / y
    return {"pool_tokens": x, "pool_tokens_pct": x / x0 * 100,
            "buyer_tokens_pct": (x0 - x) / x0 * 100,
            "price_v": y / x, "fdv_usd": (y / x) * x0 * VUSD}


c = curve(44_000)
# to LEAVE a target % in the pool, how much VIRTUAL is required?
targets = {}
for pct in (5, 10, 15, 16.8, 25, 50):
    x_target = 1e9 * pct / 100
    y_needed = (1e9 * 8500.0) / x_target
    v_needed = (y_needed - 8500.0) / 0.99
    targets[f"leave_{pct}pct_in_pool"] = {
        "virtual_required": round(v_needed, 2),
        "usd_required": round(v_needed * VUSD, 2),
        "buyer_receives_pct": round(100 - pct, 2),
    }

res["curve_reality"] = {
    "proposed": "bond 5% of supply, leave 10% in the pool, for ~44,000 VIRTUAL",
    "what_44k_virtual_actually_does": {
        "buyer_receives_pct_of_supply": round(c["buyer_tokens_pct"], 2),
        "pool_retains_pct_of_supply": round(c["pool_tokens_pct"], 2),
        "fdv_created_usd": round(c["fdv_usd"], 2),
        "usd_cost": round(44_000 * VUSD, 2),
    },
    "to_leave_a_given_pct_in_the_pool": targets,
    "correction": "the curve does not consume 5% and leave 10%. Buying to graduation "
                  "consumes ~84% of the curve's token side and leaves ~16%. The more you "
                  "bond, the MORE you receive and the LESS remains in the pool.",
}

# ── 2. is 85% allocation even achievable? who has done it? ───────────────────
seen, byproj = set(), {}
for v in V:
    k = (v["virtual_id"], v["bucket"], v["amount_tokens"])
    if k in seen:
        continue
    seen.add(k)
    byproj.setdefault(v["virtual_id"], []).append(v)

alloc = []
for vid, bs in byproj.items():
    r = next((x for x in L if x["virtual_id"] == vid), None)
    if not r:
        continue
    supply = f(r, "total_supply")
    if not supply:
        continue
    total = sum(f(b, "amount_tokens") or 0 for b in bs)
    alloc.append({
        "symbol": r["symbol"], "app_url": r["app_url"], "factory": r["factory"],
        "allocated_pct": round(total / supply * 100, 2),
        "n_buckets": len(bs),
        "liquidity_usd": f(r, "liquidity_usd"),
        "volume_24h": f(r, "volume_24h_usd"),
        "holders": f(r, "holder_count"),
        "top10_pct": f(r, "top10_holder_pct"),
    })
alloc.sort(key=lambda a: -a["allocated_pct"])
high = [a for a in alloc if a["allocated_pct"] >= 70]
res["high_allocation_precedents"] = {
    "n_projects_with_tokenomics": len(alloc),
    "n_allocating_70pct_or_more": len(high),
    "max_allocated_pct": alloc[0]["allocated_pct"] if alloc else None,
    "median_allocated_pct": round(st.median([a["allocated_pct"] for a in alloc]), 2) if alloc else None,
    "examples": high[:14],
    "median_volume_of_high_allocators": round(
        st.median([a["volume_24h"] for a in high if a["volume_24h"] is not None]), 2) if high else None,
    "median_volume_of_all": round(
        st.median([a["volume_24h"] for a in alloc if a["volume_24h"] is not None]), 2) if alloc else None,
}

# ── 3. ACF - is it real, and who uses it? ────────────────────────────────────
acf = Counter()
acf_projects = []
for r in L:
    d = detail(r["virtual_id"])
    li = (d.get("launchInfo") or {}) if isinstance(d.get("launchInfo"), dict) else {}
    val = li.get("needAcf", r.get("needs_acf"))
    if val in (None, ""):
        continue
    acf[str(val)] += 1
    if str(val).lower() in ("true", "1"):
        acf_projects.append({"symbol": r["symbol"], "app_url": r["app_url"],
                             "liquidity_usd": f(r, "liquidity_usd")})
res["acf"] = {
    "field": "launchInfo.needAcf (Automated Capital Formation)",
    "counts": dict(acf),
    "projects_using_it": acf_projects[:12],
    "note": "ACF is a real launch flag. Whether it can hold 25% of supply, and on what "
            "release terms, is NOT exposed by the API - it must be confirmed with Virtuals.",
}

# ── 4. the real 85% precedent: Waveform ──────────────────────────────────────
wave = next((x for x in L if x["virtual_id"] == "37813"), None)
if wave:
    d = detail("37813")
    res["waveform_precedent"] = {
        "app_url": wave["app_url"],
        "why": "the closest real analogue to the proposal: 85% allocated, 25% to Team & VC "
               "released in a SINGLE immediate unlock on 2025-12-18",
        "allocated_pct": 85.0,
        "buckets": [{"name": e.get("name"), "amount": e.get("amount"),
                     "pct": round((e.get("amount") or 0) / 1e9 * 100, 2),
                     "enforced": bool((e.get("project") or {}).get("unlockerAddress"))
                                 and bool(e.get("recipients")),
                     "release": [{"type": x.get("type"), "starts": x.get("startsAt"),
                                  "dur": x.get("duration"), "unit": x.get("durationUnit")}
                                 for x in (e.get("releases") or [])]}
                    for e in (d.get("tokenomics") or [])],
        "today": {
            "liquidity_usd": f(wave, "liquidity_usd"),
            "volume_24h": f(wave, "volume_24h_usd"),
            "turnover": round(f(wave, "volume_24h_usd") / f(wave, "liquidity_usd"), 4)
                        if f(wave, "liquidity_usd") else None,
            "holders": f(wave, "holder_count"),
            "top10_pct": f(wave, "top10_holder_pct"),
            "mcap_usd": round((f(wave, "mcap_in_virtual") or 0) * VUSD, 2),
            "fdv_usd": round((f(wave, "fdv_in_virtual") or 0) * VUSD, 2),
            "price_chg_24h": f(wave, "price_change_24h_pct"),
        },
    }

json.dump(res, open(os.path.join(OUT, "ace_split.json"), "w", encoding="utf-8"), indent=2)

print("=" * 98)
print("1. WHAT 44,000 VIRTUAL THROUGH THE CURVE ACTUALLY DOES")
print("=" * 98)
w = res["curve_reality"]["what_44k_virtual_actually_does"]
print(f"  cost                      ${w['usd_cost']:,.0f}")
print(f"  YOU receive               {w['buyer_receives_pct_of_supply']:.2f}% of supply")
print(f"  pool retains              {w['pool_retains_pct_of_supply']:.2f}% of supply")
print(f"  FDV created               ${w['fdv_created_usd']:,.0f}")
print("\n  to leave a target % in the pool you must spend:")
for k, v in targets.items():
    print(f"    {k:24s} {v['virtual_required']:>12,.0f} VIRTUAL = ${v['usd_required']:>10,.0f}"
          f"   (you get {v['buyer_receives_pct']:.1f}%)")

print("\n" + "=" * 98)
print("2. HAS ANYONE ALLOCATED 70%+ TO INSIDERS?")
print("=" * 98)
h = res["high_allocation_precedents"]
print(f"  projects with tokenomics: {h['n_projects_with_tokenomics']}   "
      f"allocating >=70%: {h['n_allocating_70pct_or_more']}   max: {h['max_allocated_pct']}%")
print(f"  median 24h volume, high allocators: ${h['median_volume_of_high_allocators']:,}")
print(f"  median 24h volume, all:             ${h['median_volume_of_all']:,}")
print(f"\n  {'agent':12s} {'alloc%':>8s} {'liquidity':>12s} {'vol24h':>11s} {'holders':>9s} {'top10':>8s}")
for a in h["examples"][:12]:
    print(f"  {(a['symbol'] or '')[:11]:12s} {a['allocated_pct']:>7.1f}% "
          f"${a['liquidity_usd'] or 0:>11,.0f} ${a['volume_24h'] or 0:>10,.0f} "
          f"{a['holders'] or 0:>9,.0f} {a['top10_pct'] or 0:>7.1f}%")

print("\n" + "=" * 98)
print("3. ACF")
print("=" * 98)
print(json.dumps(res["acf"]["counts"], indent=2))

print("\n" + "=" * 98)
print("4. WAVEFORM - the real 85% precedent")
print("=" * 98)
if wave:
    print(json.dumps(res["waveform_precedent"]["buckets"], indent=1))
    print(json.dumps(res["waveform_precedent"]["today"], indent=1))
print("\nwrote analysis/ace_split.json")
