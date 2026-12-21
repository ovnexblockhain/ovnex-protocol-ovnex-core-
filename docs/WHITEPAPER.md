# OVNEX Blockchain — Technical Whitepaper
## Version 1.0 | November 2026

---

## Abstract

OVNEX (ticker: OVNX) is a decentralized, CPU-mineable Layer-1 blockchain built on the CryptoNote protocol with the RandomX proof-of-work algorithm. OVNEX is designed to be accessible, fair, and sustainable: anyone with a standard CPU can participate in block production. The network launches with a transparent 3% premine for ecosystem bootstrapping and a protocol-level 5% developer fee on every block reward to ensure long-term development funding without reliance on grants, investors, or external funding rounds. Total supply is capped at 100,000,000 OVNX.

---

## 1. Introduction

The blockchain space has increasingly moved toward GPU and ASIC dominance, centralizing mining power in the hands of large hardware operators. OVNEX counters this trend by using RandomX — an algorithm specifically designed to be efficient on general-purpose CPUs and inefficient on specialized hardware. This design ensures that any person with a laptop or desktop computer can meaningfully participate in securing the network.

OVNEX inherits the battle-tested privacy and security foundations of Monero (CryptoNote/RingCT lineage) while introducing a sustainable economic model that funds ongoing development directly at the protocol level.

---

## 2. Technical Architecture

### 2.1 Fork Base

OVNEX is forked from **Zephyr Protocol** (`ZephyrProtocol/zephyr`), which is itself a fork of Monero. This lineage provides:

- **Cryptographic foundation:** Bulletproofs+, RingCT, Stealth Addresses (Ed25519/Curve25519)
- **Consensus:** RandomX proof-of-work (CPU-optimized, ASIC-resistant)
- **Network layer:** Peer-to-peer gossip protocol (inherited, Monero-compatible)
- **Wallet protocol:** Monero-compatible wallet format (view keys, spend keys, seed phrases)

The Zephyr-specific stablecoin (Djed/ZSD/ZRS) and external oracle mechanisms are **completely removed** from OVNEX. OVNEX is a pure, standalone Layer-1 coin with no external service dependencies at the protocol level.

### 2.2 Proof-of-Work: RandomX

RandomX is an ASIC-resistant proof-of-work algorithm that executes a random program in a sandboxed virtual machine. Key properties:

- **CPU-optimal:** Designed around modern CPU features (large L3 cache, branch prediction, AES-NI)
- **GPU inefficiency:** GPUs perform roughly 2–3x a CPU per watt on RandomX, compared to 10–1000x on SHA-256 or Ethash. This prevents GPU mining centralization.
- **ASIC resistance:** The algorithm is intentionally complex and large, making ASIC development economically unviable relative to general-purpose CPUs.
- **Memory-hard:** Requires a 2 GB dataset (scratchpad) in fast mode, favoring CPUs with large caches.

### 2.3 Network Parameters

| Parameter | Value |
|---|---|
| Consensus | RandomX Proof-of-Work |
| Target Block Time | 60 seconds |
| Max Supply | 100,000,000 OVNX |
| Decimal Precision | 8 places (1 OVNX = 10⁸ atomic units) |
| P2P Port | 28080 |
| RPC Port | 28081 |
| ZMQ Port | 28082 |
| Address Prefix | `Wt...` (98 karakter, Base58, network byte `0x2C`, prefix `0x1D7B2`) |
| Privacy | RingCT + Stealth Addresses |

### 2.4 Transaction Model

OVNEX uses the CryptoNote transaction model:
- **Stealth Addresses:** Each transaction generates a one-time address, preventing address reuse linkage.
- **Ring Signatures:** Transaction inputs are mixed with decoys, obscuring the true sender.
- **RingCT (Confidential Transactions):** Transaction amounts are hidden using Pedersen commitments.
- **Bulletproofs+:** Efficient zero-knowledge range proofs validate that hidden amounts are non-negative without revealing values.

---

## 3. Tokenomics

### 3.1 Supply Schedule

OVNEX uses a tail emission model (similar to Monero) to ensure miners always have incentive to secure the network, even after most of the supply has been distributed.

```
Total Supply: 100,000,000 OVNX
Premine:      3,000,000 OVNX (3% — distributed in Genesis Block)
Mined Supply: 97,000,000 OVNX (over time, via block rewards)
```

Block rewards decrease over time following the CryptoNote emission curve. When the main emission approaches zero, a small constant tail emission per block ensures miner incentives persist indefinitely.

> **Not (tavan ifadesi hakkında):** `100,000,000 OVNX` eğrinin **nominal referans tavanıdır**
> (`MONEY_SUPPLY`). Kalıcı tail emission (`FINAL_SUBSIDY_PER_MINUTE = 0.01 OVNX/dk`) süresiz
> devam ettiği için toplam basılmış arz çok uzun vadede bu sayıyı aşabilir. İlk blok ödülü
> ≈ 92.5064 OVNX'tir ve her blokta azalır.
>
> Emisyon: `reward = (MONEY_SUPPLY - already_generated_coins) >> 20`, alt sınır 0.01 OVNX.

### 3.2 Premine: 3%

A one-time premine of **3,000,000 OVNX** is included in the genesis block. This allocation covers:

| Use | Allocation |
|---|---|
| Initial DEX liquidity (wOVNX bridge) | 40% of premine (1,200,000 OVNX) |
| Bridge seed capital reserves | 30% of premine (900,000 OVNX) |
| Founder / core team operations | 30% of premine (900,000 OVNX) |

The premine wallet address and transaction are publicly visible on-chain from block 0. No additional premine or hidden allocation exists.

### 3.3 Developer Fee: 5% (Protocol-Level)

Every block mined on OVNEX produces a coinbase transaction with **two outputs**:

1. **Miner Reward:** 95% of the block reward → goes to the mining address
2. **Dev Fund:** 5% of the block reward → goes to `DEV_FUND_ADDRESS` (hardcoded in `cryptonote_config.h`)

This mechanism is implemented directly in the C++ daemon (`construct_miner_tx()` in `cryptonote_tx_utils.cpp`). It cannot be bypassed by pool software, modified mining clients, or any off-protocol means. Any block that does not include the correct dev fee output will be rejected by all honest nodes as invalid.

**Dev Fund uses:**
- Protocol development and maintenance
- Security audits
- Exchange listing fees
- Marketing and community development
- Infrastructure (seed nodes, explorer, pool)

The dev fund address and all incoming transactions are publicly auditable on-chain.

---

## 4. Oracle and Stablecoin Mechanism — Explicitly Disabled

Zephyr Protocol (the upstream fork base) includes a Djed-protocol stablecoin system (ZSD, ZRS) that relies on an external price oracle to function. **OVNEX removes this mechanism entirely.**

Rationale:
1. OVNEX is designed as a pure, standalone CPU-mineable coin. External oracle infrastructure contradicts this goal.
2. Oracle services have recurring costs (servers, feeds, maintenance) incompatible with the zero-budget launch model.
3. Oracle dependencies introduce a central point of failure — if the oracle goes offline, affected transaction types become unavailable.
4. The added complexity of a stablecoin mechanism is unnecessary for OVNEX's core use case.

OVNEX supports only standard CryptoNote transfers. No synthetic assets, no price feeds, no external service dependencies at the protocol level.

---

## 5. Mining

### 5.1 Who Can Mine

Any device with a CPU can mine OVNEX:
- Desktop and laptop computers (Intel, AMD, ARM)
- Low-power devices (Raspberry Pi 4+ in light mode)
- Cloud instances (CPU-based)

No GPU, ASIC, or FPGA advantage. This design maximizes decentralization.

### 5.2 Recommended Mining Software

**XMRig** — the most performant, open-source RandomX miner:
- GitHub: https://github.com/xmrig/xmrig
- Supports Windows, Linux, macOS, Android
- Native RandomX support (same algorithm as OVNEX)
- Pool and solo mining modes

For configuration details, see `MINING_GUIDE.md`.

### 5.3 Solo vs. Pool Mining

**Solo Mining:** Connect directly to your own `ovnexd` node. All block rewards (minus 5% dev fee) go directly to your wallet. High variance — you may wait a long time between blocks, especially on a low-hashrate device.

**Pool Mining:** Join a community mining pool. Rewards are shared proportionally among all pool participants. Lower variance, more predictable income. Pool operators charge a small fee (typically 1–2%) on top of the protocol dev fee.

---

## 6. Node Operation

OVNEX nodes (`ovnexd`) form the peer-to-peer backbone of the network. Running a full node:
- Validates all transactions and blocks
- Relays data to other nodes
- Provides RPC endpoint for wallets and miners

**Seed Nodes:** The initial network relies on a small number of seed nodes to bootstrap peer discovery. OVNEX launches with:
- A Windows-based seed node running on the founder's local machine (DDNS for dynamic IP)
- One or more free-tier cloud nodes (Oracle Cloud Always Free / Fly.io free tier / Render)

For setup instructions, see `NODE_SETUP.md`.

---

## 7. DEX & Bridge — Phase 4 Roadmap

After mainnet launch and network stabilization:

### 7.1 wOVNX (Wrapped OVNEX)

A wrapped version of OVNX will be deployed as a smart contract on:
- **Binance Smart Chain (BSC):** BEP-20 standard token (`wOVNX`)
- **Solana (optional):** SPL token (`wOVNX`)

### 7.2 Bridge Protocol

A trustless bridge (or initially a semi-trusted custodial bridge) will allow:
1. User locks native OVNX in a smart contract on the OVNEX chain
2. Equivalent wOVNX is minted on BSC/Solana
3. User can burn wOVNX to redeem native OVNX (reverse direction)

### 7.3 DEX Listing

wOVNX will be listed on:
- **PancakeSwap v2/v3** (BSC) — zero listing fee, permissionless
- **Raydium** (Solana) — zero listing fee, permissionless

Initial liquidity will be seeded from the premine allocation (1,200,000 OVNX equivalent).

---

## 8. Security Model

### 8.1 51% Attack Resistance

As a CPU-mineable coin, OVNEX is susceptible to CPU-based 51% attacks, particularly in the early stages when total network hashrate is low. Mitigations:
- Checkpoint system (periodic hard-coded block hash checkpoints in the client)
- Graduated difficulty adjustment
- Community monitoring

### 8.2 Privacy Guarantees

RingCT + Stealth Addresses provide strong on-chain privacy:
- Sender identity: obfuscated via ring signatures
- Recipient identity: obfuscated via stealth addresses
- Transaction amounts: hidden via Pedersen commitments + Bulletproofs+

**Note:** Privacy is not perfect — timing analysis, metadata, and exchange KYC can still deanonymize transactions in some circumstances.

### 8.3 Dev Fee Security

The 5% dev fee is enforced at the consensus layer. Any miner or pool attempting to omit the dev fee output will produce blocks that full nodes reject. This cannot be bypassed without also forking the protocol.

---

## 9. Open Source

OVNEX is fully open-source under the same license as its upstream (Monero/Zephyr: BSD-3-Clause). All code is available at:
- https://github.com/ovnex-protocol/ovnex-core

Contributions welcome. See the repository for build instructions and contribution guidelines.

---

## 10. Conclusion

OVNEX brings fair, accessible, CPU-based cryptocurrency mining back to the individual. With a transparent premine, a sustainable protocol-level developer fee, and no external dependencies, OVNEX is designed to operate indefinitely without ongoing centralized funding or oracle services. The planned DEX bridge extends OVNEX's utility into the broader DeFi ecosystem while keeping the core chain simple, secure, and decentralized.

---

*OVNEX Blockchain Whitepaper v1.0 — 2026*
*Website: https://ovnex.io/ | Email: info@ovnex.io*
*GitHub: https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-*
