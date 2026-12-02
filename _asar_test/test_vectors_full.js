/**
 * test_vectors_full.js
 * Full test-vector verification for crypto_ovnx.js
 *
 * Tests the complete pipeline:
 *   mnemonic → seed bytes → spend/view keys → public keys → OVNEX address
 *
 * Usage:
 *   node test_vectors_full.js
 *
 * Exit code 0 = all tests passed, 1 = any test failed.
 */

import {
  keccak256,
  mnemonicToSeedBytes,
  sc_reduce32,
  ge_scalarmult_base,
  mnemonicToAddress,
  validateAddress,
  moneroBase58Decode,
  moneroBase58Encode,
  bytesToHex,
  hexToBytes,
  OVNEX_WORDLIST,
} from './crypto_ovnx.js';

// ─────────────────────────────────────────────────────────────────────────────
// Test vector
// ─────────────────────────────────────────────────────────────────────────────

const TV = {
  mnemonic: 'citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting',
  spendKey: 'cad0bf9af12b86114fbaa7ca4464615a3c17d9ee5c0c9d4b19f68387a46ffc00',
  viewKey:  'f30089d8f2c141e7a94b253b7c0ca7e4cd64c6afc61499a3e4856f8b6f7f070f',
  spendPubKey: 'eb1563f2ae7ce823c8ec2169f31fa2967c5d56d9567ec60b15609add67716ce8',
  viewPubKey:  '0c2eecd938149dbf2dddd55cbd9311e7765f63941f41470b4d67f929551a92d9',
  address:  'WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn',
  addressLen: 98,
  rawPrefix: 'b2af07',   // varint(120754)
};

// ─────────────────────────────────────────────────────────────────────────────
// Minimal test harness
// ─────────────────────────────────────────────────────────────────────────────

let passed = 0;
let failed = 0;
const results = [];

function check(name, got, expected) {
  const ok = got === expected;
  if (ok) {
    passed++;
    results.push(`  ✓  ${name}`);
  } else {
    failed++;
    results.push(`  ✗  ${name}`);
    results.push(`       got:      ${got}`);
    results.push(`       expected: ${expected}`);
  }
}

function checkTrue(name, condition, detail) {
  if (condition) {
    passed++;
    results.push(`  ✓  ${name}`);
  } else {
    failed++;
    results.push(`  ✗  ${name}` + (detail ? `: ${detail}` : ''));
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Suite 1: Wordlist sanity
// ─────────────────────────────────────────────────────────────────────────────

results.push('\n[ Suite 1: Wordlist ]');
check('OVNEX_WORDLIST has 1626 entries', OVNEX_WORDLIST.length, 1626);
check('OVNEX_WORDLIST[0]', OVNEX_WORDLIST[0], 'abbey');
check('OVNEX_WORDLIST[1625]', OVNEX_WORDLIST[1625], 'zoom');
check('"citadel" index', OVNEX_WORDLIST.indexOf('citadel'), 248);
check('"cavernous" index', OVNEX_WORDLIST.indexOf('cavernous'), 233);

// ─────────────────────────────────────────────────────────────────────────────
// Suite 2: Keccak-256
// ─────────────────────────────────────────────────────────────────────────────

results.push('\n[ Suite 2: Keccak-256 ]');

// Known vector: keccak256('') = c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470
const emptyHash = bytesToHex(keccak256(new Uint8Array(0)));
check('keccak256("")', emptyHash, 'c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470');

// Known vector: keccak256('abc') = 4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45
const abcHash = bytesToHex(keccak256(new TextEncoder().encode('abc')));
check('keccak256("abc")', abcHash, '4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45');

// Should NOT equal SHA-3 (which uses 0x06 padding)
// SHA3-256('') = a7ffc6f8bf1ed76651c14756a061d662f580ff4de43b49fa82d80a4b80f8434a
checkTrue('keccak256 ≠ SHA3-256 (different padding)',
  emptyHash !== 'a7ffc6f8bf1ed76651c14756a061d662f580ff4de43b49fa82d80a4b80f8434a');

// keccak256 of spend_sk should give hash that reduces to view_sk
const spendSkBytes = hexToBytes(TV.spendKey);
const keccakOfSpend = keccak256(spendSkBytes);
const viewSkFromHash = sc_reduce32(keccakOfSpend);
check('keccak256(spendSk) → sc_reduce32 → viewSk', bytesToHex(viewSkFromHash), TV.viewKey);

// ─────────────────────────────────────────────────────────────────────────────
// Suite 3: Mnemonic decode
// ─────────────────────────────────────────────────────────────────────────────

results.push('\n[ Suite 3: Mnemonic decode ]');

const seedBytes = mnemonicToSeedBytes(TV.mnemonic);
check('seedBytes.length', seedBytes.length, 32);
check('mnemonic → seedBytes = spendKey (raw seed = spend secret key)',
  bytesToHex(seedBytes), TV.spendKey);

// Also test 24-word (without checksum)
const words24 = TV.mnemonic.split(' ').slice(0, 24).join(' ');
const seed24 = mnemonicToSeedBytes(words24);
check('24-word mnemonic also decodes correctly', bytesToHex(seed24), TV.spendKey);

// ─────────────────────────────────────────────────────────────────────────────
// Suite 4: sc_reduce32
// ─────────────────────────────────────────────────────────────────────────────

results.push('\n[ Suite 4: sc_reduce32 ]');

// Identity: values already < l are unchanged
const spendReduced = sc_reduce32(seedBytes);
check('sc_reduce32(spendKey) = spendKey (already reduced)', bytesToHex(spendReduced), TV.spendKey);

// l itself should reduce to 0
const l_bytes = hexToBytes('edd3f55c1a631258d69cf7a2def9de1400000000000000000000000000000010');
const l_reduced = sc_reduce32(l_bytes);
check('sc_reduce32(l) = 0', bytesToHex(l_reduced), '0'.repeat(64));

// l - 1 should be unchanged
const lMinus1 = hexToBytes('ecd3f55c1a631258d69cf7a2def9de1400000000000000000000000000000010');
const lm1r = sc_reduce32(lMinus1);
check('sc_reduce32(l-1) = l-1', bytesToHex(lm1r), 'ecd3f55c1a631258d69cf7a2def9de1400000000000000000000000000000010');

// ─────────────────────────────────────────────────────────────────────────────
// Suite 5: Ed25519 public key derivation
// ─────────────────────────────────────────────────────────────────────────────

results.push('\n[ Suite 5: Ed25519 (ge_scalarmult_base) ]');

// Scalar 1 → compressed base point G = 5866...66
const pkOf1 = bytesToHex(ge_scalarmult_base(hexToBytes('0100000000000000000000000000000000000000000000000000000000000000')));
check('ge_scalarmult_base(1) = compressed G',
  pkOf1, '5866666666666666666666666666666666666666666666666666666666666666');

// Spend public key
const computedSpendPk = bytesToHex(ge_scalarmult_base(hexToBytes(TV.spendKey)));
check('ge_scalarmult_base(spendKey) = spendPubKey', computedSpendPk, TV.spendPubKey);

// View public key
const computedViewPk = bytesToHex(ge_scalarmult_base(hexToBytes(TV.viewKey)));
check('ge_scalarmult_base(viewKey) = viewPubKey', computedViewPk, TV.viewPubKey);

// ─────────────────────────────────────────────────────────────────────────────
// Suite 6: Monero Base58
// ─────────────────────────────────────────────────────────────────────────────

results.push('\n[ Suite 6: Monero Base58 ]');

// Encode known address bytes and compare
const rawAddressBytes = moneroBase58Decode(TV.address);
check('moneroBase58Decode(address).length', rawAddressBytes.length, 71);
check('decoded prefix bytes', bytesToHex(rawAddressBytes.subarray(0, 3)), TV.rawPrefix);
check('decoded spendPubKey', bytesToHex(rawAddressBytes.subarray(3, 35)), TV.spendPubKey);
check('decoded viewPubKey',  bytesToHex(rawAddressBytes.subarray(35, 67)), TV.viewPubKey);

const reEncoded = moneroBase58Encode(rawAddressBytes);
check('moneroBase58Encode(decoded) round-trips', reEncoded, TV.address);

// ─────────────────────────────────────────────────────────────────────────────
// Suite 7: Full address generation (the main test)
// ─────────────────────────────────────────────────────────────────────────────

results.push('\n[ Suite 7: mnemonicToAddress (full pipeline) ]');

const result = mnemonicToAddress(TV.mnemonic);

check('address',  result.address,  TV.address);
check('spendKey', result.spendKey, TV.spendKey);
check('viewKey',  result.viewKey,  TV.viewKey);
check('address length', result.address.length, 98);
checkTrue('address starts with "Wt"', result.address.startsWith('Wt'),
  `starts with "${result.address.slice(0,2)}"`);

// ─────────────────────────────────────────────────────────────────────────────
// Suite 8: Address validation
// ─────────────────────────────────────────────────────────────────────────────

results.push('\n[ Suite 8: validateAddress ]');

const valid = validateAddress(TV.address);
checkTrue('valid address passes', valid.valid, valid.error);

const wrongLen = validateAddress(TV.address.slice(0, -1));
checkTrue('wrong length fails', !wrongLen.valid);

const badChar = validateAddress(TV.address.replace(TV.address[5], '0'));
checkTrue('corrupted address fails', !badChar.valid);

// ─────────────────────────────────────────────────────────────────────────────
// Summary
// ─────────────────────────────────────────────────────────────────────────────

const total = passed + failed;
results.push(`\n${'─'.repeat(60)}`);
results.push(`Results: ${passed}/${total} passed, ${failed} failed`);

if (failed === 0) {
  results.push('\n✓ ALL TESTS PASSED');
} else {
  results.push(`\n✗ ${failed} TEST(S) FAILED`);
}

console.log(results.join('\n'));
process.exit(failed === 0 ? 0 : 1);
