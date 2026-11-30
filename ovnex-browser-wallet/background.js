/**
 * background.js — OVNEX Browser Wallet Service Worker (MV3)
 * 
 * Minimal service worker: no persistent state, no network calls.
 * Key vault operations happen in popup.js (extension page context).
 */

// Listen for install event
self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(clients.claim());
});

// No background network requests — all API calls are made from popup.js
// to maintain clear permission boundaries (host_permissions: ovnex.io only)
