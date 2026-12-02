/**
 * popup.js — OVNEX Browser Wallet UI Controller v0.2
 *
 * Runs in the extension popup (MV3 extension page context).
 * Depends on ovnex_crypto.js loaded before this file (sets globalThis.OvnexCrypto).
 * Uses chrome.storage.local for encrypted vault persistence.
 * NO inline event handlers — CSP compliant.
 * NO ES module imports — works without type="module" restrictions.
 */

'use strict';

// ─── Crypto engine reference ─────────────────────────────────────────────────
// ovnex_crypto.js is loaded before popup.js and sets globalThis.OvnexCrypto
var Crypto = (typeof OvnexCrypto !== 'undefined') ? OvnexCrypto : null;

// ─── Vault storage ─────────────────────────────────────────────────────────
var VAULT_KEY = 'ovnex_vault_v2';

async function saveVault(vaultData, password) {
  if (!Crypto) throw new Error('Crypto engine not loaded');
  var encrypted = await Crypto.encryptWallet(vaultData, password);
  return new Promise(function(resolve, reject) {
    var obj = {};
    obj[VAULT_KEY] = encrypted;
    chrome.storage.local.set(obj, function() {
      if (chrome.runtime.lastError) reject(chrome.runtime.lastError);
      else resolve();
    });
  });
}

async function loadVault(password) {
  if (!Crypto) throw new Error('Crypto engine not loaded');
  return new Promise(function(resolve, reject) {
    chrome.storage.local.get(VAULT_KEY, async function(result) {
      if (chrome.runtime.lastError) { reject(chrome.runtime.lastError); return; }
      if (!result[VAULT_KEY]) { reject(new Error('No vault found')); return; }
      try {
        var decrypted = await Crypto.decryptWallet(result[VAULT_KEY], password);
        resolve(decrypted);
      } catch (e) {
        reject(new Error('Wrong password or corrupt vault'));
      }
    });
  });
}

function vaultExists() {
  return new Promise(function(resolve) {
    chrome.storage.local.get(VAULT_KEY, function(result) {
      resolve(!!(result && result[VAULT_KEY]));
    });
  });
}

function clearVaultStorage() {
  return new Promise(function(resolve) {
    chrome.storage.local.remove(VAULT_KEY, resolve);
  });
}

// ─── Wallet creation ──────────────────────────────────────────────────────────
async function createNewWallet(password) {
  if (!Crypto) throw new Error('Crypto engine (OvnexCrypto) is not loaded. Please reinstall the extension.');
  var wallet = Crypto.generateWallet();
  var vaultData = {
    version: 2,
    created: new Date().toISOString(),
    address: wallet.address,
    seed_hex: Crypto.toHex(wallet.seed32),
    mnemonic: wallet.mnemonic,
    spend_public: Crypto.toHex(wallet.spend_public),
    view_public: Crypto.toHex(wallet.view_public),
  };
  await saveVault(vaultData, password);
  return { address: wallet.address, mnemonic: wallet.mnemonic };
}

// ─── Network stats ────────────────────────────────────────────────────────────
async function fetchNetworkStats() {
  var r = await fetch('https://ovnex.io/api/stats.json', { cache: 'no-store' });
  if (!r.ok) throw new Error('stats.json HTTP ' + r.status);
  return r.json();
}

// ─── View management ──────────────────────────────────────────────────────────
var VIEWS = ['setup', 'unlock', 'wallet', 'loading'];

function showView(name) {
  VIEWS.forEach(function(v) {
    var el = document.getElementById('view-' + v);
    if (el) el.classList.toggle('hidden', v !== name);
  });
}

function showError(id, msg) {
  var el = document.getElementById(id);
  if (!el) return;
  el.textContent = msg;
  el.classList.remove('hidden');
  setTimeout(function() { el.classList.add('hidden'); }, 6000);
}

// ─── State ────────────────────────────────────────────────────────────────────
var sessionVault = null; // cleared on lock

// ─── Init ─────────────────────────────────────────────────────────────────────
async function init() {
  showView('loading');

  // Safety check: crypto engine must be present
  if (!Crypto) {
    showView('setup');
    showError('setup-error', 'Crypto engine failed to load. Please reinstall the extension.');
    return;
  }

  try {
    var exists = await vaultExists();
    showView(exists ? 'unlock' : 'setup');
  } catch (e) {
    showView('setup');
  }
}

// ─── Setup view ───────────────────────────────────────────────────────────────
document.getElementById('btn-create-vault').addEventListener('click', async function() {
  var pwd  = document.getElementById('setup-password').value;
  var conf = document.getElementById('setup-confirm').value;
  if (!pwd || pwd.length < 8) return showError('setup-error', 'Password must be at least 8 characters.');
  if (pwd !== conf) return showError('setup-error', 'Passwords do not match.');

  var btn = document.getElementById('btn-create-vault');
  btn.disabled = true;
  btn.textContent = 'Creating…';
  showView('loading');

  try {
    var result = await createNewWallet(pwd);
    sessionVault = { address: result.address, mnemonic: result.mnemonic };
    showWalletView();
  } catch (e) {
    showView('setup');
    showError('setup-error', 'Error: ' + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Create Vault & New Wallet';
  }
});

// ─── Unlock view ──────────────────────────────────────────────────────────────
document.getElementById('btn-unlock').addEventListener('click', async function() {
  var pwd = document.getElementById('unlock-password').value;
  if (!pwd) return showError('unlock-error', 'Enter your password.');
  var btn = document.getElementById('btn-unlock');
  btn.disabled = true;
  btn.textContent = 'Unlocking…';
  showView('loading');

  try {
    var vault = await loadVault(pwd);
    sessionVault = { address: vault.address, mnemonic: vault.mnemonic };
    showWalletView();
  } catch (e) {
    showView('unlock');
    showError('unlock-error', e.message || 'Wrong password or corrupt vault.');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Unlock';
  }
});

document.getElementById('btn-forget').addEventListener('click', async function() {
  if (!confirm('This will permanently delete your local vault. Make sure you have your seed phrase backed up!')) return;
  await clearVaultStorage();
  sessionVault = null;
  showView('setup');
});

// ─── Wallet view ──────────────────────────────────────────────────────────────
function showWalletView() {
  if (!sessionVault) { showView('unlock'); return; }
  document.getElementById('wallet-address').textContent = sessionVault.address || '—';
  showView('wallet');
  loadNetworkStats();
}

function formatHashrate(h) {
  if (h >= 1e9) return (h / 1e9).toFixed(2) + ' GH/s';
  if (h >= 1e6) return (h / 1e6).toFixed(2) + ' MH/s';
  if (h >= 1e3) return (h / 1e3).toFixed(1) + ' KH/s';
  return h + ' H/s';
}

async function loadNetworkStats() {
  try {
    var stats = await fetchNetworkStats();
    var h   = stats.height || stats.block_height || '—';
    var hr  = stats.hashrate || stats.network_hashrate || 0;
    var sup = stats.circulating_supply_ovnx || 0;
    var pool = stats.pool || {};

    document.getElementById('net-height').textContent   = '#' + h;
    document.getElementById('net-hashrate').textContent = hr > 0 ? formatHashrate(hr) : '—';
    document.getElementById('net-supply').textContent   = sup > 0 ? sup.toLocaleString() + ' OVNX' : '—';

    document.getElementById('pool-miners').textContent   = pool.miners !== undefined ? pool.miners : (stats.connected_miners || '—');
    document.getElementById('pool-hashrate').textContent = pool.hashrate > 0 ? formatHashrate(pool.hashrate) : '—';
    document.getElementById('pool-blocks').textContent   = pool.blocks_found !== undefined ? pool.blocks_found : '—';

    var dot = document.querySelector('.dot');
    if (dot) dot.style.background = '#22c55e';
  } catch (e) {
    document.getElementById('net-height').textContent = 'offline';
    var dot = document.querySelector('.dot');
    if (dot) dot.style.background = '#f59e0b';
  }
}

// Copy address
document.getElementById('btn-copy-addr').addEventListener('click', function() {
  var addr = document.getElementById('wallet-address').textContent;
  if (!addr || addr === '—') return;
  navigator.clipboard.writeText(addr).then(function() {
    var toast = document.getElementById('copy-toast');
    if (toast) {
      toast.classList.remove('hidden');
      setTimeout(function() { toast.classList.add('hidden'); }, 2000);
    }
  });
});

// Refresh
document.getElementById('btn-refresh').addEventListener('click', loadNetworkStats);

// Show seed
document.getElementById('btn-show-seed').addEventListener('click', function() {
  var container = document.getElementById('seed-container');
  if (!container) return;
  if (!container.classList.contains('hidden')) {
    container.classList.add('hidden');
    document.getElementById('btn-show-seed').textContent = 'Show Seed Phrase';
    return;
  }
  if (!sessionVault || !sessionVault.mnemonic) return;
  var words = sessionVault.mnemonic.split(' ');
  var el = document.getElementById('seed-words');
  if (el) {
    el.innerHTML = words.map(function(w, i) {
      return '<span style="color:#64748b;font-size:10px;">' + (i + 1).toString().padStart(2, '0') + '.</span> ' + w;
    }).join('  ');
  }
  container.classList.remove('hidden');
  document.getElementById('btn-show-seed').textContent = 'Hide Seed Phrase';
});

// Lock
document.getElementById('btn-lock').addEventListener('click', function() {
  sessionVault = null;
  var pwdEl = document.getElementById('unlock-password');
  if (pwdEl) pwdEl.value = '';
  showView('unlock');
});

// ─── Boot ─────────────────────────────────────────────────────────────────────
init();
