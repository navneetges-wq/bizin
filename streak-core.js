/* Day streak: any day BizIn is opened counts, on every page (reading, Shorts, podcasts, clips). Loaded before chrome.js and on pages without it.
   A missed day is covered by a streak freeze if you hold enough; otherwise the streak starts again.
   Every visited day is kept (up to 800) for the streak calendar. Stored only on this device. */
window.BizStreak = (function () {
  const KEY = "bizin.streak", TKEY = "bizin.time", NKEY = "bizin.freezenote", MAXF = 2, START = 2, NEED = 15 * 60;   // keep at most 2 freezes, new users start with 2; 15 active minutes earns one
  const day = d => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  const at = k => new Date(k + "T00:00:00");
  const addDays = (k, n) => { const d = at(k); d.setDate(d.getDate() + n); return day(d); };
  const gap = (a, b) => Math.round((at(b) - at(a)) / 864e5);
  const ck = () => { try { const m = document.cookie.match(/(?:^|; )bzs=([^;]*)/); return m ? JSON.parse(decodeURIComponent(m[1])) : null; } catch (e) { return null; } };
  const uniq = a => Array.from(new Set(a)).sort();
  const out = { count: 0, best: 0, days: [], frozen: [], today: "", max: MAXF, need: NEED };

  // streak length ending on date k: visited days count, frozen days bridge a gap without counting
  function run(k, have, ice) { let n = 0, d = k; while (true) { if (have.has(d)) n++; else if (!ice.has(d)) break; d = addDays(d, -1); } return n; }

  function readS() {
    let s = { last: "", count: 0, best: 0, days: [], frozen: [], freezes: 0 };
    try { s = Object.assign(s, JSON.parse(localStorage.getItem(KEY) || "{}")); } catch (e) {}
    if (!Array.isArray(s.days)) s.days = [];
    if (!Array.isArray(s.frozen)) s.frozen = [];
    s.freezes = Math.max(0, Math.min(MAXF, Math.floor(Number(s.freezes) || 0)));
    return s;
  }
  function writeS(s) {
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {}
    try { document.cookie = "bzs=" + encodeURIComponent(JSON.stringify({ d: s.days.slice(-60), f: s.frozen.slice(-30), z: s.freezes })) + "; max-age=31536000; path=/; SameSite=Lax"; } catch (e) {}
  }

  function record() {
    const now = new Date(), today = day(now);
    const fresh = !localStorage.getItem(KEY);
    const s = readS();
    if (!s.days.length && s.count > 0 && s.last) {          // streak saved before the calendar existed: rebuild its days
      let d = s.last; for (let k = 0; k < s.count; k++) { s.days.unshift(d); d = addDays(d, -1); }
    }
    const c = ck();                                         // second copy survives a cleared localStorage
    if (c && Array.isArray(c.d)) s.days = s.days.concat(c.d);
    if (c && Array.isArray(c.f)) s.frozen = s.frozen.concat(c.f);
    if (fresh) s.freezes = c && typeof c.z === "number" ? Math.max(0, Math.min(MAXF, Math.floor(c.z))) : START;   // new users start with 2 freezes
    s.days = uniq(s.days); s.frozen = uniq(s.frozen);
    let gifted = false;                                     // one-time gift: people who were here before freezes existed get 2 (the most you can hold)
    if (fresh) s.gift = 1;
    else if (!s.gift) { s.gift = 1; if (s.freezes < MAXF) { s.freezes = MAXF; gifted = true; } }

    // first open of a new day: use freezes to cover the days that were missed
    if (s.days.indexOf(today) < 0) {
      const prev = s.days.filter(d => d < today).pop();
      if (prev) {
        const open = [];
        for (let k = 1; k < gap(prev, today); k++) { const dk = addDays(prev, k); if (s.frozen.indexOf(dk) < 0) open.push(dk); }
        if (open.length && open.length <= s.freezes) {
          s.frozen = uniq(s.frozen.concat(open)); s.freezes -= open.length;
        }
      }
      s.days.push(today);
    }
    s.days = uniq(s.days).slice(-800);
    s.frozen = s.frozen.filter(d => d >= s.days[0]).slice(-120);
    const n = run(today, new Set(s.days), new Set(s.frozen));
    s.count = n; s.last = today; s.best = Math.max(s.best || 0, n);
    writeS(s);
    out.count = s.count; out.best = s.best; out.days = s.days; out.frozen = s.frozen; out.today = today;
  }
  record();
  Object.defineProperty(out, "freezes", { get: () => readS().freezes, enumerable: true });
  Object.defineProperty(out, "seconds", { get: () => loadT().s, enumerable: true });
  try { navigator.storage && navigator.storage.persist && navigator.storage.persist(); } catch (e) {}   // ask the phone not to clear BizIn's data

  /* Time spent today (read here; counted by freeze.js). */
  function loadT() {
    const today = day(new Date());
    let t = { d: "", s: 0, e: 0 };
    try { t = Object.assign(t, JSON.parse(localStorage.getItem(TKEY) || "{}")); } catch (e) {}
    return t.d === today ? t : { d: today, s: 0, e: 0 };
  }
  // active time, and the freeze it earns, is counted by freeze.js (Shorts and podcast pages load it too)
  if (!window.__bizTime) { const sc = document.createElement("script"); sc.src = "freeze.js?v=3"; sc.defer = true; document.head.appendChild(sc); }

  try { localStorage.removeItem(NKEY); } catch (e) {}      // freezes work quietly: no pop-ups
  document.addEventListener("visibilitychange", () => {          // app left open past midnight: count the new day
    if (document.visibilityState === "visible" && out.today !== day(new Date())) location.reload();
  });
  return out;
})();
