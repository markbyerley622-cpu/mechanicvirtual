# Case study — HALO

**[app.virtuals.io/virtuals/130418](https://app.virtuals.io/virtuals/130418)** ·
Base · `ERC20_PRO` · token `0xbbd27C575fB0e113219D610cc787B02Eeff71d42`

Launched **2026-08-06**, ten days before this research. HALO is the most
important case in the sample because it is the counter-example: a clean-looking
allocation table with **nothing enforcing it**.

---

## The headline finding

HALO's tokenomics table describes cliffs and vesting in plain language:

> *Core contributors — 250,000,000 (25%). "Core team and early contributors.
> 12-month cliff, then 24-month linear vest. **Nothing at TGE.**"*

The API record for that bucket is:

```json
{
  "name": "Core contributors",
  "amount": 250000000,
  "isLocked": false,
  "project": null,
  "recipients": [],
  "releases": []
}
```

`isLocked: false`. No `unlockerAddress`. No recipients. No releases.
**All four HALO buckets are like this.**

Compare REPPO, where all 12 buckets carry a live Unlocker, named recipient
wallets, and typed release schedules.

`VERIFIED` — this is a direct API read, not an inference. What it means:

- The *stated* schedule may still be honoured off-chain by the team.
- But **no smart contract prevents those 250M tokens moving tomorrow.**
- Any diligence that reads the allocation table and concludes "25% is locked for
  12 months" is wrong.

`NEEDS-VIRTUALS-CONFIRMATION` — whether `ERC20_PRO` launches are *permitted* to
skip the Unlocker, or whether HALO simply has not registered its schedule yet.
This is a question to put to Virtuals directly.

---

## Declared allocation

| Bucket | Tokens | % | Stated schedule | Contract-enforced |
|---|---|---|---|---|
| Community & Ecosystem | 350,000,000 | 35% | genesis airdrop + 14-day LP incentive, then seasonal against verified usage | **no** |
| Core contributors | 250,000,000 | 25% | 12-mo cliff → 24-mo linear, nothing at TGE | **no** |
| Treasury | 250,000,000 | 25% | 30% at TGE, rest linear over 12 mo | **no** |
| Liquidity & Market Making | 150,000,000 | 15% | fully liquid at TGE; Virtuals pool locked 10 yrs | **no** |

---

## Market state (2026-08-16, day 10)

| Metric | Value |
|---|---|
| Liquidity | **$950,304** |
| 24h volume | $79,302 |
| Volume / liquidity | 0.083 |
| Holders | **589** |
| Market cap | 25.91M VIRTUAL ≈ $14.50M |
| FDV | 86.36M VIRTUAL ≈ $48.33M |
| **mcap / FDV** | **0.30** |
| Top-10 concentration | **99.86%** |
| `circulatingSupply` reported | 0 (not yet computed by the indexer) |

---

## On-chain LP (`VERIFIED`)

Pool `0x85900924bD09898C73EF8B931691D069a943e54A`:

| Item | Value |
|---|---|
| HALO in pool | 9,872,209.85 (0.99% of supply) |
| VIRTUAL in pool | **835,679.16** ≈ **$467,606** |
| LP token total supply | 2,872,281.32 |
| LP held by `0x…dead` | **0.0** → LP is *not* burned |

Two things follow.

1. **The cash side of HALO's market is ~$467.6k.** That is the real capital
   supporting a $48.3M FDV — a ratio of about **103:1**.
2. Of the 150,000,000 tokens (15%) earmarked "Liquidity & Market Making", only
   **9.87M** are actually deployed in this pool. The other ~140M are held back.

---

## Why HALO matters to our decision

HALO is, in structural terms, exactly the launch the brief asks whether we can
build: **low float, high FDV, most of supply held back, under half a million
dollars of real cash in the pool.** And it is trading — $79k/day on day 10, with
8.3% turnover, which is 8× the sample median.

So the structure demonstrably *works* at launch.

The open questions are the ones the structure cannot answer yet:

- **589 holders** and **99.86% top-10 concentration.** This is not a distributed
  market; it is a handful of wallets.
- Ten days is not a track record. REPPO is nine months old.
- The 0.30 mcap/FDV ratio means **70% of the supply is a forward claim** with no
  contract governing when it lands.

HALO shows the capital-efficient shape is achievable. It does not yet show it is
survivable.
