"""The 85/15 hypothesis, tested.

Q1  If we hold 85% and only 15% is market-facing after insta-bonding,
    what sets the price of that 15%?
Q2  How do we distribute the vested 85% into real demand without being
    the sell pressure ourselves?

Part A  what actually goes into the pool at graduation (real LP compositions)
Part B  who pays for the pool if we insta-bond
Part C  absorption capacity - how much can be sold per day, per pool size
Part D  unlock rate vs observed buy flow, on real agents with real schedules
Part E  has anyone ever actually distributed a large allocation here?
"""
import csv, json, os, statistics as st
from collections import defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
CACHE = os.path.join(ROOT, "cache", "raw")
VUSD = 0.559582
FEE = 0.01

L = list(csv.DictReader(open(os.path.join(DATA, "launches.csv"), newline="", encoding="utf-8")))
V = list(csv.DictReader(open(os.path.join(DATA, "vesting.csv"), newline="", encoding="utf-8")))
RISK = json.load(open(os.path.join(OUT, "lp_risk.json"), encoding="utf-8"))["agents"]


def f(r, k):
    v = r.get(k, "")
    if v in ("", None):
        return None
    try:
        return float(v)
    except ValueError:
        return None


res = {"generated_at": datetime.now(timezone.utc).isoformat(), "virtual_usd": VUSD}

# ─────────────────────────────── A. what lands in the pool ───────────────────
byid = {r["virtual_id"]: r for r in L}
comps = []
for a in RISK:
    tok, quote = a.get("pool_agent_tokens"), a.get("pool_virtual")
    r = byid.get(a["virtual_id"])
    if not (tok and quote and r):
        continue
    supply = f(r, "total_supply") or 1e9
    price_v = quote / tok
    comps.append({
        "symbol": a["symbol"], "app_url": a["app_url"], "factory": a["factory"],
        "tokens_in_pool": tok,
        "pct_of_supply_in_pool": round(tok / supply * 100, 3),
        "virtual_in_pool": quote,
        "usd_in_pool_cash_side": round(quote * VUSD, 2),
        "implied_price_virtual": price_v,
        "implied_fdv_usd": round(price_v * supply * VUSD, 2),
        "liquidity_usd_api": f(r, "liquidity_usd"),
        "volume_24h": f(r, "volume_24h_usd"),
    })
comps.sort(key=lambda c: -(c["usd_in_pool_cash_side"] or 0))
pcts = [c["pct_of_supply_in_pool"] for c in comps]
res["A_pool_composition"] = {
    "n": len(comps),
    "median_pct_of_supply_in_pool": round(st.median(pcts), 3) if pcts else None,
    "mean_pct_of_supply_in_pool": round(sum(pcts) / len(pcts), 3) if pcts else None,
    "note": "the pool holds only a SLIVER of supply. Price of the float is set by "
            "the ratio of these two numbers, and depth by the cash side alone.",
    "examples": comps[:14],
}

# ─────────────────────────── B. who funds the pool if we insta-bond ──────────
def curve_buy(v_in, x0=1e9, y0=8500.0, fee=FEE):
    k = x0 * y0
    net = v_in * (1 - fee)
    ny = y0 + net
    nx = k / ny
    return x0 - nx, ny, nx


scenarios = []
for grad_v in (42_000, 100_000, 145_000):
    tokens, ny, nx = curve_buy(grad_v)
    scenarios.append({
        "graduation_virtual": grad_v,
        "usd_cost_to_insta_bond": round(grad_v * VUSD, 2),
        "tokens_bought_on_curve": round(tokens, 0),
        "pct_of_supply_bought": round(tokens / 1e9 * 100, 2),
        "who_supplies_the_pool": "YOU - the VIRTUAL you paid becomes the LP cash side",
        "pool_cash_side_usd": round(grad_v * VUSD, 2),
        "and_it_is": "locked ~10 years in the agent veToken",
    })
res["B_insta_bond_cost"] = {
    "headline": "insta-bonding means YOU fund the pool. The ~$23.5k-$81k is not free "
                "liquidity - it is your capital, converted into a 10-year-locked LP.",
    "scenarios": scenarios,
}

# ─────────────────────────────── C. absorption capacity ──────────────────────
def sellable(cash_side_usd, impact):
    """Constant product: selling S against cash side C moves price S/(C+S)."""
    return cash_side_usd * impact / (1 - impact)


rows = []
for liq in (50_000, 100_000, 250_000, 500_000, 1_000_000, 3_000_000):
    cash = liq / 2
    r = {"pool_liquidity_usd": liq, "cash_side_usd": cash}
    for imp, lbl in ((0.01, "1pct"), (0.02, "2pct"), (0.05, "5pct")):
        r[f"daily_sellable_at_{lbl}_impact"] = round(sellable(cash, imp), 2)
    rows.append(r)
res["C_absorption"] = {
    "model": "single-sided sell into a constant-product pool; impact = S/(C+S), C = liquidity/2",
    "table": rows,
}

# time to distribute 85% at various FDVs against a proportionate pool
dist = []
for fdv in (5_000_000, 10_000_000, 25_000_000, 50_000_000):
    for liq_pct in (0.05, 0.10):
        liq = fdv * liq_pct
        cash = liq / 2
        s1 = sellable(cash, 0.01)
        to_sell = fdv * 0.85
        dist.append({
            "fdv_usd": fdv,
            "pool_pct_of_fdv": liq_pct * 100,
            "pool_liquidity_usd": liq,
            "value_of_85pct_at_fdv": to_sell,
            "daily_sellable_at_1pct_impact": round(s1, 2),
            "days_to_distribute": round(to_sell / s1, 0) if s1 else None,
            "years_to_distribute": round(to_sell / s1 / 365, 1) if s1 else None,
        })
res["C_distribution_time"] = {
    "assumption": "selling ONLY into pool depth, at 1% impact per trade, with price "
                  "held flat - i.e. the most generous possible case",
    "table": dist,
}

# ─────────────────── D. unlock rate vs observed buy flow (real agents) ───────
seen = set()
buckets = defaultdict(list)
for v in V:
    key = (v["virtual_id"], v["bucket"], v["amount_tokens"])
    if key in seen:
        continue
    seen.add(key)
    buckets[v["virtual_id"]].append(v)

flow = []
for vid, bs in buckets.items():
    r = byid.get(vid)
    if not r:
        continue
    vol = f(r, "volume_24h_usd")
    liq = f(r, "liquidity_usd")
    mcap_v = f(r, "mcap_in_virtual")
    supply = f(r, "total_supply")
    circ = f(r, "circulating_supply")
    if not (vol and liq and mcap_v and supply and circ and circ > 0):
        continue
    price_usd = (mcap_v * VUSD) / circ
    # monthly unlock value across all enforced buckets, using stated durations
    monthly_tokens = 0.0
    for b in bs:
        amt = f(b, "amount_tokens") or 0
        dur = f(b, "release_duration")
        unit = (b.get("release_duration_unit") or "").lower()
        if not dur or dur <= 0:
            continue
        months = {"months": dur, "weeks": dur / 4.345, "days": dur / 30.44}.get(unit)
        if not months:
            continue
        monthly_tokens += amt / months
    if monthly_tokens <= 0:
        continue
    daily_unlock_usd = monthly_tokens / 30.44 * price_usd
    flow.append({
        "symbol": r["symbol"], "app_url": r["app_url"],
        "price_usd": round(price_usd, 8),
        "daily_unlock_usd": round(daily_unlock_usd, 2),
        "daily_volume_usd": round(vol, 2),
        "liquidity_usd": round(liq, 2),
        "unlock_to_volume_ratio": round(daily_unlock_usd / vol, 2) if vol else None,
        "daily_sellable_at_1pct": round(sellable(liq / 2, 0.01), 2),
        "unlock_to_absorbable_ratio": round(daily_unlock_usd / sellable(liq / 2, 0.01), 2),
    })
flow.sort(key=lambda x: -(x["unlock_to_volume_ratio"] or 0))
ratios = [x["unlock_to_volume_ratio"] for x in flow if x["unlock_to_volume_ratio"]]
absorb = [x["unlock_to_absorbable_ratio"] for x in flow if x["unlock_to_absorbable_ratio"]]
res["D_unlock_vs_flow"] = {
    "n": len(flow),
    "median_unlock_to_volume": round(st.median(ratios), 2) if ratios else None,
    "median_unlock_to_absorbable": round(st.median(absorb), 2) if absorb else None,
    "pct_where_unlock_exceeds_volume": round(
        sum(1 for x in ratios if x > 1) / len(ratios) * 100, 1) if ratios else None,
    "pct_where_unlock_exceeds_absorbable": round(
        sum(1 for x in absorb if x > 1) / len(absorb) * 100, 1) if absorb else None,
    "worst": flow[:12],
    "best": [x for x in flow if x["unlock_to_volume_ratio"] is not None][-8:],
}

# ─────────────────── E. has anyone actually distributed? ─────────────────────
claimed_any, total_recips, projects_with_claims = 0, 0, set()
for vid in buckets:
    p = os.path.join(CACHE, f"v_{vid}.json")
    if not os.path.exists(p):
        continue
    try:
        d = json.load(open(p, encoding="utf-8")).get("data") or {}
    except json.JSONDecodeError:
        continue
    for e in d.get("tokenomics") or []:
        for rc in e.get("recipients") or []:
            total_recips += 1
            ac = rc.get("amountClaimed")
            if ac not in (None, "0", 0, ""):
                claimed_any += 1
                projects_with_claims.add(vid)
res["E_actual_claims"] = {
    "recipients_examined": total_recips,
    "recipients_with_nonzero_claimed": claimed_any,
    "projects_with_any_claim": len(projects_with_claims),
    "interpretation": "amountClaimed is the Unlocker's own record of tokens pulled. "
                      "If this is ~0 across the board, essentially nobody on the platform "
                      "has yet distributed a large vested allocation - meaning there is NO "
                      "precedent for the second half of the hypothesis working.",
}

json.dump(res, open(os.path.join(OUT, "float_model.json"), "w", encoding="utf-8"), indent=2)

# ───────────────────────────────── console ───────────────────────────────────
print("=" * 92)
print("A. WHAT ACTUALLY SITS IN THE POOL AT GRADUATION")
print("=" * 92)
print(f"median % of supply held in the pool: {res['A_pool_composition']['median_pct_of_supply_in_pool']}%")
print(f"{'agent':12s} {'% supply in pool':>17s} {'cash side USD':>15s} {'implied FDV':>15s} {'vol/day':>12s}")
for c in comps[:12]:
    print(f"{c['symbol'][:11]:12s} {c['pct_of_supply_in_pool']:>16.2f}% "
          f"${c['usd_in_pool_cash_side']:>14,.0f} ${c['implied_fdv_usd']:>14,.0f} "
          f"${c['volume_24h'] or 0:>11,.0f}")

print("\n" + "=" * 92)
print("B. INSTA-BONDING: WHO PAYS FOR THE POOL?")
print("=" * 92)
for s in scenarios:
    print(f"  graduate at {s['graduation_virtual']:>7,} VIRTUAL = ${s['usd_cost_to_insta_bond']:>9,.0f} "
          f"-> you receive {s['pct_of_supply_bought']:>5.2f}% of supply, "
          f"and ${s['pool_cash_side_usd']:,.0f} becomes the locked pool")

print("\n" + "=" * 92)
print("C. HOW MUCH CAN BE SOLD PER DAY")
print("=" * 92)
print(f"{'pool liquidity':>16s} {'@1% impact':>13s} {'@2%':>12s} {'@5%':>12s}")
for r in rows:
    print(f"${r['pool_liquidity_usd']:>15,} ${r['daily_sellable_at_1pct_impact']:>12,.0f} "
          f"${r['daily_sellable_at_2pct_impact']:>11,.0f} ${r['daily_sellable_at_5pct_impact']:>11,.0f}")

print("\n  TIME TO DISTRIBUTE 85% (selling only into pool depth, price held flat):")
for d in dist:
    print(f"   FDV ${d['fdv_usd']:>11,}  pool {d['pool_pct_of_fdv']:>4.0f}% (${d['pool_liquidity_usd']:>10,.0f})"
          f"  -> {d['years_to_distribute']:>8.1f} years")

print("\n" + "=" * 92)
print("D. UNLOCK RATE vs ACTUAL BUY FLOW (real agents, real schedules)")
print("=" * 92)
print(f"median unlock/volume ratio: {res['D_unlock_vs_flow']['median_unlock_to_volume']}x")
print(f"median unlock/absorbable ratio: {res['D_unlock_vs_flow']['median_unlock_to_absorbable']}x")
print(f"% of agents where daily unlock EXCEEDS daily volume: "
      f"{res['D_unlock_vs_flow']['pct_where_unlock_exceeds_volume']}%")
print(f"\n{'agent':12s} {'unlock/day':>13s} {'volume/day':>13s} {'ratio':>9s} {'absorb ratio':>13s}")
for x in flow[:12]:
    print(f"{x['symbol'][:11]:12s} ${x['daily_unlock_usd']:>12,.0f} ${x['daily_volume_usd']:>12,.0f} "
          f"{x['unlock_to_volume_ratio']:>8.1f}x {x['unlock_to_absorbable_ratio']:>12.1f}x")

print("\n" + "=" * 92)
print("E. HAS ANYONE ACTUALLY DONE IT?")
print("=" * 92)
print(json.dumps(res["E_actual_claims"], indent=2))
print("\nwrote analysis/float_model.json")
