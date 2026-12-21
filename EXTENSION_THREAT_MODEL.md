# OVNEX Browser Wallet — Extension Threat Model
# Status: Written for the beta extension. Chrome Web Store listing: none.

---

## Scope

This document covers the security architecture and threat model for the OVNEX
Manifest V3 browser extension wallet.

**Current reality (updated 2026-12-21):**

| Item | Status |
|---|---|
| Code | `ovnex-browser-wallet/` v0.2.0 — exists, working |
| Distribution | `ovnex.io/downloads/ovnex-chrome-wallet-beta.zip` (sideload / "Load unpacked") |
| Chrome Web Store | **Not published** |
| Capabilities | Local `Wt...` address generation, AES-256-GCM vault, 25-word seed backup, network stats |
| Not possible | RingCT transaction signing, balance display (amounts are private) |
| E2E | Playwright test passed (98-char address, 0 console errors) |

Because the extension is distributed as an unpacked sideload (not through the store),
the "malicious update" threat below is partly mitigated by there being no auto-update
channel, and partly worsened by users having no signature/ID verification. Users must
verify the SHA256 of the zip from the official site.

---

## Non-Goals (what this extension will NOT do at launch)

- Accept user seed phrases remotely (seed must stay on device only)
- Send private keys or view keys to any server
- Claim to support native OVNX on MetaMask/Trust Wallet (see CROSS_CHAIN_ROADMAP.md)
- Replace the CLI wallet for high-value operations

---

## Threat Vectors and Mitigations

### 1. Phishing / Fake Extension
**Risk:** Attacker publishes look-alike extension named "OVNEX Wallet" or "OVNX".
**Mitigation:**
- Official extension will be published only under the verified `info@ovnex.io` developer account.
- Extension ID pinned in ovnex.io website's Content Security Policy and in a signed manifest.
- README warns users to verify the exact store URL.

### 2. Malicious Update / Supply Chain
**Risk:** Attacker compromises the developer account and pushes a malicious update that
exfiltrates seed phrases entered by users.
**Mitigation:**
- Seed phrases must NEVER be stored in extension storage, `localStorage`, or sent over the network.
- All signing operations must happen in the background Service Worker with no network egress of raw keys.
- Two-factor auth required on the browser store developer account.
- Code reviews mandatory before any update touching key derivation or storage.

### 3. Content Script Isolation
**Risk:** Malicious web page injects code into the content script execution context,
reads wallet state, or tricks the extension into signing an unexpected transaction.
**Mitigation (Manifest V3 architecture):**
- Content scripts run in an isolated world by default (`isolated` world, not `main` world).
- Background service worker exposes only a narrow API: `{ requestSign, getAddress }`.
- Each signing request shows an explicit confirmation popup with the full transaction details.
- Content script never has access to the private key or seed — only the background worker does.

### 4. Phishing Transaction Approval
**Risk:** DApp asks user to sign a transaction with a misleading description ("Claim reward")
that actually sends funds to attacker.
**Mitigation:**
- Confirmation dialog shows decoded transaction: recipient address (full, not truncated),
  amount, fee — never just "confirm".
- Known-bad address list checked against community-maintained blocklist.
- 5-second countdown before the "Confirm" button activates for large amounts.

### 5. Seed Backup Risk
**Risk:** User loses seed phrase and cannot recover funds.
**Mitigation:**
- Extension setup wizard requires the user to verify seed phrase before first use
  (re-enter 3 random words from the 25-word phrase).
- Hardware wallet integration planned for future (Ledger/Trezor via WebUSB).

### 6. Extension Automatic Update
**Risk:** Chromium automatically updates extensions without user consent.
**Mitigation:**
- Release notes and SHA256 of each update published on ovnex.io before the store update goes live.
- Enterprise/advanced users can pin extension version via browser policy.

---

## Key Derivation Requirements

The extension MUST use the same key derivation path as `ovnex-wallet-cli`:
1. Generate entropy → 25-word CryptoNote mnemonic (Electrum word list)
2. Derive spend key: `Keccak-256(entropy) → sc_reduce32 → scalar`
3. Derive view key: `Keccak-256(spend_key_scalar) → sc_reduce32`
4. Derive address: standard CryptoNote address encoding with OVNEX mainnet prefix

This derivation must be cross-verified against `ovnex-wallet-cli --generate-new-wallet`
output on at least 10 test vectors before shipping.

**Do NOT use:**
- BIP39 / BIP44 derivation (incompatible with CryptoNote)
- Any unaudited JS port of the key derivation that has not been verified against the C++ reference

---

## Verdict: Not Ready for Production

A production extension requires:
1. Completed and audited key derivation implementation in JS/WASM
2. Cross-verification against CLI on test vectors
3. External security audit of the extension code
4. Browser store account with two-factor authentication
5. This threat model reviewed and signed off by an independent security reviewer
