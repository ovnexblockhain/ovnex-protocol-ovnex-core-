# OVNEX Protocol — Technical Whitepaper v1.0

**Ticker:** OVNX  
**Website:** https://ovnex.io  
**GitHub:** https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-  
**Email:** info@ovnex.io  
**Network Status:** MAINNET LIVE (height 2,723+, 2026-11-28)

---

## Abstract

OVNEX (OVNX) is a CPU-mineable Layer-1 blockchain built as a fork of the Zephyr Protocol (ZephyrProtocol/zephyr v2.3.0), itself derived from Monero. OVNEX removes the oracle-dependent stablecoin layer entirely and focuses on a single, simple mission: a fair-launch, RandomX proof-of-work currency accessible to any CPU miner. The Oracle/Djed system is permanently disabled (HF_VERSION_DJED=99).

---

## 1. Motivation

GPU and ASIC dominance in most proof-of-work networks has gradually excluded ordinary users from participating in block production. Monero pioneered RandomX to resist this, but its established network leaves new entrants with negligible mining share. OVNEX launches a fresh RandomX chain with a small premine for development funding and an ongoing 5% protocol-level developer fee that sustains the project without inflation beyond the emission schedule.

---

## 2. Technical Parameters

| Parameter | Value |
|---|---|
| Algorithm | RandomX (CPU-only PoW) |
| Max Supply | 100,000,000 OVNX |
| Block Time | 60 seconds |
| Emission Speed Factor | 20 |
| Block Reward (current) | ~92.5 OVNX/block |
| Final Subsidy | 0 (tail emission disabled) |
| Developer Fee | 5% of every block reward (protocol-level, hardfork v2 from block 1) |
| Miner Share | 95% of every block reward |
| Genesis Premine | 3,000,000 OVNX (3% of max supply) → Founder wallet |
| P2P Port | 28080 |
| RPC Port | 28081 (localhost only) |
| Stratum Port | 3333 |
| Address Prefix | W... (Zephyr-compatible base58, prefix 0x1D7B2) |
| Cryptography | Ed25519 + Curve25519, Pedersen commitments, Bulletproofs+ |
| Privacy | Ring signatures (default ring size 16), stealth addresses, RingCT |
| Fork Base | ZephyrProtocol/zephyr v2.3.0 |

---

## 3. Emission Schedule

The block reward follows the Monero emission formula with ESF=20:

```
reward(h) = (M - A(h)) / 2^ESF
```

Where:
- M = 2^64 - 1 (maximum atomic units)
- A(h) = already generated coins at height h
- ESF = 20

At height 1 (first mined block after genesis): **9,250,640,869 atomic = 92.5064 OVNX/block**

Block rewards decrease gradually. At height 2,723 (mainnet launch day), reward ≈ **92.27 OVNX/block**.

**Developer fee**: 5% of every block reward is automatically sent to the founder wallet at the protocol level (implemented in `cryptonote_tx_utils.cpp`, active from hardfork v2 at block 1). This is transparent and on-chain verifiable.

**Projected milestones:**
- Year 1: ~48,600,000 OVNX in circulation
- Year 5: ~82,000,000 OVNX in circulation  
- Year 10: ~95,000,000 OVNX in circulation

---

## 4. Genesis Block

The genesis block (height 0) contains a premine of exactly **3,000,000 OVNX** directed to the founder wallet:

```
Genesis Hash:   3f2d389b42a069fc319b63e07cc3c7288b63031a1c37f37e0ac094b52c49ee6f
Genesis Reward: 300,000,000,000,000 atomic = 3,000,000 OVNX
Recipient:      WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn
```

The premine funds:
- 1,500,000 OVNX — Presale allocation (OTC at tiered pricing)
- 1,000,000 OVNX — Exchange listing liquidity reserve
- 300,000 OVNX  — Development and infrastructure
- 200,000 OVNX  — Marketing and community

---

## 5. Developer Fee Implementation

The 5% developer fee is enforced at the consensus layer, not via a voluntary donation:

```cpp
// src/cryptonote_core/cryptonote_tx_utils.cpp
uint64_t dev_fee = block_reward * DEV_FEE_PERCENT / 100;
uint64_t miner_reward = block_reward - dev_fee;
// dev_fee output → GOVERNANCE_WALLET_ADDRESS
// miner_reward output → miner's address
```

Both outputs appear in every mined block's coinbase transaction. The developer fee accumulates at the founder wallet address visible at:
`https://ovnex.io/api/stats.json` (field: `founder_balance_ovnx`)

As of mainnet launch day (block 2,723): **~3,248,390 OVNX** (3M premine + ~248K accumulated dev fee).

---

## 6. Oracle Removal

Zephyr Protocol includes a complex oracle-driven stablecoin mechanism (Djed). OVNEX permanently disables this:

```cpp
// src/cryptonote_config.h
static const uint8_t HF_VERSION_DJED = 99;  // never activates
```

All `validate_miner_transaction` oracle price checks return true unconditionally. The `ZSD`, `ZRS`, `ZEPHUSD`, `ZEPHRSV` asset types remain in the codebase for binary compatibility but carry no economic weight.

---

## 7. Network Architecture

### Seed Node (Permanent)
- **IP**: 172.174.131.15 (Azure Ubuntu 24.04 LTS, 7/24)
- **P2P**: 172.174.131.15:28080
- **Stratum Pool**: 172.174.131.15:3333
- **Uptime SLA**: 99.9% (Azure infrastructure)

### Additional Nodes
- Instabox cloud node (syncing): m_agrb2fzifruohz4exrjz3lzoxm

### Mining Pool
Single official pool at `172.174.131.15:3333`. Community pools may connect to the seed node. Pool fee: 0% (payout in full to miner, dev fee handled at protocol level).

---

## 8. Privacy Features

OVNEX inherits Monero's full privacy stack:

- **Ring Signatures** (default ring size 16): hides sender identity among a set of decoys
- **Stealth Addresses**: one-time addresses prevent address linking
- **RingCT** (Bulletproofs+): hides transaction amounts
- **Dandelion++**: network-level transaction propagation anonymisation

All transactions are private by default. No optional privacy — there is no transparent pool.

---

## 9. wOVNX ERC-20/BEP-20 Bridge

A wrapped version of OVNX (`wOVNX`) enables DeFi integration on BSC and Ethereum:

- **Contract**: OvnexBridge (Hardhat/Solidity, source at `ovnex-bridge-dex/contracts/`)
- **Flow (EVM → Native)**: User burns wOVNX → relayer sends native OVNX
- **Flow (Native → EVM)**: User sends OVNX to deposit address with EVM addr in note → relayer mints wOVNX
- **Fee**: 0.1% bridge fee
- **Max Supply**: mirrors native 100M OVNX (8 decimals)

---

## 10. Presale

**Allocation**: 3,000,000 OVNX from genesis premine.  
**Method**: Manual OTC (pre-smart-contract phase) + on-chain presale contract.  
**Deadline**: December 31, 2026 23:59 UTC.

| Tier | Price | Allocation |
|---|---|---|
| Tier 1 — Genesis | $0.015/OVNX | 0 – 1,000,000 OVNX |
| Tier 2 — Early | $0.025/OVNX | 1,000,001 – 2,000,000 OVNX |
| Tier 3 — Public | $0.050/OVNX | 2,000,001 – 3,000,000 OVNX |

Accepted payment: USDT (BEP-20/TRC-20/ERC-20), BNB, SOL.  
Contact: info@ovnex.io | https://ovnex.io/presale.html

---

## 11. Roadmap

| Phase | Timeline | Milestone |
|---|---|---|
| Phase 1 — Mainnet | ✅ Nov 2026 | Chain live, seed node, stratum pool, explorer |
| Phase 2 — Ecosystem | Dec 2026 | Desktop wallet release, presale completion |
| Phase 3 — Bridge | Q1 2027 | wOVNX BSC bridge live, DEX listing (PancakeSwap) |
| Phase 4 — Exchanges | Q1–Q2 2027 | TradeOgre, XeggeX, SafeTrade CEX listings |
| Phase 5 — Growth | Q2–Q3 2027 | Mining pool aggregator listings (MiningPoolStats), CoinGecko/CMC |

---

## 12. API Reference

| Endpoint | Description |
|---|---|
| `https://ovnex.io/api/stats.json` | Live chain stats (height, hashrate, difficulty, blocks, founder balance) |
| `http://172.174.131.15:28081/get_info` | Node RPC (direct, localhost-equivalent via VPN) |
| `http://172.174.131.15:8080/api/pool` | Pool stats |
| `http://172.174.131.15:8080/api/miner?address=W...` | Per-miner stats |

**stats.json fields:**
```json
{
  "height": 2723,
  "hashrate": 461,
  "difficulty": 27660,
  "circulating_supply_ovnx": 3000000.0,
  "block_reward_ovnx": 92.27,
  "dev_fee_percent": 5,
  "miner_percent": 95,
  "founder_balance_ovnx": 3248390.4,
  "founder_unlocked_ovnx": 3242946.2,
  "blocks": [ ... ]
}
```

---

## 13. Build & Source

```bash
git clone https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-
cd ovnex-protocol-ovnex-core-
# Build via GitHub Actions (ubuntu-22.04 runner)
# See .github/workflows/build.yml
```

Latest binary: https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/tag/v1.2.3

---

## 14. Legal Disclaimer

OVNX is a mineable proof-of-work cryptocurrency. It is not a security, investment vehicle, or financial instrument. The presale is a manual OTC exchange of OVNX tokens for cryptocurrency at defined prices. Purchasers should conduct their own due diligence. The OVNEX team makes no guarantees of exchange listings, price appreciation, or return on investment. Participation in the presale and use of the OVNEX network is at the participant's own risk.

---

*OVNEX Protocol — info@ovnex.io — https://ovnex.io — 2026*
