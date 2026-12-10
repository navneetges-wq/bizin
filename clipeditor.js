/* BizIn clip editor: pick one or more parts of a YouTube video.
   Used by approve.html (admin) and myclips.html (everyone).
   ClipEditor.mount(el, { id, parts: [{s, e}], dur? }) -> { parts(), total() } */
(function () {
  const css = `
.ce .vid { position:relative; aspect-ratio:16/9; background:#000; border-radius:12px; overflow:hidden; }
.ce .vid iframe, .ce .vid img { position:absolute; inset:0; width:100%; height:100%; border:0; object-fit:cover; }
.ce .vid .cover { position:absolute; inset:0; background:none; border:0; color:#fff; font-size:15px; cursor:pointer; }
.ce .vid .cover span { background:rgba(0,0,0,.7); padding:8px 14px; border-radius:99px; }
.ce .tlhead { font-size:12px; color:#9a968e; margin:14px 0 6px; }
.ce .bar { position:relative; height:44px; background:#121212; border:1px solid #2b2b2b; border-radius:8px; touch-action:none; user-select:none; }
.ce .seg { position:absolute; top:6px; bottom:6px; background:rgba(240,160,75,.28); border:2px solid #f0a04b; border-radius:6px; }
.ce .seg.sel { background:rgba(240,160,75,.55); }
.ce .seg i { position:absolute; top:-2px; bottom:-2px; width:22px; cursor:ew-resize; }
.ce .seg i::after { content:""; position:absolute; top:8px; bottom:8px; left:9px; width:4px; border-radius:2px; background:#f0a04b; }
.ce .seg i.l { left:-12px; } .ce .seg i.r { right:-12px; }
.ce .seg b { position:absolute; left:50%; top:50%; transform:translate(-50%,-50%); font-size:11px; color:#fff; pointer-events:none; }
.ce .ph { position:absolute; top:0; bottom:0; width:2px; background:#fff; pointer-events:none; display:none; }
.ce .ticks { display:flex; justify-content:space-between; font-size:11px; color:#666; margin-top:3px; font-variant-numeric:tabular-nums; }
.ce .parts { margin-top:10px; display:grid; gap:6px; }
.ce .part { display:flex; align-items:center; gap:10px; background:#121212; border:2px solid transparent; border-radius:10px; padding:8px 10px; cursor:pointer; }
.ce .part.sel { border-color:#f0a04b; }
.ce .pnum { width:22px; height:22px; border-radius:50%; background:#333; color:#f4f1ea; font-size:12px; font-weight:700; display:grid; place-items:center; flex:none; }
.ce .part.sel .pnum { background:#f0a04b; color:#111; }
.ce .range { font-size:16px; font-weight:700; font-variant-numeric:tabular-nums; color:#f4f1ea; }
.ce .range span { color:#9a968e; font-weight:500; margin:0 5px; }
.ce .plen { margin-left:auto; color:#9a968e; font-size:12.5px; }
.ce .ib { width:32px; height:32px; border-radius:8px; border:0; background:#2b2b2b; color:#f4f1ea; font-size:14px; cursor:pointer; flex:none; }
.ce .marks { display:grid; grid-template-columns:1fr 1fr 1fr; gap:6px; margin-top:10px; }
.ce .marks button { padding:10px 4px; border-radius:9px; border:0; background:#3a2c1a; color:#f0a04b; font-size:13.5px; font-weight:600; cursor:pointer; }
.ce .guide { margin-top:12px; background:#121212; border:1px solid #2b2b2b; border-radius:10px; padding:10px 12px; font-size:13px; color:#cfcac0; }
.ce .guide b { color:#f4f1ea; } .ce .guide ol { margin:6px 0 0; padding-left:18px; } .ce .guide li { margin:2px 0; }
.ce .marks2 { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:10px; }
.ce .marks2 .big { padding:13px 6px; border-radius:10px; border:0; background:#f0a04b; color:#14110a; font-size:15px; font-weight:700; cursor:pointer; }
.ce .marks { grid-template-columns:1fr 1fr !important; }
.ce .marks .ghost { background:none; border:1px dashed #555; color:#cfcac0; }
.ce .hint2 { font-size:12px; color:#9a968e; margin-top:6px; }
.ce .total { font-size:13px; color:#9a968e; margin-top:8px; } .ce .total b { color:#f4f1ea; }
.ce-toast { position:fixed; left:50%; bottom:90px; transform:translateX(-50%); background:#fff; color:#111; padding:9px 16px; border-radius:99px; font:14px system-ui,sans-serif; opacity:0; transition:opacity .2s; pointer-events:none; z-index:99; }
.ce-toast.on { opacity:1; }`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const mmss = s => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = String(s % 60).padStart(2, "0"); return h ? `${h}:${String(m).padStart(2, "0")}:${x}` : `${m}:${x}`; };
  const len = s => s >= 60 ? `${Math.floor(s / 60)}m ${s % 60}s` : `${s}s`;
  let toastEl;
  const toast = m => { if (!toastEl) { toastEl = document.createElement("div"); toastEl.className = "ce-toast"; document.body.appendChild(toastEl); }
    toastEl.textContent = m; toastEl.classList.add("on"); clearTimeout(toast.t); toast.t = setTimeout(() => toastEl.classList.remove("on"), 1900); };
  const editors = [];

  function mount(root, opt) {
    const id = opt.id, p = (opt.parts && opt.parts.length ? opt.parts : [{ s: 0, e: 60 }]).map(x => ({ s: x.s, e: x.e }));
    let sel = 0, win = null, curT = null;
    root.classList.add("ce");
    root.innerHTML = `<div class="vid"><img src="https://i.ytimg.com/vi/${esc(id)}/hqdefault.jpg" alt=""><button class="cover" type="button"><span>▶ Play the video</span></button></div>
      <div class="guide"><b>How to clip</b><ol><li>Tap play and watch.</li><li>Pause where your clip should begin, then tap <b>Set start</b>.</li><li>Pause where it should end, then tap <b>Set end</b>.</li></ol></div>
      <div class="marks2"><button type="button" class="big" data-mk="s">Set start</button><button type="button" class="big" data-mk="e">Set end</button></div>
      <div class="tlhead">Your clip is the orange part. Drag its edges to fine-tune.</div>
      <div class="bar"><div class="ph"></div></div><div class="ticks"></div>
      <div class="parts"></div>
      <div class="marks"><button type="button" data-playsel>Play my clip</button><button type="button" class="ghost" data-add>Add another part</button></div>
      <div class="total"></div>`;
    const vid = root.querySelector(".vid"), bar = root.querySelector(".bar");
    const ed = { root, frame: null, setT(t) { curT = t; const w = win; if (!w) return; const ph = root.querySelector(".ph"); ph.style.display = t >= w.a && t <= w.b ? "block" : "none"; ph.style.left = ((t - w.a) / (w.b - w.a)) * 100 + "%"; } };
    editors.push(ed);

    const windowOf = () => { const lo = Math.min(...p.map(x => x.s)), hi = Math.max(...p.map(x => x.e)), pad = Math.max(60, (hi - lo) * 0.5);
      return { a: Math.max(0, Math.floor((lo - pad) / 10) * 10), b: Math.ceil((hi + pad) / 10) * 10 }; };
    function play(from, upto) {
      vid.innerHTML = `<iframe allow="autoplay; encrypted-media" allowfullscreen src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?start=${Math.floor(from)}${upto ? "&end=" + Math.ceil(upto) : ""}&autoplay=1&playsinline=1&rel=0&enablejsapi=1&origin=${encodeURIComponent(location.origin)}"></iframe>`;
      const f = ed.frame = vid.querySelector("iframe");
      f.onload = () => { try { f.contentWindow.postMessage(JSON.stringify({ event: "listening", id: 1 }), "*"); } catch (e) {} };
    }
    function paint() {
      const w = win || (win = windowOf()), pct = t => ((t - w.a) / (w.b - w.a)) * 100;
      sel = Math.min(sel, p.length - 1);
      bar.querySelectorAll(".seg").forEach(n => n.remove());
      p.forEach((x, k) => { const d = document.createElement("div"); d.className = "seg" + (k === sel ? " sel" : ""); d.dataset.k = k;
        d.style.left = pct(x.s) + "%"; d.style.width = (pct(x.e) - pct(x.s)) + "%";
        d.innerHTML = `<i class="l" data-h="s"></i><b>${p.length > 1 ? k + 1 : ""}</b><i class="r" data-h="e"></i>`; bar.appendChild(d); });
      root.querySelector(".ticks").innerHTML = [0, 1, 2, 3, 4].map(n => `<span>${mmss(w.a + (w.b - w.a) * n / 4)}</span>`).join("");
      root.querySelector(".parts").innerHTML = p.map((x, k) => `<div class="part${k === sel ? " sel" : ""}" data-k="${k}">
        <div class="pnum">${k + 1}</div><div class="range" title="Part ${k + 1}">${mmss(x.s)}<span>→</span>${mmss(x.e)}</div><div class="plen">${len(Math.round(x.e - x.s))}</div>
        <button type="button" class="ib" data-pl aria-label="Play part">▶</button>${p.length > 1 ? `<button type="button" class="ib" data-rm aria-label="Remove part">✕</button>` : ""}</div>`).join("");
      const tot = p.reduce((n, x) => n + Math.round(x.e - x.s), 0);
      root.querySelector(".total").innerHTML = `${p.length > 1 ? `${p.length} parts, played back to back · ` : ""}Total <b>${len(tot)}</b>${tot > 180 ? " · long for a Short" : ""}`;
      root.querySelectorAll(".part").forEach(el => { const k = +el.dataset.k;
        el.onclick = () => { sel = k; paint(); };
        el.querySelector("[data-pl]").onclick = e => { e.stopPropagation(); sel = k; paint(); play(p[k].s, p[k].e); };
        const rm = el.querySelector("[data-rm]"); if (rm) rm.onclick = e => { e.stopPropagation(); p.splice(k, 1); win = null; paint(); }; });
      opt.onChange && opt.onChange();
    }
    function setEdge(k, h, t) { const x = p[k]; t = Math.max(0, Math.round(t));
      if (h === "s") x.s = Math.min(t, x.e - 3); else x.e = Math.max(t, x.s + 3);
      if (x.s < win.a || x.e > win.b) win = null; paint(); }
    bar.onpointerdown = ev => {
      const h = ev.target.dataset.h, seg = ev.target.closest(".seg");
      if (seg && !h) { sel = +seg.dataset.k; return paint(); } if (!h || !seg) return;
      const k = sel = +seg.dataset.k, w = win, r = bar.getBoundingClientRect(); bar.setPointerCapture(ev.pointerId);
      bar.onpointermove = e => { const t = w.a + (Math.min(Math.max(e.clientX - r.left, 0), r.width) / r.width) * (w.b - w.a), x = p[k];
        if (h === "s") x.s = Math.min(Math.round(t), x.e - 3); else x.e = Math.max(Math.round(t), x.s + 3); paint(); };
      bar.onpointerup = () => { bar.onpointermove = bar.onpointerup = null; const x = p[k]; play(h === "s" ? x.s : Math.max(x.s, x.e - 4), x.e); };
    };
    root.querySelector(".cover").onclick = () => play(p[0].s, 0);
    root.querySelectorAll("[data-mk]").forEach(b => b.onclick = () => {
      if (curT == null) return toast("Tap play on the video first, then pause at your moment");
      setEdge(sel, b.dataset.mk, curT); toast((b.dataset.mk === "s" ? "Start" : "End") + " set to " + mmss(curT)); });
    root.querySelector("[data-playsel]").onclick = () => play(p[sel].s, p[sel].e);
    root.querySelector("[data-add]").onclick = () => {
      const from = curT != null ? Math.round(curT) : Math.max(...p.map(x => x.e)) + 30;
      p.push({ s: from, e: from + 30 }); p.sort((a, b) => a.s - b.s); sel = p.findIndex(x => x.s === from); win = null; paint();
      toast("Part " + (sel + 1) + " starts at " + mmss(from) + ". Now pause where it ends and tap Set end."); };
    paint();
    return { parts: () => p.map(x => ({ s: Math.round(x.s), e: Math.round(x.e) })).sort((a, b) => a.s - b.s),
             total: () => p.reduce((n, x) => n + Math.round(x.e - x.s), 0), play };
  }

  addEventListener("message", e => {
    if (!/youtube/.test(e.origin)) return;
    try { const d = typeof e.data === "string" ? JSON.parse(e.data) : e.data, t = d && d.info && d.info.currentTime; if (t == null) return;
      const ed = editors.find(x => x.frame && x.frame.contentWindow === e.source); if (ed) ed.setT(t); } catch (_) {}
  });

  /* helpers shared by the pages */
  function ytId(s) {
    s = String(s || "").trim();
    const m = s.match(/(?:youtu\.be\/|v=|\/shorts\/|\/embed\/|\/live\/)([\w-]{11})/) || s.match(/^([\w-]{11})$/);
    return m ? m[1] : null;
  }
  function ytStart(s) { const m = String(s || "").match(/[?&]t=(\d+)/); return m ? +m[1] : 0; }
  async function ytInfo(id) {
    try { const r = await fetch("https://www.youtube.com/oembed?format=json&url=" + encodeURIComponent("https://www.youtube.com/watch?v=" + id));
      if (r.ok) { const j = await r.json(); return { title: j.title || "", show: j.author_name || "" }; } } catch (e) {}
    return { title: "", show: "" };
  }
  window.ClipEditor = { mount, ytId, ytStart, ytInfo, toast, mmss, len, esc };
})();
