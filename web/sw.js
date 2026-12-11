// Service worker: lets the ride screen open without network.
// Network first, cache as fallback, so new versions load as soon as the server is reachable.
// API calls are never cached here (the outbox in store.js handles offline uploads).

const CACHE = "bumpahead-shell-v1";
const SHELL = [
  "/ride.html", "/css/bumpahead.css", "/manifest.webmanifest",
  "/js/api.js", "/js/audio.js", "/js/bumpdetector.js", "/js/geo.js", "/js/sensors.js",
  "/js/store.js", "/js/warner.js",
];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => Promise.allSettled(SHELL.map((u) => c.add(u)))));
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) =>
    Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))));
  self.clients.claim();
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin || url.pathname.startsWith("/api/")) return;
  e.respondWith(
    fetch(e.request)
      .then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(e.request, copy));
        }
        return res;
      })
      .catch(() => caches.match(e.request)),
  );
});
