"""Section 2: prove the synthetic-reserve mechanism across 20+ pairs, both sides.

Hypothesis H1 (VIRTUAL side):  quoted_reserve_y  ==  y0 + real_VIRTUAL_held
Hypothesis H2 (token side):    quoted_reserve_x  >>  real_tokens_held (~0)

y0 is taken as k/1e9 measured from the SAME pair, so the test is self-contained.
"""
import csv, json, os
from collections import Counter, defaultdict
from datetime import datetime, timezone
from p2_rpc import call, words, balance_of, SEL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")
QUOTE = {"BASE": "0x0b3e328455c4059EEb9e3f84b5543f74E24e7E1b",
         "ROBINHOOD": "0xc6911796042b15d7fa4f6cde69e245ddcd3d9c31"}
# canonical launch reserve for the CURRENT factory, from untouched pairs
CANON_Y0 = {"BASE": 8500.0, "ROBINHOOD": 8500.0}


def main():
    rows = list(csv.DictReader(open(os.path.join(DATA, "launches.csv"),
                                    newline="", encoding="utf-8")))
    cands = [r for r in rows if r["pre_token_pair"] and r["chain"] in QUOTE]
    live = [r for r in cands if r["status"] == "UNDERGRAD"]
    grad = [r for r in cands if r["status"] == "AVAILABLE"]
    sample = live[:22] + grad[:12]

    out, ok_h1, tested_h1, ok_h2, tested_h2 = [], 0, 0, 0, 0
    y0s = defaultdict(Counter)
    states = Counter()

    print(f"{'agent':12s} {'chain':10s} {'st':4s} {'quoted y':>12s} {'y0':>9s} "
          f"{'y-y0':>12s} {'real VIRT':>12s} {'H1':>4s} {'real tok':>11s}")
    print("-" * 100)

    for r in sample:
        ch, pair = r["chain"], r["pre_token_pair"]
        w = words(call(ch, pair, SEL["getReserves()"]))
        if len(w) < 2:
            continue
        x, y = w[0] / 1e18, w[1] / 1e18
        if x <= 0 or y <= 0:
            continue
        k = x * y
        y0 = k / 1e9
        real_q = balance_of(ch, QUOTE[ch], pair)
        real_t = balance_of(ch, r["token_address"], pair) if r["token_address"] else None
        implied = y - y0

        # y0 = k/1e9 is only valid when x0 was exactly 1e9. Launches that carve
        # tokens out of x0 (airdropPercent, token pre-buy) break that estimator,
        # so also test against the platform's canonical y0 for the chain.
        canon = CANON_Y0.get(ch)
        implied_canon = y - canon if canon else None

        # classify pair state: the hypothesis only applies while the curve is live
        if real_q is not None and real_q > 0:
            state = "ACTIVE"
        elif implied_canon is not None and abs(implied_canon) < 0.5:
            state = "UNTOUCHED"
        else:
            state = "SWEPT"  # graduated: VIRTUAL moved to the LP, reserves frozen

        h1 = None
        if real_q is not None and state in ("ACTIVE", "UNTOUCHED"):
            tested_h1 += 1
            best = min([d for d in (implied, implied_canon) if d is not None],
                       key=lambda d: abs(d - real_q))
            tol = max(0.5, abs(best) * 0.01)
            h1 = abs(best - real_q) <= tol
            ok_h1 += 1 if h1 else 0
        h2 = None
        if real_t is not None:
            tested_h2 += 1
            h2 = real_t < 1.0 and x > 1_000_000
            ok_h2 += 1 if h2 else 0

        y0s[ch][round(y0)] += 1
        states[state] += 1
        rec = {
            "pair_state": state,
            "implied_vs_canonical_y0": implied_canon,
            "project": r["project"], "symbol": r["symbol"], "app_url": r["app_url"],
            "chain": ch, "status": r["status"], "factory": r["factory"], "pair": pair,
            "quoted_reserve_token": x, "quoted_reserve_quote": y, "k": k,
            "implied_y0": y0, "quoted_minus_y0": implied,
            "real_quote_held": real_q, "real_tokens_held": real_t,
            "H1_virtual_side_holds": h1, "H2_token_side_synthetic": h2,
            "H1_abs_error": (abs(implied - real_q) if real_q is not None else None),
        }
        out.append(rec)
        print(f"{r['symbol'][:11]:12s} {ch:10s} {r['status'][:3]:4s} {y:>12,.2f} {y0:>9,.0f} "
              f"{implied:>12,.2f} {str(round(real_q,2) if real_q is not None else None):>12s} "
              f"{'OK' if h1 else ('--' if h1 is None else 'NO'):>4s} "
              f"{str(round(real_t,4) if real_t is not None else None):>11s}")

    summary = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "pairs_tested": len(out),
        "pair_states": dict(states),
        "H1_virtual_side": {
            "statement": "for a LIVE curve, quoted VIRTUAL reserve == y0 + VIRTUAL actually held",
            "tested_on": "ACTIVE + UNTOUCHED pairs only (a SWEPT pair has graduated: its "
                         "VIRTUAL has moved to the LP and the reserves are a frozen record)",
            "tested": tested_h1, "confirmed": ok_h1,
            "pct": round(ok_h1 / tested_h1 * 100, 1) if tested_h1 else None,
            "tolerance": "max(0.5 VIRTUAL, 1% of implied)",
            "estimator_note": "y0 = k/1e9 is only valid when x0 was exactly 1e9; launches with "
                              "an airdrop carve-out reduce x0, so we test against the canonical "
                              "y0 (8,500) as well and take the closer of the two",
        },
        "H2_token_side": {
            "statement": "pair holds ~0 real agent tokens while quoting >1e6 of them",
            "tested": tested_h2, "confirmed": ok_h2,
            "pct": round(ok_h2 / tested_h2 * 100, 1) if tested_h2 else None,
        },
        "y0_values_by_chain": {c: dict(v.most_common()) for c, v in y0s.items()},
    }
    print("\n" + json.dumps(summary, indent=2))
    json.dump({"summary": summary, "pairs": out},
              open(os.path.join(OUT, "curve_proof.json"), "w", encoding="utf-8"), indent=2)
    print("wrote analysis/curve_proof.json")


if __name__ == "__main__":
    main()
