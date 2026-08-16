# Virtuals App API — reverse-engineered surface

Base URL: `https://api.virtuals.io/api`

Public, unauthenticated, JSON (Strapi-style). No authentication was bypassed and
no access control was circumvented — every endpoint below answers anonymous
`GET` requests. Requests were single-threaded with a 0.6s delay and all
responses cached to `cache/raw/`.

---

## `GET /virtuals`

Paginated list of every agent. **79,788 records** at time of collection.

Query parameters (Strapi conventions):

```
pagination[page]=1
pagination[pageSize]=25
filters[status]=AVAILABLE | UNDERGRAD | GENESIS
sort[0]=mcapInVirtual:desc | liquidityUsd:desc | lpCreatedAt:desc | volume24h:asc | createdAt:desc
```

Example:

```
https://api.virtuals.io/api/virtuals?pagination[page]=1&pagination[pageSize]=25
  &filters[status]=AVAILABLE&sort[0]=liquidityUsd:desc
```

Returns `{ data: [...], meta: { pagination: { page, pageSize, pageCount, total } } }`.

### Fields that only appear on the LIST endpoint

`launchInfo` is **absent from the per-id detail response** — you must read it here:

```json
"launchInfo": {
  "launchMode": 0,
  "antiSniperTaxType": 1,
  "airdropPercent": 0,
  "needAcf": false,
  "isProject60days": false,
  "launchRadarEnabled": false,
  "isRobotics": false,
  "feeDelegationType": "twitter",
  "feeDelegatedRecipient": "JohnPixelArt",
  "feeDelegationVaultAddress": "0x274eBe8979e783C705D799b9eE4dF996c5e1e3Fc",
  "feeDelegationClaimed": false
}
```

Also list-only: `genesis`, `creator`, `image`, `cores`, `vibesInfo`.

---

## `GET /virtuals/{id}`

Full record for one agent. This is the highest-value endpoint in the whole
system — it returns the complete vesting configuration including recipient
wallets and claim state.

Example: `https://api.virtuals.io/api/virtuals/41356` (REPPO)

### Field groups

**Identity / status**
`id, uid, name, symbol, status, chain, category, role, factory, createdAt,
launchedAt, lpCreatedAt, isVerified, level`

**Addresses**
`tokenAddress, lpAddress, preToken, preTokenPair, daoAddress, veTokenAddress,
walletAddress, sentientWalletAddress, tbaAddress, stakingAddress,
agentStakingContract, merkleDistributor, airdropMerkleDistributor,
migrateTokenAddress, usdcV3PoolAddress, taxRecipient`

**Market state**
`totalSupply, circulatingSupply, virtualTokenValue, mcapInVirtual, fdvInVirtual,
liquidityUsd, volume24h, volume6h, volume1h, volume5m, virtualsPoolVol24h,
netVolume24h, priceChangePercent24h/6h/1h/5m, holderCount,
holderCountPercent24h, top10HolderPercentage, devHoldingPercentage,
totalValueLocked, mindshare`

**Launch capital**
`initialPurchasedAmount` (tokens, 18-dec string), `initialPurchase` (VIRTUAL
spent by the founder, 18-dec string), `initialPairAmount`

**Tokenomics** — see below.

### `tokenomics[]` — the vesting payload

```json
{
  "id": 12777,
  "name": "Private Investors and Angels",
  "description": "6 month cliff, 2 year monthly vesting",
  "isLocked": true,
  "amount": 86426899.017,
  "startsAt": "2026-05-21T14:00:00.000Z",
  "linearStartTimestampRelative": [0, 1],
  "linearEndTimestampRelative": 59616001,
  "linearBips": [416, 9584],
  "numOfUnlocksForEachLinear": [1, 23],
  "project": {
    "unlockerAddress":    "0x4259C0a7C9bDed6523A0c2906BbD19C832786164",
    "futureTokenAddress": "0x1A448Dc6f55583d2985819DEd89CfAB784Cbbf04",
    "trackerTokenAddress":"0xF430F96b745B5D6773Cc159d14a66E207c2e26e8",
    "tokenAddress":       "0xFf8104251E7761163faC3211eF5583FB3F8583d6",
    "chain": "BASE"
  },
  "recipients": [
    { "recipientAddress": "0xBbf3…64ed", "amount": 39999953.26, "amountClaimed": null }
  ],
  "releases": [
    { "type": "LINEAR", "startsAt": "2026-05-21T14:00:00.000Z",
      "duration": 24, "durationUnit": "months", "bips": 10000 }
  ]
}
```

**The critical read:** a bucket is only enforced by code when
`project.unlockerAddress` is non-null **and** `recipients` is non-empty.
Buckets with `isLocked: false`, `project: null`, `recipients: []` are marketing
copy with no contract behind them (HALO's entire table is like this).

`tokenomicsStatus` gives `{ hasUnlocked, daysFromFirstUnlock }`.

---

## `GET /geneses`

Historical Genesis raises.

```
pagination[page], pagination[pageSize]
filters[status]=FINALIZED | FAILED | CANCELLED | STARTED | INITIALIZED
sort[0]=startsAt:desc
```

Per record:

```json
{
  "id": 8860, "genesisId": "413", "status": "FINALIZED",
  "genesisAddress": "0xCd485A211811121Eb22E6ae8e3D0B2F0814a6f43",
  "genesisTx": "0x9caef97e…",
  "startsAt": "2025-10-03T12:00:00.000Z",
  "endsAt":   "2025-10-04T12:00:00.000Z",
  "totalPoints": 33710229,
  "totalVirtuals": 27070.31,
  "totalParticipants": 662,
  "virtual": { …full nested agent record… }
}
```

`totalVirtuals` is the **actual VIRTUAL pledged** — the single best measure of
what a launch really raised.

**Live status check (August 2026):** `STARTED` → 0 results, `INITIALIZED` → 0
results, `FINALIZED` → 145. Genesis is not currently running.

---

## `GET /geneses/{id}`

Adds `userResult` (empty when unauthenticated) and the full nested `virtual`.

---

## Data-quality caveats found

1. **`lpCreatedAt` can precede `launchedAt`** on legacy/backfilled records
   (e.g. ROBO shows −11.3 hours). 47 of 143 records have a zero or negative
   delta. These must be excluded before computing time-to-graduation, or the
   median is badly understated.
2. **`circulatingSupply` is 0** for some freshly graduated tokens (HALO) even
   though the token trades — treat as "not yet computed", not as zero float.
3. **`lpAddress` sometimes equals `tokenAddress`** (REPPO) — it is not always a
   pool address.
4. Test/garbage records exist with absurd dates (`startsAt: 2033-12-29`).
5. `initialPurchasedAmount` is an 18-decimal string with dust
   (`285000000000000000000000786`), so parse as a big integer then scale.

---

## Off-platform sources used

| Source | Use |
|---|---|
| Base mainnet RPC (`base-rpc.publicnode.com`, `1rpc.io/base`, `mainnet.base.org`) | `eth_call` for `getReserves()`, `balanceOf()`, `totalSupply()`. **Requires a `User-Agent` header** — `mainnet.base.org` returns 403 without one. |
| CoinGecko `simple/price` | VIRTUAL/USD spot = **$0.559582** (2026-08-16) |
