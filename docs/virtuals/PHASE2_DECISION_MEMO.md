# Phase 2 Decision Memo

**Date:** 2026-08-16 · VIRTUAL = $0.559582
**Evidence:** 250 launches, 300 Genesis raises, 34 bonding pairs proven on-chain,
148 graduated LPs audited, 383 vesting buckets classified, two chains.

---

# 1. Is reducing bonding capital an opportunity?

**NO. Definitively.**

The curve's opening reserve is fictional — proven 20/20 on live pairs, exact to
the decimal. Graduation is funded by buyers. Below the graduation floor, capital
round-trips at 1.99%. Observed founder spend on real graduated launches:
[bunnyOS $56](https://app.virtuals.io/virtuals/80805),
[Veyronn $468](https://app.virtuals.io/virtuals/129038),
[rootAI $4,361](https://app.virtuals.io/virtuals/92029),
[Karma $6,783](https://app.virtuals.io/virtuals/111515),
[Strike Robot $9,157](https://app.virtuals.io/virtuals/70972).

There is no cost to remove and therefore no product to sell.

# 2. What capital is actually at risk during launch?

**The founder's pre-buy, and nothing else.** Median among founders who pay:
**12,122 VIRTUAL ≈ $6,783**.

That pre-buy is a **token position, not a deposit** — not escrowed, not locked,
recoverable at market minus fees and impact. Below the ~42,000 VIRTUAL
graduation floor it round-trips at exactly 1.99% (two crossings of the 1% fee;
own slippage reverses).

**Correction to Phase 1:** the "66.3% commit zero capital" figure mixed agents
still on the curve with graduated ones. Among launches that actually graduated it
is **40.4%** (40 of 99). Still remarkable, not the headline number.

# 3. What capital becomes permanent liquidity?

**Only the VIRTUAL swept into the graduation LP** — and it was contributed by
buyers, not the founder.

Mechanism: at ~42,000 VIRTUAL the bonding pair is drained to **0 tokens / 0
VIRTUAL** and the balance becomes the cash side of a Uniswap V2 pool. The LP
tokens are deposited into a per-agent `AgentVeTokenV2` clone (non-transferable).

**It is not permanent.** `withdraw()` releases the LP to the **founder** once
`block.timestamp >= matureAt`. `setMatureAt()` can be changed arbitrarily by
anyone holding `ADMIN_ROLE` on the agentNft contract. `removeLpLiquidity()` is
callable by the factory (`owner()` is renounced on 97/97 agents checked).

# 4. How much liquidity do successful projects actually need?

**Data-backed range: $390k–$1.0M of pool depth is where functioning markets
appear**, but depth alone does not produce one.

| Working markets | Liquidity | Turnover |
|---|---|---|
| [Fabric Protocol](https://app.virtuals.io/virtuals/45520) | $393,640 | 63% |
| [OpenGradient](https://app.virtuals.io/virtuals/72059) | $440,594 | 19.3% |
| [REPPO](https://app.virtuals.io/virtuals/41356) | $1,008,235 | 12.5% |
| [TIBBIR](https://app.virtuals.io/virtuals/18820) | $3,299,244 | 46% |

| Dead markets at equal or greater depth | Liquidity | Turnover |
|---|---|---|
| [GAME](https://app.virtuals.io/virtuals/273) | $1,777,249 | 0.03% |
| [LUNA](https://app.virtuals.io/virtuals/68) | $1,428,137 | 0.06% |
| [CONVO](https://app.virtuals.io/virtuals/272) | $655,026 | 0.0004% |

Modelled minimum for ≤2% impact: **9.8% of FDV**, half of it outside cash
($490k at $10M FDV). Necessary, nowhere near sufficient.

# 5. Is 40% initial float actually better?

**NO — DISPROVEN.**

Phase 1 claimed 72% float → 10.7% impact vs ~40% float → ~2%. Recomputing:
72%/6% LP gives **10.714%** ✅, but 40%/10% LP gives **3.846%**, not 2%. And the
comparison changed float *and* liquidity simultaneously.

Isolating float with a **fixed $10,000 trade** against a fixed pool:

| Float | 20% | 40% | 72% |
|---|---|---|---|
| Price impact | **1.961%** | **1.961%** | **1.961%** |

**Float has zero effect on price impact.** The apparent relationship was
definitional — the reference trade was defined as a percentage of circulating
market cap, so lower float shrank the test trade.

Price impact is set by **absolute liquidity depth**. Float still governs forward
sell pressure and unlock overhang — real concerns — but the Phase 1
recommendation was argued on the wrong axis and does not stand.

# 6. How widespread is unenforced vesting?

**2.4% of projects (6 of 250) publish a vesting table with no contract behind
it**, holding **$2,600,244** of liquidity: [HALO](https://app.virtuals.io/virtuals/130418),
[DEUS](https://app.virtuals.io/virtuals/75919),
[OpenGradient](https://app.virtuals.io/virtuals/72059),
[Fabric Protocol](https://app.virtuals.io/virtuals/45520), Wickr, ThreatSlayerAI.
All the large ones are `ERC20`/`ERC20_PRO` — the non-bonding path.

Full classification: LEVEL 0 (no vesting) **55.2%**, LEVEL 1 (declared only)
**2.4%**, LEVEL 2/3 (enforced) **42.4%**.

**We cannot reach LEVEL 3 or 4 for anyone.** The Unlocker implementation is not
source-verified on any reachable explorer, so *immutability is unproven*. Phase 1
treated enforced schedules as immutable; that was an overclaim.

# 7. Can buyers distinguish enforced from unenforced vesting?

**MOSTLY YES — which kills the product thesis.**

Across 383 buckets the app's `isLocked` flag matches on-chain reality **98.43%**
of the time, and never falsely reports *unlocked*. HALO's buckets are correctly
flagged `false`.

The residue is real but small: **6 buckets flag insider allocations as locked
with no contract**, worst being ThreatSlayerAI's **490,000,000 tokens (49% of
supply)** in a bucket named *"Dev Tokens (1 Year Lock)"*.

And the gap that remains is **presentation**: `isLocked` is a raw API boolean
while the page prints the promised cliff in prose. HALO's page says "12-month
cliff, nothing at TGE" beside a flag that says unlocked.

# 8. Who controls graduated LP?

```
LP tokens → AgentVeTokenV2 clone (impl 0xd851e9f4…21e7, per agent, non-transferable)
    ├── founder    withdraw() once block.timestamp >= matureAt
    ├── ADMIN_ROLE on agentNft   setMatureAt() — arbitrary, no bounds check
    └── factory    removeLpLiquidity()  (owner() renounced on 97/97)
```

The platform's own source comments `matureAt` as *"The timestamp when the founder
can withdraw the tokens."*

**Lock reality:** 132 of 145 agents (**91.0%**) have genuine ~10-year locks
(median **9.993 years**). But **12 agents (8.3%) have no lock at all** —
`matureAt` was set equal to the graduation timestamp — and they hold
**$5,562,321, or 25.6% of sampled liquidity**.

**13 agents (9.0%) are already past maturity**, holding **$5,955,809 = 25.8% of
sampled liquidity**. Two have already emptied the lock:
[AIXBT](https://app.virtuals.io/virtuals/1199) (0.0% of LP remaining, $1.1M
displayed liquidity) and [VADER](https://app.virtuals.io/virtuals/896) (0.001%).
[AIDOG](https://app.virtuals.io/virtuals/19308) (44.98%) and
[SOVRN](https://app.virtuals.io/virtuals/17921) (38.31%) are majority-out with
locks nominally running to 2035.

# 9. What is the ROBINHOOD network?

**RESOLVED: Robinhood Chain**, an Arbitrum Orbit L2. Chain ID **4663**, client
`nitro/v3.11.3`, RPC `rpc.mainnet.chain.robinhood.com`, explorer
`robinhoodchain.blockscout.com`, ETH gas, ~101s blocks. Agent contracts exist
there and not on Base, and vice versa — genuinely separate.

Its quote asset is a **different** VIRTUAL, `0xc691…9c31`, and this is the
finding that matters:

> **Total bridged VIRTUAL supply on Robinhood Chain is 8,980,597 ≈ $5,025,332.**

That is the entire quote-asset float backing 124 of our 250 sampled launches,
against a graduation floor of ~51,000 VIRTUAL each. It is a hard ceiling on the
chain's agent economy.

# 10. What is the actual opportunity?

**The strongest evidence-backed statement we can make is a negative one, plus one
structural observation.**

**Negative:** there is no capital-efficiency arbitrage on Virtuals. Bonding is
free, LP is buyer-funded and contract-locked, float does not affect execution
quality, and the vesting-transparency gap is 1.6% wide. Every Phase 1 product
hypothesis either died or shrank to a feature.

**Structural:** every agent token is quoted **only in VIRTUAL**. A buyer must
acquire the platform token before they can touch an agent — a two-hop path that
caps the addressable market to existing VIRTUAL holders. On Robinhood Chain that
cap is literal and small ($5.0M). This is why 45% of graduated agents turn over
under 0.1% of their pool per day while the same mechanics produce 63% turnover
for [Fabric Protocol](https://app.virtuals.io/virtuals/45520).

**Order flow is scarce because the quote asset gates access — not because
liquidity is mispriced.**

If we build anything, it is one of:

1. **LP-risk / launch analytics surface** — `matureAt`, zero-lock legacy agents,
   LP that has left the lock, falsely-flagged buckets. All computable from public
   RPC, none surfaced by Virtuals. Real gap, cheap, but monetisation unproven.
2. **One-hop routing to agent tokens** from USDC/ETH. Addresses the actual
   bottleneck. Hardest to build, needs Virtuals' cooperation, and is plausibly
   something Virtuals and Robinhood will do themselves.

**Recommendation: do not commit engineering yet.** Take the answers in §13 to
Virtuals first. Two of them — whether ADMIN_ROLE can rewrite `matureAt` in
practice, and whether the VIRTUAL bridge supply is capped — materially change
whether either product is worth building.

---

# 11. What we got wrong in Phase 1

Stated plainly, because the brief asked for truth over narrative:

| Phase 1 claim | Phase 2 finding |
|---|---|
| 66.3% commit zero founder capital | 65.5% recomputed; **40.4%** among graduated launches |
| ~98% of bonding capital is recoverable | True **only below the graduation floor**; above it the curve closes |
| 40% float → ~2% impact vs 72% → 10.7% | 40%/10% is **3.846%**; float has **no** effect at fixed trade size |
| Enforced vesting is immutable | **Unproven** — Unlocker implementation unverified |
| Buyers cannot distinguish enforced vesting | They mostly can — `isLocked` is **98.43%** accurate |
| LP "locked 10 years", not burned | True for 91%; **8.3% never locked**, 9.0% already matured, founder-withdrawable |
| ROBINHOOD unresolved | Robinhood Chain, ID 4663, $5.0M bridged quote asset |

# 12. What would have to be true

1. **Someone pays for launch-risk transparency.** Untested. The 25.8%-of-liquidity
   maturity exposure is real and invisible; whether anyone buys a dashboard for it
   is not.
2. **Virtuals does not close the routing gap itself.** If they ship one-hop
   USDC→agent routing, opportunity 2 evaporates.
3. **The bridged VIRTUAL ceiling on Robinhood is a constraint, not a choice.** If
   the bridge mints on demand, the $5.0M figure is noise.

# 13. Questions for Virtuals — now sharper

1. Who holds `ADMIN_ROLE` on agentNft `0x4008561d…d8d0` and `0x50725af1…32c0`,
   and has `setMatureAt` ever been called post-deployment?
2. Why do 12 legacy agents have `matureAt == lpCreatedAt` (no lock)? Deliberate
   for the pre-lock cohort, or a bug?
3. [AIDOG](https://app.virtuals.io/virtuals/19308) and
   [SOVRN](https://app.virtuals.io/virtuals/17921) have most of their LP outside
   the veToken with locks running to 2035. What removed it?
4. Is the Unlocker implementation source published anywhere? Can an admin cancel
   or rewrite a vesting schedule?
5. Is `ERC20_PRO` permitted to bypass the Unlocker entirely
   ([HALO](https://app.virtuals.io/virtuals/130418): 100% declared, 0% enforced,
   LP not in the lock either)?
6. Why does the app flag ThreatSlayerAI's 490M-token *"Dev Tokens (1 Year Lock)"*
   bucket as locked when no contract enforces it?
7. Is the ~8.98M bridged VIRTUAL supply on Robinhood Chain capped, or minted on
   demand?
8. Is `y₀` founder-configurable? We observed 3,150 / 5,700 / 6,000 / 6,300 /
   8,415 / 8,500 / 8,571 / 8,955 / 9,000.
9. Is Genesis retired, paused, or invite-only? `STARTED` and `INITIALIZED` both
   return zero.
10. Are external market makers and project-controlled secondary pools permitted
    alongside the locked graduation LP?
