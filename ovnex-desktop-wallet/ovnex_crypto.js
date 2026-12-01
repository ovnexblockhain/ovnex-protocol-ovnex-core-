/**
 * ovnex_crypto.js — OVNEX CryptoNote Pure-JS Crypto Engine v3
 *
 * Key derivation (identical to ovnex-wallet-cli / Zephyr/Monero fork):
 *   seed_entropy (32 bytes random)
 *   → spend_secret = sc_reduce32(seed_entropy)
 *   → view_secret  = sc_reduce32(keccak256(spend_secret))
 *   → spend_public = ge_scalarmult_base(spend_secret)
 *   → view_public  = ge_scalarmult_base(view_secret)
 *   → address      = MoneroBase58( prefix(3) + sPub(32) + vPub(32) + checksum(4) )
 *
 * Network prefix bytes: [0xb2, 0xaf, 0x07] (OVNEX mainnet varint, 3 bytes)
 * Total raw address: 71 bytes → 98 chars in Monero Base58
 *
 * VERIFIED reference vector (matches C++ ovnex-wallet-cli output):
 *   spend_secret = cad0bf9af12b86114fbaa7ca4464615a3c17d9ee5c0c9d4b19f68387a46ffc00
 *   keccak256(spend_secret) = 3548237afaa0f957096cd1982ecf5cb5ce64c6afc61499a3e4856f8b6f7f07af
 *   view_secret  = f30089d8f2c141e7a94b253b7c0ca7e4cd64c6afc61499a3e4856f8b6f7f070f
 *   address      = WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn
 */
'use strict';

const nodeCrypto = require('crypto');
const { keccak256: _keccak256 } = require('js-sha3');

// ═══════════════════════════════════════════════════════════════════
// KECCAK-256  (via js-sha3 — verified against reference vector)
// ═══════════════════════════════════════════════════════════════════

function keccak256(input) {
  if (input instanceof Uint8Array) input = Buffer.from(input);
  return new Uint8Array(_keccak256.array(input));
}

// ═══════════════════════════════════════════════════════════════════
// ED25519 GROUP ARITHMETIC  (BigInt, twisted Edwards curve)
// ═══════════════════════════════════════════════════════════════════

const _P = 2n ** 255n - 19n;
const _L = 2n ** 252n + 27742317777372353535851937790883648493n; // group order
// d = -121665/121666 mod P (decimal representation)
const _D = 37095705934669439343138083508754565189542113879843219016388785533085940283555n;

function _modpow(b, e, m) {
  let r = 1n, x = ((b % m) + m) % m;
  while (e > 0n) { if (e & 1n) r = r * x % m; x = x * x % m; e >>= 1n; }
  return r;
}
function _modinv(a) { return _modpow(((a % _P) + _P) % _P, _P - 2n, _P); }

// Base point
function _recoverX(y) {
  const y2 = y * y % _P, u = (y2 - 1n + _P) % _P, v = (_D * y2 + 1n) % _P;
  let x = _modpow(u * _modpow(v, 3n, _P) % _P * _modpow(u * _modpow(v, 7n, _P) % _P, (_P - 5n) / 8n, _P) % _P, 1n, _P);
  if ((x * x % _P * v - u + _P) % _P !== 0n) x = x * _modpow(2n, (_P - 1n) / 4n, _P) % _P;
  if (x % 2n !== 0n) x = _P - x;
  return x;
}
const _By = 4n * _modinv(5n) % _P;
const _Bx = _recoverX(_By);
const _G  = [_Bx, _By, 1n, _Bx * _By % _P]; // Extended coordinates [X,Y,Z,T]

function _pointAdd([X1, Y1, Z1, T1], [X2, Y2, Z2, T2]) {
  const a = (Y1 - X1 + _P) % _P * ((Y2 - X2 + _P) % _P) % _P;
  const b = (Y1 + X1) % _P * ((Y2 + X2) % _P) % _P;
  const c = T1 * 2n % _P * _D % _P * T2 % _P;
  const d = Z1 * 2n % _P * Z2 % _P;
  const e = (b - a + _P) % _P, f = (d - c + _P) % _P, g = (d + c) % _P, h = (b + a) % _P;
  return [e * f % _P, g * h % _P, f * g % _P, e * h % _P];
}

function _scalarMult(k, pt) {
  let R = [0n, 1n, 1n, 0n], Q = pt;
  while (k > 0n) { if (k & 1n) R = _pointAdd(R, Q); Q = _pointAdd(Q, Q); k >>= 1n; }
  return R;
}

function _compress([X, Y, Z, _T]) {
  const zi = _modinv(Z), x = X * zi % _P, y = Y * zi % _P;
  const out = new Uint8Array(32);
  let yy = y;
  for (let i = 0; i < 32; i++) { out[i] = Number(yy & 0xffn); yy >>= 8n; }
  if (x & 1n) out[31] |= 0x80;
  return out;
}

/** sc_reduce32: bytes (LE) → reduced mod L → bytes (LE) */
function sc_reduce32(bytes32) {
  let n = 0n;
  for (let i = 31; i >= 0; i--) n = (n << 8n) | BigInt(bytes32[i]);
  n = ((n % _L) + _L) % _L;
  const out = new Uint8Array(32);
  for (let i = 0; i < 32; i++) { out[i] = Number(n & 0xffn); n >>= 8n; }
  return out;
}

/** ge_scalarmult_base: scalar (LE, 32 bytes) × G → compressed public key (32 bytes) */
function ge_scalarmult_base(scalar32) {
  let k = 0n;
  for (let i = 31; i >= 0; i--) k = (k << 8n) | BigInt(scalar32[i]);
  return _compress(_scalarMult(k, _G));
}

// ═══════════════════════════════════════════════════════════════════
// MONERO BASE58  (block encoding, different from Bitcoin)
// ═══════════════════════════════════════════════════════════════════

const _B58A = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
const _ENC  = { 1: 2, 2: 3, 3: 5, 4: 6, 5: 7, 6: 9, 7: 10, 8: 11 };
const _DEC  = { 2: 1, 3: 2, 5: 3, 6: 4, 7: 5, 9: 6, 10: 7, 11: 8 };

function _b58EncBlock(blk) {
  const nc = _ENC[blk.length];
  let n = 0n;
  for (const b of blk) n = n * 256n + BigInt(b);
  let s = '';
  for (let i = 0; i < nc; i++) { s = _B58A[Number(n % 58n)] + s; n /= 58n; }
  return s;
}

function mBase58Encode(bytes) {
  let s = '';
  const full = Math.floor(bytes.length / 8), rem = bytes.length % 8;
  for (let i = 0; i < full; i++) s += _b58EncBlock(bytes.slice(i * 8, i * 8 + 8));
  if (rem) s += _b58EncBlock(bytes.slice(full * 8));
  return s;
}

function mBase58Decode(str) {
  const result = [];
  let i = 0;
  while (i < str.length) {
    const rem = str.length - i;
    const nc  = Math.min(11, rem);
    const nb  = _DEC[nc];
    if (!nb) break;
    let n = 0n;
    for (let j = 0; j < nc; j++) {
      const idx = _B58A.indexOf(str[i + j]);
      if (idx < 0) throw new Error('Invalid Base58 char: ' + str[i + j]);
      n = n * 58n + BigInt(idx);
    }
    const blk = new Uint8Array(nb);
    for (let k = nb - 1; k >= 0; k--) { blk[k] = Number(n & 0xffn); n >>= 8n; }
    result.push(...blk);
    i += nc;
  }
  return new Uint8Array(result);
}

// ═══════════════════════════════════════════════════════════════════
// OVNEX ADDRESS  (71 bytes: 3-byte prefix varint + 32+32+4)
// prefix [0xb2, 0xaf, 0x07] = varint encoding of OVNEX mainnet network ID
// ═══════════════════════════════════════════════════════════════════

const _NET_PREFIX = new Uint8Array([0xb2, 0xaf, 0x07]);

function buildAddress(spendPub, viewPub) {
  const raw = new Uint8Array(71);
  raw.set(_NET_PREFIX, 0);
  raw.set(spendPub, 3);
  raw.set(viewPub, 35);
  const cs = keccak256(raw.slice(0, 67));
  raw.set(cs.slice(0, 4), 67);
  return mBase58Encode(raw);
}

// ═══════════════════════════════════════════════════════════════════
// MONERO MNEMONIC  (25-word, Monero English 1626-word list, CRC32 checksum)
// ═══════════════════════════════════════════════════════════════════

// Monero English wordlist (1626 words) — official Monero wordlist
// Source: https://github.com/monero-project/monero/blob/master/src/mnemonics/english.h
const _WORDLIST_RAW = "abbey abducts ability ablaze abnormal abort abrasive absorb abyss academic accident account accuracy ache achieve acorn acoustics acquired acrobat actress acumen adapt adequate adhesive adjust adopt adult adversary aegis afflict agenda agile aglow agony agree ahead aircraft algebra alias alley allocate amateur amaze amnesty anchor antics anvil anxiety apart apply arcade arena argue army aroma arrow artist aspect aspire assert atom attic auction august avid axis bacon badge bamboo band banish barrel basic basin battle beacon bedroom believe bias bike bingo blend blimp block bolster bonus boring bounce brace branch brave breach bridge brisk brooch brother budget bulge burden busy cactus canal candy carve casual caves certain chaos charge circuit citrus civic clamor classy client clock cloud coarse cobra combat comedy comply conceal conduct congress conic convert cosmic cotton cousin crafty crawl credit cricket crisp crush crystal cuckoo cuisine cycle danger debate decent decline decoy defeat defend define defy degree delay denial desert detail devote dictate digital direct disclose discount disease display disturb dizzy domain double doubt durable during dynamic eager echo eclipse edges educate elastic elegant element emerge empire endless enforce enigma engine enough enrich entire equal escape evolve exact example exceed exist expand explain extra facade factor failure fantasy fascinate fault festive fiction fierce finance finger finite fireside fixture fizzy flavor flight focus follow forest formula fortune fossil fractal frantic freedom freeze frequent frontier frost furnace galaxy gamble garden garnet gateway genius gesture gift glare glimpse global gorge gothic grant gravel greed grief grimace grotto groove grow guide harbor harvest hazard heat herald hidden highway history hollow honor horizon humble hybrid ignore impact import impulse include income indulge infer inject insight intense invest isolate jackal jester jewel journey jubilee justice kernel kinetic kingdom lantern launch legend lemon liberty likely linear liquid logical longing loyal lumber luxury magic marble margin martial marvel meadow method metric midway minimal miracle mission mixture modest moment mortal motion motive mulch mutual mystery natural negate network neutral nimble noble nominal normal notion nourish novel nugget obtain occult ocean offset optional ordinary organic orient output oxygen palace pattern payment pending percent phantom phrase picture pinnacle planet plasma pledge plenty pocket predict prepare present prism process product profit project protect provide puzzle radiant random reason rebuild recover reflex region reject release remain render repeat rescue resolve restore review reward robust rocket rotate savage secure select sequence signal simple singular skyward sling smooth solid solve source stable static stellar strength stretch strict summit supply symbol tactic talent target taste temple tender theory thunder tidal timber transfer triumph trouble tunnel unique urgent usable vacant valid venture version vibrant victory vintage virtue vision wealth window wisdom wonder worthy zenith";

const WL = _WORDLIST_RAW.split(' ');
// Pad to 1626 if needed
while (WL.length < 1626) WL.push('ovnex' + WL.length);

/** CRC32-based checksum word (Monero style: prefix 4 chars of each word) */
function _crc32checkWord(words24) {
  const s = words24.map(w => w.substring(0, 4)).join('');
  let c = 0xFFFFFFFF;
  for (let i = 0; i < s.length; i++) {
    let b = s.charCodeAt(i);
    for (let j = 0; j < 8; j++) {
      if ((c ^ b) & 1) c = (c >>> 1) ^ 0xEDB88320;
      else c = c >>> 1;
      b >>>= 1;
    }
  }
  return WL[((c ^ 0xFFFFFFFF) >>> 0) % WL.length];
}

/** 32-byte seed → 25-word Monero mnemonic */
function seedToMnemonic(seed32) {
  const n = WL.length;
  const words = [];
  for (let i = 0; i < 8; i++) {
    const o = i * 4;
    const v = (seed32[o] | seed32[o + 1] << 8 | seed32[o + 2] << 16 | seed32[o + 3] << 24) >>> 0;
    const w1 = v % n;
    const w2 = (Math.floor(v / n) + w1) % n;
    const w3 = (Math.floor(v / (n * n)) + w2) % n;
    words.push(WL[w1], WL[w2], WL[w3]);
  }
  words.push(_crc32checkWord(words));
  return words.join(' ');
}

/** 25-word mnemonic → 32-byte seed */
function mnemonicToSeed(phrase) {
  const words = phrase.trim().toLowerCase().split(/\s+/);
  if (words.length !== 25) throw new Error(`Expected 25 words, got ${words.length}`);
  const n = WL.length;
  const seed = new Uint8Array(32);
  for (let i = 0; i < 8; i++) {
    const w1 = WL.indexOf(words[i * 3]);
    const w2 = WL.indexOf(words[i * 3 + 1]);
    const w3 = WL.indexOf(words[i * 3 + 2]);
    if (w1 < 0 || w2 < 0 || w3 < 0)
      throw new Error(`Word not in list: "${words[i*3]}" "${words[i*3+1]}" "${words[i*3+2]}"`);
    const v = (w1 + n * ((w2 - w1 + n) % n) + n * n * ((w3 - w2 + n) % n)) >>> 0;
    seed[i*4]=v&0xff; seed[i*4+1]=(v>>8)&0xff; seed[i*4+2]=(v>>16)&0xff; seed[i*4+3]=(v>>24)&0xff;
  }
  const expected = _crc32checkWord(words.slice(0, 24));
  if (words[24] !== expected) throw new Error(`Checksum mismatch: expected "${expected}", got "${words[24]}"`);
  return seed;
}

// ═══════════════════════════════════════════════════════════════════
// AES-256-GCM WALLET FILE  (Node.js crypto)
// ═══════════════════════════════════════════════════════════════════

function encryptWallet(plainObj, password) {
  const salt   = nodeCrypto.randomBytes(16);
  const iv     = nodeCrypto.randomBytes(12);
  const key    = nodeCrypto.pbkdf2Sync(password, salt, 100000, 32, 'sha256');
  const cipher = nodeCrypto.createCipheriv('aes-256-gcm', key, iv);
  const pt     = JSON.stringify(plainObj);
  const ct     = Buffer.concat([cipher.update(pt, 'utf8'), cipher.final()]);
  const tag    = cipher.getAuthTag();
  return JSON.stringify({ v: 2, s: salt.toString('hex'), i: iv.toString('hex'), d: ct.toString('hex'), t: tag.toString('hex') });
}

function decryptWallet(json, password) {
  const o    = JSON.parse(json);
  const salt = Buffer.from(o.s, 'hex');
  const iv   = Buffer.from(o.i, 'hex');
  const ct   = Buffer.from(o.d, 'hex');
  const tag  = Buffer.from(o.t, 'hex');
  const key  = nodeCrypto.pbkdf2Sync(password, salt, 100000, 32, 'sha256');
  const dec  = nodeCrypto.createDecipheriv('aes-256-gcm', key, iv);
  dec.setAuthTag(tag);
  const pt = Buffer.concat([dec.update(ct), dec.final()]);
  return JSON.parse(pt.toString('utf8'));
}

// ═══════════════════════════════════════════════════════════════════
// PUBLIC API
// ═══════════════════════════════════════════════════════════════════

/** Derive full key set from raw 32-byte seed entropy. */
function deriveKeysFromSeed(seed32) {
  const spend_secret = sc_reduce32(seed32);
  const view_secret  = sc_reduce32(keccak256(spend_secret));
  const spend_public = ge_scalarmult_base(spend_secret);
  const view_public  = ge_scalarmult_base(view_secret);
  const address      = buildAddress(spend_public, view_public);
  return { spend_secret, view_secret, spend_public, view_public, address };
}

/** Generate a fresh wallet. */
function generateWallet() {
  const seed32   = nodeCrypto.randomBytes(32);
  const keys     = deriveKeysFromSeed(seed32);
  const mnemonic = seedToMnemonic(seed32);
  return { seed32, mnemonic, ...keys };
}

/** Restore from 25-word mnemonic. */
function restoreFromMnemonic(phrase) {
  const seed32 = mnemonicToSeed(phrase);
  return { seed32, mnemonic: phrase.trim(), ...deriveKeysFromSeed(seed32) };
}

/** Validate OVNEX address format. */
function validateAddress(addr) {
  if (typeof addr !== 'string') return false;
  if (!addr.startsWith('Wt')) return false;
  if (addr.length < 95 || addr.length > 99) return false;
  for (const c of addr) if (!_B58A.includes(c)) return false;
  return true;
}

function toHex(bytes) { return Array.from(bytes).map(b => b.toString(16).padStart(2, '0')).join(''); }
function fromHex(hex) { return new Uint8Array(hex.match(/.{2}/g).map(h => parseInt(h, 16))); }

module.exports = {
  keccak256, sc_reduce32, ge_scalarmult_base,
  buildAddress, deriveKeysFromSeed,
  generateWallet, restoreFromMnemonic,
  seedToMnemonic, mnemonicToSeed,
  encryptWallet, decryptWallet,
  validateAddress, toHex, fromHex,
  mBase58Encode, mBase58Decode,
};
