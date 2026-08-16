# Decision Memo — Virtuals launch structuring

**To:** Senior engineering · **Date:** 2026-08-16
**Evidence base:** 250 launches, 300 Genesis raises, 30 on-chain pair reads,
9 deep case studies. VIRTUAL = $0.559582.

---

# 1. What Virtuals actually does

Virtuals is a token launcher with a synthetic bonding curve and an opinionated
vesting default, now running mostly on `BONDING_V5`.

- Agent creation costs **$0**.
- The token opens on `x·y = k` with `x0 = 1e9`, `y0 = 8,500 VIRTUAL`.
  **`y0` is fictional** — measured against real pair balances, capital in the
  curve is exactly `y − y0` (CHESUS: reserve 6,248, holds 248.12).
- Pairs hold **zero real agent tokens** — the token side is pure accounting.
- At ~42,000 VIRTUAL of real inflow the agent graduates to a Uniswap V2 pool
  with a 10-year LP lock.
- A per-project **Unlocker** contract enforces vesting (`futureToken` +
  `trackerToken` + typed releases).

`launchInfo` exposes the real configuration surface: `launchMode`,
`antiSniperTaxType` (0–5), `airdropPercent`, `feeDelegation*`.

# 2. How much capital a launch really requires

| Line item | Amount |
|---|---|
| Create the agent | **$0** |
| Open the curve (`y0` is fictional) | **$0** |
| Reach graduation | ~42,000 VIRTUAL ≈ **$23,500**, paid by *whoever buys* |
| Founder pre-buy — 66.3% of launches | **$0** |
| Founder pre-buy — median of the rest | 12,122 VIRTUAL ≈ **$6,783** |

Observed founder spend: bunnyOS **$56** · Veyronn **$468** · rootAI **$4,361** ·
Karma **$6,783** · Strike Robot **$9,157**.

**A graduated, LP-locked, tradeable market costs a founder roughly $500.**

# 3. Where that capital ends up

- Capital through the curve is **~98% recoverable**. A full round trip costs
  **1.99%** — two crossings of the 1% fee; own-slippage cancels.
- The only permanently committed capital is the **cash side of the graduation
  LP**, locked 10 years.
- HALO's pool: 9,872,209 HALO + **835,679 VIRTUAL ($467,606)** against $48.3M
  FDV. LP is **not burned** (burn address holds 0) — it is held by a locker we
  could not identify.
- Fees: 1% on swaps, split creator/treasury.

"Bonded capital is locked forever" is **false**. Only the LP cash side is.

# 4. How tokens are distributed

Supply is 1e9 for 217 of 250 sampled launches. The default template:

| Bucket | Median % | Schedule | Projects |
|---|---|---|---|
| Team | **25.0%** | 12-mo cliff → 6-mo linear | 71 |
| Sniper Tax Buyback | 2.67% | 3-mo cliff → 9-mo linear | 76 |
| Team Initial Buy | 6.0% | 6-mo linear | 21 |
| Treasury | 10.0% | 12 mo | 16 |

Allocation has drifted hard in the founder's favour over 20 months:

| Launch | Date | Allocated to insiders |
|---|---|---|
| [SHEKEL](https://app.virtuals.io/virtuals/8290) | Dec 2024 | **0%** — pure fair launch |
| [Waveform](https://app.virtuals.io/virtuals/37813) | Sep 2025 | 85% |
| [REPPO](https://app.virtuals.io/virtuals/41356) | Nov 2025 | 55.9% |
| [Strike Robot](https://app.virtuals.io/virtuals/70972) | Apr 2026 | 69.7% |
| [Karma](https://app.virtuals.io/virtuals/111515) | Jul 2026 | 47.4% |
| [HALO](https://app.virtuals.io/virtuals/130418) | Aug 2026 | 100% declared / **0% enforced** |

# 5. How vesting actually works

Two mechanisms, only one of which is real.

**Enforced** — `project.unlockerAddress` set, `recipients` populated, typed
`releases`. 104 projects. Release types: LINEAR 271, IMMEDIATE 127. Durations
cluster at 6 months (102) and 9 months (77).

**Declared-only** — `isLocked: false`, `project: null`, `recipients: []`.
6 projects, including **all four of HALO's buckets**, whose page nonetheless
promises a 12-month cliff on 25% of supply.

Even enforced vesting does not mean sold: REPPO's `amountClaimed` is null or
`"0"` on **every** recipient nine months in. Track four distinct states —
**allocated / circulating / unlocked / sold**.

Watch: `IMMEDIATE` releases with a future date are cliff-then-dump.
Waveform released **250,000,000 (25%) in a single IMMEDIATE unlock** on
2025-12-18.

# 6. What successful software launches did

| Agent | Liquidity | 24h vol | Turnover | Holders | Float |
|---|---|---|---|---|---|
| [TIBBIR](https://app.virtuals.io/virtuals/18820) | $3,299,244 | $1,511,753 | **46%** | 74,287 | — |
| [Fabric Protocol](https://app.virtuals.io/virtuals/45520) | $393,640 | $246,775 | **63%** | 2,344 | — |
| [REPPO](https://app.virtuals.io/virtuals/41356) | $1,008,235 | $125,675 | 12.5% | 23,085 | 64.5% |
| [OpenGradient](https://app.virtuals.io/virtuals/72059) | $440,594 | $85,117 | 19.3% | 5,810 | — |
| [Strike Robot](https://app.virtuals.io/virtuals/70972) | $376,735 | $11,650 | 3.1% | 21,287 | **39.9%** |

Common factors: a shipped product, contract-enforced vesting, and turnover far
above the 0.96% median. **Not** larger launch capital.

# 7. What failed launches did

They did the same things. Cohort C (81 agents, $10–100k liquidity) has a median
volume of **$7.76/day**; cohort D (17 agents) **$0.19/day**.

**68 graduated agents hold >$3,000 liquidity and trade <$50/day** — including
GAME ($1.78M / $590), LUNA ($1.43M / $923), CONVO ($655k / $2.46),
IONA ($414k / $0.00), OLYN ($364k / $0.00).

Genesis failed **47.3%** of the time and is now switched off.

The failure mode is never insufficient launch capital. It is no demand.

# 8. The most capital-efficient structures observed

Market cap carried per dollar of liquidity (filtered to genuinely trading
markets):

| Agent | mcap $ per liq $ | Liquidity | 24h vol |
|---|---|---|---|
| [REKT](https://app.virtuals.io/virtuals/17445) | **251.7×** | $167,115 | $4,294 |
| [Fabric Protocol](https://app.virtuals.io/virtuals/45520) | 80.4× | $393,640 | $246,775 |
| [TIBBIR](https://app.virtuals.io/virtuals/18820) | 54.9× | $3,299,244 | $1,511,753 |
| [OpenGradient](https://app.virtuals.io/virtuals/72059) | 41.8× | $440,594 | $85,117 |
| [TOSHI](https://app.virtuals.io/virtuals/5700) | 35.9× | $1,206,357 | $76,339 |

High ratios are only meaningful alongside turnover. Fabric Protocol carries 80×
its liquidity *and* trades 63% of it daily — that is real efficiency. A high
ratio with no volume is just a thin market.

# 9. Can we reduce upfront bonding/liquidity?

**Yes — but there is nothing left to reduce.** Two thirds of launches already
commit zero founder capital, `y0` is fictional, graduation is funded by buyers,
and curve capital is 98% recoverable.

The binding constraint is **minimum viable liquidity for a functional market**,
which our model puts at **9.8% of FDV** (2% impact on a 0.5%-of-mcap trade at
20% float), of which half is outside cash:

| FDV | Liquidity needed | Cash side |
|---|---|---|
| $1M | $98,000 | $49,000 |
| $10M | $980,000 | $490,000 |
| $50M | $4,900,000 | $2,450,000 |

Reducing *that* is not capital engineering — it is either accepting a worse
market or bringing a market maker.

# 10. Three viable launch structures

### A — Platform default (Veyronn / bunnyOS)

| | |
|---|---|
| Initial capital | **$56 – $468** |
| Initial liquidity | $13k – $45k |
| Initial circulating | ~70% |
| Vesting | Team 25%, 12-mo cliff → 6-mo linear (enforced) |
| Advantages | Free, instant, permissionless, LP locked, sniper tax may gift 2–8% of supply |
| Risks | ~$13k liquidity supports no real trading; 98.6% top-10 concentration; 125 holders |
| Unknowns | Whether any organic demand ever arrives |

### B — Structured low-float, contract-enforced (Strike Robot)

| | |
|---|---|
| Initial capital | **~$9,157** founder pre-buy |
| Initial liquidity | $376,735 |
| Initial circulating | **39.9%** |
| Vesting | 7 enforced buckets, 69.7% allocated, 6–9 month streams |
| Advantages | Verifiable by counterparties; 21,287 holders; low float without misleading anyone; captured 8.65% of supply via sniper tax |
| Risks | 92.8% top-10 concentration; 3.1% turnover is still thin |
| Unknowns | Behaviour through the first large unlock |

### C — Declared-only low float (HALO)

| | |
|---|---|
| Initial capital | ~$467,606 cash side of LP |
| Initial liquidity | $950,304 |
| Initial circulating | ~30% (mcap/FDV 0.30) |
| Vesting | 100% of supply on a **stated** schedule, **0% enforced** |
| Advantages | $48.3M FDV on <$0.5M cash; 8.3% turnover on day 10 |
| Risks | Nothing prevents the 25% "12-month cliff" bucket moving tomorrow; 589 holders; 99.86% top-10; no track record |
| Unknowns | Whether Virtuals permits this or HALO simply hasn't registered |

# 11. Recommended structure

**Structure B — contract-enforced low float.**

Take the platform default, then deviate on two axes only:

1. **Float ~40%, not 72%.** The default produces 10.7% price impact on a
   reference trade; 40% float with proportionate liquidity produces ~2%.
2. **Every bucket through the Unlocker.** Enforcement is free and is the only
   claim a counterparty can verify. HALO's structure gets the same economics
   and forfeits all credibility.

Budget **$10k–15k** of founder capital (pre-buy plus buffer), expect the
anti-sniper tax to return 2–8% of supply, and size the LP cash side against the
9.8%-of-FDV rule for whatever valuation you can actually defend.

Do **not** build infrastructure to reduce bonding capital. That problem is
solved and worth $0.

# 12. What would have to be true for this to be a real opportunity

1. **Order flow is the scarce good, not capital.** Supported: 68 graduated
   agents with real liquidity and <$50/day volume. Anything that routes demand
   to agent tokens is worth more than anything that cheapens launching.
2. **Enforced vesting is a sellable trust primitive.** Only 6 of 110 projects
   skip it, but nothing surfaces the difference to buyers — HALO's page reads
   identically to REPPO's. A verifier that distinguishes them is buildable today
   from one API field.
3. **Market-making capacity is the real bottleneck at $10M+ FDV.** $490k of
   outside cash is required; almost nobody has it. An MM/RFQ layer is the
   defensible product.
4. **The `ROBINHOOD` chain matters.** It already carries as many new launches as
   Base (124 vs 123). If it is a distribution channel, that is the opportunity.

If (1) and (3) hold, build market infrastructure. If only (2) holds, it is a
feature, not a company. If none hold, there is no business here.

# 13. Questions to put to Virtuals directly

1. Is `ERC20_PRO` permitted to bypass the Unlocker entirely (HALO), or is that
   an unregistered schedule?
2. Who holds graduated LP tokens and under what lock instrument? (Confirmed not
   burned.)
3. Is `y0` founder-configurable on `BONDING_V5`? We observed 3,150 / 5,700 /
   6,300 / 8,500. What is the permitted range and who approves it?
4. Is the ~42,000 VIRTUAL graduation floor still a hard constant, or per-launch?
5. Is Genesis retired, paused, or invite-only? `STARTED` and `INITIALIZED`
   return zero.
6. What is the `ROBINHOOD` chain and does the Unlocker architecture exist there?
7. Are external market makers and project-controlled secondary pools permitted
   alongside the locked graduation LP?
8. Exact anti-sniper tax curve per `antiSniperTaxType` 0–5, and the buyback
   accounting.

---

## Bottom line

**MAYBE — but not the way the question was framed.**

A legitimate low-capital, vesting-controlled, progressively-liquid launch is not
just possible on Virtuals, it is the **default**, and it costs about $500. There
is no capital arbitrage left to extract.

The variable that decides whether a launch works is **demand**, and it is
uncorrelated with launch structure across all 250 launches we measured. Build
for order flow, verification, and market making — not for cheaper bonding.
