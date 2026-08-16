"""
Virtuals launch economics - reproducible model.

Everything here is derived from parameters measured on-chain (see
research/curve.py -> analysis/curve.json) and from the live app API
(research/collect.py -> data/virtuals/launches.csv).

Change the assumptions in CONFIG and re-run:
    python analysis/virtuals_economics.py
    python analysis/virtuals_economics.py --json > analysis/model_output.json

Core mechanic (VERIFIED on-chain):
  The bonding pair is a constant-product AMM over *virtual* reserves:
      x * y = k        x = agent tokens, y = VIRTUAL
  At launch x0 = 1e9 tokens and y0 is a fictional VIRTUAL reserve that
  nobody deposits (measured: 8,500 for current BONDING_V5).
  Real capital in the curve at any moment = y - y0.
  Confirmed by comparing pair reserves to the pair's actual VIRTUAL balance:
      CHESUS  reserve y=6,248.0  real VIRTUAL held=248.12  y0=6,000  -> exact
      QVL     reserve y=6,053.2  real VIRTUAL held= 53.19  y0=6,000  -> exact

IMPORTANT CAVEAT on `tokens_sold`:
  The pair holds real VIRTUAL but essentially ZERO real agent tokens
  (measured: 0.0 for every V2/V4/V5 pair, dust <1 token for V1). The token
  side of the curve is an accounting device that sets price only. So
  `tokens_sold` / `pct_of_supply` below describe curve displacement, NOT the
  real ownership split - that is set by the project's tokenomics table and
  settled at graduation. Do not read "83% of supply sold" as 83% going to
  buyers. Real float is reported separately as circulatingSupply.
"""
import argparse
import json
import math

# --------------------------------------------------------------------- CONFIG
CONFIG = {
    # Curve parameters, measured on-chain per factory version (analysis/curve.json)
    "factories": {
        "BONDING_V5_current": {"x0": 1e9, "y0": 8500.0},   # today's default on Base
        "BONDING_V5_alt":     {"x0": 1e9, "y0": 3150.0},   # seen on several 2026 launches
        "BONDING_V4":         {"x0": 1e9, "y0": 5700.0},
        "BONDING_V2":         {"x0": 1e9, "y0": 6300.0},
        "BONDING_V1":         {"x0": 1e9, "y0": 6000.0},
    },
    "default_factory": "BONDING_V5_current",
    "virtual_usd": 0.559582,          # CoinGecko spot 2026-08-16, cache/raw/gecko_virtual.json
    "trading_fee_pct": 1.0,           # 1% swap fee observed leaking from k on live pairs
    "graduation_virtual_floor": 42000.0,  # measured cluster for fixed-threshold factories
    # Observed medians from our 248-launch sample (data/virtuals/launches.csv)
    "observed": {
        "median_post_grad_liquidity_usd": 59339.22,
        "p25_post_grad_liquidity_usd": 15655.64,
        "median_daily_turnover": 0.0096,      # volume24h / liquidity
        "median_team_alloc_pct": 25.0,
        "median_hours_to_graduation": 0.1247,
        "pct_zero_founder_prebuy": 66.3,
        "median_founder_prebuy_virtual": 12122.0,
    },
}


# ----------------------------------------------------------------- curve math
class Curve:
    """Constant-product curve over virtual reserves: x*y = k."""

    def __init__(self, x0, y0, fee_pct=1.0):
        self.x0, self.y0 = float(x0), float(y0)
        self.k = self.x0 * self.y0
        self.fee = fee_pct / 100.0
        self.x, self.y = self.x0, self.y0

    # --- state
    @property
    def price(self):
        """Marginal price in VIRTUAL per token."""
        return self.y / self.x

    @property
    def real_capital_in(self):
        """VIRTUAL actually contributed by buyers (the fictional y0 excluded)."""
        return self.y - self.y0

    @property
    def tokens_sold(self):
        return self.x0 - self.x

    @property
    def fdv_virtual(self):
        return self.price * self.x0

    # --- actions
    def buy(self, virtual_in):
        """Spend `virtual_in` VIRTUAL, return tokens received."""
        net = virtual_in * (1 - self.fee)
        new_y = self.y + net
        new_x = self.k / new_y
        out = self.x - new_x
        self.x, self.y = new_x, new_y
        self.k = self.x * self.y
        return out

    def sell(self, tokens_in):
        """Sell `tokens_in` tokens, return VIRTUAL received (after fee)."""
        new_x = self.x + tokens_in
        new_y = self.k / new_x
        gross = self.y - new_y
        self.x, self.y = new_x, new_y
        self.k = self.x * self.y
        return gross * (1 - self.fee)

    def quote_buy(self, virtual_in):
        """Non-mutating: (tokens_out, avg_price, marginal_price_after)."""
        net = virtual_in * (1 - self.fee)
        new_y = self.y + net
        new_x = self.k / new_y
        out = self.x - new_x
        return out, (virtual_in / out if out else float("nan")), new_y / new_x


def virtual_to_graduate(x0, y0, floor=42000.0):
    """Curve state when the graduation floor of real VIRTUAL has been paid in."""
    c = Curve(x0, y0)
    y_at = y0 + floor
    x_at = c.k / y_at
    return {
        "virtual_in": floor,
        "usd_in": floor * CONFIG["virtual_usd"],
        "tokens_sold": x0 - x_at,
        "tokens_sold_pct": (x0 - x_at) / x0 * 100,
        "price_after_virtual": y_at / x_at,
        "price_multiple_from_launch": (y_at / x_at) / (y0 / x0),
        "fdv_virtual_after": (y_at / x_at) * x0,
        "fdv_usd_after": (y_at / x_at) * x0 * CONFIG["virtual_usd"],
    }


# ------------------------------------------------------------------ scenarios
def capital_ladder(factory=None, points=(10_000, 25_000, 50_000, 100_000, 250_000, 500_000, 1_000_000)):
    """USD in -> what the curve does. Analytical points, not thresholds."""
    fac = CONFIG["factories"][factory or CONFIG["default_factory"]]
    rows = []
    for usd in points:
        c = Curve(fac["x0"], fac["y0"], CONFIG["trading_fee_pct"])
        v_in = usd / CONFIG["virtual_usd"]
        tokens, avg_px, marg_px = c.quote_buy(v_in)
        rows.append({
            "usd_in": usd,
            "virtual_in": round(v_in, 2),
            "tokens_out": round(tokens, 2),
            "pct_of_supply": round(tokens / fac["x0"] * 100, 3),
            "avg_price_virtual": avg_px,
            "marginal_price_virtual": marg_px,
            "price_multiple_vs_launch": round(marg_px / (fac["y0"] / fac["x0"]), 2),
            "fdv_virtual_after": round(marg_px * fac["x0"], 2),
            "fdv_usd_after": round(marg_px * fac["x0"] * CONFIG["virtual_usd"], 2),
            "graduated": v_in >= CONFIG["graduation_virtual_floor"],
        })
    return rows


def recoverability(factory=None, buy_usd=50_000):
    """How much of the capital pushed through the curve is recoverable?

    Buy in, then immediately sell the whole position back. The gap is
    fee + slippage: capital that is *spent*, not merely parked.
    """
    fac = CONFIG["factories"][factory or CONFIG["default_factory"]]
    c = Curve(fac["x0"], fac["y0"], CONFIG["trading_fee_pct"])
    v_in = buy_usd / CONFIG["virtual_usd"]
    tokens = c.buy(v_in)
    v_back = c.sell(tokens)
    return {
        "usd_in": buy_usd,
        "virtual_in": round(v_in, 2),
        "tokens_bought": round(tokens, 2),
        "virtual_returned_if_fully_sold": round(v_back, 2),
        "usd_returned": round(v_back * CONFIG["virtual_usd"], 2),
        "round_trip_loss_usd": round((v_in - v_back) * CONFIG["virtual_usd"], 2),
        "round_trip_loss_pct": round((v_in - v_back) / v_in * 100, 3),
        "note": "loss is fee + own price impact; the principal is NOT locked, it is recoverable minus this",
    }


def price_impact(liquidity_usd, trade_usd):
    """Constant-product price impact for a trade against a two-sided pool.

    For x*y=k with pool value L (both sides, USD), one side holds L/2.
    impact = trade / (side + trade)
    """
    side = liquidity_usd / 2.0
    return trade_usd / (side + trade_usd)


def min_viable_liquidity(fdv_usd_points=(1e6, 5e6, 10e6, 25e6, 50e6, 100e6),
                         float_pct=20.0, max_impact_pct=2.0, target_trade_usd=None):
    """Liquidity needed so a 'normal' trade moves price less than max_impact.

    Normal trade sizing: default 0.5% of circulating market cap, floored at $1k.
    Derived from L = 2 * trade * (1-i)/i.
    """
    out = []
    for fdv in fdv_usd_points:
        mcap = fdv * float_pct / 100.0
        trade = target_trade_usd or max(1_000.0, mcap * 0.005)
        i = max_impact_pct / 100.0
        need_l = 2 * trade * (1 - i) / i
        out.append({
            "fdv_usd": fdv,
            "float_pct": float_pct,
            "circulating_mcap_usd": round(mcap, 2),
            "reference_trade_usd": round(trade, 2),
            "max_impact_pct": max_impact_pct,
            "required_liquidity_usd": round(need_l, 2),
            "liquidity_as_pct_of_mcap": round(need_l / mcap * 100, 2),
            "liquidity_as_pct_of_fdv": round(need_l / fdv * 100, 2),
            "daily_volume_capacity_usd": round(need_l * CONFIG["observed"]["median_daily_turnover"] * 100, 2),
        })
    return out


SCENARIOS = [
    {"name": "S1 ultra-low float",  "circulating_pct": 5,  "liquidity_pct": 5,  "vested_pct": 90},
    {"name": "S2 low float",        "circulating_pct": 10, "liquidity_pct": 10, "vested_pct": 80},
    {"name": "S3 moderate",         "circulating_pct": 20, "liquidity_pct": 10, "vested_pct": 70},
    {"name": "S4 high float",       "circulating_pct": 25, "liquidity_pct": 15, "vested_pct": 60},
    {"name": "S5 Virtuals default", "circulating_pct": 72, "liquidity_pct": 6,  "vested_pct": 25},
]


def sensitivity(fdv_usd=10_000_000, max_impact_pct=2.0):
    """Vary float/liquidity mix at a fixed FDV and score capital efficiency."""
    rows = []
    for s in SCENARIOS:
        mcap = fdv_usd * s["circulating_pct"] / 100.0
        # token-side of LP is minted, only the VIRTUAL side is real outside capital
        lp_total = fdv_usd * s["liquidity_pct"] / 100.0
        lp_cash = lp_total / 2.0
        ref_trade = max(1_000.0, mcap * 0.005)
        impact = price_impact(lp_total, ref_trade) * 100
        rows.append({
            "scenario": s["name"],
            "circulating_pct": s["circulating_pct"],
            "liquidity_pct_of_fdv": s["liquidity_pct"],
            "vested_locked_pct": s["vested_pct"],
            "fdv_usd": fdv_usd,
            "circulating_mcap_usd": round(mcap, 2),
            "lp_notional_usd": round(lp_total, 2),
            "cash_side_of_lp_usd": round(lp_cash, 2),
            "reference_trade_usd": round(ref_trade, 2),
            "price_impact_pct": round(impact, 3),
            "meets_impact_target": impact <= max_impact_pct,
            "mcap_per_cash_committed": round(mcap / lp_cash, 2) if lp_cash else None,
            "sell_capacity_before_10pct_drop_usd": round(lp_total / 2 * (1 / math.sqrt(0.9) - 1), 2),
        })
    return rows


def unlock_schedule(total_tokens, cliff_months, vest_months, tge_pct=0.0, months=36):
    """Reconstruct a monthly unlock curve (the shape Virtuals' unlocker encodes)."""
    out, cum = [], total_tokens * tge_pct / 100.0
    for m in range(months + 1):
        if m == 0:
            unlocked = cum
        elif m <= cliff_months:
            unlocked = cum
        else:
            steps = min(m - cliff_months, vest_months)
            unlocked = total_tokens * tge_pct / 100.0 + \
                (total_tokens - total_tokens * tge_pct / 100.0) * steps / vest_months
        out.append({"month": m, "unlocked_tokens": round(unlocked, 2),
                    "unlocked_pct": round(unlocked / total_tokens * 100, 3)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fdv", type=float, default=10_000_000)
    args = ap.parse_args()

    fac_name = CONFIG["default_factory"]
    fac = CONFIG["factories"][fac_name]
    launch_price = fac["y0"] / fac["x0"]

    result = {
        "config": CONFIG,
        "launch_state": {
            "factory": fac_name,
            "x0_tokens": fac["x0"],
            "y0_virtual_fictional": fac["y0"],
            "k": fac["x0"] * fac["y0"],
            "launch_price_virtual_per_token": launch_price,
            "launch_fdv_virtual": fac["y0"],
            "launch_fdv_usd": round(fac["y0"] * CONFIG["virtual_usd"], 2),
            "founder_capital_required_usd": 0.0,
            "note": "y0 is a virtual reserve. No one deposits it. Founder cash to open a curve is zero.",
        },
        "graduation": virtual_to_graduate(fac["x0"], fac["y0"], CONFIG["graduation_virtual_floor"]),
        "capital_ladder": capital_ladder(fac_name),
        "recoverability": [recoverability(fac_name, u) for u in (10_000, 50_000, 250_000)],
        "min_viable_liquidity": min_viable_liquidity(),
        "sensitivity": sensitivity(args.fdv),
        "example_unlock_team_25pct": unlock_schedule(250_000_000, cliff_months=12, vest_months=6, tge_pct=0),
    }

    if args.json:
        print(json.dumps(result, indent=2))
        return

    v = CONFIG["virtual_usd"]
    print(f"\nVIRTUAL = ${v}   factory = {fac_name}")
    print("=" * 78)
    print("LAUNCH STATE")
    ls = result["launch_state"]
    print(f"  virtual reserves      x0={ls['x0_tokens']:,.0f} tokens   y0={ls['y0_virtual_fictional']:,.0f} VIRTUAL (fictional)")
    print(f"  launch price          {ls['launch_price_virtual_per_token']:.3e} VIRTUAL/token")
    print(f"  launch FDV            {ls['launch_fdv_virtual']:,.0f} VIRTUAL  = ${ls['launch_fdv_usd']:,.0f}")
    print(f"  founder cash needed   ${ls['founder_capital_required_usd']:,.0f}")

    print("\nGRADUATION (at the measured 42,000 VIRTUAL floor)")
    g = result["graduation"]
    print(f"  capital in            {g['virtual_in']:,.0f} VIRTUAL = ${g['usd_in']:,.0f}")
    print(f"  tokens sold off curve {g['tokens_sold']:,.0f}  ({g['tokens_sold_pct']:.1f}% of supply)")
    print(f"  price multiple        {g['price_multiple_from_launch']:.1f}x")
    print(f"  FDV after             ${g['fdv_usd_after']:,.0f}")

    print("\nCAPITAL LADDER (USD into the curve from launch)")
    print(f"  {'USD in':>10} {'VIRTUAL':>10} {'tokens out':>15} {'%supply':>8} {'px mult':>8} {'FDV after':>14}")
    for r in result["capital_ladder"]:
        print(f"  {r['usd_in']:>10,.0f} {r['virtual_in']:>10,.0f} {r['tokens_out']:>15,.0f} "
              f"{r['pct_of_supply']:>7.2f}% {r['price_multiple_vs_launch']:>7.1f}x ${r['fdv_usd_after']:>13,.0f}")

    print("\nIS THE CAPITAL RECOVERABLE?  (buy then immediately sell everything back)")
    for r in result["recoverability"]:
        print(f"  ${r['usd_in']:>9,.0f} in -> ${r['usd_returned']:>10,.0f} back   "
              f"loss ${r['round_trip_loss_usd']:>9,.0f} ({r['round_trip_loss_pct']:.2f}%)")

    print("\nMINIMUM VIABLE LIQUIDITY (<=2% impact on a 0.5%-of-mcap trade, 20% float)")
    print(f"  {'FDV':>12} {'mcap':>12} {'ref trade':>11} {'liquidity needed':>18} {'%FDV':>7}")
    for r in result["min_viable_liquidity"]:
        print(f"  ${r['fdv_usd']:>11,.0f} ${r['circulating_mcap_usd']:>11,.0f} ${r['reference_trade_usd']:>10,.0f} "
              f"${r['required_liquidity_usd']:>17,.0f} {r['liquidity_as_pct_of_fdv']:>6.2f}%")

    print(f"\nSENSITIVITY at FDV ${args.fdv:,.0f}")
    print(f"  {'scenario':22} {'float':>6} {'LP%':>5} {'LP notional':>13} {'cash side':>12} {'impact':>8} {'ok':>4}")
    for r in result["sensitivity"]:
        print(f"  {r['scenario']:22} {r['circulating_pct']:>5}% {r['liquidity_pct_of_fdv']:>4}% "
              f"${r['lp_notional_usd']:>12,.0f} ${r['cash_side_of_lp_usd']:>11,.0f} "
              f"{r['price_impact_pct']:>7.2f}% {'Y' if r['meets_impact_target'] else 'N':>4}")
    print()


if __name__ == "__main__":
    main()
