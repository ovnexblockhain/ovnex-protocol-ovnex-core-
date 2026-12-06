'use strict';

const { app, BrowserWindow, ipcMain, dialog, shell } = require('electron');
const path   = require('path');
const fs     = require('fs');
const os     = require('os');

// Local crypto engine — no binary dependency
// IMPORTANT: variable named 'ovnexCrypto' (not 'crypto') to avoid shadowing
// Node.js built-in 'crypto' module and Electron's globalThis.crypto (WebCrypto).
let ovnexCrypto;
let _cryptoLoadError = null;
try {
  ovnexCrypto = require('./ovnex_crypto');
  if (typeof ovnexCrypto.generateWallet !== 'function') {
    throw new Error('ovnex_crypto module loaded but generateWallet is missing');
  }
} catch (e) {
  ovnexCrypto = null;
  _cryptoLoadError = e.message;
  // Log the real error so it's visible in Electron DevTools / logs
  console.error('[OVNEX] Failed to load ovnex_crypto:', e.message, '\n', e.stack || '');
}

let mainWindow = null;
let currentWalletData = null; // { address, mnemonic, encrypted, filePath }
let minerProcess = null;

// ── Wallet directory ──────────────────────────────────────────────────────────
function getWalletDir() {
  const dir = path.join(app.getPath('userData'), 'wallets');
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
  return dir;
}

// ── Window creation ───────────────────────────────────────────────────────────
function createWindow() {
  mainWindow = new BrowserWindow({
    width:  1100,
    height: 720,
    minWidth: 900,
    minHeight: 600,
    frame: false,
    backgroundColor: '#04060f',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
    icon: path.join(__dirname, 'assets', process.platform === 'win32' ? 'icon.ico' : 'icon.png'),
  });
  mainWindow.loadFile('index.html');
  mainWindow.on('closed', () => { mainWindow = null; });
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => {
  if (minerProcess) try { minerProcess.kill(); } catch (_) {}
  if (process.platform !== 'darwin') app.quit();
});
app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });

// ── Window controls ───────────────────────────────────────────────────────────
ipcMain.on('window-minimize', () => mainWindow?.minimize());
ipcMain.on('window-maximize', () => mainWindow?.isMaximized() ? mainWindow.unmaximize() : mainWindow.maximize());
ipcMain.on('window-close',    () => app.quit());

// ── Wallet file helpers ───────────────────────────────────────────────────────
function walletFilePath(name) {
  const safe = name.replace(/[^a-zA-Z0-9_-]/g, '_').substring(0, 64);
  return path.join(getWalletDir(), safe + '.ovnex');
}

function loadWalletFile(filePath) {
  const raw = fs.readFileSync(filePath, 'utf8');
  return JSON.parse(raw);
}

// ── CREATE WALLET (pure local crypto, < 1 second) ────────────────────────────
ipcMain.handle('create-wallet', async (_, walletName, password) => {
  try {
    if (!ovnexCrypto) return { ok: false, error: 'Crypto module not available. Load error: ' + (_cryptoLoadError || 'unknown') + '. Please reinstall.' };
    if (!walletName || walletName.trim().length === 0)
      return { ok: false, error: 'Please enter a wallet name.' };
    if (!password || password.length < 8)
      return { ok: false, error: 'Password must be at least 8 characters.' };

    const wallet = ovnexCrypto.generateWallet();

    // Build the wallet file object (seed & private keys encrypted)
    const sensitive = {
      seed_hex:      ovnexCrypto.toHex(wallet.seed32),
      mnemonic:      wallet.mnemonic,
      spend_secret:  ovnexCrypto.toHex(wallet.spend_secret),
      view_secret:   ovnexCrypto.toHex(wallet.view_secret),
    };
    // encryptWallet is async — MUST await it
    const encryptedSensitive = await ovnexCrypto.encryptWallet(sensitive, password);

    const fileData = {
      version:    2,
      name:       walletName.trim(),
      address:    wallet.address,
      spend_public: ovnexCrypto.toHex(wallet.spend_public),
      view_public:  ovnexCrypto.toHex(wallet.view_public),
      created_at:   new Date().toISOString(),
      encrypted:    encryptedSensitive,  // AES-256-GCM string
    };

    const filePath = walletFilePath(walletName.trim());
    fs.writeFileSync(filePath, JSON.stringify(fileData, null, 2), 'utf8');

    // Keep in memory for session
    currentWalletData = {
      address:  wallet.address,
      name:     walletName.trim(),
      mnemonic: wallet.mnemonic,
      spend_public: fileData.spend_public,
      view_public:  fileData.view_public,
      filePath,
    };

    return {
      ok:       true,
      address:  wallet.address,
      mnemonic: wallet.mnemonic,
      name:     walletName.trim(),
      filePath,
    };
  } catch (e) {
    console.error('[OVNEX] create-wallet error:', e.message, e.stack);
    return { ok: false, error: e.message };
  }
});

// ── RESTORE WALLET from seed ──────────────────────────────────────────────────
ipcMain.handle('restore-wallet', async (_, walletName, password, seedPhrase) => {
  try {
    if (!ovnexCrypto) return { ok: false, error: 'Crypto module not available.' };
    const wallet = ovnexCrypto.restoreFromMnemonic(seedPhrase);

    const sensitive = {
      seed_hex:     ovnexCrypto.toHex(wallet.seed32),
      mnemonic:     wallet.mnemonic,
      spend_secret: ovnexCrypto.toHex(wallet.spend_secret),
      view_secret:  ovnexCrypto.toHex(wallet.view_secret),
    };
    // encryptWallet is async — MUST await it
    const encryptedSensitive = await ovnexCrypto.encryptWallet(sensitive, password || 'no-password');

    const fileData = {
      version:      2,
      name:         (walletName || 'restored').trim(),
      address:      wallet.address,
      spend_public: ovnexCrypto.toHex(wallet.spend_public),
      view_public:  ovnexCrypto.toHex(wallet.view_public),
      created_at:   new Date().toISOString(),
      restored:     true,
      encrypted:    encryptedSensitive,
    };

    const filePath = walletFilePath((walletName || 'restored').trim() + '_' + Date.now());
    fs.writeFileSync(filePath, JSON.stringify(fileData, null, 2), 'utf8');

    currentWalletData = {
      address:  wallet.address,
      name:     fileData.name,
      mnemonic: wallet.mnemonic,
      filePath,
    };

    return { ok: true, address: wallet.address, filePath };
  } catch (e) {
    console.error('[OVNEX] restore-wallet error:', e.message);
    return { ok: false, error: e.message };
  }
});

// ── OPEN EXISTING WALLET ──────────────────────────────────────────────────────
ipcMain.handle('open-wallet-dialog', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    title:      'Open OVNEX Wallet',
    defaultPath: getWalletDir(),
    filters:    [{ name: 'OVNEX Wallet', extensions: ['ovnex', 'wallet', ''] }],
    properties: ['openFile'],
  });
  return result.canceled ? null : result.filePaths[0];
});

ipcMain.handle('unlock-wallet', async (_, filePath, password) => {
  try {
    if (!fs.existsSync(filePath)) return { ok: false, error: 'Wallet file not found.' };
    if (!ovnexCrypto) return { ok: false, error: 'Crypto module not available.' };
    const fileData = loadWalletFile(filePath);

    // Try to decrypt to verify password (encryptWallet/decryptWallet are async)
    const sensitive = await ovnexCrypto.decryptWallet(fileData.encrypted, password);

    currentWalletData = {
      address:  fileData.address,
      name:     fileData.name || path.basename(filePath, '.ovnex'),
      mnemonic: sensitive.mnemonic || '',
      filePath,
    };
    return { ok: true, address: fileData.address, name: fileData.name };
  } catch (e) {
    console.error('[OVNEX] unlock-wallet error:', e.message);
    return { ok: false, error: 'Wrong password or corrupted wallet file.' };
  }
});

// ── WALLET QUERIES ────────────────────────────────────────────────────────────
ipcMain.handle('get-address', () => {
  if (!currentWalletData) return { ok: false, error: 'No wallet loaded.' };
  return { ok: true, data: currentWalletData.address };
});

ipcMain.handle('get-wallet-name', () => {
  if (!currentWalletData) return { ok: false, error: 'No wallet loaded.' };
  return { ok: true, data: currentWalletData.name };
});

ipcMain.handle('get-wallet-dir', () => getWalletDir());

ipcMain.handle('list-wallets', () => {
  try {
    const dir = getWalletDir();
    return fs.readdirSync(dir)
      .filter(f => f.endsWith('.ovnex'))
      .map(f => {
        try {
          const d = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
          return { name: d.name || f.replace('.ovnex',''), file: f, address: d.address };
        } catch (_) { return { name: f.replace('.ovnex',''), file: f, address: '' }; }
      });
  } catch (_) { return []; }
});

// ── BALANCE via ovnex.io API ──────────────────────────────────────────────────
ipcMain.handle('get-balance', async () => {
  if (!currentWalletData) return { ok: false, error: 'No wallet loaded.' };
  try {
    const https = require('https');
    const addr  = encodeURIComponent(currentWalletData.address);
    return new Promise(resolve => {
      const req = https.get(
        `https://ovnex.io/api/explorer_search.php?q=${addr}`,
        { timeout: 10000 },
        res => {
          let d = '';
          res.on('data', c => d += c);
          res.on('end', () => {
            try {
              const j = JSON.parse(d);
              resolve({
                ok:   true,
                data: {
                  balance:          j.balance_total  || 0,
                  unlocked_balance: j.balance_unlocked || 0,
                  source:           'ovnex.io',
                }
              });
            } catch (_) {
              resolve({ ok: true, data: { balance: 0, unlocked_balance: 0, source: 'ovnex.io' } });
            }
          });
        }
      );
      req.on('error', e => resolve({ ok: false, error: 'Network error: ' + e.message }));
      req.on('timeout', () => { req.destroy(); resolve({ ok: false, error: 'Request timed out.' }); });
    });
  } catch (e) { return { ok: false, error: e.message }; }
});

// ── NETWORK STATS via ovnex.io ────────────────────────────────────────────────
ipcMain.handle('get-network-stats', async () => {
  try {
    const https = require('https');
    return new Promise(resolve => {
      const req = https.get('https://ovnex.io/api/stats.json', { timeout: 10000 }, res => {
        let d = '';
        res.on('data', c => d += c);
        res.on('end', () => {
          try { resolve({ ok: true, data: JSON.parse(d) }); }
          catch (_) { resolve({ ok: false, error: 'Invalid stats response' }); }
        });
      });
      req.on('error', e => resolve({ ok: false, error: e.message }));
      req.on('timeout', () => { req.destroy(); resolve({ ok: false, error: 'Stats timeout' }); });
    });
  } catch (e) { return { ok: false, error: e.message }; }
});

// ── GET SEED (password-protected) ────────────────────────────────────────────
ipcMain.handle('get-seed', async (_, password) => {
  if (!currentWalletData) return { ok: false, error: 'No wallet loaded.' };
  if (!ovnexCrypto) return { ok: false, error: 'Crypto module not available.' };
  try {
    const fileData = loadWalletFile(currentWalletData.filePath);
    // decryptWallet is async — MUST await it
    const sensitive = await ovnexCrypto.decryptWallet(fileData.encrypted, password);
    return {
      ok:           true,
      mnemonic:     sensitive.mnemonic,
      spend_secret: sensitive.spend_secret,
      view_secret:  sensitive.view_secret,
    };
  } catch (_) { return { ok: false, error: 'Wrong password.' }; }
});

// ── TRANSFERS (placeholder — requires wallet-rpc connection) ──────────────────
ipcMain.handle('get-transfers',  async () => ({ ok: true, data: [] }));
ipcMain.handle('send-transfer',  async () => ({ ok: false, error: 'Outgoing transactions require ovnex-wallet-rpc. Connect to a node and restart.' }));

// ── MINING (xmrig wrapper) ────────────────────────────────────────────────────
// Pool URL - Instabox node (Azure eski endpoint kaldırıldı - FAZ 17)
const POOL_URL = '146.0.233.226:3333'; // Instabox public node

ipcMain.handle('start-mining', async (_, walletAddress, threads) => {
  if (minerProcess) return { ok: false, error: 'Miner already running.' };
  const xmrig = findXmrig();
  if (!xmrig) return { ok: false, error: 'xmrig not found. Download it and place in the bin/ folder next to this app.' };
  const { spawn } = require('child_process');
  minerProcess = spawn(xmrig, [
    '-o', POOL_URL, '-u', walletAddress, '-p', 'ovnex-gui',
    '-a', 'rx/0', '--coin', 'ovnex', '--threads', String(threads || 1),
    '--donate-level', '0', '--http-host', '127.0.0.1', '--http-port', '3335', '--no-color',
  ], { stdio: ['ignore', 'pipe', 'pipe'] });
  minerProcess.stdout.on('data', d => mainWindow?.webContents.send('miner-output', d.toString()));
  minerProcess.stderr.on('data', d => mainWindow?.webContents.send('miner-output', d.toString()));
  minerProcess.on('exit', () => { minerProcess = null; mainWindow?.webContents.send('miner-stopped'); });
  return { ok: true };
});

ipcMain.handle('stop-mining', async () => {
  if (minerProcess) { try { minerProcess.kill(); } catch (_) {} minerProcess = null; }
  return { ok: true };
});

ipcMain.handle('mining-status', async () => {
  if (!minerProcess) return { ok: true, running: false };
  try {
    const http = require('http');
    return new Promise(resolve => {
      const req = http.get('http://127.0.0.1:3335/2/summary', res => {
        let d = ''; res.on('data', c => d += c);
        res.on('end', () => { try { resolve({ ok: true, running: true, stats: JSON.parse(d) }); } catch (_) { resolve({ ok: true, running: true }); } });
      });
      req.on('error', () => resolve({ ok: true, running: true }));
      req.setTimeout(2000, () => { req.destroy(); resolve({ ok: true, running: true }); });
    });
  } catch (_) { return { ok: true, running: true }; }
});

// ── Helpers ───────────────────────────────────────────────────────────────────
function findXmrig() {
  const names = process.platform === 'win32' ? ['xmrig.exe'] : ['xmrig'];
  const dirs  = [path.join(__dirname, 'bin'), path.join(path.dirname(process.execPath), 'bin')];
  for (const dir of dirs) for (const n of names) {
    const p = path.join(dir, n);
    if (fs.existsSync(p)) return p;
  }
  try {
    const { execSync } = require('child_process');
    const r = execSync(process.platform === 'win32' ? 'where xmrig' : 'which xmrig', { encoding: 'utf8' });
    return r.trim().split('\n')[0] || null;
  } catch (_) { return null; }
}

ipcMain.handle('open-external', (_, url) => shell.openExternal(url));
