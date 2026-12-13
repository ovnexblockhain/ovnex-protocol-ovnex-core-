'use strict';
/* renderer.js — OVNEX Desktop Wallet UI v1.1 */

let currentAddress = '';
let refreshTimer   = null;
let miningRunning  = false;

// ── Init ─────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
  setupTitlebar();
  await loadWalletList();
  setupNavButtons();
  setupWalletForms();
  setupTabBar();
  setupDashboardButtons();
  setupMiningEvents();
  showPage('page-welcome');
});

// ── Titlebar ──────────────────────────────────────────────────────────────────
function setupTitlebar() {
  document.getElementById('btn-min')?.addEventListener('click', () => window.ovnex.minimize());
  document.getElementById('btn-max')?.addEventListener('click', () => window.ovnex.maximize());
  document.getElementById('btn-close')?.addEventListener('click', () => window.ovnex.close());
}

// ── Page navigation ───────────────────────────────────────────────────────────
function showPage(id) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  const pg = document.getElementById(id);
  if (pg) pg.classList.add('active');
}

function setupNavButtons() {
  document.querySelectorAll('[data-goto]').forEach(btn => {
    btn.addEventListener('click', () => showPage(btn.dataset.goto));
  });
}

// ── Wallet list (for unlock dropdown) ────────────────────────────────────────
async function loadWalletList() {
  const list = await window.ovnex.listWallets().catch(() => []);
  const sel  = document.getElementById('wallet-select');
  if (!sel) return;
  sel.innerHTML = '<option value="">— Select wallet —</option>';
  list.forEach(w => {
    const opt = document.createElement('option');
    opt.value = w.file;
    opt.textContent = w.name + (w.address ? '  (' + w.address.substring(0, 10) + '...)' : '');
    sel.appendChild(opt);
  });
}

// ── Wallet forms ──────────────────────────────────────────────────────────────
function setupWalletForms() {
  // Create wallet
  document.getElementById('btn-do-create')?.addEventListener('click', doCreateWallet);

  // Unlock wallet
  document.getElementById('btn-unlock')?.addEventListener('click', doUnlockWallet);
  document.getElementById('btn-browse')?.addEventListener('click', async () => {
    const f = await window.ovnex.openWalletDialog();
    if (f) {
      const el = document.getElementById('wallet-path');
      if (el) el.value = f;
    }
  });

  // Restore wallet
  document.getElementById('btn-do-restore')?.addEventListener('click', doRestoreWallet);

  // Seed backup confirmation
  document.getElementById('btn-copy-seed')?.addEventListener('click', async () => {
    const seed = document.getElementById('seed-display')?.textContent || '';
    await navigator.clipboard.writeText(seed.trim()).catch(() => {});
    const btn = document.getElementById('btn-copy-seed');
    if (btn) { btn.textContent = '✅ Copied!'; setTimeout(() => { btn.textContent = 'Copy 25-Word Seed'; }, 2000); }
  });

  document.getElementById('btn-seed-confirmed')?.addEventListener('click', enterDashboard);
}

// ── CREATE WALLET ─────────────────────────────────────────────────────────────
async function doCreateWallet() {
  const name  = document.getElementById('new-wallet-name')?.value.trim() || '';
  const pass  = document.getElementById('new-wallet-pass')?.value || '';
  const pass2 = document.getElementById('new-wallet-pass2')?.value || '';

  clearError('create-err');
  if (!name)       return showError('create-err', 'Please enter a wallet name.');
  if (pass !== pass2) return showError('create-err', 'Passwords do not match.');
  if (pass.length < 8) return showError('create-err', 'Password must be at least 8 characters.');

  const btn = document.getElementById('btn-do-create');
  setLoading(btn, true, '⏳ Creating...');

  try {
    const r = await window.ovnex.createWallet(name, pass);
    if (!r.ok) return showError('create-err', r.error);

    // Show seed backup page
    setElement('seed-display', r.mnemonic || '');
    setElement('seed-addr-display', r.address || '');
    currentAddress = r.address || '';
    showPage('page-seed-backup');
  } catch (e) {
    showError('create-err', 'Unexpected error: ' + e.message);
  } finally {
    setLoading(btn, false, 'Create Wallet');
  }
}

// ── UNLOCK WALLET ─────────────────────────────────────────────────────────────
async function doUnlockWallet() {
  const sel     = document.getElementById('wallet-select');
  const pathEl  = document.getElementById('wallet-path');
  const passEl  = document.getElementById('wallet-pass');
  const walletDir = await window.ovnex.getWalletDir().catch(() => '');

  let filePath = '';
  if (pathEl?.value.trim()) {
    filePath = pathEl.value.trim();
  } else if (sel?.value) {
    filePath = walletDir + '/' + sel.value;
  }
  if (!filePath) return showError('unlock-err', 'Please select or enter a wallet file.');

  const pass = passEl?.value || '';
  const btn  = document.getElementById('btn-unlock');
  setLoading(btn, true, '⏳ Unlocking...');

  try {
    const r = await window.ovnex.unlockWallet(filePath, pass);
    if (!r.ok) return showError('unlock-err', r.error);
    currentAddress = r.address || '';
    await enterDashboard();
  } catch (e) {
    showError('unlock-err', 'Error: ' + e.message);
  } finally {
    setLoading(btn, false, 'Unlock Wallet');
  }
}

// ── RESTORE WALLET ────────────────────────────────────────────────────────────
async function doRestoreWallet() {
  const name = document.getElementById('restore-name')?.value.trim() || 'restored';
  const pass = document.getElementById('restore-pass')?.value || '';
  const seed = document.getElementById('restore-seed')?.value.trim() || '';

  clearError('restore-err');
  if (seed.split(/\s+/).length !== 25) return showError('restore-err', 'Please enter exactly 25 seed words.');

  const btn = document.getElementById('btn-do-restore');
  setLoading(btn, true, '⏳ Restoring...');

  try {
    const r = await window.ovnex.restoreWallet(name, pass, seed);
    if (!r.ok) return showError('restore-err', r.error);
    currentAddress = r.address || '';
    showError('restore-err', '✅ Wallet restored! Address: ' + (r.address || ''), true);
    setTimeout(enterDashboard, 1500);
  } catch (e) {
    showError('restore-err', 'Error: ' + e.message);
  } finally {
    setLoading(btn, false, 'Restore Wallet');
  }
}

// ── ENTER DASHBOARD ───────────────────────────────────────────────────────────
async function enterDashboard() {
  showPage('page-dashboard');

  // Get address if not already set
  if (!currentAddress) {
    const r = await window.ovnex.getAddress().catch(() => ({ ok: false }));
    if (r.ok) currentAddress = r.data;
  }

  // Set wallet name & address in header
  const nameR = await window.ovnex.getWalletName().catch(() => ({ ok: false }));
  setElement('dash-wallet-name', nameR.ok ? nameR.data : 'OVNEX Wallet');
  setElement('dash-addr', currentAddress || '');

  // Switch to dashboard tab
  switchTab('tab-dashboard');

  // Start refresh
  if (refreshTimer) clearInterval(refreshTimer);
  refreshDashboard();
  refreshTimer = setInterval(refreshDashboard, 30000);
}

// ── TAB BAR ───────────────────────────────────────────────────────────────────
function setupTabBar() {
  document.querySelectorAll('[data-tab]').forEach(btn => {
    btn.addEventListener('click', () => {
      switchTab(btn.dataset.tab);
    });
  });
}

function switchTab(tabId) {
  document.querySelectorAll('[data-tab]').forEach(b => b.classList.remove('tab-active'));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  const btn = document.querySelector(`[data-tab="${tabId}"]`);
  const panel = document.getElementById(tabId);
  if (btn)   btn.classList.add('tab-active');
  if (panel) panel.classList.add('active');

  if (tabId === 'tab-dashboard') refreshDashboard();
  if (tabId === 'tab-receive')   setupReceiveTab();
}

// ── DASHBOARD ─────────────────────────────────────────────────────────────────
async function refreshDashboard() {
  // Network stats
  const nsR = await window.ovnex.getNetworkStats().catch(() => ({ ok: false }));
  if (nsR.ok && nsR.data) {
    const d = nsR.data;
    setElement('net-height', (d.height || d.block_height || '—').toString());
    const hs = d.hashrate || d.network_hashrate || 0;
    setElement('net-hash', hs > 1e6 ? (hs/1e6).toFixed(2)+' MH/s' : hs > 1e3 ? (hs/1e3).toFixed(1)+' KH/s' : hs.toFixed(0)+' H/s');
    setElement('net-status', '🟢 Online');
  } else {
    setElement('net-status', '🔴 Offline');
  }

  // Balance
  if (currentAddress) {
    const balR = await window.ovnex.getBalance().catch(() => ({ ok: false }));
    if (balR.ok && balR.data) {
      setElement('bal-total',    fmtOvnx(balR.data.balance) + ' OVNX');
      setElement('bal-unlocked', fmtOvnx(balR.data.unlocked_balance) + ' OVNX');
    }
  }
}

// ── RECEIVE TAB ───────────────────────────────────────────────────────────────
function setupReceiveTab() {
  setElement('receive-addr', currentAddress || '');
  if (typeof QRCode !== 'undefined' && currentAddress) {
    const qrEl = document.getElementById('receive-qr');
    if (qrEl) {
      qrEl.innerHTML = '';
      new QRCode(qrEl, { text: currentAddress, width: 180, height: 180, colorDark: '#00f5ff', colorLight: '#04060f' });
    }
  }
}

// ── DASHBOARD BUTTONS ─────────────────────────────────────────────────────────
function setupDashboardButtons() {
  document.getElementById('btn-refresh')?.addEventListener('click', refreshDashboard);

  document.getElementById('btn-copy-dash-addr')?.addEventListener('click', () => {
    navigator.clipboard.writeText(currentAddress).catch(() => {});
    const btn = document.getElementById('btn-copy-dash-addr');
    if (btn) { btn.textContent = '✅ Copied!'; setTimeout(() => { btn.textContent = 'Copy'; }, 2000); }
  });

  document.getElementById('btn-copy-receive')?.addEventListener('click', () => {
    navigator.clipboard.writeText(currentAddress).catch(() => {});
    const btn = document.getElementById('btn-copy-receive');
    if (btn) { btn.textContent = '✅ Copied!'; setTimeout(() => { btn.textContent = 'Copy Address'; }, 2000); }
  });

  document.getElementById('btn-send')?.addEventListener('click', doSend);
  document.getElementById('btn-reveal-seed')?.addEventListener('click', doRevealSeed);
  document.getElementById('btn-switch-wallet')?.addEventListener('click', async () => {
    if (refreshTimer) clearInterval(refreshTimer);
    currentAddress = '';
    await loadWalletList();
    showPage('page-welcome');
  });
}

// ── SEND ──────────────────────────────────────────────────────────────────────
async function doSend() {
  const addr = document.getElementById('send-addr')?.value.trim() || '';
  const amt  = document.getElementById('send-amount')?.value.trim() || '';
  clearError('send-result');
  if (!addr.startsWith('Wt') || addr.length < 95)
    return showError('send-result', 'Invalid OVNEX address (must start with Wt, 95-98 chars).');
  if (!amt || isNaN(parseFloat(amt)) || parseFloat(amt) <= 0)
    return showError('send-result', 'Enter a valid amount.');

  const btn = document.getElementById('btn-send');
  setLoading(btn, true, 'Sending...');
  try {
    const r = await window.ovnex.sendTransfer(addr, amt, 2);
    if (!r.ok) return showError('send-result', r.error);
    showError('send-result', '✅ Sent! TX: ' + (r.data?.tx_hash?.substring(0,20) || ''), true);
  } catch (e) {
    showError('send-result', 'Error: ' + e.message);
  } finally {
    setLoading(btn, false, 'Send OVNX');
  }
}

// ── SEED & KEYS TAB ───────────────────────────────────────────────────────────
async function doRevealSeed() {
  const pass = document.getElementById('seed-pass-confirm')?.value || '';
  if (!pass) return showError('seed-reveal-err', 'Enter your wallet password first.');
  const btn = document.getElementById('btn-reveal-seed');
  setLoading(btn, true, '🔓 Decrypting...');
  try {
    const r = await window.ovnex.getSeed(pass);
    if (!r.ok) return showError('seed-reveal-err', r.error);
    setElement('seed-mnemonic-out',  r.mnemonic     || '');
    setElement('seed-spend-key-out', r.spend_secret || '');
    setElement('seed-view-key-out',  r.view_secret  || '');
    document.getElementById('seed-revealed')?.classList.remove('hidden');
    document.getElementById('seed-reveal-err')?.classList.add('hidden');
  } catch (e) {
    showError('seed-reveal-err', 'Error: ' + e.message);
  } finally {
    setLoading(btn, false, '🔓 Reveal Seed & Keys');
  }
}

// ── MINING ────────────────────────────────────────────────────────────────────
function setupMiningEvents() {
  document.getElementById('btn-toggle-mining')?.addEventListener('click', toggleMining);
  window.ovnex.onMinerOutput(line => {
    const el = document.getElementById('miner-log');
    if (el) { el.value += line; el.scrollTop = el.scrollHeight; }
  });
  window.ovnex.onMinerStopped(() => {
    miningRunning = false;
    updateMinerUI(false);
  });
}

async function toggleMining() {
  if (miningRunning) {
    await window.ovnex.stopMining();
    miningRunning = false;
    updateMinerUI(false);
    return;
  }
  const addr    = currentAddress || document.getElementById('mine-addr-display')?.textContent || '';
  const threads = parseInt(document.getElementById('mine-threads')?.value || '1', 10);
  if (!addr) return showError('mine-err', 'Load a wallet first.');
  setElement('mine-addr-display', addr);
  const r = await window.ovnex.startMining(addr, threads);
  if (!r.ok) return showError('mine-err', r.error);
  miningRunning = true;
  updateMinerUI(true);
}

function updateMinerUI(running) {
  const btn = document.getElementById('btn-toggle-mining');
  if (btn) {
    btn.textContent = running ? '⏹ Stop Mining' : '⛏ Start Mining';
    btn.className   = running ? 'btn-danger px-6 py-2 rounded-xl font-orbitron font-bold text-sm' : 'btn-cyan px-6 py-2 rounded-xl font-orbitron font-bold text-sm';
  }
  setElement('mine-status', running ? '🟢 Mining — pool offline (check ovnex.io/pool)' : '⬜ Not Mining');
}

// ── Helpers ───────────────────────────────────────────────────────────────────
function setElement(id, text) { const e = document.getElementById(id); if (e) e.textContent = text; }
function fmtOvnx(n) { return parseFloat(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 8 }); }

function showError(id, msg, success = false) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = msg;
  el.className = success ? 'msg-success' : 'msg-error';
  el.style.display = 'block';
  if (success) setTimeout(() => { el.style.display = 'none'; }, 6000);
}

function clearError(id) {
  const el = document.getElementById(id);
  if (el) { el.textContent = ''; el.style.display = 'none'; }
}

function setLoading(btn, loading, text) {
  if (!btn) return;
  btn.textContent = text;
  btn.disabled = loading;
}
