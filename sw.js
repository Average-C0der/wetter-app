/* Service worker: lets the app open without a connection.
 * - app files: answered from the cache at once, refreshed in the background
 * - *.json (weather, evaluation): network first, last good copy when offline */
const SHELL = "wetter-shell-v1";
const DATA = "wetter-data-v1";
const FILES = ["./", "index.html", "style.css", "app.js", "manifest.webmanifest", "icon-192.png", "icon-512.png", "apple-touch-icon.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(SHELL).then((cache) => cache.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => ![SHELL, DATA].includes(k)).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

async function networkFirstJson(request) {
  const url = new URL(request.url);
  const key = new Request(url.origin + url.pathname); // ignore the ?t= cache-buster
  const cache = await caches.open(DATA);
  try {
    const response = await fetch(request, { signal: AbortSignal.timeout(10000) });
    if (response.ok) await cache.put(key, response.clone());
    return response;
  } catch (error) {
    const cached = await cache.match(key);
    if (cached) return cached;
    throw error;
  }
}

async function shellRequest(request) {
  const cache = await caches.open(SHELL);
  const cached = await cache.match(request, { ignoreSearch: true });
  const refresh = fetch(request)
    .then((response) => { if (response.ok) cache.put(request, response.clone()); return response; })
    .catch(() => null);
  if (cached) { refresh.catch(() => {}); return cached; }
  const response = await refresh;
  if (response) return response;
  if (request.mode === "navigate") return (await cache.match("index.html")) || Response.error();
  return Response.error();
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  event.respondWith(url.pathname.endsWith(".json") ? networkFirstJson(request) : shellRequest(request));
});
