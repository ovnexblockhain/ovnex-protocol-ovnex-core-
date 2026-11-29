'use strict';
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('ovnex', {
  // Window
  minimize:    ()        => ipcRenderer.send('window-minimize'),
  maximize:    ()        => ipcRenderer.send('window-maximize'),
  close:       ()        => ipcRenderer.send('window-close'),

  // Wallet management
  openWalletDialog: ()                    => ipcRenderer.invoke('open-wallet-dialog'),
  unlockWallet:     (file, pass)          => ipcRenderer.invoke('unlock-wallet', file, pass),
  createWallet:     (name, pass)          => ipcRenderer.invoke('create-wallet', name, pass),
  restoreWallet:    (name, pass, seed)    => ipcRenderer.invoke('restore-wallet', name, pass, seed),
  listWallets:      ()                    => ipcRenderer.invoke('list-wallets'),
  getWalletDir:     ()                    => ipcRenderer.invoke('get-wallet-dir'),

  // Data
  getBalance:   ()                        => ipcRenderer.invoke('get-balance'),
  getAddress:   ()                        => ipcRenderer.invoke('get-address'),
  getTransfers: (limit)                   => ipcRenderer.invoke('get-transfers', limit),
  sendTransfer: (addr, amt, prio)         => ipcRenderer.invoke('send-transfer', addr, amt, prio),

  // Mining
  startMining:  (address, threads)        => ipcRenderer.invoke('start-mining', address, threads),
  stopMining:   ()                        => ipcRenderer.invoke('stop-mining'),
  miningStatus: ()                        => ipcRenderer.invoke('mining-status'),
  onMinerOutput: (cb)                     => ipcRenderer.on('miner-output', (_, d) => cb(d)),
  onMinerStopped:(cb)                     => ipcRenderer.on('miner-stopped', cb),

  // Utils
  openExternal: (url) => ipcRenderer.invoke('open-external', url),
});
