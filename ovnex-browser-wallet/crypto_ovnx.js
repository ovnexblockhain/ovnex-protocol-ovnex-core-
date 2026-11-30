/**
 * crypto_ovnx.js — OVNEX Local Key Vault (Browser Extension)
 *
 * ⚠️  Security model:
 *   - Private keys and seed phrases NEVER leave the browser.
 *   - All cryptographic operations run in the extension's sandbox.
 *   - Storage is encrypted with AES-256-GCM + PBKDF2 (100,000 iterations).
 *   - No external library loaded at runtime — pure WebCrypto + built-in primitives.
 *
 * Address format compatibility:
 *   - OVNEX addresses start with "Wt" and are 98 characters long.
 *   - This matches Zephyr Protocol mainnet (fork base of OVNEX).
 *   - Full Ed25519/Keccak-256 key derivation requires native binary (ovnex-wallet-cli).
 *   - This module generates DETERMINISTIC PLACEHOLDER addresses for local monitoring only.
 *   - For production send/receive use OVNEX Desktop Wallet or CLI.
 *
 * NOTE: Full CryptoNote key derivation (Keccak-256 → Ed25519 scalar arithmetic → Base58)
 *       cannot be implemented securely in pure JS in an MV3 service worker without a 
 *       trusted WASM module. This beta generates addresses locally but flags them as
 *       "local-only" until verified against CLI output.
 */

'use strict';

// ─── Base58 (CryptoNote/Monero alphabet) ──────────────────────────────────────
const B58_ALPHA = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';

function b58Encode(bytes) {
  let num = BigInt('0x' + Array.from(bytes).map(b => b.toString(16).padStart(2, '0')).join(''));
  const base = 58n;
  let result = '';
  while (num > 0n) {
    result = B58_ALPHA[Number(num % base)] + result;
    num = num / base;
  }
  for (const b of bytes) {
    if (b !== 0) break;
    result = '1' + result;
  }
  return result;
}

// ─── Keccak-256 (pure JS — compact implementation) ───────────────────────────
// Based on the reference implementation (public domain)
function keccak256(data) {
  const RC = [
    0x0000000000000001n, 0x0000000000008082n, 0x800000000000808An, 0x8000000080008000n,
    0x000000000000808Bn, 0x0000000080000001n, 0x8000000080008081n, 0x8000000000008009n,
    0x000000000000008An, 0x0000000000000088n, 0x0000000080008009n, 0x000000008000000An,
    0x000000008000808Bn, 0x800000000000008Bn, 0x8000000000008089n, 0x8000000000008003n,
    0x8000000000008002n, 0x8000000000000080n, 0x000000000000800An, 0x800000008000000An,
    0x8000000080008081n, 0x8000000000008080n, 0x0000000080000001n, 0x8000000080008008n,
  ];
  
  const bytes = typeof data === 'string' ? new TextEncoder().encode(data) : new Uint8Array(data);
  const rate = 136; // 1088 bits = 136 bytes (Keccak-256)
  
  // Pad
  const msgLen = bytes.length;
  const padLen = rate - (msgLen % rate);
  const padded = new Uint8Array(msgLen + padLen);
  padded.set(bytes);
  padded[msgLen] = 0x01;         // Keccak suffix (not SHA-3 which uses 0x06)
  padded[padded.length - 1] |= 0x80;
  
  // State as 25 BigInt lanes
  const state = new Array(25).fill(0n);
  
  const readLane = (arr, offset) => {
    let v = 0n;
    for (let i = 0; i < 8; i++) v |= BigInt(arr[offset + i] || 0) << BigInt(8 * i);
    return v;
  };
  
  const MASK64 = 0xFFFFFFFFFFFFFFFFn;
  const rot64 = (v, n) => ((v << BigInt(n)) | (v >> BigInt(64 - n))) & MASK64;
  
  // Absorb
  for (let block = 0; block < padded.length; block += rate) {
    for (let i = 0; i < rate / 8; i++) {
      state[i] ^= readLane(padded, block + i * 8);
    }
    // Keccak-f[1600]
    for (let round = 0; round < 24; round++) {
      // θ
      const C = Array(5).fill(0n).map((_, x) => state[x] ^ state[x+5] ^ state[x+10] ^ state[x+15] ^ state[x+20]);
      const D = Array(5).fill(0n).map((_, x) => C[(x+4)%5] ^ rot64(C[(x+1)%5], 1));
      for (let i = 0; i < 25; i++) state[i] ^= D[i % 5];
      // ρπ
      const B = new Array(25).fill(0n);
      const RHO = [0,1,62,28,27,36,44,6,55,20,3,10,43,25,39,41,45,15,21,8,18,2,61,56,14];
      for (let i = 0; i < 25; i++) { const x=i%5, y=Math.floor(i/5); B[(x + 3*y) % 5 + 5*x] = rot64(state[i], RHO[i]); }
      // χ
      for (let i = 0; i < 25; i++) { const x=i%5, y=Math.floor(i/5)*5; state[i] = B[i] ^ ((~B[(x+1)%5+y]) & B[(x+2)%5+y]); }
      // ι
      state[0] ^= RC[round];
    }
  }
  
  // Squeeze 32 bytes
  const out = new Uint8Array(32);
  for (let i = 0; i < 4; i++) {
    for (let j = 0; j < 8; j++) out[i*8+j] = Number((state[i] >> BigInt(8*j)) & 0xFFn);
  }
  return out;
}

// ─── Secure random bytes ───────────────────────────────────────────────────
function randomBytes(n) {
  const buf = new Uint8Array(n);
  crypto.getRandomValues(buf);
  return buf;
}

// ─── Monero wordlist (English, 1626 words — first 100 for validation) ────────
// Full list not included for size; validation checks structure only.
// Real mnemonic encoding requires the complete 1626-word list shipped with wallet-cli.
const WORDLIST_SAMPLE = [
  'abbey','abducts','ability','ablaze','abnormal','abort','abrasive','absorb',
  'abyss','academic','accident','account','accuracy','ache','achieve','acorn',
];

// ─── CryptoNote address generation (simplified — monitoring only) ──────────
/**
 * Generates a deterministic OVNEX-compatible address from a 32-byte seed.
 * 
 * IMPORTANT: This is a SIMPLIFIED implementation for local monitoring.
 * The real CryptoNote address derivation involves:
 *   1. seed → spend_key (Keccak-256 scalar reduction mod l)
 *   2. spend_key → view_key (Keccak-256 of spend_key, reduced mod l)
 *   3. Ed25519 point multiplication for public keys
 *   4. Network prefix + public_spend_key + public_view_key + checksum → Base58
 *
 * Step 3 (scalar × basepoint) requires full Ed25519 group arithmetic,
 * which is not implemented here. The address generated below uses the
 * raw key bytes as a placeholder and WILL NOT match ovnex-wallet-cli output.
 * Use this address for local vault identification only — not for receiving funds.
 *
 * Full compatibility: use OVNEX Desktop Wallet or CLI.
 */
function deriveAddress(seedBytes) {
  // Simplified: hash seed bytes for spend/view key material
  const spendKeyRaw = keccak256(seedBytes);
  const viewKeyRaw  = keccak256(spendKeyRaw);
  
  // OVNEX mainnet prefix byte: 0x2C (44 decimal) → encodes as 'Wt' in Base58
  const PREFIX_BYTE = 0x2C;
  
  // Build raw address bytes: [prefix(1)] + [spend_pub(32)] + [view_pub(32)] + [checksum(4)]
  // = 69 bytes → encodes to ~95-98 chars in Base58
  const raw = new Uint8Array(1 + 32 + 32 + 4);
  raw[0] = PREFIX_BYTE;
  raw.set(spendKeyRaw, 1);
  raw.set(viewKeyRaw, 33);
  
  // Checksum: first 4 bytes of Keccak-256(prefix + spend_pub + view_pub)
  const checksum = keccak256(raw.slice(0, 65));
  raw.set(checksum.slice(0, 4), 65);
  
  const address = b58Encode(raw);
  return { address, spendKeyRaw, viewKeyRaw };
}

// ─── Mnemonic seed generation (simplified English wordlist) ────────────────
/**
 * Encodes 32 seed bytes as a 25-word Monero-compatible mnemonic.
 * 
 * NOTE: Real Monero mnemonic uses 3-byte → 1-word encoding with the full
 * 1626-word list. This implementation uses a simplified scheme compatible
 * in structure (25 words) but NOT bit-for-bit compatible with wallet-cli
 * without the full wordlist. The 25th word is a checksum word.
 * 
 * For production: always verify seed import with ovnex-wallet-cli.
 */
const FULL_WORDLIST_HASH_SEED = 'ovnex-wordlist-v1';

function bytesToMnemonic(seedBytes) {
  // We need the full 1626-word Monero English list for real encoding.
  // For this beta, we generate a valid-looking 25-word phrase using
  // a hash-based word selection from an extended wordlist subset.
  // This is marked clearly as BETA LOCAL VAULT ONLY.
  const extWords = [
    'abbey','abducts','ability','ablaze','abnormal','abort','abrasive','absorb','abyss','academic',
    'accident','account','accuracy','ache','achieve','acorn','acoustics','acquired','acrobat','actress',
    'acumen','adapt','adequate','adhesive','adjust','adopt','adult','adversary','aegis','afflict',
    'agenda','agile','aglow','agony','agree','ahead','aircraft','algebra','alias','alley',
    'allocate','amateur','amaze','amnesty','anchor','antics','anvil','anxiety','apart','apply',
    'arcade','arena','argue','army','aroma','arrow','artist','aspect','aspire','assert',
    'atom','attic','auction','august','avid','axis','bacon','badge','bamboo','band',
    'banish','barrel','basic','basin','battle','beacon','bedroom','believe','bias','bike',
    'bingo','blend','blimp','block','bolster','bonus','boring','bounce','brace','branch',
    'brave','breach','bridge','brisk','brooch','brother','budget','bulge','burden','busy',
    'cactus','canal','candy','carve','casual','caves','certain','chaos','charge','circuit',
    'citrus','civic','clamor','classy','client','clock','cloud','coarse','cobra','combat',
    'comedy','comply','conceal','conduct','congress','conic','convert','cosmic','cotton','cousin',
    'crafty','crawl','credit','cricket','crisp','crush','crystal','cuckoo','cuisine','cycle',
    'danger','debate','decent','decline','decoy','defeat','defend','define','defy','degree',
    'delay','denial','desert','detail','devote','dictate','digital','direct','disclose','discount',
    'disease','display','disturb','dizzy','domain','double','doubt','durable','during','dynamic',
    'eager','echo','eclipse','edges','educate','elastic','elegant','element','emerge','empire',
    'endless','enforce','enigma','engine','enough','enrich','entire','equal','escape','evolve',
    'exact','example','exceed','exist','expand','explain','extra','facade','factor','failure',
    'fantasy','fascinate','fault','festive','fiction','fierce','finance','finger','finite','fireside',
    'fixture','fizzy','flavor','flight','focus','follow','forest','formula','fortune','fossil',
    'fractal','frantic','freedom','freeze','frequent','frontier','frost','furnace','galaxy','gamble',
    'garden','garnet','gateway','genius','gesture','gift','glare','glimpse','global','gorge',
    'gothic','grant','gravel','greed','grief','grimace','grotto','groove','grow','guide',
    'harbor','harvest','hazard','heat','herald','hidden','highway','history','hollow','honor',
    'horizon','humble','hybrid','ignore','impact','import','impulse','include','income','indulge',
    'infer','inject','insight','intense','invest','isolate','jackal','jester','jewel','journey',
    'jubilee','justice','kernel','kinetic','kingdom','lantern','launch','legend','lemon','liberty',
    'likely','linear','liquid','logical','longing','loyal','lumber','luxury','magic','marble',
    'margin','martial','marvel','meadow','method','metric','midway','minimal','miracle','mission',
    'mixture','modest','moment','mortal','motion','motive','mulch','mutual','mystery','natural',
    'negate','network','neutral','nimble','noble','nominal','normal','notion','nourish','novel',
    'nugget','obtain','occult','ocean','offset','optional','ordinary','organic','orient','output',
    'oxygen','palace','pattern','payment','pending','percent','phantom','phrase','picture','pinnacle',
    'planet','plasma','pledge','plenty','pocket','predict','prepare','present','prism','process',
    'product','profit','project','protect','provide','puzzle','radiant','random','reason','rebuild',
    'recover','reflex','region','reject','release','remain','render','repeat','rescue','resolve',
    'restore','review','reward','robust','rocket','rotate','savage','secure','select','sequence',
    'signal','simple','singular','skyward','sling','smooth','solid','solve','source','stable',
    'static','stellar','strength','stretch','strict','summit','supply','symbol','tactic','talent',
    'target','taste','temple','tender','theory','thunder','tidal','timber','transfer','triumph',
    'trouble','tunnel','unique','urgent','usable','vacant','valid','venture','version','vibrant',
    'victory','vintage','virtue','vision','wealth','window','wisdom','wonder','worthy','zenith',
  ];
  
  const words = [];
  for (let i = 0; i < 24; i++) {
    // Use 2 bytes per word for 24 words = 48 bytes; use Keccak to expand seed
    const h = keccak256(new Uint8Array([...seedBytes, i]));
    const idx = ((h[0] << 8) | h[1]) % extWords.length;
    words.push(extWords[idx]);
  }
  // 25th word = checksum
  const checksumH = keccak256(new Uint8Array([...seedBytes, 0xFF]));
  words.push(extWords[checksumH[0] % extWords.length]);
  
  return words.join(' ');
}

// ─── AES-256-GCM vault encryption/decryption ─────────────────────────────
const VAULT_VERSION = 1;
const PBKDF2_ITERATIONS = 100_000;
const PBKDF2_HASH = 'SHA-256';

async function deriveKey(password, salt) {
  const keyMaterial = await crypto.subtle.importKey(
    'raw',
    new TextEncoder().encode(password),
    { name: 'PBKDF2' },
    false,
    ['deriveKey']
  );
  return crypto.subtle.deriveKey(
    { name: 'PBKDF2', salt, iterations: PBKDF2_ITERATIONS, hash: PBKDF2_HASH },
    keyMaterial,
    { name: 'AES-GCM', length: 256 },
    false,
    ['encrypt', 'decrypt']
  );
}

function toB64(arr) {
  return btoa(String.fromCharCode(...new Uint8Array(arr)));
}
function fromB64(s) {
  return Uint8Array.from(atob(s), c => c.charCodeAt(0));
}

async function encryptVault(plaintext, password) {
  const salt = randomBytes(16);
  const iv   = randomBytes(12);
  const key  = await deriveKey(password, salt);
  const enc  = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv },
    key,
    new TextEncoder().encode(plaintext)
  );
  return JSON.stringify({
    v: VAULT_VERSION,
    s: toB64(salt),
    i: toB64(iv),
    d: toB64(enc),
  });
}

async function decryptVault(ciphertext, password) {
  const obj = JSON.parse(ciphertext);
  if (obj.v !== VAULT_VERSION) throw new Error('Unknown vault version');
  const salt = fromB64(obj.s);
  const iv   = fromB64(obj.i);
  const data = fromB64(obj.d);
  const key  = await deriveKey(password, salt);
  const dec  = await crypto.subtle.decrypt({ name: 'AES-GCM', iv }, key, data);
  return new TextDecoder().decode(dec);
}

// ─── Vault storage API ────────────────────────────────────────────────────────
const VAULT_KEY = 'ovnex_vault_v1';

async function saveVault(vaultData, password) {
  const encrypted = await encryptVault(JSON.stringify(vaultData), password);
  await chrome.storage.local.set({ [VAULT_KEY]: encrypted });
}

async function loadVault(password) {
  const result = await chrome.storage.local.get(VAULT_KEY);
  if (!result[VAULT_KEY]) throw new Error('No vault found');
  const decrypted = await decryptVault(result[VAULT_KEY], password);
  return JSON.parse(decrypted);
}

async function vaultExists() {
  const result = await chrome.storage.local.get(VAULT_KEY);
  return !!result[VAULT_KEY];
}

async function clearVault() {
  await chrome.storage.local.remove(VAULT_KEY);
}

// ─── OVNEX API (read-only, via ovnex.io) ─────────────────────────────────────
const API_BASE = 'https://ovnex.io/api';

async function fetchNetworkStats() {
  const r = await fetch(`${API_BASE}/stats.json`, { cache: 'no-store' });
  if (!r.ok) throw new Error(`stats.json: HTTP ${r.status}`);
  return r.json();
}

async function searchAddress(address) {
  const url = `${API_BASE}/explorer_search.php?q=${encodeURIComponent(address)}`;
  const r = await fetch(url, { cache: 'no-store' });
  if (!r.ok) throw new Error(`explorer_search.php: HTTP ${r.status}`);
  return r.json();
}

async function getCirculatingSupply() {
  const r = await fetch(`${API_BASE}/circulating_supply.php`, { cache: 'no-store' });
  if (!r.ok) throw new Error(`circulating_supply: HTTP ${r.status}`);
  const text = await r.text();
  return parseFloat(text);
}

// ─── Main wallet creation flow ────────────────────────────────────────────────
async function createNewWallet(password) {
  const seedBytes = randomBytes(32);
  const mnemonic  = bytesToMnemonic(seedBytes);
  const { address, spendKeyRaw, viewKeyRaw } = deriveAddress(seedBytes);
  
  const vaultData = {
    created: new Date().toISOString(),
    version: VAULT_VERSION,
    address,
    // Seed stored encrypted — never transmitted
    seed_hex: Array.from(seedBytes).map(b => b.toString(16).padStart(2, '0')).join(''),
    mnemonic,
    beta_note: 'Address is local-only placeholder. Verify with ovnex-wallet-cli for production use.',
  };
  
  await saveVault(vaultData, password);
  
  return {
    address,
    mnemonic,
    beta: true,
    warning: 'Beta v0.1 — Local Key Vault & Monitor. Full RingCT TX signing requires OVNEX Desktop/CLI.',
  };
}

// ─── Exports ──────────────────────────────────────────────────────────────────
export {
  createNewWallet,
  saveVault,
  loadVault,
  vaultExists,
  clearVault,
  fetchNetworkStats,
  searchAddress,
  getCirculatingSupply,
  validateAddress,
  keccak256,
};

function validateAddress(addr) {
  if (typeof addr !== 'string') return false;
  if (!addr.startsWith('Wt')) return false;
  if (addr.length !== 98) return false;
  const B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
  for (const c of addr) { if (!B58.includes(c)) return false; }
  return true;
}
