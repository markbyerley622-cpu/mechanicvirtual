"""Produce the exact tables the deck renders -> analysis/deck_tables.json"""
import csv, json, os, statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
VUSD = 0.559582

L = list(csv.DictReader(open(os.path.join(DATA, "launches.csv"), newline="", encoding="utf-8")))
G = list(csv.DictReader(open(os.path.join(DATA, "genesis.csv"), newline="", encoding="utf-8")))
V = list(csv.DictReader(open(os.path.join(DATA, "vesting.csv"), newline="", encoding="utf-8")))


def f(r, k):
    v = r.get(k, "")
    if v in ("", None):
        return None
    try:
        return float(v)
    except ValueError:
        return None


def slim(r, extra=None):
    d = {
        "project": r["project"], "symbol": r["symbol"], "app_url": r["app_url"],
        "chain": r["chain"], "factory": r["factory"],
        "liquidity_usd": f(r, "liquidity_usd"), "volume_24h_usd": f(r, "volume_24h_usd"),
        "holders": f(r, "holder_count"), "top10_pct": f(r, "top10_holder_pct"),
        "mcap_virtual": f(r, "mcap_in_virtual"), "fdv_virtual": f(r, "fdv_in_virtual"),
        "mcap_usd": round((f(r, "mcap_in_virtual") or 0) * VUSD, 0) or None,
        "fdv_usd": round((f(r, "fdv_in_virtual") or 0) * VUSD, 0) or None,
        "float_pct": f(r, "float_pct"),
        "hours_to_grad": f(r, "hours_to_graduation"),
        "vol_to_liq": f(r, "volume_to_liquidity"),
        "founder_prebuy_virtual": f(r, "founder_prebuy_virtual"),
        "enforced_pct_supply": f(r, "alloc_enforced_pct_of_supply"),
    }
    if extra:
        d.update(extra)
    return d


grads = [r for r in L if r["status"] == "AVAILABLE"]
out = {}

# --- headline: biggest real markets
out["biggest_liquidity"] = [slim(r) for r in sorted(
    grads, key=lambda r: -(f(r, "liquidity_usd") or 0))[:12]]

# --- dead markets that still "graduated"
dead = [r for r in grads if (f(r, "liquidity_usd") or 0) > 3_000 and (f(r, "volume_24h_usd") or 0) < 50]
out["graduated_but_dead"] = [slim(r) for r in sorted(
    dead, key=lambda r: -(f(r, "liquidity_usd") or 0))[:12]]
out["graduated_but_dead_count"] = len(dead)

# --- fastest graduations (capital arrives in one block)
fast = [r for r in grads if f(r, "hours_to_graduation") is not None]
out["fastest_graduations"] = [slim(r) for r in sorted(
    fast, key=lambda r: (f(r, "hours_to_graduation") or 0))[:10]]

# --- most capital efficient: mcap per $ of liquidity, with a real-market filter
eff = [r for r in grads if (f(r, "liquidity_usd") or 0) > 20_000
       and (f(r, "volume_24h_usd") or 0) > 1_000 and f(r, "mcap_in_virtual")]
for r in eff:
    r["_eff"] = (f(r, "mcap_in_virtual") * VUSD) / f(r, "liquidity_usd")
out["most_capital_efficient"] = [
    slim(r, {"mcap_usd_per_liq_usd": round(r["_eff"], 2)})
    for r in sorted(eff, key=lambda r: -r["_eff"])[:12]]
out["least_capital_efficient"] = [
    slim(r, {"mcap_usd_per_liq_usd": round(r["_eff"], 2)})
    for r in sorted(eff, key=lambda r: r["_eff"])[:8]]

# --- biggest genesis raises (the old model), in USD
gg = [g for g in G if f(g, "total_virtuals_pledged")]
out["biggest_genesis"] = [{
    "project": g["project"], "symbol": g["symbol"], "app_url": g["app_url"],
    "virtual_pledged": f(g, "total_virtuals_pledged"),
    "usd_at_spot": round(f(g, "total_virtuals_pledged") * VUSD, 0),
    "participants": f(g, "total_participants"), "status": g["status"],
    "starts_at": g["starts_at"],
} for g in sorted(gg, key=lambda g: -(f(g, "total_virtuals_pledged") or 0))[:10]]

fin = [g for g in G if g["status"] == "FINALIZED" and f(g, "total_virtuals_pledged")]
out["genesis_summary"] = {
    "total_records": len(G),
    "failed": sum(1 for g in G if g["status"] == "FAILED"),
    "cancelled": sum(1 for g in G if g["status"] == "CANCELLED"),
    "finalized": sum(1 for g in G if g["status"] == "FINALIZED"),
    "median_finalized_virtual": round(st.median([f(g, "total_virtuals_pledged") for g in fin]), 0) if fin else None,
    "median_finalized_usd": round(st.median([f(g, "total_virtuals_pledged") for g in fin]) * VUSD, 0) if fin else None,
    "median_participants": round(st.median([f(g, "total_participants") for g in fin if f(g, "total_participants")]), 0) if fin else None,
    "latest_start": max((g["starts_at"] for g in G if g["starts_at"] and not g["starts_at"].startswith("20 3")), default=None),
}

# --- vesting shape: the Virtuals default template
tmpl = {}
for name in ("Team", "Sniper Tax Buyback for Team", "Team Initial Buy", "Treasury"):
    rows = [v for v in V if v["bucket"] == name]
    pcts = [f(v, "pct_of_supply") for v in rows if f(v, "pct_of_supply")]
    durs = [f"{v['release_duration']} {v['release_duration_unit']}" for v in rows
            if v["release_duration"] and v["release_duration_unit"]]
    from collections import Counter
    tmpl[name] = {
        "projects": len({v["virtual_id"] for v in rows}),
        "median_pct_of_supply": round(st.median(pcts), 3) if pcts else None,
        "common_schedules": Counter(durs).most_common(3),
        "enforced_onchain": sum(1 for v in rows if v["enforced_onchain"] == "True"),
        "declared_only": sum(1 for v in rows if v["enforced_onchain"] != "True"),
    }
out["vesting_template"] = tmpl

# --- case studies
for vid, label in (("41356", "reppo"), ("130418", "halo"), ("129038", "veyronn"),
                   ("80805", "bunnyos"), ("37813", "waveform"), ("8290", "shekel"),
                   ("111515", "karma"), ("70972", "strikerobot"), ("92029", "rootai")):
    r = next((x for x in L if x["virtual_id"] == vid), None)
    if not r:
        continue
    out[f"case_{label}"] = {
        "summary": slim(r, {
            "virtual_id": vid, "status": r["status"], "launched_at": r["launched_at"],
            "lp_created_at": r["lp_created_at"], "unlocker": r["unlocker_address"],
            "token_address": r["token_address"], "total_supply": f(r, "total_supply"),
            "circulating_supply": f(r, "circulating_supply"),
            "sniper_tax_buyback": f(r, "sniper_tax_buyback"),
            "alloc_enforced": f(r, "alloc_enforced"),
            "alloc_declared_only": f(r, "alloc_declared_only"),
        }),
        "buckets": [{
            "bucket": v["bucket"], "amount": f(v, "amount_tokens"),
            "pct_of_supply": f(v, "pct_of_supply"),
            "enforced": v["enforced_onchain"] == "True",
            "release_type": v["release_type"], "starts_at": v["release_starts_at"],
            "duration": v["release_duration"], "unit": v["release_duration_unit"],
            "bips": v["release_bips"], "recipients": v["recipient_count"],
        } for v in V if v["virtual_id"] == vid],
    }

with open(os.path.join(OUT, "deck_tables.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)

print(json.dumps({k: (v if not isinstance(v, list) else f"[{len(v)} rows]") for k, v in out.items()}, indent=2)[:2000])
print("\n--- biggest liquidity ---")
for r in out["biggest_liquidity"][:8]:
    print(f"  {r['symbol']:12s} ${r['liquidity_usd']:>12,.0f} liq  vol24h ${r['volume_24h_usd'] or 0:>12,.0f}  "
          f"holders {r['holders'] or 0:>8,.0f}  {r['app_url']}")
print("\n--- graduated but dead (vol24h < $50) ---")
for r in out["graduated_but_dead"][:8]:
    print(f"  {r['symbol']:12s} ${r['liquidity_usd']:>10,.0f} liq  vol24h ${r['volume_24h_usd'] or 0:>8,.2f}  {r['app_url']}")
print("\n--- most capital efficient ---")
for r in out["most_capital_efficient"][:8]:
    print(f"  {r['symbol']:12s} mcap/liq {r['mcap_usd_per_liq_usd']:>8,.1f}x  liq ${r['liquidity_usd']:>10,.0f}  {r['app_url']}")
print("\nwrote analysis/deck_tables.json")
