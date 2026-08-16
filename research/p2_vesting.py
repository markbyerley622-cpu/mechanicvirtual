"""Vesting enforcement audit -> LEVEL 0..4 classification.

LEVEL 0  no vesting declared at all
LEVEL 1  vesting displayed in the app, but no contract behind it
LEVEL 2  contract exists, but an admin can materially alter the schedule
LEVEL 3  contract-enforced, admin cannot alter the schedule
LEVEL 4  as 3, and independently verifiable (verified source + named recipients)

Reads the Unlocker implementation source to determine whether schedules are
mutable, then classifies every project in the dataset.
"""
import csv, json, os, re, urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from p2_rpc import get_code

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
CACHE = os.path.join(ROOT, "cache", "raw")
H = {"accept": "application/json", "user-agent": "virtuals-launch-research/2.0"}
RH_BS = "https://robinhoodchain.blockscout.com/api/v2"


def impl_of(code):
    m = re.search(r"363d3d373d3d3d363d73([0-9a-f]{40})5af43d", code or "", re.I)
    return "0x" + m.group(1) if m else None


def fetch_src(addr):
    key = os.path.join(CACHE, f"src_{addr.lower()}.json")
    if os.path.exists(key):
        try:
            return json.load(open(key, encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    try:
        req = urllib.request.Request(f"{RH_BS}/smart-contracts/{addr}", headers=H)
        d = json.loads(urllib.request.urlopen(req, timeout=45).read().decode())
    except Exception as exc:
        d = {"_error": str(exc)}
    json.dump(d, open(key, "w", encoding="utf-8"), indent=1)
    return d


def impl_any(code):
    """EIP-1167 and the compact 3d3d3d3d363d3d37363d73<addr> clone both used here."""
    for pat in (r"363d3d373d3d3d363d73([0-9a-f]{40})5af43d",
                r"3d3d3d3d363d3d37363d73([0-9a-f]{40})5af43d"):
        m = re.search(pat, code or "", re.I)
        if m:
            return "0x" + m.group(1)
    return None


def analyse_unlocker(rows):
    """Find an Unlocker, resolve its implementation, and read its mutability surface.

    NOTE: as of this run the Unlocker implementation is NOT source-verified on any
    reachable explorer (Base Blockscout 500s, Sourcify 503s, Robinhood Blockscout
    has no source). Mutability therefore stays UNRESOLVED and we must not claim
    schedules are immutable.
    """
    unlockers = [(r["chain"], r["unlocker_address"]) for r in rows
                 if r.get("unlocker_address")]
    info = {"probed": [], "mutability": None, "implementations": {}}
    for chain, a in dict.fromkeys(unlockers):
        code = get_code(chain, a)
        impl = impl_any(code)
        if impl:
            info["implementations"].setdefault(f"{chain}:{impl}", 0)
            info["implementations"][f"{chain}:{impl}"] += 1
        if chain != "ROBINHOOD":
            continue
        target = impl or a
        d = fetch_src(target)
        if d.get("is_verified"):
            abi = d.get("abi") or []
            fns = sorted({f.get("name") for f in abi if f.get("type") == "function"})
            src = d.get("source_code") or ""
            danger = {}
            for kw in ("cancel", "revoke", "setActual", "updateActual", "onlyOwner",
                       "AccessControl", "ADMIN_ROLE", "disable", "amendment", "amend"):
                n = len(re.findall(kw, src, re.I))
                if n:
                    danger[kw] = n
            info["probed"].append({
                "unlocker": a, "implementation": impl, "name": d.get("name"),
                "verified": True, "functions": fns, "keyword_hits": danger,
                "source_chars": len(src),
            })
            # pull the signature of any cancel/revoke style function
            for fn in ("cancel", "revoke", "createActual", "updateActual"):
                m = re.search(r"function\s+" + fn + r"\w*\s*\([^)]*\)[^{]*\{", src)
                if m:
                    info.setdefault("sensitive_functions", {})[fn] = re.sub(
                        r"\s+", " ", src[m.start():m.start() + 320]).strip()
            break
    return info


def main():
    rows = list(csv.DictReader(open(os.path.join(DATA, "launches.csv"),
                                    newline="", encoding="utf-8")))
    vest = list(csv.DictReader(open(os.path.join(DATA, "vesting.csv"),
                                    newline="", encoding="utf-8")))

    unl = analyse_unlocker(rows)
    print("=== UNLOCKER CONTRACT ===")
    print(json.dumps(unl, indent=2)[:2600])

    # can an admin cancel/alter? -> decides whether enforced projects are L2 or L3/L4
    probed = unl["probed"][0] if unl["probed"] else {}
    fns = set(probed.get("functions") or [])
    source_available = bool(probed.get("verified"))
    mutable = bool(fns & {"cancel", "revoke", "cancelActual", "updateActual",
                          "setActual", "amend", "disable"}) if source_available else None
    unl["mutability"] = {
        "source_available": source_available,
        "admin_can_cancel_or_alter": mutable,
        "evidence_functions": sorted(fns & {"cancel", "revoke", "cancelActual",
                                            "updateActual", "setActual", "amend", "disable"}),
        "note": ("UNRESOLVED - Unlocker implementation is not source-verified on any "
                 "reachable explorer, so we cannot separate LEVEL 2 from LEVEL 3"
                 if not source_available else "read from verified source"),
    }

    # ---- classify every project ------------------------------------------
    by_proj = defaultdict(list)
    for v in vest:
        by_proj[v["virtual_id"]].append(v)

    levels, out_rows = Counter(), []
    supply_by_level = Counter()
    for r in rows:
        vid = r["virtual_id"]
        bs = by_proj.get(vid, [])
        supply = float(r["total_supply"]) if r["total_supply"] else None
        if not bs:
            lvl, why = 0, "no tokenomics buckets published"
            locked_pct = 0.0
        else:
            enforced = [b for b in bs if b["enforced_onchain"] == "True"]
            declared = [b for b in bs if b["enforced_onchain"] != "True"]
            # de-dup buckets (vesting.csv has one row per release)
            def uniq(bl):
                seen, tot = set(), 0.0
                for b in bl:
                    k = (b["bucket"], b["amount_tokens"])
                    if k in seen:
                        continue
                    seen.add(k)
                    tot += float(b["amount_tokens"] or 0)
                return tot
            enf_tokens, dec_tokens = uniq(enforced), uniq(declared)
            locked_pct = round(enf_tokens / supply * 100, 2) if supply else None
            if not enforced:
                lvl, why = 1, "buckets published but none carry an unlocker + recipients"
            elif mutable:
                lvl, why = 2, "unlocker enforces, but admin retains alter/cancel authority"
            else:
                # Enforcement is proven (unlocker + named recipients on-chain), but the
                # Unlocker implementation is unverified, so immutability is NOT proven.
                # Report as 2/3 rather than overclaiming LEVEL 3.
                lvl = 23
                why = ("enforced on-chain via unlocker with named recipients; "
                       "immutability unproven (implementation source unavailable)")
        levels[lvl] += 1
        if supply and locked_pct:
            supply_by_level[lvl] += locked_pct
        out_rows.append({
            "virtual_id": vid, "project": r["project"], "symbol": r["symbol"],
            "app_url": r["app_url"], "chain": r["chain"], "factory": r["factory"],
            "status": r["status"], "level": lvl, "reason": why,
            "enforced_pct_of_supply": locked_pct,
            "declared_only_pct": (round(float(r["alloc_declared_only"] or 0) / supply * 100, 2)
                                  if supply and r.get("alloc_declared_only") else 0.0),
            "liquidity_usd": r["liquidity_usd"],
        })

    total = sum(levels.values())
    summary = {
        "projects_classified": total,
        "levels": {(f"LEVEL_{k}" if k != 23 else "LEVEL_2_OR_3"):
                   {"n": v, "pct": round(v / total * 100, 1)}
                   for k, v in sorted(levels.items())},
        "admin_can_alter_schedules": mutable,
        "mutability_note": unl["mutability"]["note"],
        "level_definitions": {
            "0": "no vesting declared",
            "1": "displayed but not contract-enforced",
            "2": "contract exists, admin can materially alter",
            "2_OR_3": "enforced on-chain; immutability unproven (impl source unavailable)",
            "3": "contract-enforced, immutable",
            "4": "contract-enforced, immutable, independently verifiable",
        },
    }
    l1 = [r for r in out_rows if r["level"] == 1]
    summary["level1_projects"] = [{"symbol": r["symbol"], "app_url": r["app_url"],
                                   "declared_only_pct": r["declared_only_pct"],
                                   "liquidity_usd": r["liquidity_usd"]} for r in l1]
    summary["level1_liquidity_usd"] = round(
        sum(float(r["liquidity_usd"] or 0) for r in l1), 2)

    print("\n=== CLASSIFICATION ===")
    print(json.dumps(summary, indent=2)[:3000])

    with open(os.path.join(DATA, "vesting_levels.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    json.dump({"unlocker": unl, "summary": summary},
              open(os.path.join(OUT, "vesting_levels.json"), "w", encoding="utf-8"), indent=2)
    print("\nwrote data/virtuals/vesting_levels.csv + analysis/vesting_levels.json")


if __name__ == "__main__":
    main()
