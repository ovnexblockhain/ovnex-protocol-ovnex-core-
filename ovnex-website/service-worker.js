/* OVNEX PWA Service Worker — cache-first for static assets, network-only for API */
const CACHE_NAME = 'ovnex-wallet-v1';
const STATIC_ASSETS = [
  '/',
  '/index.html',
  '/wallet.html',
  '/explorer.html',
  '/pool.html',
  '/presale.html',
  '/bridge.html',
  '/whitepaper.html',
  '/manifest.json',
  '/favicon.svg'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  // API calls: always network (live data)
  if (url.pathname.startsWith('/api/')) {
    return; // network-only
  }
  // Static: cache-first with background refresh
  e.respondWith(
    caches.match(e.request).then((cached) => {
      const fetchPromise = fetch(e.request)
        .then((response) => {
          if (response.ok) {
            const clone = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(e.request, clone));
          }
          return response;
        })
        .catch(() => cached);
      return cached || fetchPromise;
    })
  );
});
