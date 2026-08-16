"""Analyse the collected Virtuals dataset -> analysis/findings.json (feeds the deck)."""
import csv, json, os, statistics as st
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
os.makedirs(OUT, exist_ok=True)


def load(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def f(row, key):
    v = row.get(key, "")
    if v in ("", None):
        return None
    try:
        return float(v)
    except ValueError:
        return None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 4) if xs else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 4) if xs else None


L = load("launches.csv")
V = load("vesting.csv")
G = load("genesis.csv")

graduated = [r for r in L if r["status"] == "AVAILABLE"]
bonding = [r for r in L if r["status"] == "UNDERGRAD"]

findings = {"universe": {}, "graduation": {}, "liquidity": {}, "vesting": {}, "genesis": {},
            "cohorts": {}, "capital_efficiency": {}, "case_studies": {}}

# ------------------------------------------------------------------ universe
findings["universe"] = {
    "sampled_launches": len(L),
    "graduated": len(graduated),
    "still_bonding": len(bonding),
    "chains": Counter(r["chain"] for r in L).most_common(),
    "factories": Counter(r["factory"] for r in L if r["factory"]).most_common(),
    "categories": Counter(r["category"] for r in L if r["category"]).most_common(),
    "total_supply_values": Counter(r["total_supply"] for r in L if r["total_supply"]).most_common(5),
}

# ---------------------------------------------------------------- graduation
# Legacy/backfilled records carry lpCreatedAt == launchedAt (or earlier), which
# is a data artifact, not a 0-second graduation. Report those separately so the
# headline "time to graduate" is measured only on records that actually timed it.
raw_gt = [f(r, "hours_to_graduation") for r in graduated]
raw_gt = [x for x in raw_gt if x is not None]
gt = [x for x in raw_gt if x > 0]
artifacts = [x for x in raw_gt if x <= 0]
buckets = Counter()
for h in gt:
    if h < 1: buckets["<1 hour"] += 1
    elif h < 24: buckets["1-24 hours"] += 1
    elif h < 24 * 7: buckets["1-7 days"] += 1
    elif h < 24 * 30: buckets["7-30 days"] += 1
    else: buckets[">30 days"] += 1
findings["graduation"] = {
    "n_with_lp_timestamp": len(raw_gt),
    "n_excluded_zero_or_negative_artifact": len(artifacts),
    "n_measured": len(gt),
    "median_hours": med(gt),
    "median_minutes": round((med(gt) or 0) * 60, 2),
    "mean_hours": mean(gt),
    "min_hours": round(min(gt), 4) if gt else None,
    "max_hours": round(max(gt), 2) if gt else None,
    "pct_under_1h": round(sum(1 for h in gt if h < 1) / len(gt) * 100, 1) if gt else None,
    "pct_under_24h": round(sum(1 for h in gt if h < 24) / len(gt) * 100, 1) if gt else None,
    "buckets": buckets.most_common(),
    "caveat": "zero/negative deltas are legacy backfilled rows, excluded from the median",
}

# ----------------------------------------------------------------- liquidity
liq = [f(r, "liquidity_usd") for r in graduated]
liq = [x for x in liq if x]
liq_sorted = sorted(liq)
def pct(p):
    if not liq_sorted: return None
    i = int(len(liq_sorted) * p / 100)
    return round(liq_sorted[min(i, len(liq_sorted) - 1)], 2)
findings["liquidity"] = {
    "n": len(liq),
    "median_usd": med(liq),
    "mean_usd": mean(liq),
    "p10": pct(10), "p25": pct(25), "p75": pct(75), "p90": pct(90),
    "max_usd": round(max(liq), 2) if liq else None,
    "min_usd": round(min(liq), 2) if liq else None,
    "under_25k": sum(1 for x in liq if x < 25_000),
    "under_50k": sum(1 for x in liq if x < 50_000),
    "over_500k": sum(1 for x in liq if x > 500_000),
    "median_vol_to_liq": med([f(r, "volume_to_liquidity") for r in graduated]),
    "median_mcapV_to_liqUSD": med([f(r, "mcap_virtual_to_liquidity_usd") for r in graduated]),
}

# ------------------------------------------------------------------- vesting
enforced_rows = [r for r in V if r["enforced_onchain"] == "True"]
declared_rows = [r for r in V if r["enforced_onchain"] != "True"]
proj_enforced = {r["virtual_id"] for r in enforced_rows}
proj_declared_only = {r["virtual_id"] for r in declared_rows} - proj_enforced
with_any_tokenomics = {r["virtual_id"] for r in V}

bucket_names = Counter(r["bucket"] for r in V if r["bucket"])
sniper = [r for r in V if r["bucket"] and "sniper" in r["bucket"].lower()]
sniper_pcts = [f(r, "pct_of_supply") for r in sniper]

team_rows = [r for r in V if r["bucket"] and r["bucket"].strip().lower() == "team"]
team_pcts = [f(r, "pct_of_supply") for r in team_rows]

findings["vesting"] = {
    "projects_with_tokenomics": len(with_any_tokenomics),
    "projects_with_onchain_enforced": len(proj_enforced),
    "projects_declared_only": len(proj_declared_only),
    "enforced_rows": len(enforced_rows),
    "declared_rows": len(declared_rows),
    "unlockers": Counter(r["unlocker_address"] for r in enforced_rows if r["unlocker_address"]).most_common(5),
    "top_bucket_names": bucket_names.most_common(15),
    "release_types": Counter(r["release_type"] for r in V if r["release_type"]).most_common(),
    "team_bucket_pct_of_supply_median": med(team_pcts),
    "team_bucket_count": len(team_rows),
    "sniper_buyback_count": len(sniper),
    "sniper_buyback_pct_of_supply_median": med(sniper_pcts),
    "sniper_buyback_pct_max": round(max([x for x in sniper_pcts if x] or [0]), 3),
    "durations_months": Counter(
        f"{r['release_duration']} {r['release_duration_unit']}"
        for r in V if r["release_duration"] and r["release_duration_unit"]
    ).most_common(10),
}

# ------------------------------------------------------------------- genesis
gv = [f(r, "total_virtuals_pledged") for r in G]
gv = [x for x in gv if x and x > 0]
gp = [f(r, "total_participants") for r in G]
gp = [x for x in gp if x and x > 0]
findings["genesis"] = {
    "records": len(G),
    "status_counts": Counter(r["status"] for r in G).most_common(),
    "with_pledges": len(gv),
    "median_virtual_pledged": med(gv),
    "mean_virtual_pledged": mean(gv),
    "max_virtual_pledged": round(max(gv), 2) if gv else None,
    "min_virtual_pledged": round(min(gv), 2) if gv else None,
    "median_participants": med(gp),
    "max_participants": round(max(gp), 0) if gp else None,
    "oversubscription_examples": sorted(
        [{"project": r["project"], "symbol": r["symbol"], "app_url": r["app_url"],
          "virtual_pledged": f(r, "total_virtuals_pledged"),
          "participants": f(r, "total_participants"), "status": r["status"]}
         for r in G if f(r, "total_virtuals_pledged")],
        key=lambda x: -(x["virtual_pledged"] or 0))[:12],
}

# ------------------------------------------------------------------- cohorts
def cohort_of(r):
    liq = f(r, "liquidity_usd") or 0
    if r["status"] == "UNDERGRAD":
        return "E_still_bonding"
    if liq >= 1_000_000: return "A_major"
    if liq >= 100_000: return "B_mid"
    if liq >= 10_000: return "C_small"
    return "D_failed_or_dead"

by_cohort = defaultdict(list)
for r in graduated + bonding:
    by_cohort[cohort_of(r)].append(r)

for name, rows in sorted(by_cohort.items()):
    findings["cohorts"][name] = {
        "n": len(rows),
        "median_liquidity_usd": med([f(r, "liquidity_usd") for r in rows]),
        "median_volume_24h": med([f(r, "volume_24h_usd") for r in rows]),
        "median_holders": med([f(r, "holder_count") for r in rows]),
        "median_top10_pct": med([f(r, "top10_holder_pct") for r in rows]),
        "median_float_pct": med([f(r, "float_pct") for r in rows]),
        "median_mcap_fdv": med([f(r, "mcap_fdv_ratio") for r in rows]),
        "median_hours_to_grad": med([f(r, "hours_to_graduation") for r in rows]),
        "median_vol_to_liq": med([f(r, "volume_to_liquidity") for r in rows]),
        "pct_with_enforced_vesting": round(
            sum(1 for r in rows if f(r, "alloc_enforced")) / len(rows) * 100, 1) if rows else None,
        "median_enforced_pct_supply": med([f(r, "alloc_enforced_pct_of_supply") for r in rows]),
    }

# --------------------------------------------------------- capital efficiency
eff = []
for r in graduated:
    liq = f(r, "liquidity_usd"); mcap = f(r, "mcap_in_virtual"); vol = f(r, "volume_24h_usd")
    if not liq or liq < 5_000 or not mcap:
        continue
    eff.append({
        "project": r["project"], "symbol": r["symbol"], "app_url": r["app_url"],
        "virtual_id": r["virtual_id"], "chain": r["chain"], "factory": r["factory"],
        "liquidity_usd": liq, "mcap_in_virtual": mcap, "volume_24h_usd": vol,
        "holders": f(r, "holder_count"), "float_pct": f(r, "float_pct"),
        "top10_pct": f(r, "top10_holder_pct"),
        "mcapV_per_liqUSD": round(mcap / liq, 2),
        "vol_to_liq": round(vol / liq, 4) if vol else None,
        "holders_per_10k_liq": round((f(r, "holder_count") or 0) / (liq / 10_000), 2),
        "enforced_pct_supply": f(r, "alloc_enforced_pct_of_supply"),
    })
findings["capital_efficiency"] = {
    "n_scored": len(eff),
    "top_mcap_per_liquidity": sorted(eff, key=lambda x: -x["mcapV_per_liqUSD"])[:15],
    "top_volume_per_liquidity": sorted([e for e in eff if e["vol_to_liq"]],
                                       key=lambda x: -x["vol_to_liq"])[:15],
    "top_holders_per_liquidity": sorted(eff, key=lambda x: -x["holders_per_10k_liq"])[:15],
    "worst_volume_per_liquidity": sorted([e for e in eff if e["vol_to_liq"] is not None],
                                         key=lambda x: x["vol_to_liq"])[:10],
}

# ------------------------------------------------------- founder capital in
VIRTUAL_USD = 0.559582  # CoinGecko spot, cached cache/raw/gecko_virtual.json, 2026-08-16
prebuy = [f(r, "founder_prebuy_virtual") for r in L]
prebuy_pos = [x for x in prebuy if x and x > 0]
prebuy_zero = sum(1 for r in L if f(r, "founder_prebuy_virtual") == 0)
findings["founder_capital"] = {
    "virtual_usd_spot": VIRTUAL_USD,
    "rows_with_field": sum(1 for x in prebuy if x is not None),
    "prebuy_zero": prebuy_zero,
    "prebuy_positive": len(prebuy_pos),
    "median_prebuy_virtual": med(prebuy_pos),
    "median_prebuy_usd": round((med(prebuy_pos) or 0) * VIRTUAL_USD, 2),
    "mean_prebuy_virtual": mean(prebuy_pos),
    "max_prebuy_virtual": round(max(prebuy_pos), 2) if prebuy_pos else None,
    "min_prebuy_virtual": round(min(prebuy_pos), 4) if prebuy_pos else None,
    "pct_launching_with_zero_prebuy": (
        round(prebuy_zero / max(1, sum(1 for x in prebuy if x is not None)) * 100, 1)),
    "launch_mode_counts": Counter(r["launch_mode"] for r in L if r["launch_mode"] != "").most_common(),
    "anti_sniper_counts": Counter(r["anti_sniper_tax_type"] for r in L if r["anti_sniper_tax_type"] != "").most_common(),
    "fee_delegation_counts": Counter(r["fee_delegation_type"] for r in L if r["fee_delegation_type"]).most_common(),
    "airdrop_pct_nonzero": sorted(
        [{"project": r["project"], "app_url": r["app_url"], "airdrop_percent": f(r, "airdrop_percent")}
         for r in L if f(r, "airdrop_percent")], key=lambda x: -x["airdrop_percent"])[:10],
}

# --------------------------------------------------------------- case studies
for vid in ("41356", "130418", "129038"):
    row = next((r for r in L if r["virtual_id"] == vid), None)
    if not row:
        continue
    findings["case_studies"][vid] = {
        "launch": row,
        "vesting": [v for v in V if v["virtual_id"] == vid],
    }

with open(os.path.join(OUT, "findings.json"), "w", encoding="utf-8") as fh:
    json.dump(findings, fh, indent=2)

# ---------------------------------------------------------------- console out
def show(title, obj):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)
    print(json.dumps(obj, indent=2)[:3000])

show("UNIVERSE", findings["universe"])
show("GRADUATION SPEED", findings["graduation"])
show("LIQUIDITY DISTRIBUTION (USD)", findings["liquidity"])
show("VESTING: ENFORCED vs DECLARED", findings["vesting"])
show("GENESIS RAISES", findings["genesis"])
show("COHORTS", findings["cohorts"])
show("FOUNDER CAPITAL", findings["founder_capital"])
show("CAPITAL EFFICIENCY (top mcap/liquidity)", findings["capital_efficiency"]["top_mcap_per_liquidity"][:6])
print("\nwrote analysis/findings.json")
