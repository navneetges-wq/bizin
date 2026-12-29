/* BizIn highlights: select text anywhere, tap Highlight, and it is saved to Notes.
   Everything is stored in this browser only (localStorage key "bizin.notes.v1"). */
(function () {
  "use strict";
  if (document.body.hasAttribute("data-nohl")) return;

  const KEY = "bizin.notes.v1";
  const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
  const save = a => { try { localStorage.setItem(KEY, JSON.stringify(a)); return true; } catch { return false; } };
  const norm = s => s.replace(/\s+/g, " ").trim();
  const page = () => location.pathname.split("/").pop() || "index.html";
  const coarse = matchMedia("(pointer: coarse)").matches;
  const SKIP = "script, style, textarea, input, select, #hl-bar, #hl-toast";
  const ROOTS = "main, dialog#reader";

  const scoped = node => {
    const el = node && (node.nodeType === 1 ? node : node.parentElement);
    return !!el && !!el.closest(ROOTS) && !el.closest("#hl-bar, button, input, textarea, select, [data-nohl]");
  };

  /* ---------- where was it highlighted? (shown in Notes) ---------- */
  function context(node) {
    const el = node.nodeType === 1 ? node : node.parentElement;
    const pg = page();
    const rb = el.closest("#readerBody");
    if (rb) {
      const kind = rb.dataset.kind, failure = kind === "failure", lesson = kind === "lesson", principle = kind === "principle";
      return { page: "learn.html", read: rb.dataset.article || "", label: (rb.querySelector("h2") || {}).textContent || "Story", group: failure ? "Failure" : lesson ? "Lesson" : principle ? "First principles" : "Story", tab: failure ? "failures" : lesson ? "basics" : principle ? "principles" : "reading" };
    }
    if (pg === "jargon.html") {
      const t = el.closest(".term"), name = t ? t.querySelector("h3").firstChild.textContent.trim() : "";
      return { page: pg, label: name || "Jargon", group: "Jargon", q: name };
    }
    if (pg === "learn.html") {
      const sec = el.closest("main > section"), tab = sec ? sec.id : "reading";
      const groups = { reading: "Story", basics: "Lesson", principles: "First principles", failures: "Failure", game: "Decision", latest: "News", psychology: "Psychology", podcasts: "Podcast", saved: "Saved" };
      let label = groups[tab] || "Learn";
      const g = el.closest(".game");
      if (g) label = "Decision · " + [...g.querySelectorAll(".meta .tag")].map(t => t.textContent).join(" · ");
      else { const c = el.closest(".card"), h = c && c.querySelector("h3"); if (h) label = h.textContent.trim().slice(0, 100); }
      return { page: pg, label, group: groups[tab] || "Other", tab };
    }
    return { page: pg, label: (document.querySelector("h1") || {}).textContent || document.title, group: "Other" };
  }

  /* ---------- wrapping text in <mark> ---------- */
  function textNodesIn(range) {
    const root = range.commonAncestorContainer;
    if (root.nodeType === 3) return [root];
    const out = [];
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: n =>
      range.intersectsNode(n) && n.parentElement && !n.parentElement.closest(SKIP) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT });
    for (let n; (n = w.nextNode());) out.push(n);
    return out;
  }
  function wrapRange(range, id) {
    const sc = range.startContainer, so = range.startOffset, ec = range.endContainer, eo = range.endOffset;
    let wrapped = 0;
    for (const n of textNodesIn(range)) {
      const s = n === sc ? so : 0, e = n === ec ? eo : n.nodeValue.length;
      if (e <= s || !n.nodeValue.slice(s, e).trim()) continue;
      if (n.parentElement.closest(`mark.hl[data-id="${id}"]`)) continue;
      const r = document.createRange(); r.setStart(n, s); r.setEnd(n, e);
      const m = document.createElement("mark"); m.className = "hl"; m.dataset.id = id;
      r.surroundContents(m); wrapped++;
    }
    return wrapped;
  }
  function unwrap(id) {
    document.querySelectorAll(`mark.hl[data-id="${id}"]`).forEach(m => {
      const p = m.parentNode; while (m.firstChild) p.insertBefore(m.firstChild, m); p.removeChild(m); p.normalize();
    });
  }

  /* ---------- re-applying saved highlights after the page redraws ---------- */
  function buildMap(root) {
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: n =>
      n.parentElement && !n.parentElement.closest(SKIP) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT });
    let str = ""; const nodes = [], offs = [];   // same joining rule as Range.toString(): text nodes are simply concatenated
    for (let n; (n = w.nextNode());) {
      const v = n.nodeValue;
      for (let i = 0; i < v.length; i++) {
        if (/\s/.test(v[i])) { if (!str || str[str.length - 1] === " ") continue; str += " "; } else str += v[i];
        nodes.push(n); offs.push(i);
      }
    }
    return { str, nodes, offs };
  }
  function applyOne(root, h) {
    const needle = norm(h.text); if (!needle) return;
    for (let guard = 0; guard < 6; guard++) {
      const m = buildMap(root); let from = 0, did = false;
      for (;;) {
        const i = m.str.indexOf(needle, from); if (i < 0) break;
        const j = i + needle.length - 1;
        if (m.nodes[i].parentElement.closest(`mark.hl[data-id="${h.id}"]`)) { from = j + 1; continue; }
        const r = document.createRange(); r.setStart(m.nodes[i], m.offs[i]); r.setEnd(m.nodes[j], m.offs[j] + 1);
        wrapRange(r, h.id); did = true; break;
      }
      if (!did) break;
    }
  }
  let busy = false, timer = 0;
  const mo = new MutationObserver(() => { if (!busy) { clearTimeout(timer); timer = setTimeout(applyAll, 90); } });
  const observe = () => mo.observe(document.body, { childList: true, subtree: true });
  function applyAll() {
    const hs = load().filter(h => h.page === page());
    if (!hs.length) return;
    busy = true; mo.disconnect();
    try { document.querySelectorAll(ROOTS).forEach(root => hs.forEach(h => applyOne(root, h))); } catch (e) { /* never break the page */ }
    mo.takeRecords(); busy = false; observe();
  }

  /* ---------- the little toolbar ---------- */
  const bar = document.createElement("div");
  bar.id = "hl-bar"; bar.hidden = true;
  bar.innerHTML = '<button type="button" data-a="add">Highlight</button><button type="button" data-a="remove" hidden>Remove</button><a href="notes.html">Notes</a>';
  document.body.appendChild(bar);
  const toastEl = document.createElement("div"); toastEl.id = "hl-toast"; toastEl.hidden = true; document.body.appendChild(toastEl);
  let mode = "", curId = "", pending = null, tt = 0, pressAt = 0, lastAct = 0;   // pending = what you selected, kept even if the page changes

  const hostFor = node => { const el = node && (node.nodeType === 1 ? node : node.parentElement); return el && el.closest("dialog#reader") ? document.getElementById("reader") : document.body; };
  function show(rect, m, id, node) {
    mode = m; curId = id || "";
    bar.querySelector("[data-a=add]").hidden = m !== "add";
    bar.querySelector("[data-a=remove]").hidden = m !== "remove";
    const host = hostFor(node);
    if (bar.parentNode !== host) host.appendChild(bar);
    bar.hidden = false;
    const w = bar.offsetWidth || 200, h = bar.offsetHeight || 44;
    let top = coarse ? rect.bottom + 14 : rect.top - h - 10;
    if (top < 8) top = rect.bottom + 12;
    if (top + h > innerHeight - 8) top = Math.max(8, innerHeight - h - 8);
    const left = Math.max(8, Math.min(rect.left + rect.width / 2 - w / 2, innerWidth - w - 8));
    bar.style.top = top + "px"; bar.style.left = left + "px";
  }
  const hide = () => { bar.hidden = true; mode = ""; };
  function toast(msg, node) {
    const host = hostFor(node);
    if (toastEl.parentNode !== host) host.appendChild(toastEl);
    toastEl.innerHTML = msg + (/^Saved/.test(msg) ? ' <a href="notes.html">View notes</a>' : "");
    toastEl.hidden = false; clearTimeout(tt); tt = setTimeout(() => { toastEl.hidden = true; }, 2600);
  }

  function update() {
    const sel = getSelection();
    if (!sel || sel.isCollapsed || !sel.rangeCount) { if (mode === "add" && Date.now() - pressAt > 900) hide(); return; }   // a tap on the bar can clear the selection: keep the bar
    const r = sel.getRangeAt(0);
    if (!scoped(r.startContainer) || !scoped(r.endContainer) || norm(r.toString()).length < 3) { if (mode === "add") hide(); return; }
    const rect = r.getBoundingClientRect(); if (!rect.width && !rect.height) return;
    const node = r.commonAncestorContainer;
    pending = { range: r.cloneRange(), text: norm(r.toString()).slice(0, 1500), ctx: context(node), node };
    show(rect, "add", null, node);
  }
  let st = 0;
  document.addEventListener("selectionchange", () => { clearTimeout(st); st = setTimeout(update, coarse ? 250 : 120); });
  let raf = 0;
  addEventListener("scroll", () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(() => { if (mode === "add") update(); else if (mode) hide(); }); }, true);
  /* Phones: act the moment the button is touched, before the phone clears the selection. Mouse: act on click. */
  function act(b) {
    if (!b || Date.now() - lastAct < 700) return;
    lastAct = Date.now();
    if (b.dataset.a === "add" && pending) addHighlight(pending);
    if (b.dataset.a === "remove") removeHighlight(curId);
  }
  bar.addEventListener("pointerdown", e => { pressAt = Date.now(); const b = e.target.closest("button"); if (!b) return; e.preventDefault(); if (e.pointerType && e.pointerType !== "mouse") act(b); });
  bar.addEventListener("touchstart", e => { pressAt = Date.now(); if (e.target.closest("button")) e.preventDefault(); }, { passive: false });
  bar.addEventListener("mousedown", e => e.preventDefault());   // keeps the selection while you click

  function addHighlight(p) {
    const text = p.text; if (!text || text.length < 3) return;
    const all = load();
    let h = all.find(x => x.page === page() && x.text === text);
    if (!h) {
      h = Object.assign({ id: "h" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), text }, p.ctx, { t: Date.now(), note: "" });
      all.push(h); save(all);
    }
    const ok = load().some(x => x.id === h.id);            // read it back: only say "saved" if it really is
    let wrapped = 0;
    try { wrapped = wrapRange(p.range, h.id); } catch (e) { /* the page changed under the selection */ }
    if (!wrapped) applyAll();                              // find the text again and mark it
    const s = getSelection(); if (s) s.removeAllRanges();
    pending = null; hide();
    toast(ok ? "Saved to Notes" : "Couldn't save. Your browser's storage may be full or blocked.", p.node);
  }
  function removeHighlight(id) {
    if (!id) return;
    save(load().filter(h => h.id !== id)); unwrap(id); hide(); toast("Removed from Notes", bar);
  }
  bar.addEventListener("click", e => { const b = e.target.closest("button"); if (b) act(b); });
  document.addEventListener("click", e => {
    if (e.target.closest("#hl-bar")) return;
    const m = e.target.closest && e.target.closest("mark.hl"), sel = getSelection();
    if (m && (!sel || sel.isCollapsed)) { show(m.getBoundingClientRect(), "remove", m.dataset.id, m); return; }
    if (mode === "remove") hide();
  });

  applyAll(); observe();
  window.addEventListener("storage", e => { if (e.key === KEY) applyAll(); });
})();
