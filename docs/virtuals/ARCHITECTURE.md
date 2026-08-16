# Virtuals Protocol — Launch Architecture (as built, August 2026)

**Source discipline:** everything here comes from the live application
(`app.virtuals.io` / `api.virtuals.io`) and from Base mainnet contract reads.
The published whitepaper was **not** used as a source of truth — several of its
headline numbers (Genesis tiers, the 42,000 $VIRTUAL graduation figure as a
universal constant) no longer match what the app actually does.

Confidence tags: `VERIFIED` (read from API or chain), `INFERRED` (derived),
`UNKNOWN`, `NEEDS-VIRTUALS-CONFIRMATION`.

---

## 1. Lifecycle state machine

```
                 ┌─────────────────────────────────────────────┐
                 │ agent record created (status = GENESIS)     │
                 │ cost to founder: $0                         │
                 └──────────────────┬──────────────────────────┘
                                    │
                                    ▼
        ┌───────────────────────────────────────────────────────┐
        │ BONDING (status = UNDERGRAD)                          │
        │ synthetic constant-product curve, x·y = k             │
        │ x0 = 1e9 tokens   y0 = 8,500 VIRTUAL (FICTIONAL)      │
        │ launch FDV = 8,500 VIRTUAL ≈ $4,756                   │
        │ real capital in curve at any time = y − y0            │
        │ 1% swap fee                                           │
        │ optional anti-sniper tax (decaying)                   │
        └──────────────────┬────────────────────────────────────┘
                           │  ~42,000 VIRTUAL of REAL capital paid in
                           │  (median measured time: 19.9 minutes)
                           ▼
        ┌───────────────────────────────────────────────────────┐
        │ GRADUATION (automatic, permissionless)                │
        │ • bonding pair drained to 0 / 0                       │
        │ • Uniswap V2 pool created on Base                     │
        │ • accumulated VIRTUAL becomes the cash side of the LP │
        │ • LP position locked (10 years, per platform)         │
        │ • anti-sniper tax proceeds → buyback → team vesting   │
        └──────────────────┬────────────────────────────────────┘
                           ▼
        ┌───────────────────────────────────────────────────────┐
        │ TRADING (status = AVAILABLE)                          │
        │ • locked allocations sit in a per-project Unlocker    │
        │ • linear/immediate releases stream over 6–24 months   │
        └───────────────────────────────────────────────────────┘
```

`VERIFIED` — state values `GENESIS`, `UNDERGRAD`, `AVAILABLE` are the literal
`status` field returned by `GET /api/virtuals/{id}`.

---

## 2. The bonding curve is synthetic on both sides

This is the single most important architectural fact, and it is the one the
documentation obscures.

The bonding pair (`preTokenPair`) is a constant-product AMM over **virtual
reserves**:

```
x · y = k          x = agent tokens, y = VIRTUAL
```

At launch, `x0 = 1,000,000,000` and `y0` is a **fictional VIRTUAL reserve that
nobody deposits**. Reading `getReserves()` on freshly launched pairs returns
exactly `(1e9, 8500)` — before a single trade.

### Proof that y0 is fictional (`VERIFIED`)

We compared each pair's quoted reserve to the VIRTUAL it *actually holds*
(`balanceOf(VIRTUAL, pair)`), on Base mainnet:

| Agent | quoted `y` | real VIRTUAL held | `y − y0` (y0=6,000) |
|---|---|---|---|
| CHESUS | 6,248.00 | **248.12** | 248.00 |
| QVL | 6,053.19 | **53.19** | 53.19 |
| WSBAI | 6,013.17 | **13.17** | 13.17 |
| TWOD | 6,009.90 | **9.90** | 9.90 |
| PGDGN | 6,001.83 | **1.83** | 1.83 |

The match is exact. **Real capital in the curve = `y − y0`.** The 6,000–8,500
VIRTUAL baseline is an accounting subsidy that lets a token open at a non-zero
price with zero capital committed by anyone.

### The token side is synthetic too (`VERIFIED`)

`balanceOf(agentToken, pair)` returns **0.0** for every `BONDING_V2 / V4 / V5`
pair measured, and sub-1-token dust for legacy `BONDING` pairs — while the
quoted `x` reserve is hundreds of millions. The pair never custodies the tokens.

**Consequence (`INFERRED`, important):** the curve's `x` displacement is a
pricing device, not a distribution record. A curve that has "sold" 83% of `x`
has **not** transferred 83% of supply to buyers. Real ownership is set by the
project's tokenomics table and settled at graduation. Any analysis that reads
curve displacement as float is wrong.

---

## 3. Curve parameters by factory version (`VERIFIED`, on-chain)

`k` is read directly from live pairs; `y0 = k / 1e9`.

| Factory | `k` | `y0` (VIRTUAL) | Launch price (VIRTUAL/token) | Launch FDV |
|---|---|---|---|---|
| `BONDING` (v1) | 6.0e12 | 6,000 | 6.0e-6 | 6,000 V ≈ $3,358 |
| `BONDING_V2` | 6.3e12 | 6,300 | 6.3e-6 | 6,300 V ≈ $3,525 |
| `BONDING_V4` | 5.7e12 | 5,700 | 5.7e-6 | 5,700 V ≈ $3,190 |
| `BONDING_V5` (current default) | 8.5e12 | 8,500 | 8.5e-6 | **8,500 V ≈ $4,756** |
| `BONDING_V5` (alt config seen) | 3.15e12 | 3,150 | 3.15e-6 | 3,150 V ≈ $1,763 |
| `VIBES_BONDING_V2` | 6.3e12 | 6,300 | 6.3e-6 | 6,300 V ≈ $3,525 |

**`y0` is configurable per launch under V5** (3,150 and 8,500 both observed in
2026). That makes opening valuation a launch parameter, not a platform constant.

`ERC20` / `ERC20_PRO` are a different path entirely: no bonding curve, the token
is deployed and liquidity is provided directly. HALO and OpenGradient use this.

### Fee leakage confirms the 1% swap fee (`VERIFIED`)

`k` is not perfectly conserved. On DIV, `k` fell from 8.500e12 to 8.436e12 after
a single small buy — the swap fee is taken out of the curve, so `k` decays with
volume. Consistent with the 1% fee the platform advertises.

---

## 4. Graduation

`VERIFIED` — for fixed-threshold factories the trigger clusters tightly at
**~42,000 VIRTUAL of real capital** (`y − y0`):

| Agent | Factory | `y` at graduation | `y − y0` |
|---|---|---|---|
| AIDOG | BONDING | 48,028 | 42,028 |
| 1000X | BONDING | 48,071 | 42,071 |
| CPHY | BONDING | 48,144 | 42,144 |
| NOX | BONDING_V4 | 47,859 | 42,159 |
| TIBBIR | BONDING | 48,336 | 42,336 |
| WIRE | BONDING | 48,655 | 42,655 |

At today's VIRTUAL price ($0.559582) that is **≈ $23,500 of real capital** to
graduate — supplied by *whoever buys*, not necessarily by the founder.

`VERIFIED` — many launches blow far past the floor because a Genesis raise or a
large buy lands in one transaction: REPPO 102,694 · REPLY 122,291 · SR 127,054 ·
EXY 139,199 · PRXVT 141,387 · ROO 152,105 · SCL 168,580 · CAS 175,991 ·
AXB 208,145 · BOT 229,992 VIRTUAL. The floor is a floor, not a cap.

`VERIFIED` — after graduation the bonding pair holds **0 tokens and 0 VIRTUAL**
(checked on REPPO: both balances exactly 0). Everything is swept into the
Uniswap V2 LP.

---

## 5. Post-graduation liquidity

`VERIFIED` — HALO's Uniswap pool (`0x8590…54A`) holds:

- 9,872,209.85 HALO
- 835,679.16 VIRTUAL (**≈ $467,606** cash side)
- LP token supply 2,872,281.32
- LP held by `0x…dead` (burn address): **0.0** → the LP is **not burned**, it is
  held by a locker/staking contract.

`NEEDS-VIRTUALS-CONFIRMATION` — the identity of the LP holder and the exact lock
instrument. The platform states a 10-year lock on graduation LP; we confirmed
the LP is not burned but did not resolve the custodian contract.

---

## 6. Anti-sniper tax → team allocation

`VERIFIED` — 76 of ~110 projects with tokenomics carry a bucket literally named
**"Sniper Tax Buyback for Team"**, always on a **9-month linear** schedule,
always enforced on-chain. Median size **2.67% of supply**; maximum observed
**55.06%**.

Mechanically: a decaying launch tax is charged on early trades, the proceeds buy
the token back, and those tokens vest to the team. `INFERRED` — this is a
capital-formation channel that costs the founder nothing and is funded entirely
by early traders. Concrete cases: REPPO 23,607,834 tokens (2.36%),
Veyronn 46,556,275 tokens (4.66%).

`launchInfo.antiSniperTaxType` in the API takes values 0–5 (0 = off, 31 of 150
configured launches; 1 = most common, 97 of 150).

---

## 7. Vesting architecture

Two mechanisms exist and they are **not** equivalent.

### (a) Contract-enforced — the Unlocker (`VERIFIED`)

Each project gets its own Unlocker instance. The tokenomics entry carries:

```json
"project": {
  "unlockerAddress":      "0x4259C0a7C9bDed6523A0c2906BbD19C832786164",
  "futureTokenAddress":   "0x1A448Dc6f55583d2985819DEd89CfAB784Cbbf04",
  "trackerTokenAddress":  "0xF430F96b745B5D6773Cc159d14a66E207c2e26e8",
  "tokenAddress":         "0xFf8104251E7761163faC3211eF5583FB3F8583d6"
},
"recipients": [ { "recipientAddress": "0x…", "amount": …, "amountClaimed": … } ],
"releases":   [ { "type": "LINEAR|IMMEDIATE", "startsAt": …, "duration": 6, "durationUnit": "months", "bips": 10000 } ]
```

The `futureToken` / `trackerToken` pair is how locked supply is represented
before it is claimable. Release types observed: **LINEAR 271, IMMEDIATE 127**.

### (b) Declared-only (`VERIFIED`)

Some projects — notably **HALO** — publish a full allocation table where every
bucket has `isLocked: false`, `project: null`, and `recipients: []`. Nothing is
enforced. HALO's page states "12-month cliff, then 24-month linear vest,
nothing at TGE" for 250M tokens (25% of supply) with **no contract behind it**.

In our sample: **104 projects enforce on-chain, 6 are declared-only.** Reading a
tokenomics table without checking `unlockerAddress` will mislead you.

---

## 8. The default template most launches accept (`VERIFIED`)

| Bucket | Projects | Median % of supply | Schedule |
|---|---|---|---|
| Team | 71 | **25.0%** | 6 months linear (65/71) |
| Sniper Tax Buyback for Team | 76 | 2.67% | 9 months linear (76/76) |
| Team Initial Buy | 21 | 6.0% | 6 months linear (16/21) |
| Treasury | 16 | 10.0% | 12 months / 24 weeks |

25% team on a 6-month linear vest is the platform default and the single most
common structure on Virtuals.

---

## 9. Launch configuration surface (`VERIFIED`)

`launchInfo` on the list endpoint exposes the founder's actual choices:

```json
{
  "launchMode": 0,
  "antiSniperTaxType": 1,
  "airdropPercent": 0,
  "needAcf": false,
  "isProject60days": false,
  "launchRadarEnabled": false,
  "isRobotics": false,
  "feeDelegationType": "twitter",
  "feeDelegatedRecipient": "JohnPixelArt",
  "feeDelegationVaultAddress": "0x274eBe8979e783C705D799b9eE4dF996c5e1e3Fc"
}
```

Observed across the sample: `airdropPercent` is 0 for 138 of 148 configured
launches (max seen 5%); fee delegation is used by 64 launches (45 `twitter`,
19 `address`).

---

## 10. Chains

`VERIFIED` — in our 248-launch sample: **ROBINHOOD 124, BASE 123, SOLANA 1**.
A `ROBINHOOD` chain now carries as much new-launch volume as Base. Veyronn
(`129038`) launched there on 2026-08-04. `UNKNOWN` — the chain's settlement
details and whether the same Unlocker architecture applies there.

---

## 11. Genesis is effectively wound down (`VERIFIED`)

Querying `/api/geneses` by status:

- `STARTED`: **0**
- `INITIALIZED`: **0**
- `FINALIZED`: 145 total

Of 300 Genesis records sampled: **142 FAILED (47.3%)**, 126 FINALIZED (42.0%),
32 CANCELLED (10.7%). The most recent genuine starts are **October 2025**
(SWOLO 2025-10-03, WAV3 2025-09-30). Current launches go straight to
`BONDING_V5`.

Treating Genesis as the live mechanism — as the whitepaper does — would be
planning against a system that is no longer running.
