# Executive Summary — Virtuals launch mechanics & capital efficiency

**Date:** 2026-08-16 · **VIRTUAL/USD:** $0.559582 ·
**Sample:** 250 launches (148 graduated, 98 on-curve) drawn from 79,788 agents,
plus 300 Genesis raises, plus 30 bonding pairs read directly on Base mainnet.

**Sources:** the live app API (`api.virtuals.io`) and Base mainnet `eth_call`.
The published whitepaper was deliberately **not** used — several of its headline
numbers are stale, and at least one (Genesis) describes a mechanism that is no
longer running.

---

## 1. How a Virtuals launch actually works

A founder creates an agent for **$0**. The token opens on a synthetic
constant-product curve `x·y = k` with `x0 = 1,000,000,000` tokens and
`y0 = 8,500 VIRTUAL`.

**`y0` is fictional.** Nobody deposits it. We proved this by comparing each
pair's quoted reserve to the VIRTUAL it actually holds:

| Agent | quoted reserve | VIRTUAL actually held | `reserve − y0` |
|---|---|---|---|
| CHESUS | 6,248.00 | **248.12** | 248.00 |
| QVL | 6,053.19 | **53.19** | 53.19 |
| WSBAI | 6,013.17 | **13.17** | 13.17 |

Real capital in the curve = `y − y0`, exactly. The 8,500 baseline is an
accounting subsidy that lets the token open at a $4,756 valuation with zero
capital committed by anyone.

The token side is synthetic too: pairs hold **0.0 real agent tokens**. Curve
displacement is a pricing device, not a record of who owns what.

## 2. How much capital is really required

**To graduate: ~42,000 VIRTUAL ≈ $23,500 — and it does not have to be yours.**

Measured on-chain across fixed-threshold launches, graduation triggers at:
AIDOG 42,028 · 1000X 42,071 · CPHY 42,144 · NOX 42,159 · TIBBIR 42,336 ·
WIRE 42,655 VIRTUAL.

**What the founder actually pays:**

- **66.3%** of launches commit **zero** founder capital.
- Median pre-buy among those who do pay: **12,122 VIRTUAL ≈ $6,783**.
- Real examples: [Veyronn](https://app.virtuals.io/virtuals/129038) **$468** ·
  [bunnyOS](https://app.virtuals.io/virtuals/80805) **$56** ·
  [rootAI](https://app.virtuals.io/virtuals/92029) **$4,361** ·
  [Karma](https://app.virtuals.io/virtuals/111515) **$6,783** ·
  [Strike Robot](https://app.virtuals.io/virtuals/70972) **$9,157**.

**The upfront-capital problem the brief asks us to solve does not exist.**
It has already been engineered away by the platform.

## 3. Where the capital ends up

At graduation the bonding pair is drained to **0 tokens / 0 VIRTUAL**
(verified on REPPO) and everything moves into a Uniswap V2 pool whose LP is
locked for ten years.

Capital pushed *through* the curve is largely **recoverable**, not locked: a
round trip (buy then immediately sell everything back) costs **1.99%** — two
crossings of the 1% fee. Your own slippage cancels out. The permanently
committed capital is only what ends up as the cash side of the LP.

[HALO's](https://app.virtuals.io/virtuals/130418) pool holds **835,679 VIRTUAL
(~$467,606)** against a **$48.3M FDV** — roughly **103:1**.

## 4. How tokens are distributed, and how vesting really works

There is a platform default and almost everyone takes it:

| Bucket | Projects | Median % of supply | Schedule |
|---|---|---|---|
| Team | 71 | **25.0%** | 6-month linear after a 12-month cliff |
| Sniper Tax Buyback for Team | 76 | 2.67% | 9-month linear after a 3-month cliff |
| Team Initial Buy | 21 | 6.0% | 6-month linear |
| Treasury | 16 | 10.0% | 12 months |

**The critical distinction: enforced vs declared.** A bucket is only real when
`project.unlockerAddress` is set and `recipients` is non-empty.

- **104 projects** enforce vesting through a per-project Unlocker contract.
- **6 projects declare a schedule with no contract behind it.**

[HALO](https://app.virtuals.io/virtuals/130418) is the clearest case. Its page
says core contributors have a *"12-month cliff, then 24-month linear vest,
nothing at TGE"* for 250M tokens. The API shows `isLocked: false`,
`project: null`, `recipients: []` on **all four** of its buckets. Nothing stops
those tokens moving tomorrow.

[REPPO](https://app.virtuals.io/virtuals/41356) is the opposite: 12 buckets,
55.86% of supply, every one enforced, 14 named investor wallets, real cliffs —
and `amountClaimed` is still null on every recipient. **Allocated ≠ circulating
≠ unlocked ≠ sold**, and REPPO shows all four differing at once.

## 5. The anti-sniper tax is an unremarked funding channel

76 of ~110 projects carry a "Sniper Tax Buyback for Team" bucket — a decaying
launch tax whose proceeds buy the token back and vest to the team over 9 months.
Median **2.67%** of supply, maximum observed **55.06%**.

It costs the founder nothing; early traders fund it. But it is **inversely
related to how organically you launch**:

| Agent | Time to graduate | Sniper tax to team |
|---|---|---|
| [Veyronn](https://app.virtuals.io/virtuals/129038) | 7 min | 46,556,275 (4.66%) |
| [Strike Robot](https://app.virtuals.io/virtuals/70972) | 1h 38m | 86,492,600 (8.65%) |
| [rootAI](https://app.virtuals.io/virtuals/92029) | 1h 38m | 75,020,183 (7.50%) |
| [bunnyOS](https://app.virtuals.io/virtuals/80805) | **10 days** | **70,355 (0.01%)** |

A slow, organic launch forfeits this entirely.

## 6. What successful launches did — and what "success" is worth

Graduation is trivial: **median time to graduate is 19.9 minutes** (n=96 with
reliable timestamps); 57% graduate inside an hour.

Liquidity afterwards is thin: **median $59,339**, 25th percentile $15,656.
Only 10 of 147 graduated agents hold more than $500k.

And liquidity is not a market. Median daily turnover is **0.96%**. **68
graduated agents** hold more than $3,000 of liquidity yet trade **under $50 a
day**:

| Agent | Liquidity | 24h volume |
|---|---|---|
| [GAME](https://app.virtuals.io/virtuals/273) | $1,777,249 | **$590** |
| [LUNA](https://app.virtuals.io/virtuals/68) | $1,428,137 | **$923** |
| [CONVO](https://app.virtuals.io/virtuals/272) | $655,026 | **$2.46** |
| [IONA](https://app.virtuals.io/virtuals/69) | $414,444 | **$0.00** |
| [OLYN](https://app.virtuals.io/virtuals/70) | $364,137 | **$0.00** |

These are Virtuals' own flagship agents. Deep pools, dead order flow.

The genuine exceptions have products behind them:
[TIBBIR](https://app.virtuals.io/virtuals/18820) $3.30M liquidity / $1.51M daily
(46% turnover) · [REPPO](https://app.virtuals.io/virtuals/41356) $1.01M / $126k
(12.5%) · [Fabric Protocol](https://app.virtuals.io/virtuals/45520) $394k / $247k
(63%).

## 7. What failed launches did

Nothing distinguishes them structurally. Failed and successful launches use the
same template, the same 25% team vest, the same curve. Our cohort split by
liquidity shows the difference is **demand, not design**:

| Cohort | n | Median liquidity | Median 24h vol | Median holders | Median top-10 |
|---|---|---|---|---|---|
| A — major (>$1M) | 6 | $1,317,247 | $45,337 | 348,346 | 53.5% |
| B — mid ($100k–1M) | 44 | $177,130 | $4,527 | 6,242 | 78.4% |
| C — small ($10–100k) | 81 | $26,310 | **$7.76** | 386 | 96.6% |
| D — dead (<$10k) | 17 | $8,274 | **$0.19** | 186 | 98.5% |

Note cohort C's median volume: **$7.76 per day**. Concentration rises and holder
count collapses as you go down the table. There is no capital structure that
fixes this.

**Genesis — the mechanism the whitepaper still centres on — failed 47.3% of the
time** (142 of 300 records; 32 more cancelled) and is no longer running:
`STARTED` and `INITIALIZED` both return zero. The last genuine raises were
October 2025.

## 8. Is a lower-capital launch viable?

**Yes, and it is already the default.** But that answers the wrong question.

Our model puts minimum viable liquidity — the pool needed to absorb a
0.5%-of-market-cap trade inside 2% price impact at 20% float — at **9.8% of
FDV**, regardless of size:

| FDV | Circulating mcap | Liquidity required |
|---|---|---|
| $1M | $200,000 | $98,000 |
| $10M | $2,000,000 | $980,000 |
| $50M | $10,000,000 | $4,900,000 |

Only the cash half is outside money, so a $10M FDV launch needs roughly
**$490,000 of real capital** to trade properly. HALO is running at $467,606 —
right at that line, and it is trading.

Note what happens to the **Virtuals default** (72% float, ~6% liquidity): a
reference trade moves price **10.7%**. The standard template does not produce a
functional market at scale. The low-float structures do:

| Scenario | Float | LP % of FDV | Cash side | Price impact |
|---|---|---|---|---|
| S1 ultra-low float | 5% | 5% | $250,000 | 0.99% ✅ |
| S2 low float | 10% | 10% | $500,000 | 0.99% ✅ |
| S3 moderate | 20% | 10% | $500,000 | 1.96% ✅ |
| S5 Virtuals default | 72% | 6% | $300,000 | **10.71% ❌** |

## 9. What structure looks most attractive

The evidence points at **Strike Robot's** shape, not HALO's:
[70972](https://app.virtuals.io/virtuals/70972) — 7 contract-enforced buckets,
69.65% of supply allocated, **39.9% float**, $376,735 liquidity, 21,287 holders,
and an 8.65% sniper-tax buyback that cost the founder nothing on a $9,157 stake.

Low float is the right lever. It should be **contract-enforced** (REPPO/Strike
Robot), not merely stated (HALO), because enforcement is the only part of this
that a counterparty can verify — and it is free.

## 10. What we still need to confirm with Virtuals

1. Is skipping the Unlocker on `ERC20_PRO` (HALO's position) permitted policy or
   an unregistered schedule?
2. Who custodies graduated LP tokens, and under what instrument? We confirmed
   the LP is **not** burned but could not identify the holder.
3. Is `y0` (3,150 / 5,700 / 6,300 / 8,500 all observed) founder-configurable on
   `BONDING_V5`, and what is the permitted range?
4. Is Genesis retired, paused, or invite-only?
5. What is the `ROBINHOOD` chain, and does the Unlocker architecture apply there?
6. Are external market makers and project-controlled secondary liquidity
   permitted alongside the locked graduation LP?

---

## The one-line answer

**The upfront-capital barrier this project was formed to attack has already been
removed — a graduated market costs a founder about $500.** What is scarce on
Virtuals is not capital, it is **order flow**: 68 graduated agents sit on real
liquidity and trade under $50 a day. Any product we build should target
distribution and market quality, not cheaper bonding.
