/**
 * popup.js — OVNEX Browser Wallet UI Controller
 * Runs in the extension popup (MV3 extension page context).
 */

import {
  createNewWallet,
  loadVault,
  vaultExists,
  clearVault,
  fetchNetworkStats,
  searchAddress,
  validateAddress,
} from './crypto_ovnx.js';

// ─── View management ──────────────────────────────────────────────────────────
const VIEWS = ['setup', 'unlock', 'wallet', 'loading'];
function showView(name) {
  VIEWS.forEach(v => {
    const el = document.getElementById(`view-${v}`);
    if (el) el.classList.toggle('hidden', v !== name);
  });
}

function showError(id, msg) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = msg;
  el.classList.remove('hidden');
  setTimeout(() => el.classList.add('hidden'), 5000);
}

// ─── State ────────────────────────────────────────────────────────────────────
let sessionVault = null;   // in-memory only; cleared on lock

// ─── Init ─────────────────────────────────────────────────────────────────────
async function init() {
  showView('loading');
  try {
    const exists = await vaultExists();
    if (!exists) {
      showView('setup');
    } else {
      showView('unlock');
    }
  } catch (e) {
    showView('setup');
  }
}

// ─── Setup view ───────────────────────────────────────────────────────────────
document.getElementById('btn-create-vault')?.addEventListener('click', async () => {
  const pwd  = document.getElementById('setup-password').value;
  const conf = document.getElementById('setup-confirm').value;
  if (!pwd || pwd.length < 8) return showError('setup-error', 'Password must be at least 8 characters.');
  if (pwd !== conf) return showError('setup-error', 'Passwords do not match.');

  const btn = document.getElementById('btn-create-vault');
  btn.disabled = true;
  btn.textContent = 'Creating…';
  showView('loading');

  try {
    const result = await createNewWallet(pwd);
    sessionVault = { address: result.address, mnemonic: result.mnemonic };
    showWalletView();
  } catch (e) {
    showView('setup');
    showError('setup-error', `Error: ${e.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Create Vault & New Wallet';
  }
});

// ─── Unlock view ──────────────────────────────────────────────────────────────
document.getElementById('btn-unlock')?.addEventListener('click', async () => {
  const pwd = document.getElementById('unlock-password').value;
  if (!pwd) return showError('unlock-error', 'Enter your password.');
  const btn = document.getElementById('btn-unlock');
  btn.disabled = true; btn.textContent = 'Unlocking…';
  showView('loading');

  try {
    const vault = await loadVault(pwd);
    sessionVault = { address: vault.address, mnemonic: vault.mnemonic };
    showWalletView();
  } catch (e) {
    showView('unlock');
    showError('unlock-error', 'Wrong password or corrupt vault.');
  } finally {
    btn.disabled = false; btn.textContent = 'Unlock';
  }
});

document.getElementById('btn-forget')?.addEventListener('click', async () => {
  if (!confirm('This will permanently delete your local vault. Make sure you have your seed phrase backed up!')) return;
  await clearVault();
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

async function loadNetworkStats() {
  try {
    const stats = await fetchNetworkStats();
    const h = stats.height ?? '—';
    const hr = stats.hashrate ?? 0;
    const sup = stats.circulating_supply_ovnx ?? 0;
    const pool = stats.pool ?? {};

    document.getElementById('net-height').textContent   = `#${h}`;
    document.getElementById('net-hashrate').textContent = hr > 0 ? `${formatHashrate(hr)}` : '—';
    document.getElementById('net-supply').textContent   = sup > 0 ? `${sup.toLocaleString()} OVNX` : '—';

    document.getElementById('pool-miners').textContent   = pool.miners ?? '—';
    document.getElementById('pool-hashrate').textContent = pool.hashrate > 0 ? formatHashrate(pool.hashrate) : '—';
    document.getElementById('pool-blocks').textContent   = pool.blocks_found ?? '—';

    // Update status dot to green (live)
    const dot = document.querySelector('.dot');
    if (dot) { dot.style.background = '#22c55e'; }
  } catch (e) {
    document.getElementById('net-height').textContent = 'offline';
    const dot = document.querySelector('.dot');
    if (dot) dot.style.background = '#f59e0b';
  }
}

function formatHashrate(h) {
  if (h >= 1e9) return `${(h/1e9).toFixed(2)} GH/s`;
  if (h >= 1e6) return `${(h/1e6).toFixed(2)} MH/s`;
  if (h >= 1e3) return `${(h/1e3).toFixed(1)} KH/s`;
  return `${h} H/s`;
}

// Copy address
document.getElementById('btn-copy-addr')?.addEventListener('click', () => {
  const addr = document.getElementById('wallet-address').textContent;
  navigator.clipboard.writeText(addr).then(() => {
    const toast = document.getElementById('copy-toast');
    if (toast) { toast.classList.remove('hidden'); setTimeout(() => toast.classList.add('hidden'), 2000); }
  });
});

// Refresh
document.getElementById('btn-refresh')?.addEventListener('click', loadNetworkStats);

// Show seed
document.getElementById('btn-show-seed')?.addEventListener('click', () => {
  const container = document.getElementById('seed-container');
  if (!container) return;
  if (!container.classList.contains('hidden')) {
    container.classList.add('hidden');
    document.getElementById('btn-show-seed').textContent = 'Show Seed Phrase';
    return;
  }
  if (!sessionVault?.mnemonic) return;
  const words = sessionVault.mnemonic.split(' ');
  const el = document.getElementById('seed-words');
  if (el) {
    el.innerHTML = words.map((w, i) => `<span style="color:#64748b;font-size:10px;">${(i+1).toString().padStart(2,'0')}.</span> ${w}`).join('  ');
  }
  container.classList.remove('hidden');
  document.getElementById('btn-show-seed').textContent = 'Hide Seed Phrase';
});

// Lock
document.getElementById('btn-lock')?.addEventListener('click', () => {
  sessionVault = null;
  document.getElementById('unlock-password') && (document.getElementById('unlock-password').value = '');
  showView('unlock');
});

// ─── Boot ─────────────────────────────────────────────────────────────────────
init();
