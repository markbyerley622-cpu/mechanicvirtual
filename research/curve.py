"""Derive the Virtuals bonding curve per factory version, on-chain.

Two things matter for the capital question:
  1. the VIRTUAL *reserve* the curve quotes against (accounting number), and
  2. the VIRTUAL the pair contract *actually holds* (real capital).
The gap between them is the "virtual reserve" subsidy - capital nobody supplied.

Outputs analysis/curve.json
"""
import csv, json, os, statistics as st
from collections import defaultdict
from datetime import datetime, timezone
from onchain import rpc, call, words, SEL, RPCS  # reuse RPC plumbing

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
os.makedirs(OUT, exist_ok=True)

VIRTUAL_BASE = "0x0b3e328455c4059EEb9e3f84b5543f74E24e7E1b"  # confirmed as tokenB on every Base pair
BAL = "0x70a08231"  # balanceOf(address)


def balance_of(token, holder):
    data = BAL + "0" * 24 + holder.lower().replace("0x", "")
    res = call(RPCS["BASE"], token, data)
    w = words(res)
    return w[0] / 1e18 if w else None


def main():
    rows = list(csv.DictReader(open(os.path.join(DATA, "launches.csv"), newline="", encoding="utf-8")))
    base = [r for r in rows if r["chain"] == "BASE" and r["pre_token_pair"]]

    # sample per factory, both states
    picks = []
    per = defaultdict(lambda: {"UNDERGRAD": 0, "AVAILABLE": 0})
    for r in base:
        st_ = r["status"]
        fac = r["factory"]
        if per[fac][st_] < 6:
            per[fac][st_] += 1
            picks.append(r)

    out = {"checked_at": datetime.now(timezone.utc).isoformat(),
           "virtual_token_base": VIRTUAL_BASE, "samples": []}

    for r in picks:
        pair = r["pre_token_pair"]
        w = words(call(RPCS["BASE"], pair, SEL["getReserves()"]))
        if len(w) < 2:
            continue
        rt, rv = w[0] / 1e18, w[1] / 1e18
        real_v = balance_of(VIRTUAL_BASE, pair)
        real_t = balance_of(r["token_address"], pair) if r["token_address"] else None
        k = rt * rv
        y0 = k / 1e9  # virtual VIRTUAL reserve at x0 = 1e9 tokens
        s = {
            "project": r["project"], "symbol": r["symbol"], "virtual_id": r["virtual_id"],
            "app_url": r["app_url"], "status": r["status"], "factory": r["factory"],
            "pair": pair,
            "reserve_token": round(rt, 4), "reserve_virtual": round(rv, 4),
            "k": k, "implied_y0_virtual": round(y0, 4),
            "virtual_raised_net_of_y0": round(rv - y0, 4),
            "tokens_sold_from_curve": round(1e9 - rt, 4),
            "real_virtual_held_by_pair": round(real_v, 4) if real_v is not None else None,
            "real_token_held_by_pair": round(real_t, 4) if real_t is not None else None,
            "virtual_subsidy": (round(rv - real_v, 4) if real_v is not None else None),
            "price_virtual_per_token": rv / rt if rt else None,
        }
        out["samples"].append(s)
        print(f"{s['factory']:16s} {s['status']:10s} {s['symbol'][:12]:12s} "
              f"k={k:.4g} y0={y0:>9.1f} rv={rv:>11.1f} realV={s['real_virtual_held_by_pair']} "
              f"sold={s['tokens_sold_from_curve']:>14,.0f}")

    # summarise per factory
    byfac = defaultdict(list)
    for s in out["samples"]:
        byfac[s["factory"]].append(s)
    summary = {}
    for fac, ss in byfac.items():
        ks = [s["k"] for s in ss]
        y0s = [s["implied_y0_virtual"] for s in ss]
        grads = [s for s in ss if s["status"] == "AVAILABLE"]
        summary[fac] = {
            "n": len(ss),
            "k_values": sorted(set(round(x, 0) for x in ks)),
            "median_k": st.median(ks),
            "median_implied_y0_virtual": round(st.median(y0s), 2),
            "initial_price_virtual_per_token": round(st.median(y0s) / 1e9, 12),
            "initial_fdv_virtual": round(st.median(y0s), 2),
            "graduated_samples": len(grads),
            "median_virtual_in_curve_at_grad": (
                round(st.median([g["virtual_raised_net_of_y0"] for g in grads]), 2) if grads else None),
            "median_tokens_sold_at_grad": (
                round(st.median([g["tokens_sold_from_curve"] for g in grads]), 0) if grads else None),
            "median_real_virtual_held": (
                round(st.median([s["real_virtual_held_by_pair"] for s in ss
                                 if s["real_virtual_held_by_pair"] is not None]), 2)
                if any(s["real_virtual_held_by_pair"] is not None for s in ss) else None),
        }
    out["per_factory"] = summary
    print("\n=== PER FACTORY ===")
    print(json.dumps(summary, indent=2))

    with open(os.path.join(OUT, "curve.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print("\nwrote analysis/curve.json")


if __name__ == "__main__":
    main()
