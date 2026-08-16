"""Launch-by-launch flow reconstruction for the 85/15 hypothesis.

The API is point-in-time for price, but it exposes NESTED TIME WINDOWS that let us
reconstruct behaviour without an archive node:

  volume5m / volume1h / volume6h / volume24h      -> attention decay curve
  priceChangePercent5m / 1h / 6h / 24h            -> post-graduation price path
  netVolume24h                                    -> NET buy/sell pressure (the key field)
  virtualsPoolVol24h vs volume24h                 -> where the trading actually happens
  holderCountPercent24h                           -> is the holder base still growing

For agents that graduated within the last few days these windows ARE the
post-graduation record.
"""
import csv, json, os, statistics as st
from collections import Counter
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
CACHE = os.path.join(ROOT, "cache", "raw")
VUSD = 0.559582
NOW = datetime.now(timezone.utc)

L = list(csv.DictReader(open(os.path.join(DATA, "launches.csv"), newline="", encoding="utf-8")))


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


def parse(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


res = {"generated_at": NOW.isoformat(), "virtual_usd": VUSD}

# ═════════════ 1. the graduation arithmetic: capital in -> FDV out ═══════════
def curve_state(v_in, x0=1e9, y0=8500.0, fee=0.01):
    k = x0 * y0
    y = y0 + v_in * (1 - fee)
    x = k / y
    price = y / x
    return {"virtual_in": v_in, "x_remaining": x, "y": y, "price_virtual": price,
            "fdv_virtual": price * x0, "fdv_usd": price * x0 * VUSD,
            "curve_displacement_pct": (x0 - x) / x0 * 100}


ladder = []
for v_in in (21_000, 42_000, 60_000, 100_000, 145_000, 200_000):
    s = curve_state(v_in)
    ladder.append({
        "capital_virtual": v_in,
        "capital_usd": round(v_in * VUSD, 2),
        "fdv_at_graduation_usd": round(s["fdv_usd"], 2),
        "fdv_multiple_on_capital": round(s["fdv_usd"] / (v_in * VUSD), 2),
        "curve_displacement_pct": round(s["curve_displacement_pct"], 2),
        "pool_cash_side_usd": round(v_in * VUSD, 2),
        "pool_as_pct_of_fdv": round((v_in * VUSD) / s["fdv_usd"] * 100, 2),
    })
res["graduation_arithmetic"] = {
    "note": "capital pushed through the curve sets BOTH the graduation FDV and the pool. "
            "They are the same money. Pool-as-%-of-FDV is therefore mechanically fixed.",
    "ladder": ladder,
}

# ═════════════ 2. real pool composition at graduation ════════════════════════
comps = []
for src in ("lp_base.json", "lp_forensics.json"):
    p = os.path.join(OUT, src)
    if not os.path.exists(p):
        continue
    d = json.load(open(p, encoding="utf-8"))
    items = d.get("samples") or (d.get("base", []) + d.get("robinhood", []))
    for s in items:
        tok = s.get("pool_agent_tokens")
        q = s.get("pool_virtual")
        if not (tok and q and tok > 0):
            continue
        r = next((x for x in L if x["app_url"] == s.get("app_url")), None)
        supply = (f(r, "total_supply") if r else None) or 1e9
        price_v = q / tok
        comps.append({
            "symbol": s.get("symbol"), "app_url": s.get("app_url"),
            "tokens_in_pool": tok,
            "pct_of_supply_in_pool": round(tok / supply * 100, 3),
            "virtual_in_pool": q,
            "pool_cash_usd": round(q * VUSD, 2),
            "implied_fdv_usd": round(price_v * supply * VUSD, 2),
            "pool_as_pct_of_fdv": round((q * VUSD) / (price_v * supply * VUSD) * 100, 2),
        })
seen = set()
comps = [c for c in comps if not (c["symbol"] in seen or seen.add(c["symbol"]))]
comps.sort(key=lambda c: -c["pool_cash_usd"])
pcts = [c["pct_of_supply_in_pool"] for c in comps]
fdvp = [c["pool_as_pct_of_fdv"] for c in comps]
res["real_pool_composition"] = {
    "n": len(comps),
    "median_pct_of_supply_in_pool": round(st.median(pcts), 3) if pcts else None,
    "median_pool_as_pct_of_fdv": round(st.median(fdvp), 2) if fdvp else None,
    "examples": comps[:14],
}

# ═════════════ 3. flow reconstruction per agent ══════════════════════════════
flows = []
for r in L:
    if r["status"] != "AVAILABLE":
        continue
    d = detail(r["virtual_id"])
    v24 = f(r, "volume_24h_usd")
    if not v24 or v24 <= 0:
        continue
    v5m = d.get("volume5m") or 0
    v1h = d.get("volume1h") or 0
    v6h = d.get("volume6h") or 0
    net = d.get("netVolume24h")
    vp24 = f(r, "virtuals_pool_vol_24h") or 0
    lpc = parse(d.get("lpCreatedAt"))
    age_d = (NOW - lpc).total_seconds() / 86400 if lpc else None
    liq = f(r, "liquidity_usd")
    rec = {
        "symbol": r["symbol"], "app_url": r["app_url"], "chain": r["chain"],
        "age_days": round(age_d, 2) if age_d is not None else None,
        "liquidity_usd": liq,
        "vol_24h": v24, "vol_6h": v6h, "vol_1h": v1h, "vol_5m": v5m,
        # attention decay: last-6h run-rate as a share of the 24h average
        "recent_vs_average": round((v6h * 4) / v24, 3) if v24 else None,
        "net_volume_24h": net,
        "net_flow_ratio": round(net / v24, 4) if (net is not None and v24) else None,
        "pct_traded_on_virtuals_pool": round(vp24 / v24 * 100, 1) if v24 else None,
        "price_chg_24h": f(r, "price_change_24h_pct"),
        "price_chg_6h": d.get("priceChangePercent6h"),
        "price_chg_1h": d.get("priceChangePercent1h"),
        "holder_growth_24h": f(r, "holder_count_pct_24h"),
        "turnover": round(v24 / liq, 4) if liq else None,
    }
    flows.append(rec)

nets = [x["net_flow_ratio"] for x in flows if x["net_flow_ratio"] is not None]
decays = [x["recent_vs_average"] for x in flows if x["recent_vs_average"] is not None]
res["flow"] = {
    "n": len(flows),
    "median_net_flow_ratio": round(st.median(nets), 4) if nets else None,
    "pct_net_SELLING": round(sum(1 for x in nets if x < 0) / len(nets) * 100, 1) if nets else None,
    "pct_net_buying": round(sum(1 for x in nets if x > 0) / len(nets) * 100, 1) if nets else None,
    "median_recent_vs_average": round(st.median(decays), 3) if decays else None,
    "pct_decaying": round(sum(1 for x in decays if x < 1) / len(decays) * 100, 1) if decays else None,
    "note": "net_flow_ratio = netVolume24h / volume24h. Negative = the market is a net "
            "seller. recent_vs_average < 1 = volume is decaying.",
}

# young agents: the 24h window IS post-graduation behaviour
young = sorted([x for x in flows if x["age_days"] is not None and x["age_days"] <= 21],
               key=lambda x: x["age_days"])
res["recent_graduates"] = {
    "n": len(young),
    "median_net_flow_ratio": round(st.median(
        [x["net_flow_ratio"] for x in young if x["net_flow_ratio"] is not None]), 4)
        if any(x["net_flow_ratio"] is not None for x in young) else None,
    "agents": young[:20],
}

# ═════════════ 4. the specific $200k proposal ════════════════════════════════
def sellable(cash, imp):
    return cash * imp / (1 - imp)


grad = curve_state(42_000)
prop = {
    "premise": "insta-bond to graduation, hold the rest, target ~$200k FDV",
    "capital_required_usd": round(42_000 * VUSD, 2),
    "fdv_produced_at_graduation_usd": round(grad["fdv_usd"], 2),
    "pool_cash_side_usd": round(42_000 * VUSD, 2),
    "pool_as_pct_of_fdv": round((42_000 * VUSD) / grad["fdv_usd"] * 100, 2),
    "value_of_85pct_at_that_fdv": round(grad["fdv_usd"] * 0.85, 2),
    "daily_sellable_at_1pct_impact": round(sellable(42_000 * VUSD, 0.01), 2),
    "daily_sellable_at_5pct_impact": round(sellable(42_000 * VUSD, 0.05), 2),
}
prop["days_to_sell_85pct_at_1pct_impact"] = round(
    prop["value_of_85pct_at_that_fdv"] / prop["daily_sellable_at_1pct_impact"], 0)
prop["years_to_sell_85pct_at_1pct_impact"] = round(
    prop["days_to_sell_85pct_at_1pct_impact"] / 365, 1)
prop["observed_median_daily_volume_for_this_pool_size"] = round(
    st.median([x["vol_24h"] for x in flows
               if x["liquidity_usd"] and 15_000 <= x["liquidity_usd"] <= 60_000]), 2) \
    if any(x["liquidity_usd"] and 15_000 <= x["liquidity_usd"] <= 60_000 for x in flows) else None
res["the_200k_proposal"] = prop

json.dump(res, open(os.path.join(OUT, "flow_model.json"), "w", encoding="utf-8"), indent=2)

# ───────────────────────────── console ───────────────────────────────────────
print("=" * 96)
print("1. CAPITAL IN -> FDV OUT (the same money is both the valuation and the pool)")
print("=" * 96)
print(f"{'capital VIRTUAL':>16s} {'capital USD':>13s} {'FDV at grad':>14s} {'multiple':>10s} "
      f"{'curve displ':>12s} {'pool % of FDV':>14s}")
for x in ladder:
    print(f"{x['capital_virtual']:>16,} ${x['capital_usd']:>12,.0f} ${x['fdv_at_graduation_usd']:>13,.0f} "
          f"{x['fdv_multiple_on_capital']:>9.2f}x {x['curve_displacement_pct']:>11.2f}% "
          f"{x['pool_as_pct_of_fdv']:>13.2f}%")

print("\n" + "=" * 96)
print("2. REAL POOL COMPOSITION AT GRADUATION")
print("=" * 96)
print(f"median % of total supply sitting in the pool: {res['real_pool_composition']['median_pct_of_supply_in_pool']}%")
print(f"median pool as % of FDV: {res['real_pool_composition']['median_pool_as_pct_of_fdv']}%")
print(f"{'agent':12s} {'% supply in pool':>17s} {'pool cash USD':>15s} {'implied FDV':>15s} {'pool/FDV':>10s}")
for c in comps[:12]:
    print(f"{(c['symbol'] or '')[:11]:12s} {c['pct_of_supply_in_pool']:>16.2f}% "
          f"${c['pool_cash_usd']:>14,.0f} ${c['implied_fdv_usd']:>14,.0f} {c['pool_as_pct_of_fdv']:>9.2f}%")

print("\n" + "=" * 96)
print("3. NET FLOW - IS ANYONE ACTUALLY BUYING?")
print("=" * 96)
print(json.dumps({k: v for k, v in res["flow"].items() if k != "note"}, indent=2))

print("\n  RECENT GRADUATES (<=21 days old) - this IS post-graduation behaviour:")
print(f"  {'agent':12s} {'age d':>7s} {'liq':>11s} {'vol24h':>11s} {'net flow':>11s} "
      f"{'net/vol':>9s} {'6h run vs avg':>14s} {'chg24h':>9s}")
for x in young[:16]:
    print(f"  {x['symbol'][:11]:12s} {x['age_days']:>7.1f} ${x['liquidity_usd'] or 0:>10,.0f} "
          f"${x['vol_24h']:>10,.0f} ${x['net_volume_24h'] or 0:>10,.0f} "
          f"{str(x['net_flow_ratio']):>9s} {str(x['recent_vs_average']):>14s} "
          f"{str(round(x['price_chg_24h'],1) if x['price_chg_24h'] is not None else None):>9s}")

print("\n" + "=" * 96)
print("4. THE $200k PROPOSAL, COSTED")
print("=" * 96)
print(json.dumps(prop, indent=2))
print("\nwrote analysis/flow_model.json")
