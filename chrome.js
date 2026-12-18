/* One private random ID per phone, shared with SalesIQ (chat) and OneSignal (notifications)
   so a chat reply or missed call can reach this phone as a notification. No name or number is shared. */
window.BIZIN_UID = (function () {
  try { let u = localStorage.getItem("bizin.uid"); if (!u) { u = "bz-" + Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4); localStorage.setItem("bizin.uid", u); } return u; }
  catch (e) { return ""; }
})();
/* BizIn shared chrome: top bar (desktop/tablet) and bottom tab bar (phones). */
(function () {
  const page = location.pathname.split("/").pop() || "index.html";
  const items = [
    ["index.html", "Home", '<path d="M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z"/>'],
    ["learn.html", "Learn", '<path d="M4 5.5A1.5 1.5 0 0 1 5.5 4H11v15H5.5A1.5 1.5 0 0 0 4 20.5z"/><path d="M20 5.5A1.5 1.5 0 0 0 18.5 4H13v15h5.5a1.5 1.5 0 0 1 1.5 1.5z"/>'],
    ["shorts.html", "Shorts", '<rect x="6" y="3" width="12" height="18" rx="3"/><path d="M10.5 9.5v5l4-2.5z"/>'],
    ["jargon.html", "Words", '<path d="M4 18l5-12 5 12M5.8 14h6.4"/><path d="M16 18v-5a2.5 2.5 0 0 1 5 0v5M16 15.5h5"/>'],
    ["notes.html", "Notes", '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13 7l4 4"/>']
  ];
  const cur = f => (f === page || (page === "" && f === "index.html") || (page === "reports.html" && f === "learn.html")) ? ' aria-current="page"' : "";
  const top = document.createElement("div");
  top.className = "topbar";
  const LINES = ["All of business. One place.", "Business, decoded.", "Wins, flops and everything between.", "Where business gets interesting.", "Learn it the way it really happened.", "Stories. Words. Signals. One place.", "Every business lesson, minus the boring."];
  const line = LINES[Math.floor(Math.random() * LINES.length)];
  top.innerHTML = '<div class="wrap"><div class="brandwrap"><a class="brand" href="index.html" aria-label="BizIn home"><img src="icons/logo-96.png" alt="BizIn" width="34" height="34"></a><span class="tagline">' + line + '</span></div><nav class="mainnav">' +
    items.map(i => `<a href="${i[0]}"${cur(i[0])}>${i[1]}</a>`).join("") + "</nav></div>";
  const bar = document.createElement("nav");
  bar.className = "tabbar"; bar.setAttribute("aria-label", "Main");
  bar.innerHTML = items.map(i => `<a href="${i[0]}"${cur(i[0])}><svg viewBox="0 0 24 24">${i[2]}</svg><span>${i[1]}</span></a>`).join("");
  const slot = document.getElementById("chrome");
  if (slot) { slot.replaceWith(top); } else { document.body.prepend(top); }
  const foot = document.createElement("footer");
  foot.className = "sitefoot";
  foot.innerHTML = '<div class="wrap"><span>BizIn · for learning, not advice</span><span><a href="about.html">About</a> · <a href="about.html#report" data-report>Report a mistake</a></span></div>';
  document.body.appendChild(foot);
  document.body.appendChild(bar);
})();

/* Always land at the top of a page. Links like learn.html#reading would otherwise jump to the middle. */
try { history.scrollRestoration = "manual"; } catch (e) {}
(function () {
  const top = () => { if (!document.querySelector("dialog[open]")) window.scrollTo(0, 0); };
  addEventListener("load", () => { top(); setTimeout(top, 80); setTimeout(top, 400); });
  addEventListener("pageshow", top);
  addEventListener("hashchange", () => window.scrollTo(0, 0));
})();

/* Day streak: counts each calendar day (your device's time) the app is opened; a missed day resets it to 1.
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
          const before = run(prev, new Set(s.days), new Set(s.frozen));
          s.frozen = uniq(s.frozen.concat(open)); s.freezes -= open.length;
          try { localStorage.setItem(NKEY, JSON.stringify({ days: open, left: s.freezes, streak: before, used: open.length })); } catch (e) {}
        }
      }
      s.days.push(today);
    }
    s.days = uniq(s.days).slice(-800);
    s.frozen = s.frozen.filter(d => d >= s.days[0]).slice(-120);
    const n = run(today, new Set(s.days), new Set(s.frozen));
    s.count = n; s.last = today; s.best = Math.max(s.best || 0, n);
    writeS(s);
    if (gifted) toast("2 free streak freezes", "A thank-you gift. A freeze covers a day you miss. You can hold 2 at most.");
    out.count = s.count; out.best = s.best; out.days = s.days; out.frozen = s.frozen; out.today = today;
  }
  record();
  Object.defineProperty(out, "freezes", { get: () => readS().freezes, enumerable: true });
  Object.defineProperty(out, "seconds", { get: () => loadT().s, enumerable: true });
  try { navigator.storage && navigator.storage.persist && navigator.storage.persist(); } catch (e) {}   // ask the phone not to clear BizIn's data

  /* Time spent: counts only while BizIn is on screen and you are doing something (scroll, tap, type). 15 minutes in a day earns a freeze, if you hold fewer than 2. */
  function loadT() {
    const today = day(new Date());
    let t = { d: "", s: 0, e: 0 };
    try { t = Object.assign(t, JSON.parse(localStorage.getItem(TKEY) || "{}")); } catch (e) {}
    return t.d === today ? t : { d: today, s: 0, e: 0 };
  }
  let lastAct = Date.now(), lastTick = Date.now();
  ["pointerdown", "keydown", "scroll", "touchmove", "wheel"].forEach(ev => addEventListener(ev, () => { lastAct = Date.now(); }, { passive: true, capture: true }));
  setInterval(() => {
    const t0 = Date.now(), dt = Math.min(10, (t0 - lastTick) / 1000); lastTick = t0;
    if (document.visibilityState !== "visible" || t0 - lastAct > 120000) return;
    const t = loadT(); t.s += dt;
    if (window.BizLog) window.BizLog.secs(t.s);
    if (!t.e && t.s >= NEED) {
      t.e = 1;
      const s = readS();
      if (s.freezes < MAXF) { s.freezes++; writeS(s); toast("Streak freeze earned", "You now hold " + s.freezes + " of " + MAXF + "."); }   // at 2 already: nothing is added
    }
    try { localStorage.setItem(TKEY, JSON.stringify(t)); } catch (e) {}
  }, 5000);

  function ready(fn) { document.readyState === "loading" ? addEventListener("DOMContentLoaded", fn) : fn(); }
  function toast(h, p) {
    ready(() => {
      const el = document.createElement("div"); el.className = "frz-toast"; el.setAttribute("role", "status");
      el.innerHTML = '<img src="icons/streak-freeze-96.png" alt=""><div><b></b><span></span></div>';
      el.querySelector("b").textContent = h; el.querySelector("span").textContent = p;
      document.body.appendChild(el); requestAnimationFrame(() => el.classList.add("on"));
      setTimeout(() => { el.classList.remove("on"); setTimeout(() => el.remove(), 400); }, 5000);
    });
  }
  // told once, the first time BizIn is opened after a freeze was used
  ready(() => {
    let n = null; try { n = JSON.parse(localStorage.getItem(NKEY) || "null"); } catch (e) {}
    if (!n || !n.days) return;
    const nice = k => { const d = at(k); return d.toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" }); };
    const yest = addDays(out.today, -1);
    const when = n.days.length === 1 ? (n.days[0] === yest ? "yesterday" : nice(n.days[0])) : n.days.map(nice).join(" and ");
    const veil = document.createElement("div"); veil.className = "frz-veil"; veil.setAttribute("role", "dialog"); veil.setAttribute("aria-modal", "true"); veil.setAttribute("aria-label", "Streak freeze used");
    veil.innerHTML = '<div class="frz-card"><img src="icons/streak-freeze.png" alt=""><h3></h3><p class="a"></p><p class="b"></p><button type="button">Got it</button></div>';
    veil.querySelector("h3").textContent = n.used > 1 ? n.used + " streak freezes used" : "Streak freeze used";
    veil.querySelector(".a").textContent = "You missed " + when + ", so a streak freeze covered it. Your " + (n.streak || out.count) + "-day streak is safe.";
    veil.querySelector(".b").textContent = "Freezes left: " + n.left + " of " + MAXF + ". Spend 15 minutes in BizIn in a day to earn one.";
    document.body.appendChild(veil); requestAnimationFrame(() => veil.classList.add("on"));
    const close = () => { try { localStorage.removeItem(NKEY); } catch (e) {} veil.classList.remove("on"); setTimeout(() => veil.remove(), 300); };
    veil.querySelector("button").onclick = close; veil.addEventListener("click", e => { if (e.target === veil) close(); });
  });

  document.addEventListener("visibilitychange", () => {          // app left open past midnight: count the new day
    if (document.visibilityState === "visible" && out.today !== day(new Date())) location.reload();
  });
  return out;
})();

/* Activity log and weekly recap. Counts stories opened, Shorts watched and active seconds per day.
   Stored only on this device (and included in backup). The recap shows the last full Monday to Sunday week. */
(function () {
  const AK = "bizin.activity", RK = "bizin.recap.seen";
  const day = d => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  const at = k => new Date(k + "T00:00:00");
  const addDays = (k, n) => { const d = at(k); d.setDate(d.getDate() + n); return day(d); };
  const today = () => day(new Date());
  const monday = k => { const d = at(k); d.setDate(d.getDate() - (d.getDay() + 6) % 7); return day(d); };
  function read() {
    let a = { since: "", d: {} };
    try { a = Object.assign(a, JSON.parse(localStorage.getItem(AK) || "{}")); } catch (e) {}
    if (!a.d || typeof a.d !== "object") a.d = {};
    return a;
  }
  function write(a) {
    const keys = Object.keys(a.d).sort(); keys.slice(0, Math.max(0, keys.length - 70)).forEach(k => delete a.d[k]);
    try { localStorage.setItem(AK, JSON.stringify(a)); } catch (e) {}
  }
  const slot = (a, k) => a.d[k] || (a.d[k] = { st: [], sh: [], s: 0 });
  { const a = read(); if (!a.since) { a.since = today(); write(a); } }      // the log starts the day it is first used
  window.BizLog = {
    add(kind, id) {
      if (kind !== "st" && kind !== "sh") return;
      const a = read(), x = slot(a, today());
      if (x[kind].indexOf(id) < 0 && x[kind].length < 300) { x[kind].push(id); write(a); }
    },
    secs(n) { const a = read(), x = slot(a, today()); x.s = Math.max(x.s || 0, Math.round(n)); write(a); }
  };

  function week() {
    const S = window.BizStreak || { days: [], count: 0, freezes: 0 };
    const a = read(), start = addDays(monday(today()), -7);
    const m = monday(a.since), firstFull = m === a.since ? m : addDays(m, 7);      // first Monday on or after the log began
    let st = 0, sh = 0, secs = 0, opened = 0;
    for (let i = 0; i < 7; i++) {
      const k = addDays(start, i), x = a.d[k];
      if (x) { st += (x.st || []).length; sh += (x.sh || []).length; secs += x.s || 0; }
      if ((S.days || []).indexOf(k) >= 0) opened++;
    }
    return { start, end: addDays(start, 6), eligible: start >= firstFull, stories: st, shorts: sh, minutes: Math.round(secs / 60), opened, streak: S.count, freezes: S.freezes };
  }
  const nice = k => at(k).toLocaleDateString(undefined, { day: "numeric", month: "short" });
  window.BizRecap = {
    get: week,
    mount(el, opt) {
      opt = opt || {};
      if (!el) return false;
      const w = week();
      if (!w.eligible) return false;
      let seen = ""; try { seen = localStorage.getItem(RK) || ""; } catch (e) {}
      if (opt.dismissible && seen === w.start) return false;
      const quiet = !w.stories && !w.shorts && !w.minutes && !w.opened;
      const line = quiet ? "Last week was quiet. Start this week with one story."
        : w.opened >= 7 ? "You showed up every day. Keep it going."
        : w.opened >= 4 ? "A solid week. Aim for one more day." : "Every day counts. Try for one more this week.";
      const stat = (n, label) => '<div><b>' + n + '</b><span>' + label + '</span></div>';
      el.innerHTML = '<div class="rc-top"><div><div class="rc-eye">' + (opt.label || "Your week") + '</div><div class="rc-range">' + nice(w.start) + ' to ' + nice(w.end) + '</div></div>' +
        (opt.dismissible ? '<button type="button" class="rc-x" aria-label="Close"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg></button>' : '') + '</div>' +
        '<div class="rc-grid">' + stat(w.stories, w.stories === 1 ? "story" : "stories") + stat(w.shorts, w.shorts === 1 ? "Short" : "Shorts") + stat(w.minutes, "minutes") + stat(w.opened + "/7", "days opened") + '</div>' +
        '<p class="rc-line">' + line + '</p><div class="rc-foot"><span>' + w.streak + '-day streak</span><span>' + w.freezes + ' of 2 freezes</span></div>';
      el.hidden = false;
      const x = el.querySelector(".rc-x");
      if (x) x.onclick = () => { try { localStorage.setItem(RK, w.start); } catch (e) {} el.hidden = true; };
      return true;
    }
  };
})();

/* Flame: streak count in the top bar, links to the streak calendar. */
(function () {
  const top = document.querySelector(".topbar .wrap"), nav = document.querySelector(".mainnav");
  if (!top || !window.BizStreak) return;
  const a = document.createElement("a");
  a.className = "flame"; a.href = "streak.html"; a.setAttribute("aria-label", window.BizStreak.count + " day streak");
  if (location.pathname.split("/").pop() === "streak.html") a.setAttribute("aria-current", "page");
  a.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill-rule="evenodd" d="M12.3 1.8c.3 3.2 1.9 5.2 3.7 7.1 1.7 1.8 3.2 3.7 3.2 6.6a7.2 7.2 0 0 1-14.4 0c0-2.3 1-4 2.3-5.4.2 1.4.9 2.3 1.9 2.7-.2-3.6.2-7.3 3.3-11zM12 20.4a3.2 3.2 0 0 0 3.2-3.2c0-1.4-.9-2.4-1.8-3.4-.5-.5-.9-1.1-1.1-1.9-.8 1-2.2 2.2-2.2 4.1.1 2.1 1 4.4 1.9 4.4z"/></svg><b>' + window.BizStreak.count + '</b>';
  nav ? top.insertBefore(a, nav) : top.appendChild(a);
})();

/* Hot news: the day's most-covered business stories (hot.js, rebuilt every morning). */
addEventListener("DOMContentLoaded", () => {
  const H = window.HOT, box = document.getElementById("hotBox");
  if (!box || !H || !H.items || !H.items.length) return;
  let closed = ""; try { closed = localStorage.getItem("bizin.hotpop.closed") || ""; } catch (e) {}
  if (box.dataset.home) return;   // home shows Hot news only as the pop-up; the list lives in News
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const d = new Date(H.date + "T00:00:00");
  document.getElementById("hotLabel").textContent = H.label === "Yesterday" ? "Yesterday's hot news" : "Hot news today";
  document.getElementById("hotDate").textContent = d.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });
  document.getElementById("hotList").innerHTML = H.items.map((x, i) => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener"><span class="hn">${i + 1}</span><span class="hb"><b>${esc(x.title)}</b>${x.why ? `<em>${esc(x.why)}</em>` : ""}<small>${x.outlets > 1 ? `Reported by ${x.outlets} outlets` : esc(x.source)}${x.outlets > 1 ? " · " + esc(x.source) : ""}</small></span></a></li>`).join("");
  box.hidden = false;
});

/* Streak badge on the home-screen icon (iPhone: iOS 16.4+, app added to home screen, notifications allowed). */
(function () {
  try {
    if (!("setAppBadge" in navigator) || !window.BizStreak) return;
    const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
    if (!standalone) return;
    navigator.setAppBadge(window.BizStreak.count).catch(() => {});
  } catch (e) {}
})();

/* Morning reminders (OneSignal web push). Works on iPhone (iOS 16.4+) once Biz/n is added to the home screen, and on Android/desktop. */
(function () {
  const APP_ID = "08500105-6bc6-4b42-b878-2e76bb97638a";
  const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  const isIOS = /iphone|ipad|ipod/i.test(navigator.userAgent);
  const pushable = "Notification" in window && "serviceWorker" in navigator && (!isIOS || standalone);
  const today = () => { const d = new Date(); return d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate(); };
  window.OneSignalDeferred = window.OneSignalDeferred || [];
  if (pushable) {
    setTimeout(() => { const sc = document.createElement("script"); sc.src = "https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.page.js"; sc.async = true; document.head.appendChild(sc); }, 4000);
    OneSignalDeferred.push(async function (OneSignal) {
      await OneSignal.init({ appId: APP_ID, serviceWorkerPath: "bizin/OneSignalSDKWorker.js", serviceWorkerParam: { scope: "/bizin/" }, notifyButton: { enable: false } });
      try { if (window.BIZIN_UID) await OneSignal.login(window.BIZIN_UID); } catch (e) {}
      const tag = () => { try { OneSignal.User.addTags({ last_open: String(today()), streak: String((window.BizStreak || {}).count || 1) }); } catch (e) {} };
      if (OneSignal.Notifications.permission) tag();
      OneSignal.Notifications.addEventListener("permissionChange", granted => { if (granted) { tag(); try { navigator.setAppBadge && navigator.setAppBadge((window.BizStreak || {}).count || 1); } catch (e) {} } paint(); });
    });
  }
  // the "Turn on morning reminders" card (home page) and button (streak page)
  function paint() {
    const card = document.getElementById("remind"); if (!card) return;
    let dismissed = false; try { dismissed = localStorage.getItem("bizin.remind.off") === "1"; } catch (e) {}
    const granted = "Notification" in window && Notification.permission === "granted";
    const msg = card.querySelector(".rm-msg"), btn = card.querySelector(".rm-on");
    if (granted) { card.hidden = !card.dataset.always; if (msg) msg.textContent = "Morning reminders are on. See you at 8 AM."; if (btn) btn.hidden = true; return; }
    if (dismissed && !card.dataset.always) { card.hidden = true; return; }
    card.hidden = false;
    if (!pushable) { if (msg) msg.textContent = isIOS ? "To get an 8 AM reminder, add Biz/n to your home screen (Share → Add to Home Screen), then open it from there." : "Reminders aren't supported in this browser."; if (btn) btn.hidden = true; return; }
    if (btn) btn.onclick = () => OneSignalDeferred.push(async OneSignal => { await OneSignal.Notifications.requestPermission(); paint(); });
  }
  addEventListener("DOMContentLoaded", () => {
    paint();
    const x = document.querySelector("#remind .rm-x");
    if (x) x.onclick = () => { try { localStorage.setItem("bizin.remind.off", "1"); } catch (e) {} document.getElementById("remind").hidden = true; };
  });
})();

/* Hot news pop-up on the home page: once per edition, after the intro and the name card. The x closes it and lifts the blur. */
(function () {
  const homeBox = document.getElementById("hotBox");
  if (!homeBox || !homeBox.dataset.home) return;               // home page only
  const H = window.HOT; if (!H || !H.items || !H.items.length) return;
  const APPMODE = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  const SHOWN = "bizin.hotpop" + (APPMODE ? ".app" : "");
  let shownFor = ""; try { shownFor = localStorage.getItem(SHOWN) || ""; } catch (e) {}
  if (shownFor === H.date && !/[?&]hotpop/.test(location.search)) return;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  function row(x, i) {
    return '<li><a href="' + esc(x.url) + '" target="_blank" rel="noopener"><span class="hn">' + (i + 1) + '</span><span><b>' + esc(x.title) + '</b>' +
      (x.why ? '<em>' + esc(x.why) + '</em>' : '') + '<small>' + (x.outlets > 1 ? 'Reported by ' + x.outlets + ' outlets · ' : '') + esc(x.source) + '</small></span></a></li>';
  }
  function open() {
    const d = new Date(H.date + "T00:00:00").toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "short" });
    const veil = document.createElement("div");
    veil.className = "hotpop-veil"; veil.setAttribute("role", "dialog"); veil.setAttribute("aria-modal", "true"); veil.setAttribute("aria-label", "Hot news");
    veil.innerHTML = '<div class="hotpop"><button class="hp-x" aria-label="Close"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg></button>' +
      '<div class="hp-head"><span class="hp-app"><img src="icons/logo-96.png" alt=""></span><span class="hp-t">' + (H.label === "Yesterday" ? "Yesterday's hot news" : "Hot news today") + '<span class="hp-d">' + esc(d) + '</span></span></div>' +
      '<ol>' + H.items.slice(0, matchMedia("(max-width: 560px)").matches ? 3 : 5).map(row).join("") + '</ol>' +
      '<div class="hp-foot"><span>Tap a story to read it</span><a href="learn.html#latest">All news &rarr;</a></div></div>';
    document.body.appendChild(veil);
    void veil.offsetWidth; setTimeout(() => veil.classList.add("on"), 30);
    try { localStorage.setItem(SHOWN, H.date); } catch (e) {}
    const esck = e => { if (e.key === "Escape") close(); };
    function close() { veil.classList.remove("on"); setTimeout(() => veil.remove(), 380); document.removeEventListener("keydown", esck);
      try { localStorage.setItem("bizin.hotpop.closed", H.date); } catch (e) {}
      const hb = document.getElementById("hotBox"); if (hb && hb.dataset.home) hb.hidden = true; }
    veil.querySelector(".hp-x").onclick = close;
    veil.addEventListener("click", e => { if (e.target === veil) close(); });
    document.addEventListener("keydown", esck);
  }
  let tries = 0;
  function whenClear() {
    let asked = true; try { asked = localStorage.getItem("bizin.asked") === "1"; } catch (e) {}
    const busy = document.getElementById("splash") || document.querySelector("#ask.show") || !asked;
    if (busy && tries++ < 150) return setTimeout(whenClear, 300);   // gives up waiting after ~45 s and shows it anyway
    setTimeout(open, 450);
  }
  if (document.readyState === "loading") addEventListener("DOMContentLoaded", whenClear); else whenClear();
})();

/* Zoho SalesIQ chat bubble on every app page (sits above the tab bar) */
(function () {
  if (document.getElementById("zsiqscript")) return;
  var st = document.createElement("style");
  st.textContent = "@media (max-width:900px){#zsiq_float,.zsiq-float{bottom:calc(84px + env(safe-area-inset-bottom))!important}}" +
    "@media (max-width:600px){#zsiq_chat_wrap.chat-iframe-open{top:env(safe-area-inset-top)!important;height:calc(100% - env(safe-area-inset-top))!important;max-height:none!important;bottom:auto!important}}";
  document.head.appendChild(st);
  window.$zoho = window.$zoho || {};
  $zoho.salesiq = $zoho.salesiq || { ready: function () {
    var z = $zoho.salesiq, t = function (f) { try { f(); } catch (e) {} };
    t(function () { z.chat.theme("#f0a04b"); });
    t(function () { if (window.BIZIN_UID) z.visitor.info({ "BizIn ID": window.BIZIN_UID }); });
    t(function () {                                              // a hidden email carries the private ID into every chat event, so a reply can reach this phone
      if (!window.BIZIN_UID) return;
      z.visitor.email(window.BIZIN_UID + "@bizin.app");
      var n = ""; try { n = (localStorage.getItem("bizin.name") || "").trim().slice(0, 30); } catch (e) {}
      if (n) z.visitor.name(n);
    });
    t(function () { z.floatwindow.onlinetitle("Ask BizIn"); });
    t(function () { z.floatwindow.offlinetitle("Leave a note for BizIn"); });
    t(function () { z.chat.messagehint("Ask about a story, a term, or the app…"); });
  } };
  var s = document.createElement("script");
  s.id = "zsiqscript"; s.defer = true;
  s.src = "https://salesiq.zohopublic.in/widget?wc=siq0360e7da6f7deaacbb51e2442acc912e90c65b458d98a91ca4ba221cb684f1b8";
  setTimeout(function () { document.body.appendChild(s); }, 2500);   // after the page is up, so opening stays fast
})();

/* "Report a mistake" opens the SalesIQ chat with the page already named */
document.addEventListener("click", e => {
  const a = e.target.closest("[data-report]"); if (!a) return;
  const z = window.$zoho && $zoho.salesiq; if (!z || !z.floatwindow) return;     // chat not loaded yet: fall back to the About page
  e.preventDefault();
  const page = (document.querySelector("h1") || {}).textContent || document.title;
  const msg = "Mistake report — Page: " + page.trim().slice(0, 80) + " (" + location.pathname.split("/").pop() + "). What's wrong: ";
  try { z.visitor.question(msg); } catch (_) {}
  try { z.floatwindow.visible("show"); } catch (_) {}
  try { z.chat.start(); } catch (_) {}
});

/* "Clip" on any podcast episode opens the clipper with that episode ready */
document.addEventListener("click", e => {
  const c = e.target.closest("[data-clip]"); if (!c) return;
  e.preventDefault(); e.stopPropagation();
  location.href = "myclips.html?url=" + encodeURIComponent("https://youtu.be/" + c.dataset.clip) + (+c.dataset.d ? "&d=" + c.dataset.d : "") + "&src=podcast";
}, true);

/* Back-to-top button: appears after scrolling down a page, one tap glides to the top */
(function () {
  if (/shorts\.html/.test(location.pathname)) return;
  const b = document.createElement("button");
  b.className = "totop"; b.setAttribute("aria-label", "Back to top");
  b.innerHTML = '<svg viewBox="0 0 24 24"><path d="M12 19V5M6 11l6-6 6 6"/></svg>';
  b.onclick = () => window.scrollTo({ top: 0, behavior: "smooth" });
  const add = () => document.body.appendChild(b);
  document.body ? add() : addEventListener("DOMContentLoaded", add);
  let tick = false;
  addEventListener("scroll", () => { if (tick) return; tick = true; requestAnimationFrame(() => { b.classList.toggle("on", scrollY > 700); tick = false; }); }, { passive: true });
})();

/* smoother scrolling: decode images off the main thread */
(function () {
  const fix = () => document.querySelectorAll("img:not([decoding])").forEach(i => { i.decoding = "async"; });
  let t; const later = () => { clearTimeout(t); t = setTimeout(fix, 250); };
  fix(); new MutationObserver(later).observe(document.documentElement, { childList: true, subtree: true });
})();
