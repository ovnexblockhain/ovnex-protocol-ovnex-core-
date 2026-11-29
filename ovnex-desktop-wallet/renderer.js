'use strict';
/* renderer.js — OVNEX Desktop Wallet UI logic */

// ── State ────────────────────────────────────────────────────────────────────
let currentAddress = '';
let refreshTimer   = null;
let miningRunning  = false;

// ── Init ─────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
  setupTitlebar();
  setupTabs();
  await loadWalletList();
  showPage('unlock');

  // Mining output listener
  window.ovnex.onMinerOutput(line => appendMinerLog(line));
  window.ovnex.onMinerStopped(() => {
    miningRunning = false;
    setMinerUI(false);
  });
});

// ── Titlebar ─────────────────────────────────────────────────────────────────
function setupTitlebar() {
  document.getElementById('btn-min')?.addEventListener('click', () => window.ovnex.minimize());
  document.getElementById('btn-max')?.addEventListener('click', () => window.ovnex.maximize());
  document.getElementById('btn-close')?.addEventListener('click', () => window.ovnex.close());
}

// ── Page navigation ──────────────────────────────────────────────────────────
function showPage(id) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  const pg = document.getElementById('page-' + id);
  if (pg) pg.classList.add('active');
}

function setupTabs() {
  document.querySelectorAll('[data-tab]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-tab]').forEach(b => b.classList.remove('tab-active'));
      btn.classList.add('tab-active');
      showPage(btn.dataset.tab);
      if (btn.dataset.tab === 'dashboard') refreshDashboard();
      if (btn.dataset.tab === 'history')   refreshHistory();
      if (btn.dataset.tab === 'receive')   generateReceive();
    });
  });
}

// ── Wallet list ──────────────────────────────────────────────────────────────
async function loadWalletList() {
  const list = await window.ovnex.listWallets();
  const sel  = document.getElementById('wallet-select');
  if (!sel) return;
  sel.innerHTML = '<option value="">— Select wallet —</option>';
  list.forEach(w => {
    const opt = document.createElement('option');
    opt.value = w; opt.textContent = w;
    sel.appendChild(opt);
  });
}

// ── Unlock page ──────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('btn-unlock')?.addEventListener('click', doUnlock);
  document.getElementById('btn-browse')?.addEventListener('click', async () => {
    const f = await window.ovnex.openWalletDialog();
    if (f) document.getElementById('wallet-path').value = f;
  });
  document.getElementById('btn-create-tab')?.addEventListener('click', () => showPage('create'));
  document.getElementById('btn-restore-tab')?.addEventListener('click', () => showPage('restore'));
});

async function doUnlock() {
  const walletPath = document.getElementById('wallet-path')?.value.trim()
    || (document.getElementById('wallet-select')?.value
        ? (await window.ovnex.getWalletDir()) + '/' + document.getElementById('wallet-select').value
        : '');
  const pass = document.getElementById('wallet-pass')?.value || '';
  if (!walletPath) return showError('unlock-err', 'Select or enter a wallet file.');
  setLoading('btn-unlock', true, 'Unlocking...');
  const r = await window.ovnex.unlockWallet(walletPath, pass);
  setLoading('btn-unlock', false, 'Unlock Wallet');
  if (!r.ok) return showError('unlock-err', r.error);
  await postUnlock();
}

async function postUnlock() {
  document.getElementById('page-unlock')?.classList.remove('active');
  document.getElementById('app-shell')?.classList.add('active');
  document.querySelectorAll('[data-tab]')[0]?.click();
  if (refreshTimer) clearInterval(refreshTimer);
  refreshTimer = setInterval(refreshDashboard, 30000);
}

// ── Create wallet ────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('btn-do-create')?.addEventListener('click', doCreateWallet);
  document.getElementById('btn-do-restore')?.addEventListener('click', doRestoreWallet);
});

async function doCreateWallet() {
  const name = document.getElementById('new-wallet-name')?.value.trim() || '';
  const pass = document.getElementById('new-wallet-pass')?.value || '';
  const pass2= document.getElementById('new-wallet-pass2')?.value || '';
  if (pass !== pass2) return showError('create-err', 'Passwords do not match.');
  if (pass.length < 8) return showError('create-err', 'Password must be at least 8 characters.');
  setLoading('btn-do-create', true, 'Creating...');
  const r = await window.ovnex.createWallet(name, pass);
  setLoading('btn-do-create', false, 'Create Wallet');
  if (!r.ok) return showError('create-err', r.error);
  // Show seed
  document.getElementById('created-seed').textContent  = r.seed    || 'Seed generated — check wallet file.';
  document.getElementById('created-addr').textContent  = r.address || '';
  document.getElementById('create-result').style.display = 'block';
}

async function doRestoreWallet() {
  const name = document.getElementById('restore-name')?.value.trim() || '';
  const pass = document.getElementById('restore-pass')?.value || '';
  const seed = document.getElementById('restore-seed')?.value.trim() || '';
  if (seed.split(' ').length < 25) return showError('restore-err', 'Enter all 25 seed words.');
  setLoading('btn-do-restore', true, 'Restoring...');
  const r = await window.ovnex.restoreWallet(name, pass, seed);
  setLoading('btn-do-restore', false, 'Restore Wallet');
  if (!r.ok) return showError('restore-err', r.error);
  showError('restore-err', '✅ Wallet restored! ' + (r.address || ''), true);
}

// ── Dashboard ────────────────────────────────────────────────────────────────
async function refreshDashboard() {
  const [balRes, addrRes] = await Promise.all([window.ovnex.getBalance(), window.ovnex.getAddress()]);
  if (balRes.ok) {
    const b = balRes.data;
    setText('bal-total',    fmt8(b.balance)           + ' OVNX');
    setText('bal-unlocked', fmt8(b.unlocked_balance)  + ' OVNX (available)');
    setText('bal-locked',   fmt8(b.balance - b.unlocked_balance) + ' OVNX (pending)');
  }
  if (addrRes.ok) {
    currentAddress = addrRes.data;
    setText('dashboard-addr', addrRes.data);
  }
  updateDaemonStatus();
}

async function updateDaemonStatus() {
  const ms = await window.ovnex.miningStatus().catch(() => ({ ok:false }));
  setText('mining-badge', ms.running ? '⛏ Mining Active' : '⬜ Mining Inactive');
  if (ms.running && ms.stats) {
    const hs = ms.stats.hashrate?.total?.[0] || 0;
    setText('mining-badge', `⛏ Mining: ${hs.toFixed(1)} H/s`);
  }
}

// ── Send ─────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('btn-send')?.addEventListener('click', doSend);
});

async function doSend() {
  const addr = document.getElementById('send-addr')?.value.trim() || '';
  const amt  = document.getElementById('send-amount')?.value.trim() || '';
  if (!addr.startsWith('W') || addr.length < 90) return showError('send-err', 'Invalid OVNEX address (must start with W).');
  if (isNaN(parseFloat(amt)) || parseFloat(amt) <= 0) return showError('send-err', 'Invalid amount.');
  setLoading('btn-send', true, 'Sending...');
  const r = await window.ovnex.sendTransfer(addr, amt, 2);
  setLoading('btn-send', false, 'Send OVNX');
  if (!r.ok) return showError('send-err', r.error);
  showError('send-err', `✅ Sent! TX: ${r.data.tx_hash.substring(0,20)}...`, true);
  document.getElementById('send-addr').value = '';
  document.getElementById('send-amount').value = '';
  setTimeout(refreshDashboard, 3000);
}

// ── Receive ──────────────────────────────────────────────────────────────────
async function generateReceive() {
  if (!currentAddress) {
    const r = await window.ovnex.getAddress();
    if (r.ok) currentAddress = r.data;
  }
  setText('receive-addr', currentAddress);
  if (typeof QRCode !== 'undefined' && currentAddress) {
    document.getElementById('receive-qr').innerHTML = '';
    new QRCode(document.getElementById('receive-qr'), { text: currentAddress, width: 180, height: 180, colorDark: '#00f5ff', colorLight: '#04060f' });
  }
  document.getElementById('btn-copy-addr')?.addEventListener('click', () => {
    navigator.clipboard.writeText(currentAddress).catch(()=>{});
    setText('btn-copy-addr', 'Copied!');
    setTimeout(() => setText('btn-copy-addr', 'Copy Address'), 2000);
  });
}

// ── History ──────────────────────────────────────────────────────────────────
async function refreshHistory() {
  const r = await window.ovnex.getTransfers(100);
  const tbody = document.getElementById('tx-tbody');
  if (!tbody) return;
  if (!r.ok) { tbody.innerHTML = `<tr><td colspan="5" class="text-red-400 text-center py-4">${r.error}</td></tr>`; return; }
  if (!r.data.length) { tbody.innerHTML = `<tr><td colspan="5" class="text-slate-500 text-center py-6">No transactions yet.</td></tr>`; return; }
  tbody.innerHTML = r.data.map(t => `
    <tr class="border-b border-slate-800 hover:bg-slate-800/30">
      <td class="py-2 px-3 font-mono text-xs">${new Date(t.timestamp*1000).toLocaleDateString()}</td>
      <td class="py-2 px-3"><span class="${t.direction==='in'?'text-green-400':'text-red-400'}">${t.direction==='in'?'↓ IN':'↑ OUT'}</span></td>
      <td class="py-2 px-3 font-mono text-xs">${fmt8(t.amount)} OVNX</td>
      <td class="py-2 px-3 font-mono text-xs text-slate-400">${t.height}</td>
      <td class="py-2 px-3 font-mono text-xs text-cyan-400 truncate max-w-xs" title="${t.txid}">${t.txid.substring(0,16)}...</td>
    </tr>`).join('');
}

// ── Mining tab ───────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('btn-toggle-mining')?.addEventListener('click', toggleMining);
});

async function toggleMining() {
  if (miningRunning) {
    await window.ovnex.stopMining();
    miningRunning = false;
    setMinerUI(false);
  } else {
    const addr    = currentAddress || document.getElementById('mine-addr')?.value.trim();
    const threads = parseInt(document.getElementById('mine-threads')?.value || '1', 10);
    if (!addr) return showError('mine-err', 'Load a wallet first to get your mining address.');
    setText('mine-addr-display', addr);
    const r = await window.ovnex.startMining(addr, threads);
    if (!r.ok) return showError('mine-err', r.error);
    miningRunning = true;
    setMinerUI(true);
  }
}

function setMinerUI(running) {
  const btn = document.getElementById('btn-toggle-mining');
  if (btn) { btn.textContent = running ? '⏹ Stop Mining' : '⛏ Start Mining'; btn.className = running ? 'btn-danger' : 'btn-primary'; }
  setText('mine-status', running ? '🟢 Mining Active — 172.174.131.15:3333' : '⬜ Not Mining');
}

function appendMinerLog(line) {
  const el = document.getElementById('miner-log');
  if (!el) return;
  el.textContent += line;
  el.scrollTop = el.scrollHeight;
}

// ── Helpers ──────────────────────────────────────────────────────────────────
function setText(id, txt) { const e = document.getElementById(id); if (e) e.textContent = txt; }
function fmt8(n) { return parseFloat(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 8 }); }
function showError(id, msg, success = false) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = msg;
  el.className = success ? 'msg-success' : 'msg-error';
  el.style.display = 'block';
  if (success) setTimeout(() => { el.style.display = 'none'; }, 5000);
}
function setLoading(id, loading, text) {
  const btn = document.getElementById(id);
  if (!btn) return;
  btn.textContent = text;
  btn.disabled = loading;
}
