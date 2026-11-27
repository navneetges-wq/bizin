"""Build shutdowns.js for Proven from premortem's public data export.

Usage: python3 drafts/build_shutdowns.py <premortem repo path> shutdowns.js

Reads catalyst/shared/snapshot.json (premortem's bulk export) and, if present,
newer per-type files from the repo's `data` branch, which override the snapshot.
Only shut-down companies are kept, with premortem's one-line reason, causes and a source link.
"""
import json, pathlib, re, subprocess, sys

REPO = pathlib.Path(sys.argv[1]).expanduser()
OUT = pathlib.Path(sys.argv[2])
PREMORTEM_APP = "https://whotriedit-60093906253.development.catalystserverless.in/app/index.html"

# Proven article id -> (premortem business types, plain label for the reader)
MAP = {
    "dunzo": (["quick commerce", "online grocery"], "quick commerce and online grocery"),
    "byjus": (["school tutoring", "test prep"], "tutoring and test prep"),
    "ccd": (["café and coffee chain"], "café and coffee chains"),
    "netflix": (["streaming and OTT"], "streaming and OTT"),
    "parleg": (["snacks and packaged food"], "snacks and packaged food"),
    "maggi": (["snacks and packaged food"], "snacks and packaged food"),
    "zerodha": (["investing and trading"], "investing and trading apps"),
    "amul": (["dairy and plant-based brands"], "dairy brands"),
    "boat": (["gadgets and electronics brands"], "gadgets and electronics brands"),
    "jio": ([], ""), "kingfisher": ([], ""), "jetairways": ([], ""),
}
SKIP_NAMES = {"dunzo": ["dunzo"], "byjus": ["byju"], "ccd": ["coffee day", "ccd"]}
PER_ARTICLE = 8


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def load_companies():
    snap = json.loads((REPO / "catalyst/shared/snapshot.json").read_text())
    by_niche = {}
    for row in snap["companies"]:
        by_niche.setdefault(row["niche"], []).append(row["details"])
    # newer per-type files on the data branch override the snapshot
    for niche in {n for v in MAP.values() for n in v[0]}:
        try:
            raw = subprocess.run(["git", "-C", str(REPO), "show", f"origin/data:data/niches/{slug(niche)}.json"],
                                 capture_output=True, text=True, check=True).stdout
            data = json.loads(raw)
            rows = data.get("companies", data if isinstance(data, list) else [])
            if rows:
                by_niche[niche] = [r.get("details", r) for r in rows]
                print(f"  using data-branch file for {niche}")
        except subprocess.CalledProcessError:
            pass
    return snap.get("exported_at", ""), by_niche


def pick(rows, skip):
    seen, out = set(), []
    shut = [r for r in rows if r.get("status") == "shut down"]
    shut.sort(key=lambda r: (r.get("country") != "India", r.get("match") != "same idea",
                             not r.get("closed_year"), -(r.get("closed_year") or 0)))
    for r in shut:
        name = (r.get("name") or "").strip()
        key = name.lower()
        if not name or key in seen or any(s in key for s in skip):
            continue
        seen.add(key)
        causes = []
        for c in r.get("causes") or []:
            label = c.get("cause") if isinstance(c, dict) else c
            if label and label not in causes:
                causes.append(label)
        src = (r.get("sources") or [None])[0]
        out.append({
            "name": name,
            "country": r.get("country") or "",
            "founded": r.get("founded_year"),
            "closed": r.get("closed_year"),
            "money": r.get("money_raised") if r.get("money_raised") not in (None, "", "Not reported") else "",
            "line": r.get("one_line") or "",
            "causes": causes[:3],
            "source": src if isinstance(src, str) else "",
        })
        if len(out) >= PER_ARTICLE:
            break
    return out


exported, by_niche = load_companies()
result = {}
for aid, (niches, label) in MAP.items():
    rows = [r for n in niches for r in by_niche.get(n, [])]
    total = sum(1 for r in rows if r.get("status") == "shut down")
    result[aid] = {
        "label": label,
        "links": [{"niche": n, "url": f"{PREMORTEM_APP}#/results/{n.replace(' ', '%20')}"} for n in niches],
        "total": total,
        "companies": pick(rows, SKIP_NAMES.get(aid, [])),
    }
    print(f"{aid:11} {total:3} shut-downs, showing {len(result[aid]['companies'])}")

OUT.write_text("/* Shut-down companies from premortem's public data (" + exported[:10] +
               "). Regenerate with drafts/build_shutdowns.py */\nwindow.PREMORTEM = " +
               json.dumps({"app": PREMORTEM_APP, "exported": exported[:10], "byArticle": result},
                          ensure_ascii=False, indent=1) + ";\n")
print("wrote", OUT)
