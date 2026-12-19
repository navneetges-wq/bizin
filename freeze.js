/* Active time and streak freezes.
   Time counts while BizIn is on screen and you are doing something (scroll, tap, type): reading pages allow 2 minutes
   of quiet, Shorts 3 minutes, podcasts 60 minutes (window.BIZ_MEDIA = { idle: seconds }).
   On Shorts and podcast pages time also counts only while a video is actually playing (when the player reports it).
   Reading, Shorts or podcasts all add to the same total: 15 minutes in a day earns one freeze, if you hold fewer than 2.
   Stored only on this device. */
(function () {
  if (window.__bizTime) return; window.__bizTime = 1;
  const KEY = "bizin.streak", TKEY = "bizin.time", AK = "bizin.activity", MAXF = 2, NEED = 15 * 60;
  const cfg = window.BIZ_MEDIA ? (typeof window.BIZ_MEDIA === "object" ? window.BIZ_MEDIA : {}) : null;
  const idleMs = (cfg ? (cfg.idle || 180) : 120) * 1000;
  const players = new Map();                              // video frame -> is it playing (YouTube player messages)
  const day = d => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  function loadT() {
    const today = day(new Date());
    let t = { d: "", s: 0, e: 0 };
    try { t = Object.assign(t, JSON.parse(localStorage.getItem(TKEY) || "{}")); } catch (e) {}
    return t.d === today ? t : { d: today, s: 0, e: 0 };
  }
  function logSecs(n) {                                   // same total goes to the weekly recap
    try {
      const A = JSON.parse(localStorage.getItem(AK) || "{}"), k = day(new Date());
      A.d = A.d || {}; A.since = A.since || k;
      const x = A.d[k] = A.d[k] || { st: [], sh: [], s: 0 }; x.s = Math.max(x.s || 0, Math.round(n));
      localStorage.setItem(AK, JSON.stringify(A));
    } catch (e) {}
  }
  function addFreeze() {                                  // returns the new count, or 0 when nothing was added
    let raw = null; try { raw = localStorage.getItem(KEY); } catch (e) {}
    if (!raw) return 0;                                   // no streak saved yet: BizIn sets the starting freezes first
    let s; try { s = JSON.parse(raw); } catch (e) { return 0; }
    const f = Math.max(0, Math.min(MAXF, Math.floor(Number(s.freezes) || 0)));
    if (f >= MAXF) return 0;                              // already holding 2: nothing is added
    s.freezes = f + 1;
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {}
    try { document.cookie = "bzs=" + encodeURIComponent(JSON.stringify({ d: (s.days || []).slice(-60), f: (s.frozen || []).slice(-30), z: s.freezes })) + "; max-age=31536000; path=/; SameSite=Lax"; } catch (e) {}
    return s.freezes;
  }
  if (cfg) addEventListener("message", e => {
    if (!/(^|\.)youtube(-nocookie)?\.com$/.test((() => { try { return new URL(e.origin).hostname; } catch (x) { return ""; } })())) return;
    let m = e.data; if (typeof m === "string") { try { m = JSON.parse(m); } catch (x) { return; } }
    if (!m || typeof m !== "object") return;
    if (m.event === "onStateChange" && typeof m.info === "number") players.set(e.source, m.info === 1);
    else if (m.event === "infoDelivery" && m.info && typeof m.info.playerState === "number") players.set(e.source, m.info.playerState === 1);
  });
  let lastAct = Date.now(), lastTick = Date.now();
  ["pointerdown", "keydown", "scroll", "touchmove", "wheel"].forEach(ev => addEventListener(ev, () => { lastAct = Date.now(); }, { passive: true, capture: true }));
  setInterval(() => {
    const now = Date.now(), dt = Math.min(10, (now - lastTick) / 1000); lastTick = now;
    if (document.visibilityState !== "visible") return;
    if (now - lastAct > idleMs) return;                    // too long without a scroll or tap
    if (cfg && players.size && !Array.from(players.values()).some(Boolean)) return;   // video paused or stopped
    const t = loadT(); t.s += dt;
    logSecs(t.s);
    if (!t.e && t.s >= NEED) {
      t.e = 1;
      addFreeze();                                          // quietly; no pop-up
    }
    try { localStorage.setItem(TKEY, JSON.stringify(t)); } catch (e) {}
  }, 5000);
})();
