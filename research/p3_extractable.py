"""The bound that settles the hypothesis: how much can the 85% ever realise?

For a constant-product pool holding C cash and T tokens, selling H tokens yields
    proceeds = C * H / (T + H)
which tends to C as H grows. You can never extract more than the cash side, no
matter how many tokens you hold. Ownership does not create exit value; other
people's deposits do.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "analysis")
VUSD = 0.559582
FEE = 0.01


def curve_graduation(v_in, x0=1e9, y0=8500.0, fee=FEE):
    k = x0 * y0
    y = y0 + v_in * (1 - fee)
    x = k / y
    return {
        "virtual_in": v_in,
        "tokens_to_insta_bonder": x0 - x,
        "tokens_to_pool": x,
        "pool_cash_virtual": v_in,
        "price_virtual": y / x,
        "fdv_usd": (y / x) * x0 * VUSD,
    }


def proceeds(cash, pool_tokens, sell_tokens, fee=0.003):
    """Uniswap V2 constant product, 0.3% swap fee on the way out."""
    s = sell_tokens * (1 - fee)
    return cash * s / (pool_tokens + s)


rows = []
for v_in in (42_000, 60_000, 100_000, 145_000):
    g = curve_graduation(v_in)
    cash_usd = v_in * VUSD
    held = g["tokens_to_insta_bonder"]
    pool_t = g["tokens_to_pool"]
    fdv = g["fdv_usd"]

    dump_all = proceeds(cash_usd, pool_t, held)
    # partial exits
    partials = {}
    for frac in (0.05, 0.10, 0.25, 0.50, 1.00):
        p = proceeds(cash_usd, pool_t, held * frac)
        partials[f"sell_{int(frac*100)}pct_of_holding"] = {
            "usd_out": round(p, 2),
            "notional_value_at_fdv": round(fdv * (held / 1e9) * frac, 2),
            "realised_vs_notional_pct": round(
                p / (fdv * (held / 1e9) * frac) * 100, 2) if frac else None,
        }

    rows.append({
        "capital_in_usd": round(cash_usd, 2),
        "fdv_at_graduation_usd": round(fdv, 2),
        "tokens_held_pct": round(held / 1e9 * 100, 2),
        "notional_value_of_holding_usd": round(fdv * held / 1e9, 2),
        "pool_cash_usd": round(cash_usd, 2),
        "pool_tokens_pct": round(pool_t / 1e9 * 100, 2),
        "max_extractable_if_dump_everything_usd": round(dump_all, 2),
        "net_vs_capital_in_usd": round(dump_all - cash_usd, 2),
        "realised_pct_of_notional": round(dump_all / (fdv * held / 1e9) * 100, 2),
        "partial_exits": partials,
    })

res = {
    "model": "single actor insta-bonds to graduation, then sells into the pool their own "
             "capital created, with NO outside buyers arriving",
    "hard_bound": "proceeds = C*H/(T+H) -> C. The cash side is the ceiling on all exits, "
                  "forever, regardless of how much supply is held.",
    "scenarios": rows,
}

json.dump(res, open(os.path.join(OUT, "extractable.json"), "w", encoding="utf-8"), indent=2)

print("=" * 100)
print("IF NO OUTSIDE BUYER EVER ARRIVES: what can the insider stack actually realise?")
print("=" * 100)
print(f"{'capital in':>12s} {'FDV created':>14s} {'holding %':>10s} {'notional value':>16s} "
      f"{'dump-all proceeds':>19s} {'net vs capital':>16s}")
for r in rows:
    print(f"${r['capital_in_usd']:>11,.0f} ${r['fdv_at_graduation_usd']:>13,.0f} "
          f"{r['tokens_held_pct']:>9.2f}% ${r['notional_value_of_holding_usd']:>15,.0f} "
          f"${r['max_extractable_if_dump_everything_usd']:>18,.0f} "
          f"${r['net_vs_capital_in_usd']:>15,.0f}")

print("\nPARTIAL EXITS at the $23,502 / $165,110 FDV case:")
base = rows[0]
print(f"  {'sell':>22s} {'notional':>14s} {'actually get':>14s} {'realised':>10s}")
for k, v in base["partial_exits"].items():
    print(f"  {k:>22s} ${v['notional_value_at_fdv']:>13,.0f} ${v['usd_out']:>13,.0f} "
          f"{v['realised_vs_notional_pct']:>9.1f}%")

print("\nwrote analysis/extractable.json")
