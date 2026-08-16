"""
Virtuals Protocol launch-data collector.

Source of truth: the live app API behind https://app.virtuals.io
  - https://api.virtuals.io/api/virtuals            (agent/launch records)
  - https://api.virtuals.io/api/virtuals/{id}       (full record incl. tokenomics/vesting)
  - https://api.virtuals.io/api/geneses             (Genesis raise records)

Design rules (per research brief):
  * deterministic + rerunnable
  * every raw response cached to cache/raw/*.json with a fetch timestamp
  * no invented values -> missing data is written as empty (NULL) in CSV
  * polite: single-threaded, sleep between calls, no auth bypass

Usage:
    python research/collect.py            # use cache where present
    python research/collect.py --refresh  # re-fetch everything
"""

import argparse
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache", "raw")
DATA = os.path.join(ROOT, "data", "virtuals")
API = "https://api.virtuals.io/api"
UA = "virtuals-launch-research/1.0 (research; contact via repo)"
SLEEP = 0.6  # seconds between network calls

os.makedirs(CACHE, exist_ok=True)
os.makedirs(DATA, exist_ok=True)


def fetch(url, key, refresh=False):
    """GET url, cache body under cache/raw/<key>.json, return parsed JSON or None."""
    path = os.path.join(CACHE, key + ".json")
    if os.path.exists(path) and not refresh:
        with open(path, "r", encoding="utf-8") as fh:
            try:
                return json.load(fh)
            except json.JSONDecodeError:
                pass
    req = urllib.request.Request(url, headers={"accept": "application/json", "user-agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = resp.read().decode("utf-8")
    except Exception as exc:  # network/HTTP errors are recorded, never fatal
        print(f"  ! fetch failed {key}: {exc}", file=sys.stderr)
        return None
    time.sleep(SLEEP)
    payload = json.loads(body)
    payload["_fetched_at"] = datetime.now(timezone.utc).isoformat()
    payload["_source_url"] = url
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)
    return payload


def list_virtuals(page, page_size, status, sort, refresh=False):
    q = {
        "pagination[page]": page,
        "pagination[pageSize]": page_size,
        "sort[0]": sort,
    }
    if status:
        q["filters[status]"] = status
    url = f"{API}/virtuals?" + urllib.parse.urlencode(q)
    key = f"list_{status or 'any'}_{sort.replace(':', '-')}_p{page}"
    return fetch(url, key, refresh)


def get_virtual(vid, refresh=False):
    return fetch(f"{API}/virtuals/{vid}", f"v_{vid}", refresh)


def list_geneses(page, page_size, refresh=False):
    q = {"pagination[page]": page, "pagination[pageSize]": page_size, "sort[0]": "startsAt:desc"}
    url = f"{API}/geneses?" + urllib.parse.urlencode(q)
    return fetch(url, f"geneses_p{page}", refresh)


# ---------------------------------------------------------------- sampling ---
# Cohorts are built from deterministic sorted slices so the sample is
# reproducible and spans winners -> mid -> small -> dead, not just the top.
SAMPLING_PLAN = [
    # (label, status, sort, pages, page_size)
    ("A_top_mcap",      "AVAILABLE", "mcapInVirtual:desc", 3, 25),
    ("B_mid_liquidity", "AVAILABLE", "liquidityUsd:desc",  3, 25),
    ("C_recent_grads",  "AVAILABLE", "lpCreatedAt:desc",   3, 25),
    ("D_low_volume",    "AVAILABLE", "volume24h:asc",      2, 25),
    ("E_bonding_now",   "UNDERGRAD", "createdAt:desc",     2, 25),
]


def collect_ids(refresh=False):
    """Return ({virtual_id: [cohorts]}, {virtual_id: list_item}).

    The list endpoint carries `launchInfo` (anti-sniper config, airdrop %, fee
    delegation) which the per-id detail endpoint omits, so we keep both.
    """
    found, list_items = {}, {}
    for label, status, sort, pages, size in SAMPLING_PLAN:
        got = 0
        for page in range(1, pages + 1):
            payload = list_virtuals(page, size, status, sort, refresh)
            if not payload or not payload.get("data"):
                break
            for item in payload["data"]:
                vid = item.get("id")
                if vid is None:
                    continue
                found.setdefault(vid, [])
                if label not in found[vid]:
                    found[vid].append(label)
                list_items[vid] = item
                got += 1
        print(f"  cohort {label:16s} -> {got} rows (running unique: {len(found)})")
    return found, list_items


# ------------------------------------------------------------- derivations ---
def to_float(x):
    try:
        if x is None or x == "":
            return None
        return float(x)
    except (TypeError, ValueError):
        return None


def parse_ts(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def hours_between(a, b):
    ta, tb = parse_ts(a), parse_ts(b)
    if not ta or not tb:
        return None
    return round((tb - ta).total_seconds() / 3600.0, 4)


def wei_to_tokens(raw):
    """initialPurchasedAmount / virtualTokenValue are 18-dec fixed point strings."""
    v = to_float(raw)
    if v is None:
        return None
    return v / 1e18


def summarise_tokenomics(entries):
    """Split declared allocations into contract-enforced vs declared-only.

    A tokenomics entry is ENFORCED by the Virtuals unlocker only when it carries
    a `project.unlockerAddress` and on-chain `recipients`. Entries with
    isLocked=false / project=null are marketing statements, not code.
    """
    out = {
        "alloc_total": 0.0,
        "alloc_enforced": 0.0,
        "alloc_declared_only": 0.0,
        "team_alloc": None,
        "investor_alloc": None,
        "treasury_alloc": None,
        "community_alloc": None,
        "liquidity_alloc": None,
        "sniper_tax_buyback": None,
        "unlocker_address": None,
        "n_buckets": 0,
        "n_recipients": 0,
        "first_unlock": None,
        "last_unlock": None,
    }
    if not entries:
        return out
    firsts, lasts = [], []
    for e in entries or []:
        amt = to_float(e.get("amount")) or 0.0
        name = (e.get("name") or "").lower()
        proj = e.get("project") or {}
        recips = e.get("recipients") or []
        enforced = bool(proj.get("unlockerAddress")) and bool(recips)
        out["alloc_total"] += amt
        out["n_buckets"] += 1
        out["n_recipients"] += len(recips)
        if enforced:
            out["alloc_enforced"] += amt
            out["unlocker_address"] = proj.get("unlockerAddress")
        else:
            out["alloc_declared_only"] += amt

        def bump(field):
            out[field] = (out[field] or 0.0) + amt

        if "sniper" in name:
            bump("sniper_tax_buyback")
        elif "team" in name or "core contributor" in name or "contributor" in name:
            bump("team_alloc")
        elif "investor" in name or "angel" in name or "private" in name or "echo" in name:
            bump("investor_alloc")
        elif "treasury" in name or "foundation" in name or "safeguard" in name:
            bump("treasury_alloc")
        elif "liquidity" in name or "market making" in name:
            bump("liquidity_alloc")
        elif "community" in name or "ecosystem" in name or "emission" in name or "airdrop" in name:
            bump("community_alloc")

        for rel in e.get("releases") or []:
            st = parse_ts(rel.get("startsAt"))
            if st:
                firsts.append(st)
                dur = rel.get("duration") or 0
                unit = rel.get("durationUnit") or ""
                days = {"months": 30, "weeks": 7, "days": 1}.get(unit, 0) * dur
                lasts.append(st.timestamp() + days * 86400)
    if firsts:
        out["first_unlock"] = min(firsts).isoformat()
    if lasts:
        out["last_unlock"] = datetime.fromtimestamp(max(lasts), tz=timezone.utc).isoformat()
    return out


LAUNCH_FIELDS = [
    "virtual_id", "app_url", "project", "symbol", "chain", "status", "category", "factory",
    "cohorts", "created_at", "launched_at", "lp_created_at", "hours_to_graduation",
    "token_address", "pre_token_pair", "lp_address", "airdrop_merkle_distributor",
    "unlocker_address", "creator_wallet",
    "total_supply", "circulating_supply", "float_pct",
    "price_in_virtual", "mcap_in_virtual", "fdv_in_virtual", "mcap_fdv_ratio",
    "liquidity_usd", "volume_24h_usd", "virtuals_pool_vol_24h",
    "volume_to_liquidity", "mcap_virtual_to_liquidity_usd",
    "holder_count", "holder_count_pct_24h", "top10_holder_pct", "dev_holding_pct",
    "price_change_24h_pct",
    "alloc_total", "alloc_enforced", "alloc_declared_only", "alloc_enforced_pct_of_supply",
    "team_alloc", "investor_alloc", "treasury_alloc", "community_alloc", "liquidity_alloc",
    "sniper_tax_buyback", "vesting_buckets", "vesting_recipients",
    "first_unlock", "last_unlock", "has_unlocked",
    "initial_purchased_tokens", "founder_prebuy_virtual",
    "launch_mode", "anti_sniper_tax_type", "airdrop_percent", "is_project_60days",
    "launch_radar_enabled", "needs_acf", "fee_delegation_type", "fee_delegation_vault",
    "genesis_total_virtuals", "genesis_participants",
    "genesis_points", "genesis_status", "genesis_starts_at",
    "data_source", "fetched_at", "confidence",
]


def row_for(vid, cohorts, detail, genesis_by_vid, list_item=None):
    d = (detail or {}).get("data") or {}
    if not d:
        return None
    if list_item:  # merge in list-only fields (launchInfo)
        for k, v in list_item.items():
            if k not in d or d.get(k) in (None, ""):
                d[k] = v
    tk = summarise_tokenomics(d.get("tokenomics"))
    supply = to_float(d.get("totalSupply"))
    circ = to_float(d.get("circulatingSupply"))
    mcap = to_float(d.get("mcapInVirtual"))
    fdv = to_float(d.get("fdvInVirtual"))
    liq = to_float(d.get("liquidityUsd"))
    vol = to_float(d.get("volume24h"))
    g = genesis_by_vid.get(vid, {})
    li = d.get("launchInfo") or {}

    row = {
        "virtual_id": vid,
        "app_url": f"https://app.virtuals.io/virtuals/{vid}",
        "project": d.get("name"),
        "symbol": d.get("symbol"),
        "chain": d.get("chain"),
        "status": d.get("status"),
        "category": d.get("category"),
        "factory": d.get("factory"),
        "cohorts": "|".join(cohorts),
        "created_at": d.get("createdAt"),
        "launched_at": d.get("launchedAt"),
        "lp_created_at": d.get("lpCreatedAt"),
        "hours_to_graduation": hours_between(d.get("launchedAt"), d.get("lpCreatedAt")),
        "token_address": d.get("tokenAddress"),
        "pre_token_pair": d.get("preTokenPair"),
        "lp_address": d.get("lpAddress"),
        "airdrop_merkle_distributor": d.get("airdropMerkleDistributor"),
        "unlocker_address": tk["unlocker_address"],
        "creator_wallet": d.get("walletAddress"),
        "total_supply": supply,
        "circulating_supply": circ,
        "float_pct": round(circ / supply * 100, 3) if (circ and supply) else None,
        "price_in_virtual": wei_to_tokens(d.get("virtualTokenValue")),
        "mcap_in_virtual": mcap,
        "fdv_in_virtual": fdv,
        "mcap_fdv_ratio": round(mcap / fdv, 4) if (mcap and fdv) else None,
        "liquidity_usd": liq,
        "volume_24h_usd": vol,
        "virtuals_pool_vol_24h": to_float(d.get("virtualsPoolVol24h")),
        "volume_to_liquidity": round(vol / liq, 4) if (vol and liq) else None,
        "mcap_virtual_to_liquidity_usd": round(mcap / liq, 3) if (mcap and liq) else None,
        "holder_count": d.get("holderCount"),
        "holder_count_pct_24h": to_float(d.get("holderCountPercent24h")),
        "top10_holder_pct": to_float(d.get("top10HolderPercentage")),
        "dev_holding_pct": to_float(d.get("devHoldingPercentage")),
        "price_change_24h_pct": to_float(d.get("priceChangePercent24h")),
        "alloc_total": tk["alloc_total"] or None,
        "alloc_enforced": tk["alloc_enforced"] or None,
        "alloc_declared_only": tk["alloc_declared_only"] or None,
        "alloc_enforced_pct_of_supply": (
            round(tk["alloc_enforced"] / supply * 100, 3) if (supply and tk["alloc_enforced"]) else None
        ),
        "team_alloc": tk["team_alloc"],
        "investor_alloc": tk["investor_alloc"],
        "treasury_alloc": tk["treasury_alloc"],
        "community_alloc": tk["community_alloc"],
        "liquidity_alloc": tk["liquidity_alloc"],
        "sniper_tax_buyback": tk["sniper_tax_buyback"],
        "vesting_buckets": tk["n_buckets"] or None,
        "vesting_recipients": tk["n_recipients"] or None,
        "first_unlock": tk["first_unlock"],
        "last_unlock": tk["last_unlock"],
        "has_unlocked": (d.get("tokenomicsStatus") or {}).get("hasUnlocked"),
        "initial_purchased_tokens": wei_to_tokens(d.get("initialPurchasedAmount")),
        "founder_prebuy_virtual": wei_to_tokens(d.get("initialPurchase")),
        "launch_mode": li.get("launchMode"),
        "anti_sniper_tax_type": li.get("antiSniperTaxType"),
        "airdrop_percent": li.get("airdropPercent"),
        "is_project_60days": li.get("isProject60days"),
        "launch_radar_enabled": li.get("launchRadarEnabled"),
        "needs_acf": li.get("needAcf"),
        "fee_delegation_type": li.get("feeDelegationType"),
        "fee_delegation_vault": li.get("feeDelegationVaultAddress"),
        "genesis_total_virtuals": g.get("totalVirtuals"),
        "genesis_participants": g.get("totalParticipants"),
        "genesis_points": g.get("totalPoints"),
        "genesis_status": g.get("status"),
        "genesis_starts_at": g.get("startsAt"),
        "data_source": f"{API}/virtuals/{vid}",
        "fetched_at": (detail or {}).get("_fetched_at"),
        "confidence": "VERIFIED_API",
    }
    return row


def collect_geneses(pages, refresh=False):
    """Return ({virtual_id: genesis}, [genesis rows]) from /api/geneses."""
    by_vid, rows = {}, []
    for page in range(1, pages + 1):
        payload = list_geneses(page, 50, refresh)
        if not payload or not payload.get("data"):
            break
        for g in payload["data"]:
            v = g.get("virtual") or {}
            vid = v.get("id")
            rec = {
                "genesis_row_id": g.get("id"),
                "genesis_id": g.get("genesisId"),
                "virtual_id": vid,
                "app_url": f"https://app.virtuals.io/virtuals/{vid}" if vid else "",
                "project": v.get("name"),
                "symbol": v.get("symbol"),
                "status": g.get("status"),
                "genesis_address": g.get("genesisAddress"),
                "genesis_tx": g.get("genesisTx"),
                "starts_at": g.get("startsAt"),
                "ends_at": g.get("endsAt"),
                "total_virtuals_pledged": g.get("totalVirtuals"),
                "total_points": g.get("totalPoints"),
                "total_participants": g.get("totalParticipants"),
                "data_source": f"{API}/geneses",
            }
            rows.append(rec)
            if vid:
                by_vid[vid] = g
    return by_vid, rows


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})
    print(f"  wrote {path}  ({len(rows)} rows)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="ignore cache, re-fetch")
    ap.add_argument("--genesis-pages", type=int, default=6)
    ap.add_argument("--pin", default="41356,130418,129038,80805,37813,8290,111515,70972,92029",
                    help="always-include virtual ids (the ones we were told to study)")
    args = ap.parse_args()

    print("[1/4] Genesis raises ...")
    genesis_by_vid, genesis_rows = collect_geneses(args.genesis_pages, args.refresh)
    print(f"  {len(genesis_rows)} genesis records")

    print("[2/4] Sampling launches ...")
    ids, list_items = collect_ids(args.refresh)
    for pid in [int(x) for x in args.pin.split(",") if x.strip()]:
        ids.setdefault(pid, []).append("PINNED_CASE_STUDY")
    print(f"  {len(ids)} unique launches to detail-fetch")

    print("[3/4] Detail fetch ...")
    launches, vesting_rows = [], []
    for i, (vid, cohorts) in enumerate(sorted(ids.items()), 1):
        detail = get_virtual(vid, args.refresh)
        if not detail:
            continue
        row = row_for(vid, cohorts, detail, genesis_by_vid, list_items.get(vid))
        if not row:
            continue
        launches.append(row)
        d = detail.get("data") or {}
        for e in d.get("tokenomics") or []:
            proj = e.get("project") or {}
            recips = e.get("recipients") or []
            for rel in (e.get("releases") or [None]):
                vesting_rows.append({
                    "virtual_id": vid,
                    "app_url": f"https://app.virtuals.io/virtuals/{vid}",
                    "project": d.get("name"),
                    "symbol": d.get("symbol"),
                    "bucket": e.get("name"),
                    "description": (e.get("description") or "").replace("\n", " ")[:300],
                    "amount_tokens": to_float(e.get("amount")),
                    "pct_of_supply": (
                        round(to_float(e.get("amount")) / to_float(d.get("totalSupply")) * 100, 4)
                        if to_float(e.get("amount")) and to_float(d.get("totalSupply")) else None
                    ),
                    "is_locked_flag": e.get("isLocked"),
                    "enforced_onchain": bool(proj.get("unlockerAddress")) and bool(recips),
                    "unlocker_address": proj.get("unlockerAddress"),
                    "future_token_address": proj.get("futureTokenAddress"),
                    "tracker_token_address": proj.get("trackerTokenAddress"),
                    "recipient_count": len(recips),
                    "release_type": (rel or {}).get("type"),
                    "release_starts_at": (rel or {}).get("startsAt"),
                    "release_duration": (rel or {}).get("duration"),
                    "release_duration_unit": (rel or {}).get("durationUnit"),
                    "release_bips": (rel or {}).get("bips"),
                    "bucket_starts_at": e.get("startsAt"),
                    "data_source": f"{API}/virtuals/{vid}",
                })
        if i % 25 == 0:
            print(f"  ... {i}/{len(ids)}")

    print("[4/4] Writing datasets ...")
    launches.sort(key=lambda r: (r.get("mcap_in_virtual") or 0), reverse=True)
    write_csv(os.path.join(DATA, "launches.csv"), LAUNCH_FIELDS, launches)
    write_csv(os.path.join(DATA, "vesting.csv"), list(vesting_rows[0].keys()) if vesting_rows else ["virtual_id"], vesting_rows)
    write_csv(os.path.join(DATA, "genesis.csv"), list(genesis_rows[0].keys()) if genesis_rows else ["genesis_id"], genesis_rows)

    holders = [{
        "virtual_id": r["virtual_id"], "app_url": r["app_url"], "project": r["project"], "symbol": r["symbol"],
        "holder_count": r["holder_count"], "top10_holder_pct": r["top10_holder_pct"],
        "dev_holding_pct": r["dev_holding_pct"], "float_pct": r["float_pct"],
        "circulating_supply": r["circulating_supply"], "total_supply": r["total_supply"],
        "data_source": r["data_source"],
    } for r in launches]
    write_csv(os.path.join(DATA, "holders.csv"), list(holders[0].keys()) if holders else ["virtual_id"], holders)

    liquidity = [{
        "virtual_id": r["virtual_id"], "app_url": r["app_url"], "project": r["project"], "symbol": r["symbol"],
        "chain": r["chain"], "factory": r["factory"], "lp_address": r["lp_address"],
        "lp_created_at": r["lp_created_at"], "liquidity_usd": r["liquidity_usd"],
        "volume_24h_usd": r["volume_24h_usd"], "volume_to_liquidity": r["volume_to_liquidity"],
        "mcap_in_virtual": r["mcap_in_virtual"], "fdv_in_virtual": r["fdv_in_virtual"],
        "mcap_virtual_to_liquidity_usd": r["mcap_virtual_to_liquidity_usd"],
        "hours_to_graduation": r["hours_to_graduation"], "data_source": r["data_source"],
    } for r in launches]
    write_csv(os.path.join(DATA, "liquidity.csv"), list(liquidity[0].keys()) if liquidity else ["virtual_id"], liquidity)

    meta = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "launches": len(launches),
        "vesting_rows": len(vesting_rows),
        "genesis_rows": len(genesis_rows),
        "sampling_plan": [dict(zip(["label", "status", "sort", "pages", "page_size"], p)) for p in SAMPLING_PLAN],
        "api_base": API,
    }
    with open(os.path.join(DATA, "collection_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
