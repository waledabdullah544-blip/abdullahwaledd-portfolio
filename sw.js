// Service Worker: instant repeat visits & offline resilience on any connection speed.
// - Fonts (content-hashed): cache-first (instant)
// - Images & favicon: stale-while-revalidate (instant + updates silently if replaced)
// - HTML navigation: network-first (always fresh after publishing) with cache fallback
// - GitHub API & cross-origin: bypassed completely so #/admin works normally
const V = 'aw-v1';
const FONT_C = V + '-fonts';
const IMG_C = V + '-imgs';
const PAGE_C = V + '-pages';

self.addEventListener('install', (e) => {
  self.skipWaiting();
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => !k.startsWith(V)).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Content-hashed fonts: cache-first
  if (url.pathname.includes('/fonts/')) {
    e.respondWith(
      caches.open(FONT_C).then((c) =>
        c.match(req).then((hit) => hit || fetch(req).then((res) => {
          if (res.ok) c.put(req, res.clone());
          return res;
        }))
      )
    );
    return;
  }

  // Images, logo & favicon: stale-while-revalidate
  if (url.pathname.includes('/images/') || url.pathname.endsWith('/favicon.svg') || url.pathname.endsWith('/name-ar.webp')) {
    e.respondWith(
      caches.open(IMG_C).then((c) =>
        c.match(req).then((hit) => {
          const net = fetch(req).then((res) => {
            if (res.ok) c.put(req, res.clone());
            return res;
          }).catch(() => hit);
          return hit || net;
        })
      )
    );
    return;
  }

  // HTML / root navigation: network-first, fallback to cache
  if (req.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('.html')) {
    e.respondWith(
      fetch(req).then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(PAGE_C).then((c) => c.put(req, copy));
        }
        return res;
      }).catch(() => caches.open(PAGE_C).then((c) => c.match(req) || c.match('./')))
    );
  }
});
