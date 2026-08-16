# Case study — REPPO

**[app.virtuals.io/virtuals/41356](https://app.virtuals.io/virtuals/41356)** ·
Base · `BONDING_V2` · token `0xFf8104251E7761163faC3211eF5583FB3F8583d6`

The closest comparable in our sample to a real software/data-infrastructure
launch, and the most professionally structured tokenomics we found. REPPO is a
data/AI-training network; the token pays for publishing, sourcing, annotation
and validation.

---

## Timeline (`VERIFIED`)

| Event | Timestamp |
|---|---|
| Agent record created | 2025-11-18 07:17:12Z |
| Vesting buckets configured | 2025-11-18 → 2025-11-19 |
| Launch | 2025-11-21 15:00:00Z |
| Unlocker project deployed | 2025-11-21 15:01:26Z |
| LP created (graduation) | 2025-11-21 16:38:14Z |
| **Time to graduation** | **1h 38m** |

Note this is *slow* by Virtuals standards — the sample median is 19.9 minutes.

---

## Capital

| Metric | Value |
|---|---|
| VIRTUAL in the curve at graduation | **102,694** (`y`=108,994 − `y0`=6,300) |
| At today's spot ($0.5596) | ≈ **$57,467** |
| Founder pre-buy | 285,000,000 tokens purchased |
| Bonding pair after graduation | **0 tokens, 0 VIRTUAL** — fully swept |

`VERIFIED` — `totalSupply()` on-chain is exactly **1,000,000,000**.

---

## Current market state (2026-08-16)

| Metric | Value |
|---|---|
| Liquidity | **$1,008,235** |
| 24h volume | $125,675 |
| Volume / liquidity | 0.125 (12.5% daily turnover — genuinely active) |
| Holders | **23,085** |
| Market cap | 16.26M VIRTUAL ≈ $9.10M |
| FDV | 25.76M VIRTUAL ≈ $14.41M |
| mcap / FDV | 0.63 |
| Circulating | 644,525,302 (64.5%) |
| Top-10 concentration | 73.94% |
| Dev holding | 0% |

REPPO is one of only a handful of agents in the entire sample with **both**
seven-figure liquidity and meaningful daily volume. Compare GAME
($1.78M liquidity, $590/day) — see `docs/virtuals/EXECUTIVE_SUMMARY.md`.

---

## Allocation table (all 12 buckets `VERIFIED` on-chain)

Unlocker `0x4259C0a7C9bDed6523A0c2906BbD19C832786164`.

| Bucket | Tokens | % supply | Schedule | Enforced |
|---|---|---|---|---|
| Team | 250,000,000 | 25.0% | 12-mo cliff → 6-mo linear from 2026-11-21 | yes |
| Protocol Safeguard Max-Lock | 88,999,896 | 8.90% | IMMEDIATE at TGE, max-locked in VeREPPO | yes |
| Private Investors & Angels | 86,426,899 | 8.64% | 6-mo cliff → 24-mo monthly from 2026-05-21 | yes (14 wallets) |
| Community + Ecosystem | 39,899,953 | 3.99% | 50% at TGE, 50% linear over 6 mo | yes |
| Echo Community Round | 33,333,961 | 3.33% | IMMEDIATE to Echo team; cliff handled off-platform | yes |
| Sniper Tax Buyback for Team | 23,607,834 | 2.36% | 3-mo cliff → 9-mo linear from 2026-02-22 | yes |
| Network Emissions Y1–2 | 10,499,988 | 1.05% | 50% at TGE, 50% over 50 weeks | yes |
| Network Emissions Y3–4 | 10,499,988 | 1.05% | 24-mo linear from 2027-11-16 | yes |
| Open Source Contributors | 9,999,988 | 1.00% | 12-mo cliff → 24-mo linear | yes (4 wallets) |
| Crypto Economics Lab | 4,999,994 | 0.50% | 12-mo cliff → 24-mo linear | yes |
| Advisors — Outlaw Consulting | 333,333 | 0.03% | IMMEDIATE | yes |
| Team Initial Buy | 14,000 | ~0% | 30-day lock → 6-mo linear | yes |
| **Total in Unlocker** | **558,615,834** | **55.86%** | | |

---

## Allocated ≠ circulating ≠ unlocked ≠ sold

This is the distinction the brief asked for, and REPPO demonstrates it cleanly.

```
Total supply                    1,000,000,000    100%
  ├─ In Unlocker (allocated)      558,615,834    55.9%
  └─ Free at graduation           441,384,166    44.1%

Of the allocated 558.6M, released IMMEDIATE at TGE:
  Protocol Safeguard              88,999,896
  Echo Community Round            33,333,961
  Community+Eco (50%)             19,949,977
  Network Emissions Y1 (50%)       5,249,994
  Advisors                           333,333
                                 ───────────
                                 147,867,161    14.8%

441.4M free + 147.9M immediate ≈ 589.3M at TGE.
Reported circulating today:      644,525,302    64.5%
Difference (~55M) = linear unlocks that have streamed since Nov 2025.
```

`VERIFIED` — `tokenomicsStatus.hasUnlocked` is **false** and
`amountClaimed` is `null` or `"0"` on every recipient. **Nothing has been
claimed.** Tokens are unlocking on schedule but the recipients have not pulled
them. "Unlocked" and "sold" are not the same event, and here the gap is total.

The largest cliff still ahead: Team 250M (25% of supply) begins unlocking
**2026-11-21** over 6 months. Private investors' 86.4M began 2026-05-21 over 24
months.

---

## What REPPO did that is worth copying

1. **Real cliffs on the big buckets.** Team gets nothing for 12 months, then a
   6-month stream. Investors 6-month cliff, 24-month stream.
2. **Every bucket enforced by contract**, with named recipient wallets — not a
   marketing table.
3. **Max-locked treasury.** 8.9% is released at TGE but immediately max-locked
   into VeREPPO for governance defence rather than left liquid.
4. **A live product behind it.** REPPO's 12.5% daily turnover is the outlier in
   a dataset where the median is 0.96%.

## What to be careful about

- Top-10 concentration is **73.94%**. Distribution is not wide.
- 55.9% of supply sits in one Unlocker controlled largely by a single treasury
  wallet (`0x5996B5c5…F39e` receives 7 of the 12 buckets).
- The 25% team unlock beginning November 2026 is a large forward supply event
  against ~$1M of liquidity.
