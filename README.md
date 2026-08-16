# Virtuals Protocol — launch mechanics & capital-efficiency research

Reverse-engineering of how a [Virtuals Protocol](https://app.virtuals.io)
agent-token launch actually works, how much capital it really needs, where that
capital ends up, and whether a materially cheaper launch structure exists.

**Answer up front:** the upfront-capital barrier has already been engineered
away — a graduated, LP-locked, tradeable market costs a founder about **$500**.
The scarce resource is **order flow**, not capital: 68 graduated agents in our
sample hold real liquidity and trade under **$50 a day**.

Start with **[docs/virtuals/DECISION_MEMO.md](docs/virtuals/DECISION_MEMO.md)**
or the **[executive summary](docs/virtuals/EXECUTIVE_SUMMARY.md)**.

---

## Method

- **Primary source is the live app**, `api.virtuals.io` — *not* the published
  whitepaper, which is stale (it still centres Genesis, a mechanism that is
  switched off, and quotes graduation numbers that no longer hold universally).
- **Curve mechanics verified on Base mainnet** by `eth_call` against live
  bonding pairs (`getReserves`, `balanceOf`, `totalSupply`).
- Every raw response cached to `cache/raw/` with fetch timestamp and source URL.
- Single-threaded, 0.6s between calls. No authentication bypassed, no access
  control circumvented, no rate limits evaded — all endpoints answer anonymous
  GETs.
- Missing data is written as empty (NULL). Nothing is invented.

Confidence tags used throughout: `VERIFIED` / `INFERRED` / `UNKNOWN` /
`NEEDS-VIRTUALS-CONFIRMATION`.

## Headline findings

| Finding | Value |
|---|---|
| Founder cost to open a curve | **$0** — `y0` is a fictional reserve |
| Launches with zero founder pre-buy | **66.3%** |
| Median pre-buy among the rest | 12,122 VIRTUAL ≈ **$6,783** |
| Capital to graduate | ~42,000 VIRTUAL ≈ **$23,500**, paid by buyers |
| Median time to graduate | **19.9 minutes** |
| Median post-graduation liquidity | **$59,339** |
| Median daily turnover | **0.96%** |
| Graduated agents with >$3k liquidity and <$50/day volume | **68** |
| Genesis raises that failed | **142 of 300 (47.3%)** — mechanism now off |
| Projects with contract-enforced vesting | **104**; declared-only: **6** |
| Platform-default team allocation | **25%**, 12-mo cliff → 6-mo linear |
| Round-trip cost of curve capital | **1.99%** — it is recoverable, not locked |

## Proof that the curve's VIRTUAL reserve is fictional

Quoted reserve vs VIRTUAL the pair actually holds, Base mainnet:

| Agent | quoted `y` | real VIRTUAL held | `y − y0` (y0 = 6,000) |
|---|---|---|---|
| CHESUS | 6,248.00 | 248.12 | 248.00 |
| QVL | 6,053.19 | 53.19 | 53.19 |
| WSBAI | 6,013.17 | 13.17 | 13.17 |
| TWOD | 6,009.90 | 9.90 | 9.90 |
| PGDGN | 6,001.83 | 1.83 | 1.83 |

## Case studies

| Agent | Launched | Structure |
|---|---|---|
| [SHEKEL](https://app.virtuals.io/virtuals/8290) | Dec 2024 | fair launch, **0%** allocated to insiders |
| [Waveform](https://app.virtuals.io/virtuals/37813) | Sep 2025 | 85% allocated; 25% released in one IMMEDIATE unlock |
| [REPPO](https://app.virtuals.io/virtuals/41356) | Nov 2025 | 12 enforced buckets, real cliffs — [writeup](docs/virtuals/case-studies/reppo.md) |
| [Strike Robot](https://app.virtuals.io/virtuals/70972) | Apr 2026 | 7 enforced buckets, 39.9% float — **recommended shape** |
| [bunnyOS](https://app.virtuals.io/virtuals/80805) | May 2026 | $56 founder cost, 10 days to graduate |
| [rootAI](https://app.virtuals.io/virtuals/92029) | Jun 2026 | $4,361 founder cost |
| [Karma](https://app.virtuals.io/virtuals/111515) | Jul 2026 | $6,783 pre-buy, ROBINHOOD chain |
| [Veyronn](https://app.virtuals.io/virtuals/129038) | Aug 2026 | **$468**, graduated in 7m15s — [writeup](docs/virtuals/case-studies/veyronn.md) |
| [HALO](https://app.virtuals.io/virtuals/130418) | Aug 2026 | 100% declared, **0% enforced** — [writeup](docs/virtuals/case-studies/halo.md) |

## Repository layout

```
docs/virtuals/
  DECISION_MEMO.md        13-section decision memo  <- start here
  EXECUTIVE_SUMMARY.md    ~5 page summary
  ARCHITECTURE.md         lifecycle, curve mechanics, vesting architecture
  CONTRACTS.md            every address, with evidence and confidence
  API.md                  reverse-engineered API surface + data-quality caveats
  case-studies/           reppo.md, halo.md, veyronn.md

data/virtuals/
  launches.csv            250 launches x 60 fields
  vesting.csv             428 vesting buckets, enforced vs declared
  genesis.csv             300 Genesis raises
  holders.csv             concentration + float
  liquidity.csv           liquidity, volume, graduation timing
  collection_meta.json    sampling plan + timestamps

analysis/
  virtuals_economics.py   the model - change assumptions, re-run
  model_output.json       generated output
  findings.json           aggregate statistics
  curve.json              on-chain curve parameters, 30 pairs
  deck_tables.json        tables rendered in the deck
  supply_lp_check.json    ERC20 supply + LP ownership checks

research/
  collect.py              API collector (cached, deterministic)
  analyse.py              statistics
  curve.py                derives curve params per factory version
  onchain.py              RPC plumbing
  verify_supply_lp.py     supply + LP verification
  deck_tables.py          builds deck tables

cache/raw/                every raw response, timestamped
deck.html                 the slide deck
```

## Reproducing

Python 3.11+, standard library only — no dependencies.

```bash
python research/collect.py            # use cache
python research/collect.py --refresh  # re-fetch everything
python research/analyse.py
python research/curve.py              # on-chain curve derivation
python research/verify_supply_lp.py
python research/deck_tables.py
python analysis/virtuals_economics.py           # human-readable
python analysis/virtuals_economics.py --json    # machine-readable
```

The collector is deterministic: same sampling plan, same cache, same output.

## Limitations

- Point-in-time snapshot (2026-08-16). No historical time series — the API
  exposes current state only, so liquidity-over-time could not be reconstructed
  without an archive node or a third-party indexer.
- Holder-level distribution is limited to `holderCount`, `top10HolderPercentage`
  and `devHoldingPercentage`; full holder lists would need an indexer.
- Actual sell behaviour by vested recipients was not traced through transfers —
  we report `amountClaimed` from the Unlocker instead.
- The bonding factory's `gradThreshold()` was derived empirically from pair
  reserves, not read from a factory getter.
- The custodian of graduated LP tokens is unidentified (confirmed not burned).
