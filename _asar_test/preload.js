'use strict';
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('ovnex', {
  // Window controls
  minimize:      ()                 => ipcRenderer.send('window-minimize'),
  maximize:      ()                 => ipcRenderer.send('window-maximize'),
  close:         ()                 => ipcRenderer.send('window-close'),

  // Wallet management
  createWallet:      (name, pass)       => ipcRenderer.invoke('create-wallet', name, pass),
  restoreWallet:     (name, pass, seed) => ipcRenderer.invoke('restore-wallet', name, pass, seed),
  openWalletDialog:  ()                 => ipcRenderer.invoke('open-wallet-dialog'),
  unlockWallet:      (file, pass)       => ipcRenderer.invoke('unlock-wallet', file, pass),
  listWallets:       ()                 => ipcRenderer.invoke('list-wallets'),
  getWalletDir:      ()                 => ipcRenderer.invoke('get-wallet-dir'),

  // Data
  getAddress:        ()                 => ipcRenderer.invoke('get-address'),
  getWalletName:     ()                 => ipcRenderer.invoke('get-wallet-name'),
  getBalance:        ()                 => ipcRenderer.invoke('get-balance'),
  getNetworkStats:   ()                 => ipcRenderer.invoke('get-network-stats'),
  getTransfers:      (limit)            => ipcRenderer.invoke('get-transfers', limit),
  sendTransfer:      (addr, amt, prio)  => ipcRenderer.invoke('send-transfer', addr, amt, prio),
  getSeed:           (pass)             => ipcRenderer.invoke('get-seed', pass),

  // Mining
  startMining:       (addr, threads)    => ipcRenderer.invoke('start-mining', addr, threads),
  stopMining:        ()                 => ipcRenderer.invoke('stop-mining'),
  miningStatus:      ()                 => ipcRenderer.invoke('mining-status'),
  onMinerOutput:     (cb)               => ipcRenderer.on('miner-output', (_, d) => cb(d)),
  onMinerStopped:    (cb)               => ipcRenderer.on('miner-stopped', cb),

  // Util
  openExternal:      (url)              => ipcRenderer.invoke('open-external', url),
});
