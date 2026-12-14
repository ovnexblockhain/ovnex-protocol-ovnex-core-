/**
 * wallet-rpc-bridge.js
 * OVNEX Desktop Wallet — ovnex-wallet-rpc HTTP JSON-RPC wrapper
 *
 * IMPORTANT: Internally the Zephyr-fork daemon uses asset_type="ZEPH"
 * for the native coin. This bridge transparently maps "OVNX" <-> "ZEPH"
 * so the UI never sees "ZEPH" anywhere.
 */

'use strict';

const http  = require('http');
const { spawn } = require('child_process');
const path  = require('path');
const fs    = require('fs');
const os    = require('os');

// ── Config ──────────────────────────────────────────────────────────────────
const RPC_HOST    = '127.0.0.1';
const RPC_PORT    = 18083;          // local wallet-rpc port (different from Azure 28083)
// Failover seed nodes: primary = Instabox live node, fallback = ovnex.io stats API
const DAEMON_ADDR = '134.119.219.122:28081'; // Instabox live seed node (yeni IB, h=3937+)
// Fallback: if primary unreachable, wallet-rpc will try next peer automatically

// binary paths — bundled inside the app package
function getBinDir() {
  const appDir = path.dirname(process.execPath);
  const candidates = [
    path.join(appDir, 'bin'),
    path.join(__dirname, 'bin'),
    path.join(__dirname, '..', 'bin'),
  ];
  for (const c of candidates) {
    if (fs.existsSync(path.join(c, process.platform === 'win32' ? 'ovnex-wallet-rpc.exe' : 'ovnex-wallet-rpc'))) {
      return c;
    }
  }
  return null;
}

function getRpcBin() {
  const dir = getBinDir();
  if (!dir) return null;
  return path.join(dir, process.platform === 'win32' ? 'ovnex-wallet-rpc.exe' : 'ovnex-wallet-rpc');
}

// ── RPC call helper ──────────────────────────────────────────────────────────
function rpcCall(method, params = {}) {
  return new Promise((resolve, reject) => {
    const body = JSON.stringify({ jsonrpc: '2.0', id: '0', method, params });
    const req  = http.request({
      host: RPC_HOST, port: RPC_PORT, path: '/json_rpc',
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) }
    }, (res) => {
      let data = '';
      res.on('data', c => data += c);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          if (json.error) reject(new Error(json.error.message || JSON.stringify(json.error)));
          else resolve(json.result || {});
        } catch (e) { reject(e); }
      });
    });
    req.on('error', reject);
    req.setTimeout(30000, () => { req.destroy(); reject(new Error('RPC timeout')); });
    req.write(body);
    req.end();
  });
}

// ── OVNX <-> ZEPH translation ────────────────────────────────────────────────
// The daemon stores native coins as asset_type "ZEPH". We always pass "ZEPH"
// internally and return results labelled as "OVNX" to the UI.
const INTERNAL_ASSET = 'ZEPH';

// ── Public API ───────────────────────────────────────────────────────────────

/** Returns { balance, unlocked_balance } in OVNX (float, 8 decimals) */
async function getBalance() {
  const res  = await rpcCall('get_balance', { account_index: 0, asset_type: INTERNAL_ASSET });
  const bals = res.balances || [];
  const b    = bals[0] || {};
  return {
    balance:          (b.balance          || 0) / 1e8,
    unlocked_balance: (b.unlocked_balance || 0) / 1e8,
    asset:            'OVNX',
  };
}

/** Returns wallet address string */
async function getAddress() {
  const res = await rpcCall('get_address', { account_index: 0 });
  return res.address || '';
}

/**
 * Returns array of { type, height, timestamp, amount, txid, direction }
 * direction: 'in' | 'out'
 */
async function getTransfers(limit = 50) {
  const res  = await rpcCall('get_transfers', { in: true, out: true, account_index: 0 });
  const ins  = (res.in  || []).map(t => ({ ...t, direction: 'in'  }));
  const outs = (res.out || []).map(t => ({ ...t, direction: 'out' }));
  return [...ins, ...outs]
    .sort((a, b) => b.timestamp - a.timestamp)
    .slice(0, limit)
    .map(t => ({
      type:      t.type || t.direction,
      height:    t.height,
      timestamp: t.timestamp,
      amount:    (t.amount || 0) / 1e8,
      txid:      t.txid || t.tx_hash || '',
      direction: t.direction,
      asset:     'OVNX',
    }));
}

/**
 * Send OVNX to address
 * @param {string} destAddress  — recipient OVNEX address
 * @param {number} amountOvnx   — amount in OVNX (float)
 * @param {number} priority     — 1=low 2=normal 3=elevated (default 2)
 */
async function transfer(destAddress, amountOvnx, priority = 2) {
  const atomic = Math.round(amountOvnx * 1e8);
  const res = await rpcCall('transfer', {
    destinations: [{ address: destAddress, amount: atomic }],
    priority,
    asset_type: INTERNAL_ASSET,
    get_tx_key: true,
  });
  return {
    tx_hash:   res.tx_hash || '',
    tx_key:    res.tx_key  || '',
    fee:       (res.fee    || 0) / 1e8,
    amount:    amountOvnx,
  };
}

/** Create a new wallet — calls ovnex-wallet-cli (non-interactive) */
async function createWallet(walletPath, password) {
  // wallet-rpc can't create wallets directly; we shell out to wallet-cli
  return new Promise((resolve, reject) => {
    const cli = path.join(getBinDir() || '', process.platform === 'win32' ? 'ovnex-wallet-cli.exe' : 'ovnex-wallet-cli');
    if (!fs.existsSync(cli)) return reject(new Error('ovnex-wallet-cli not found'));
    const args = [
      '--generate-new-wallet', walletPath,
      '--password', password,
      '--daemon-address', DAEMON_ADDR,
      '--trusted-daemon',
      '--log-level', '0',
      '--non-interactive',
      '--command', 'exit',
    ];
    const env = { ...process.env };
    const libDir = path.join(getBinDir() || '', '..', 'lib');
    if (fs.existsSync(libDir)) env.LD_LIBRARY_PATH = libDir;
    const proc = spawn(cli, args, { env });
    let output = '';
    proc.stdout.on('data', d => output += d);
    proc.stderr.on('data', d => output += d);
    proc.on('close', code => {
      // Extract seed phrase from output
      const seedMatch = output.match(/([a-z]+ ){24}[a-z]+/);
      const seed = seedMatch ? seedMatch[0].trim() : null;
      const addrMatch = output.match(/\[wallet\s+(W[A-Za-z0-9]+)\]/);
      const address = addrMatch ? addrMatch[1] : null;
      resolve({ success: code === 0 || seed, seed, address, output });
    });
    proc.on('error', reject);
  });
}

/** Restore wallet from seed phrase */
async function restoreWallet(walletPath, password, seedPhrase) {
  return new Promise((resolve, reject) => {
    const cli = path.join(getBinDir() || '', process.platform === 'win32' ? 'ovnex-wallet-cli.exe' : 'ovnex-wallet-cli');
    if (!fs.existsSync(cli)) return reject(new Error('ovnex-wallet-cli not found'));
    const args = [
      '--restore-deterministic-wallet',
      '--generate-new-wallet', walletPath,
      '--password', password,
      '--daemon-address', DAEMON_ADDR,
      '--trusted-daemon',
      '--log-level', '0',
      '--non-interactive',
      '--command', 'exit',
    ];
    const env = { ...process.env };
    const libDir = path.join(getBinDir() || '', '..', 'lib');
    if (fs.existsSync(libDir)) env.LD_LIBRARY_PATH = libDir;
    const proc = spawn(cli, args, { env, stdio: ['pipe', 'pipe', 'pipe'] });
    let output = '';
    proc.stdout.on('data', d => { output += d; });
    proc.stderr.on('data', d => { output += d; });
    // Write seed to stdin when prompted
    setTimeout(() => { try { proc.stdin.write(seedPhrase + '\n'); proc.stdin.write('0\n'); } catch(_) {} }, 1000);
    proc.on('close', code => {
      const addrMatch = output.match(/\[wallet\s+(W[A-Za-z0-9]+)\]/);
      resolve({ success: true, address: addrMatch ? addrMatch[1] : null, output });
    });
    proc.on('error', reject);
  });
}

// ── wallet-rpc process manager ───────────────────────────────────────────────
let rpcProcess = null;

function startRpcProcess(walletFile, password) {
  return new Promise((resolve, reject) => {
    if (rpcProcess) { resolve(true); return; }
    const rpcBin = getRpcBin();
    if (!rpcBin) { reject(new Error('ovnex-wallet-rpc binary not found. Place it in the bin/ folder.')); return; }

    const env = { ...process.env };
    const libDir = path.join(path.dirname(rpcBin), '..', 'lib');
    if (fs.existsSync(libDir)) env.LD_LIBRARY_PATH = libDir;

    rpcProcess = spawn(rpcBin, [
      '--wallet-file', walletFile,
      '--password',    password,
      '--rpc-bind-port', String(RPC_PORT),
      '--rpc-bind-ip',  RPC_HOST,
      '--daemon-address', DAEMON_ADDR,
      '--trusted-daemon',
      '--disable-rpc-login',
      '--log-level', '0',
      '--allow-mismatched-daemon-version',
    ], { env });

    rpcProcess.on('error', (err) => { rpcProcess = null; reject(err); });
    rpcProcess.on('exit', () => { rpcProcess = null; });

    // Wait until RPC is reachable (max 30s)
    const start = Date.now();
    const tryConnect = () => {
      rpcCall('get_version').then(() => resolve(true)).catch(() => {
        if (Date.now() - start > 30000) { reject(new Error('wallet-rpc did not start in time')); return; }
        setTimeout(tryConnect, 800);
      });
    };
    setTimeout(tryConnect, 1500);
  });
}

function stopRpcProcess() {
  if (rpcProcess) { try { rpcProcess.kill(); } catch(_) {} rpcProcess = null; }
}

function isRpcRunning() { return rpcProcess !== null; }

module.exports = {
  startRpcProcess, stopRpcProcess, isRpcRunning,
  getBalance, getAddress, getTransfers, transfer,
  createWallet, restoreWallet,
  RPC_PORT, DAEMON_ADDR,
};
