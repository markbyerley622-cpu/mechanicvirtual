# Opportunity matrix

Scored against the Phase 2 evidence. Brutally honest — most of these are bad.

Scale: 1 = weak/low, 5 = strong/high.

| Opportunity | Problem real? | Evidence | Market | Difficulty | Virtuals dependency | Potential |
|---|---|---|---|---|---|---|
| **Reduce bonding capital** | **No** | Founder cost is $56–$9,157; `y₀` is fictional; 40.4% of graduated launches paid nothing | 1 | 1 | 5 | **1 — DEAD** |
| **Verified vesting layer** | Barely | App's `isLocked` already 98.43% accurate; only 6 buckets lie | 2 | 2 | 5 | **2 — FEATURE** |
| **Liquidity management / dynamic LP** | **No** | LP is buyer capital, locked 10 yrs by contract, not reclaimable or re-deployable | 1 | 4 | 5 | **1 — BLOCKED** |
| **Market making / RFQ** | Partly | 41.2% of liquidity does <1% turnover; but MMs cannot manufacture demand | 3 | 4 | 3 | **2–3** |
| **Launch structuring service** | Partly | Template is one click and already default; float shown not to matter | 2 | 1 | 5 | **2** |
| **Launch analytics / risk surface** | **Yes** | LP maturity is invisible; 25.8% of liquidity past its lock; 6 buckets falsely flagged | 4 | 2 | 2 | **3–4 — BEST OF THESE** |
| **Quote-asset / routing access** | **Yes** | Every agent quoted only in VIRTUAL; Robinhood has $5.0M bridged supply total | 4 | 4 | 3 | **3–4 — BIGGEST, HARDEST** |

---

## Why each score

### Reduce bonding capital — DEAD (1/5)

Phase 1 killed it, Phase 2 buried it. The curve's opening reserve is fictional,
graduation is funded by buyers, and capital below the floor round-trips at 1.99%.
Cheapest observed graduated launch: **$56** ([bunnyOS](https://app.virtuals.io/virtuals/80805)).
There is no cost to remove. **Do not resurrect this because the original brief
asked for it.**

### Verified vesting layer — FEATURE, NOT COMPANY (2/5)

The Phase 1 thesis assumed buyers cannot distinguish enforced from declared
vesting. Tested: the app's `isLocked` flag agrees with on-chain reality on
**349/355** locked claims and **never** falsely reports unlocked. The data is
already public and already right.

What survives is narrow: 6 buckets across 2 projects flag large insider
allocations as locked with no contract — including ThreatSlayerAI's
**490,000,000 tokens (49% of supply)** in a bucket named *"Dev Tokens (1 Year
Lock)"*. Catching that is worth doing. It is a page, not a business.

### Liquidity management — BLOCKED (1/5)

The premise was that projects leave capital idle in over-sized pools. They do
not have that choice. Graduated LP is buyer money swept automatically into a
contract that is non-transferable, locked ~10 years for 91% of agents, and
withdrawable only by the founder at maturity or the factory via
`removeLpLiquidity`. **There is no capital to manage.**

### Market making / RFQ — CONDITIONAL (2–3/5)

Real gap: 45% of graduated agents do <0.1% daily turnover, and Uniswap V2 passive
LP cannot quote. But the Phase 2 diagnosis is that flow is absent, not
mispriced — a market maker facing zero order flow earns zero spread. Viable only
as a component of the routing play below, not standalone.

### Launch structuring — WEAK (2/5)

Phase 1 recommended selling a ~40% float structure. Phase 2 disproved the
rationale: with a fixed $10,000 trade against a fixed pool, price impact is
**1.961% at 20%, 40% and 72% float alike**. Float does not drive impact;
liquidity depth does. The advice that remains — enforce your vesting, size your
pool to the trades you want to serve — is two sentences, not an engagement.

### Launch analytics / risk surface — BEST CONVENTIONAL OPTION (3–4/5)

The only place where Phase 2 found information that is genuinely **not**
surfaced anywhere:

- **LP maturity.** `matureAt` is a public contract field the app never shows.
  13 agents (9.0%) are already past it, holding **$5,955,809 — 25.8% of sampled
  liquidity**. [AIXBT](https://app.virtuals.io/virtuals/1199) matured in Nov 2024
  and its LP is **0% still in the lock**, against $1.1M of displayed liquidity.
- **Zero-lock legacy agents.** 12 agents had `matureAt == graduation` — never
  locked at all — holding 25.6% of sampled liquidity.
- **LP that has left the lock early.** AIDOG at 44.98% and SOVRN at 38.31%, both
  with locks nominally running to 2035.
- **Unenforced allocation tables**, including the 6 that actively misreport.

Every one of these is computable from public RPC in seconds and none appears in
the Virtuals UI. Low difficulty, low platform dependency, clear user.

The catch: it is a **trust/analytics product in a market with thin order flow**.
Who pays, and how much, is unproven.

### Quote-asset / routing access — BIGGEST AND HARDEST (3–4/5)

The structural finding. Every agent token is quoted **only in VIRTUAL**. A buyer
must acquire the platform token first — a two-hop path that caps the addressable
market to existing VIRTUAL holders.

On Robinhood Chain this is a hard numeric ceiling: total bridged VIRTUAL supply
is **8,980,597 (~$5,025,332)** supporting 124 of our 250 sampled launches, against
a graduation floor of ~51,000 VIRTUAL each.

Anything that lets a normal buyer reach an agent token in one hop from USDC or
ETH addresses the actual bottleneck. It is also the hardest to build, needs
Virtuals' cooperation or at minimum their routing, and may simply be something
Virtuals and Robinhood do themselves.

---

## Ranked conclusion

1. **Launch analytics / LP-risk surface** — real gap, cheap to build, weak monetisation
2. **Quote-asset routing** — the actual bottleneck, hardest to execute, may be pre-empted
3. **Market making** — only as part of (2)
4. **Launch structuring** — two sentences of advice
5. **Verified vesting** — a page
6. **Liquidity management** — mechanically impossible
7. **Reduce bonding capital** — no problem exists

**None of these clears the bar for a company on this evidence alone.** The
honest recommendation is in [PHASE2_DECISION_MEMO.md](PHASE2_DECISION_MEMO.md).
