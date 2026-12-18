// Service worker: lets every page open without network, the ride screen above all.
//
// - App shell (pages, CSS, JS, fonts, icons, voice clips): cache first. A new VERSION gives a
//   new cache; the old one is deleted when the new worker takes over.
// - /api/ GET calls: network first, cached copy as fallback (hazards stay usable offline).
// - Uploads (POST) are never touched here; the outbox in store.js handles them.
//
// VERSION must equal APP_VERSION in bumpahead/config.py (a test checks this).

const VERSION = "0.4.0";
const SHELL_CACHE = `bumpahead-shell-${VERSION}`;
const API_CACHE = `bumpahead-api-${VERSION}`;
const SHELL = [
  "/", "/index.html", "/ride.html", "/map.html", "/replay.html", "/manifest.webmanifest",
  "/icons.svg", "/img/logo.svg", "/img/icon-192.png", "/img/icon-512.png", "/img/icon-maskable-512.png",
  "/css/tokens.css", "/css/base.css", "/css/components.css", "/css/home.css",
  "/js/api.js", "/js/audio.js", "/js/bumpdetector.js", "/js/geo.js", "/js/i18n.js",
  "/js/pwa.js", "/js/sensors.js", "/js/store.js", "/js/ui.js", "/js/warner.js",
  "/vendor/leaflet/leaflet.js", "/vendor/leaflet/leaflet.css",
  "/vendor/fonts/atkinson-hyperlegible-400.woff2", "/vendor/fonts/atkinson-hyperlegible-700.woff2",
  "/vendor/fonts/noto-sans-tamil-400.woff2", "/vendor/fonts/noto-sans-tamil-700.woff2",
];

self.addEventListener("install", (e) => {
  // Missing files are skipped so one bad path never blocks the install.
  e.waitUntil(caches.open(SHELL_CACHE).then((c) => Promise.allSettled(SHELL.map((u) => c.add(u)))));
});

self.addEventListener("activate", (e) => {
  const keep = new Set([SHELL_CACHE, API_CACHE]);
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => !keep.has(k)).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

// The page asks the waiting worker to take over when the rider taps "reload".
self.addEventListener("message", (e) => {
  if (e.data === "skip-waiting") self.skipWaiting();
});

function networkFirst(request) {
  return fetch(request)
    .then((res) => {
      if (res.ok) {
        const copy = res.clone();
        caches.open(API_CACHE).then((c) => c.put(request, copy));
      }
      return res;
    })
    .catch(() => caches.match(request).then((hit) => hit || Response.error()));
}

function cacheFirst(request) {
  return caches.match(request, { ignoreSearch: true }).then((hit) => hit || fetch(request).then((res) => {
    if (res.ok) {
      const copy = res.clone();
      caches.open(SHELL_CACHE).then((c) => c.put(request, copy));
    }
    return res;
  }));
}

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.startsWith("/api/")) {
    // Never cache media or exports: large and private to one session.
    if (url.pathname.includes("/export") || url.pathname.includes("/photo")) return;
    e.respondWith(networkFirst(e.request));
    return;
  }
  if (url.pathname.startsWith("/fixtures/") || url.pathname === "/tests.html") return;
  e.respondWith(cacheFirst(e.request));
});
