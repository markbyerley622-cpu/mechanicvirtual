# Contracts & Addresses

Every address below was obtained either from a live `api.virtuals.io` response
or from a Base mainnet `eth_call`. Nothing is copied from documentation.

Network for all entries: **Base mainnet (chainId 8453)** unless stated.

---

## Core

| Address | Purpose | How discovered | Evidence | Confidence |
|---|---|---|---|---|
| `0x0b3e328455c4059EEb9e3f84b5543f74E24e7E1b` | **$VIRTUAL** — the quote asset for every agent pair | `tokenB()` on every bonding pair read | Returned identically by 30/30 pairs sampled | VERIFIED |

---

## Bonding pairs (`preTokenPair`) — sample

The pair is a synthetic constant-product AMM. `k = reserve0 × reserve1`;
`y0 = k / 1e9` is the fictional VIRTUAL reserve.

| Agent | Pair address | Factory | `k` | `y0` | State |
|---|---|---|---|---|---|
| GROOM | `0x7DA4085dfC49500816aA09f1D6597A99C7D8eF3e` | BONDING_V5 | 8.500e12 | 8,500 | untouched at launch |
| POUNCE | `0x49a5CEC74e4c7844394B0077eD945de8493dd595` | BONDING_V5 | 8.500e12 | 8,500 | untouched at launch |
| 8PIXLECATS | `0x842f0f3dE64bF287B8D1648988aBC6041f3F1536` | BONDING_V5 | 8.500e12 | 8,500 | untouched at launch |
| DIV | `0x9743849fFF4dC5f6f0c1921aa2FbBef820480651` | BONDING_V5 | 8.436e12 | 8,500 | traded; `k` decayed via fee |
| CHESUS | — (V1) | BONDING | 6.0e12 | 6,000 | 248.12 real VIRTUAL held |
| CTDA | `0xC7305ff105c655427Ac61709257b07cBA72Dfc26` | BONDING | 6.0e12 | 6,000 | 42,075 V raised, pre-graduation |
| REPPO | `0x357C620F454f3b37a67e0231255b479654778580` | BONDING_V2 | 6.3e12 | 6,300 | graduated; drained to 0/0 |
| PRXVT | `0xC9d4821Ef8018C2b93668Eb1634087ceAEf47060` | BONDING_V2 | 6.3e12 | 6,300 | graduated at 141,387 V |
| VADER | `0x2ddcE5902FbE3E372ecBc9D159BDd22eb175d7A1` | BONDING | 8.571e12 | 8,571 | graduated |
| CPHY | `0x14Aaf47D53939f5dEc532Ab9269b3a41d0d6373f` | BONDING | 6.0e12 | 6,000 | graduated at 42,144 V |

Full machine-readable set: `analysis/curve.json` (30 pairs).

Relevant functions confirmed present: `getReserves()`, `tokenA()`, `tokenB()`.

---

## Token + LP — case studies

| Agent | Token | LP / pool | Notes | Confidence |
|---|---|---|---|---|
| **REPPO** [`41356`](https://app.virtuals.io/virtuals/41356) | `0xFf8104251E7761163faC3211eF5583FB3F8583d6` | bonding pair drained | `totalSupply()` = **exactly 1,000,000,000** | VERIFIED |
| **HALO** [`130418`](https://app.virtuals.io/virtuals/130418) | `0xbbd27C575fB0e113219D610cc787B02Eeff71d42` | `0x85900924bD09898C73EF8B931691D069a943e54A` | pool holds 9,872,209.85 HALO + **835,679.16 VIRTUAL** (~$467.6k); LP supply 2,872,281.32; burn address holds **0** → not burned | VERIFIED |
| **Veyronn** [`129038`](https://app.virtuals.io/virtuals/129038) | `0xa60e45824ea33f5e909fFfd1F3E5DA4cae7DB300` | `0xd2B38AC2b343835bD1842C1c81a008fe871b9469` | chain = `ROBINHOOD`, not Base | VERIFIED (API) |

---

## Unlocker (vesting) contracts

Each project is issued its **own Unlocker instance** plus a `futureToken` and a
`trackerToken`. These are the contracts that actually enforce vesting.

### REPPO's unlocker set (`VERIFIED`)

| Role | Address |
|---|---|
| Unlocker | `0x4259C0a7C9bDed6523A0c2906BbD19C832786164` |
| Future token | `0x1A448Dc6f55583d2985819DEd89CfAB784Cbbf04` |
| Tracker token | `0xF430F96b745B5D6773Cc159d14a66E207c2e26e8` |
| Airdrop merkle distributor | `0xb78e88aaF78c71E2Cfc8e3B74AEa7ee22B150923` |
| Project treasury / recipient of most locked buckets | `0x5996B5c566680C0257A9b683807813DEA98CF39e` |

### Other unlocker instances seen in the sample

| Unlocker | Buckets it governs |
|---|---|
| `0x40014F56bBcaD43A78dDcA361C72081617473BAD` | 15 |
| `0xE70ae3FeCaDDF110d7825152ce9519ED5788fF49` | 15 |
| `0x4259C0a7C9bDed6523A0c2906BbD19C832786164` | 14 (REPPO) |
| `0x54d1d1fF244852F084a3c0b90DdB100f215331bc` | 11 |
| `0xe3823D106b43368D43ad448506311Cc0c569D69a` | 11 |
| `0xa354169C0a6C28E37Ec21A17Dc6cF75DFdefE1c5` | Veyronn |

Full list with per-bucket detail: `data/virtuals/vesting.csv`.

---

## REPPO investor wallets (`VERIFIED`, from the Unlocker's recipient list)

The "Private Investors and Angels" bucket — 86,426,899 tokens (8.64% of supply),
6-month cliff then 24-month monthly vest starting **2026-05-21** — is split
across 14 on-chain recipients:

| Wallet | Tokens | % of supply |
|---|---|---|
| `0xBbf3bceB8021DF44744A8784ED0b44fd12d264ed` | 39,999,953 | 4.00% |
| `0xC02ad7b9a9121fc849196E844DC869D2250DF3A6` | 9,999,988 | 1.00% |
| `0x0D81B1f99d65Ac1d34FFc3BFe0D206a9c7B25778` | 9,199,989 | 0.92% |
| `0x85A00E98aD0587D7eC18d37D605E5510eb03F178` | 8,999,989 | 0.90% |
| `0x6ea805425A41F874391491e15C31E89a353Db23A` | 3,333,329 | 0.33% |
| `0x26252b52268F2d1d5C85E4b9E1647A77662f20D1` | 3,333,329 | 0.33% |
| `0x67821e4e35d1E20c29a9Fb05748a7fe226cb142F` | 2,999,996 | 0.30% |
| `0xed11010139D5Ea6718086e55c9952332fc192311` | 2,893,330 | 0.29% |
| `0x193a2a23A21D823bC447b945345D08a27637684e` | 1,666,666 | 0.17% |
| `0x5996b5c566680c0257a9b683807813dea98cf39e` | 1,666,666 | 0.17% |
| `0x97d9e4ecDa9d641106D2337c2C74c7cB3f3abFD8` | 999,999 | 0.10% |
| `0xc16415770cE17F438DaC86F5226F1216E950E60F` | 666,667 | 0.07% |
| `0x2549e29F14D9F356a69e900032bA33256f9e9761` | 666,667 | 0.07% |
| `0x17028B87B1fd54569dD0084FDe721bCe75648DF8` | 329 | ~0% |

Other REPPO recipients:

| Bucket | Wallet | Tokens |
|---|---|---|
| Echo Community Round | `0x0D81B1f99d65Ac1d34FFc3BFe0D206a9c7B25778` | 33,333,961 |
| Advisors — Outlaw Consulting | `0x89969a57Ae2250278abE39cEB42444814dfa300e` | 333,333 |
| Crypto Economics Lab | `0xcB6B1613DAEfD8B72015BA1e3f7a3BB8c7Cbbe7F` | 4,999,994 |
| Open Source Contributors | `0x954C6910a885Bdd0a44AaFf74Fd08d5Ba621C5ca` | 2,999,996 |
| Open Source Contributors | `0x7C0B8e6fFc0CD2226B0B6A113BbeeCe3987588A3` | 2,999,996 |
| Open Source Contributors | `0x46D28107B83a89029C9e26Ba5DD119965BbB6dCb` | 1,999,998 |
| Open Source Contributors | `0x05602ced96a38694e1029ef2420638d193d4a094` | 1,999,998 |

---

## Genesis contracts (historical)

Each Genesis raise deployed its own contract, recorded with its creation tx.

| Field | Example |
|---|---|
| `genesisAddress` | `0xCd485A211811121Eb22E6ae8e3D0B2F0814a6f43` (SWOLO, genesisId 413) |
| `genesisTx` | `0x9caef97e05dbcb4bd63c4cbebf1b9735b9bdf14e76c51d3b511d818fa0035467` |
| `genesisAddress` | `0x8115F4fDBB205983E2203734a68df0549995dad1` (WAV3, genesisId 411) |
| `genesisTx` | `0x1e4f89389227af6de602fd823f5e97240b682b2ee3e7ff67426f64285c334163` |

300 records with addresses and txs: `data/virtuals/genesis.csv`.

---

## Fee delegation vaults

`VERIFIED` — launches can route creator fees to a third party via a vault, e.g.
`0x274eBe8979e783C705D799b9eE4dF996c5e1e3Fc` (delegated to X handle
`JohnPixelArt`). 64 launches in the sample use fee delegation.

---

## Not resolved

| Item | Status |
|---|---|
| Bonding factory / router contract address and its `gradThreshold()` | `NEEDS-VIRTUALS-CONFIRMATION` — the graduation floor was derived empirically from pair reserves (~42,000 VIRTUAL), not read from a factory getter |
| Custodian of graduated LP tokens and the lock instrument | `NEEDS-VIRTUALS-CONFIRMATION` — confirmed *not burned*; holder not identified |
| `ROBINHOOD` chain contract set | `UNKNOWN` |
