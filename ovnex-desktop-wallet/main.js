'use strict';

const { app, BrowserWindow, ipcMain, dialog, shell } = require('electron');
const path   = require('path');
const fs     = require('fs');
const os     = require('os');
const bridge = require('./wallet-rpc-bridge');

let mainWindow = null;
let currentWalletFile = null;
let minerProcess = null;

// ── Default wallet dir ───────────────────────────────────────────────────────
const WALLET_DIR = path.join(os.homedir(), '.ovnex-wallet');
if (!fs.existsSync(WALLET_DIR)) fs.mkdirSync(WALLET_DIR, { recursive: true });

// ── Window creation ──────────────────────────────────────────────────────────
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
app.on('window-all-closed', () => { bridge.stopRpcProcess(); if (minerProcess) try { minerProcess.kill(); } catch(_) {} if (process.platform !== 'darwin') app.quit(); });
app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });

// ── Window controls ──────────────────────────────────────────────────────────
ipcMain.on('window-minimize', () => mainWindow?.minimize());
ipcMain.on('window-maximize', () => mainWindow?.isMaximized() ? mainWindow.unmaximize() : mainWindow.maximize());
ipcMain.on('window-close',    () => { bridge.stopRpcProcess(); app.quit(); });

// ── Open wallet ──────────────────────────────────────────────────────────────
ipcMain.handle('open-wallet-dialog', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: 'Open OVNEX Wallet File',
    defaultPath: WALLET_DIR,
    filters: [{ name: 'OVNEX Wallet', extensions: ['wallet','keys',''] }],
    properties: ['openFile'],
  });
  return result.canceled ? null : result.filePaths[0];
});

ipcMain.handle('unlock-wallet', async (_, walletFile, password) => {
  try {
    if (!fs.existsSync(walletFile) && !fs.existsSync(walletFile + '.keys')) {
      return { ok: false, error: 'Wallet file not found.' };
    }
    // Strip .keys extension if provided
    const wf = walletFile.replace(/\.keys$/, '');
    bridge.stopRpcProcess();
    await bridge.startRpcProcess(wf, password);
    currentWalletFile = wf;
    return { ok: true };
  } catch (e) {
    return { ok: false, error: e.message };
  }
});

// ── Create new wallet ────────────────────────────────────────────────────────
ipcMain.handle('create-wallet', async (_, walletName, password) => {
  try {
    const walletPath = path.join(WALLET_DIR, walletName || 'ovnex_wallet_' + Date.now());
    const result = await bridge.createWallet(walletPath, password);
    return { ok: true, walletPath, seed: result.seed, address: result.address };
  } catch (e) {
    return { ok: false, error: e.message };
  }
});

// ── Restore wallet from seed ─────────────────────────────────────────────────
ipcMain.handle('restore-wallet', async (_, walletName, password, seed) => {
  try {
    const walletPath = path.join(WALLET_DIR, walletName || 'ovnex_restored_' + Date.now());
    const result = await bridge.restoreWallet(walletPath, password, seed);
    return { ok: true, walletPath, address: result.address };
  } catch (e) {
    return { ok: false, error: e.message };
  }
});

// ── Wallet data ──────────────────────────────────────────────────────────────
ipcMain.handle('get-balance',   async () => { try { return { ok: true,  data: await bridge.getBalance()   }; } catch(e) { return { ok:false, error:e.message }; } });
ipcMain.handle('get-address',   async () => { try { return { ok: true,  data: await bridge.getAddress()   }; } catch(e) { return { ok:false, error:e.message }; } });
ipcMain.handle('get-transfers', async (_, limit) => { try { return { ok: true, data: await bridge.getTransfers(limit||50) }; } catch(e) { return { ok:false, error:e.message }; } });

ipcMain.handle('send-transfer', async (_, address, amount, priority) => {
  try {
    const result = await bridge.transfer(address, parseFloat(amount), priority || 2);
    return { ok: true, data: result };
  } catch (e) {
    return { ok: false, error: e.message };
  }
});

// ── Mining (xmrig wrapper) ───────────────────────────────────────────────────
const POOL_URL = '172.174.131.15:3333';

ipcMain.handle('start-mining', async (_, walletAddress, threads) => {
  if (minerProcess) return { ok: false, error: 'Miner already running' };
  const xmrigBin = findXmrig();
  if (!xmrigBin) return { ok: false, error: 'xmrig not found. Download it and place in the bin/ folder.' };

  const { spawn } = require('child_process');
  minerProcess = spawn(xmrigBin, [
    '-o', POOL_URL,
    '-u', walletAddress,
    '-p', 'ovnex-desktop',
    '-a', 'rx/0',
    '--coin', 'ovnex',
    '--threads', String(threads || 1),
    '--donate-level', '0',
    '--http-host', '127.0.0.1',
    '--http-port', '3335',
    '--no-color',
  ], { stdio: ['ignore', 'pipe', 'pipe'] });

  minerProcess.stdout.on('data', d => mainWindow?.webContents.send('miner-output', d.toString()));
  minerProcess.stderr.on('data', d => mainWindow?.webContents.send('miner-output', d.toString()));
  minerProcess.on('exit', () => { minerProcess = null; mainWindow?.webContents.send('miner-stopped'); });
  return { ok: true };
});

ipcMain.handle('stop-mining', async () => {
  if (minerProcess) { try { minerProcess.kill(); } catch(_) {} minerProcess = null; }
  return { ok: true };
});

ipcMain.handle('mining-status', async () => {
  if (!minerProcess) return { ok: true, running: false };
  try {
    const http = require('http');
    return new Promise(resolve => {
      const req = http.get('http://127.0.0.1:3335/2/summary', res => {
        let d = ''; res.on('data', c => d += c);
        res.on('end', () => { try { resolve({ ok:true, running:true, stats: JSON.parse(d) }); } catch(_) { resolve({ ok:true, running:true }); } });
      });
      req.on('error', () => resolve({ ok: true, running: true }));
      req.setTimeout(2000, () => { req.destroy(); resolve({ ok:true, running:true }); });
    });
  } catch(_) { return { ok: true, running: true }; }
});

// ── Helpers ──────────────────────────────────────────────────────────────────
function findXmrig() {
  const binDir = path.join(__dirname, 'bin');
  const names  = process.platform === 'win32' ? ['xmrig.exe'] : ['xmrig'];
  for (const n of names) {
    const p = path.join(binDir, n);
    if (fs.existsSync(p)) return p;
  }
  // Check PATH
  const { execSync } = require('child_process');
  try { const r = execSync(process.platform === 'win32' ? 'where xmrig' : 'which xmrig', { encoding:'utf8' }); return r.trim().split('\n')[0]; } catch(_) {}
  return null;
}

ipcMain.handle('open-external', (_, url) => shell.openExternal(url));
ipcMain.handle('get-wallet-dir', () => WALLET_DIR);
ipcMain.handle('list-wallets', () => {
  try {
    return fs.readdirSync(WALLET_DIR).filter(f => f.endsWith('.keys')).map(f => f.replace('.keys',''));
  } catch(_) { return []; }
});
