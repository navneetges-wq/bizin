/* BizIn backup and restore: everything BizIn keeps on this phone (clips, saves, notes, highlights,
   streak, taste) goes into one small file you can keep, and can be put back on any phone.
   The admin GitHub token is never included. */
(function () {
  const SKIP = /ghtoken|^OneSignal|^onesignal|^os_|^_/i;

  function collect() {
    const data = {};
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (!k || SKIP.test(k)) continue;
      data[k] = localStorage.getItem(k);
    }
    return data;
  }
  function count(data) {
    const n = k => { try { const v = JSON.parse(data[k] || "null"); return Array.isArray(v) ? v.length : v && typeof v === "object" ? Object.keys(v).length : 0; } catch (e) { return 0; } };
    return { clips: n("bizin.myclips"), shorts: n("bizin.shorts.saved"), podcasts: n("bizin.watch.saved") };
  }

  async function backup() {
    const data = collect(), c = count(data);
    const file = JSON.stringify({ app: "BizIn", kind: "backup", version: 1, made: new Date().toISOString(), data }, null, 1);
    const name = "bizin-backup-" + new Date().toISOString().slice(0, 10) + ".json";
    const blob = new Blob([file], { type: "application/json" });
    try {                                                      // phones: the share sheet lets you save to Files, Drive or WhatsApp yourself
      const f = new File([blob], name, { type: "application/json" });
      if (navigator.canShare && navigator.canShare({ files: [f] }) && /Mobi|iPhone|Android/i.test(navigator.userAgent)) {
        await navigator.share({ files: [f], title: "BizIn backup" }); return c;
      }
    } catch (e) { if (e && e.name === "AbortError") return null; }
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    return c;
  }

  function restore() {
    return new Promise(resolve => {
      const inp = document.createElement("input"); inp.type = "file"; inp.accept = ".json,application/json";
      inp.onchange = () => {
        const f = inp.files && inp.files[0]; if (!f) return resolve(null);
        const r = new FileReader();
        r.onload = () => {
          let j; try { j = JSON.parse(r.result); } catch (e) { alert("That file isn't a BizIn backup."); return resolve(null); }
          if (!j || j.app !== "BizIn" || !j.data || typeof j.data !== "object") { alert("That file isn't a BizIn backup."); return resolve(null); }
          const c = count(j.data);
          if (!confirm(`Restore this backup from ${String(j.made || "").slice(0, 10)}?\n\n${c.clips} clips, ${c.shorts} saved Shorts, ${c.podcasts} saved podcasts, plus notes, highlights and streak.\n\nIt replaces what BizIn has on this phone now.`)) return resolve(null);
          Object.entries(j.data).forEach(([k, v]) => { if (!SKIP.test(k) && typeof v === "string") { try { localStorage.setItem(k, v); } catch (e) {} } });
          resolve(c);
        };
        r.readAsText(f);
      };
      inp.click();
    });
  }
  window.BizInBackup = { backup, restore };
})();
