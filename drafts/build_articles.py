"""Combine article JSON drafts into articles.js and report word counts / problems."""
import json, pathlib, sys

SRC = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
ORDER = ["jio", "netflix", "parleg", "maggi", "zerodha", "amul", "boat",
         "dunzo", "byjus", "ccd", "kingfisher", "jetairways"]
COMPANY = {"jio": "Jio", "netflix": "Netflix India", "parleg": "Parle-G", "maggi": "Maggi",
           "zerodha": "Zerodha", "amul": "Amul", "boat": "boAt", "dunzo": "Dunzo",
           "byjus": "Byju's", "ccd": "Café Coffee Day", "kingfisher": "Kingfisher Airlines",
           "jetairways": "Jet Airways"}

arts = []
extra = sorted(p.stem for p in SRC.glob("*.json") if p.stem not in ORDER)  # auto-written stories
for id_ in ORDER + extra:
    f = SRC / f"{id_}.json"
    if not f.exists():
        print(f"MISSING {id_}")
        continue
    a = json.loads(f.read_text())
    if not isinstance(a, dict) or "sections" not in a or "title" not in a:   # not a story (e.g. durations.json)
        continue
    a["company"] = a.get("company") or COMPANY.get(id_) or a["title"].split(":")[0]
    body = " ".join(p for s in a["sections"] for p in s["paragraphs"])
    words = len(body.split())
    probs = []
    for k in ["title", "industry", "summary", "sections", "lessons", "tryThis", "sources", "decision"]:
        if not a.get(k):
            probs.append(f"no {k}")
    d = a.get("decision") or {}
    if len(d.get("choices", [])) != 3 or d.get("actual") not in (0, 1, 2):
        probs.append("bad decision")
    if a["kind"] == "failure" and not a.get("status"):
        probs.append("no status")
    print(f"{id_:11} {a['kind']:8} {words:5} words  ~{round(words/220)} min  sources={len(a.get('sources', []))}  {' '.join(probs)}")
    arts.append(a)

def words(a):
    t = " ".join(p for s_ in a["sections"] for p in s_["paragraphs"])
    return len(t.split())
catalog = [{"id": a["id"], "kind": a["kind"], "status": a.get("status", ""), "title": a["title"], "industry": a["industry"],
            "summary": a["summary"], "mins": max(2, round(words(a) / 220)), "brief": bool(a.get("brief")), "topics": a.get("topics", [])}
           for a in arts]
OUT.with_name("catalog.js").write_text("/* Light list of all stories (for the home page and lists). Built by drafts/build_articles.py */\nwindow.CATALOG = "
                                       + json.dumps(catalog, ensure_ascii=False, separators=(",", ":")).replace("},{", "},\n{") + ";\n")
OUT.write_text("/* Generated from researched drafts. Each article lists its sources. */\nwindow.ARTICLES = "
               + json.dumps(arts, ensure_ascii=False, indent=1) + ";\n")
print(f"wrote {len(arts)} articles to {OUT}")
