# OVNEX Cross-Chain Roadmap
# Status: Planning document. No bridge or cross-chain contracts are live.

---

## Why Native OVNX Cannot Be Added to MetaMask as an EVM Network

MetaMask and Trust Wallet support EVM-compatible networks (Ethereum, BSC, Polygon, etc.)
using JSON-RPC endpoints that follow the Ethereum API specification (`eth_getBalance`,
`eth_sendRawTransaction`, etc.).

OVNEX runs on CryptoNote/RandomX — a completely different architecture:
- Accounts are not Ethereum-style (no secp256k1 public key → address derivation)
- Transactions use ring signatures, not ECDSA signatures
- Balances are private by default (no `eth_getBalance` equivalent)
- Block structure is different from EVM blocks

**You cannot add `172.174.131.15:28081` as a MetaMask custom RPC.** It is a CryptoNote
daemon, not an EVM JSON-RPC node. Any guide claiming to do this is incorrect.

---

## Path to EVM Interoperability: Wrapped OVNX (wOVNX)

The correct cross-chain architecture uses a bridge with a wrapped ERC-20/BEP-20 token:

```
Native OVNX (CryptoNote L1)
       │
       │  Lock in bridge custodian address
       ▼
  Bridge Relayer  ←── requires audit + reserve proof
       │
       │  Mint equivalent wOVNX
       ▼
  wOVNX (ERC-20 / BEP-20 on BSC)
       │
       └── Trade on PancakeSwap, hold in MetaMask
```

### Requirements before bridge deployment:

1. **wOVNX smart contract** — ERC-20 contract with mint/burn controlled by bridge multisig
2. **Custodian address** — OVNX L1 address that holds locked native OVNX
3. **Relayer** — Off-chain service that watches both chains and coordinates mint/burn
4. **Reserve proof** — Publicly verifiable proof that wOVNX supply ≤ locked native OVNX
5. **Mint-burn reconciliation** — Any discrepancy between locked OVNX and wOVNX supply
   is a critical incident requiring immediate halt
6. **Independent smart contract audit** — At minimum one public audit before mainnet
7. **Testnet deployment** — Full end-to-end test on BSC testnet with real lock/mint/burn/unlock cycles

**Current status (2026-11-30):** Bridge contract is drafted (see `ovnex-bridge-dex/wOVNX.sol`).
Smart contract audit has NOT been conducted. Bridge is NOT deployed to any mainnet.

---

## TRON / TRC-20 wOVNX

A TRON TRC-20 token for wOVNX is feasible with the same architecture:
- TRC-20 contract deployed on TRON mainnet
- Separate relayer watching OVNX L1 and TRON
- Same audit and reserve-proof requirements apply

**Current status:** Not designed or deployed.

---

## Solana SPL wOVNX

Same architecture on Solana:
- SPL Token mint with multisig freeze/mint authority
- Metaplex metadata for display in wallets

**Current status:** Not designed or deployed.

---

## Timeline (indicative, not committed)

| Phase | Description | Prerequisite |
|---|---|---|
| 1 (current) | Native OVNX mainnet + CPU mining | Done |
| 2 | wOVNX contract draft + testnet | Smart contract audit |
| 3 | Bridge relayer + reserve proof system | Phase 2 complete + relayer audit |
| 4 | BSC mainnet bridge launch | Phase 3 complete, public review |
| 5 | PancakeSwap liquidity + TRON/SOL | Phase 4 stable |

---

## What "Buy OVNX" on the Presale Page Means

The presale page accepts BSC/TRC-20/SOL payments and delivers **native OVNX** to a
`Wt...` address the buyer provides. This is a manual OTC-style exchange — not a bridge.
The presale does not deploy wOVNX or interact with any bridge contract.
