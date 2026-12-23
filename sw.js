/* BizIn service worker.
   - Pages: network, falling back to the saved copy after 1.5s or offline.
   - Data/scripts/styles: saved copy shown instantly, refreshed in the background (new content shows on the next open).
   - Icons: cache first.
   - Anything from other sites (news links, YouTube) is never touched.
   Bump VERSION only if you change this file's strategy. */
const VERSION = "bizin-v76";
const SHELL = ["./", "index.html", "learn.html", "jargon.html", "notes.html", "reports.html", "reports.js", "reports2.js", "reports_a.js", "reports_b.js", "reports_c.js", "reports_d.js", "reports_e.js", "reports_f.js", "reports_g.js", "about.html", "streak.html", "quiz.html", "style.css?v=32", "chrome.js?v=33", "highlights.js?v=2", "manifest.webmanifest", "icons/streak-freeze.png", "icons/streak-freeze-96.png", "freeze.js?v=3", "streak-core.js?v=1",
  "articles.js", "catalog.js", "shutdowns.js", "news.js", "podcasts.js", "shows.js", "effects.js", "effects_more.js", "terms_base.js", "terms_more.js",
  "terms_auto.js", "hot.js", "shorts.js", "shorts.html", "myclips.html", "clipeditor.js", "watch.html", "backup.js", "fonts/BricolageGrotesque-latin.woff2", "fonts/InstrumentSans-latin.woff2", "icons/icon-192.png", "icons/icon-512.png", "icons/logo-96.png", "icons/logo-256.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => Promise.all(SHELL.map(u => c.add(u).catch(() => null)))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.includes("/icons/") || url.pathname.includes("/fonts/")) {                                   // icons: cache first
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => save(req, res))));
    return;
  }
  if (req.mode === "navigate") {                                  // pages: network, but never wait more than 1.5s
    const net = fetch(req, { cache: "no-cache" }).then(res => save(req, res));
    e.respondWith(Promise.race([net, new Promise(r => setTimeout(r, 1500))]).then(res => res ||
      caches.match(req, { ignoreSearch: true }).then(hit => hit || net)).catch(() =>
      caches.match(req, { ignoreSearch: true }).then(hit => hit || caches.match("index.html"))));
    return;
  }
  if (/\/(hot\.js|shorts\.js|clips\.json)$/.test(url.pathname)) {   // daily data: fresh if the network answers within 1.2s
    const net = fetch(req, { cache: "no-cache" }).then(res => save(req, res));
    e.respondWith(Promise.race([net.catch(() => null), new Promise(r => setTimeout(r, 1200))]).then(res => res ||
      caches.match(req, { ignoreSearch: true }).then(hit => hit || net)));
    return;
  }
  // scripts, data, styles: show the saved copy instantly, refresh it in the background for next time
  const net = fetch(req, { cache: "no-cache" }).then(res => save(req, res));
  e.respondWith(caches.match(req).then(hit => {
    if (hit) { e.waitUntil(net.catch(() => null)); return hit; }
    return net.catch(() => caches.match(req, { ignoreSearch: true }).then(h => h || Response.error()));
  }));
});

function save(req, res) {
  if (res && res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); }
  return res;
}
