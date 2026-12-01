/* BizIn service worker.
   - Pages and data files: network first, so new content always shows when online;
     the last copy is used when offline.
   - Icons: cache first.
   - Anything from other sites (news links, YouTube) is never touched.
   Bump VERSION only if you change this file's strategy. */
const VERSION = "bizin-v4";
const SHELL = ["./", "index.html", "learn.html", "jargon.html", "style.css?v=4", "notes.html", "highlights.js", "terms_more.js", "articles.js", "shutdowns.js", "news.js",
  "podcasts.js", "terms_auto.js", "manifest.webmanifest", "icons/icon-192.png", "icons/icon-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => Promise.all(SHELL.map(u => c.add(u).catch(() => null)))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.includes("/icons/")) {                                   // icons: cache first
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => save(req, res))));
    return;
  }
  e.respondWith(fetch(req, { cache: "no-cache" }).then(res => save(req, res)).catch(() =>   // everything else: network first, always re-checked with the server
    caches.match(req, { ignoreSearch: false }).then(hit => hit || caches.match(req, { ignoreSearch: true })).then(hit =>
      hit || (req.mode === "navigate" ? caches.match("index.html") : Response.error()))));
});

function save(req, res) {
  if (res && res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); }
  return res;
}
