"""Build the shareable story pages, the RSS feeds and the sitemap.

Usage (from the repo root): python3 drafts/build_story_pages.py
Reads drafts/*.json (stories only, not the daily briefs) and writes:
  story/<id>.html        one clean page per story: preview card for WhatsApp/LinkedIn, full text, link into the app
  feed.xml               the latest stories (full text) for partners who republish with credit
  feed-failures.xml      the latest failure stories only
  sitemap.xml            home pages and every story page
Dates come from drafts/story_dates.json (a story gets its date the first time it is seen).
"""
import json, pathlib, subprocess, html, datetime, re, email.utils

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://navneetges-wq.github.io/bizin/"
DATES = ROOT / "drafts" / "story_dates.json"
OUT = ROOT / "story"
OUT.mkdir(exist_ok=True)
esc = lambda s: html.escape(str(s or ""), quote=True)

stories = []
for f in sorted((ROOT / "drafts").glob("*.json")):
    try:
        a = json.loads(f.read_text())
    except Exception:
        continue
    if isinstance(a, dict) and a.get("sections") and a.get("title") and not a.get("brief"):
        a["_file"] = f
        stories.append(a)

dates = json.loads(DATES.read_text()) if DATES.exists() else {}
today = datetime.date.today().isoformat()
for a in stories:
    if a["id"] in dates:
        continue
    d = ""
    try:   # the day the draft was first committed, when git history is available
        out = subprocess.run(["git", "log", "--diff-filter=A", "--format=%as", "--", str(a["_file"].relative_to(ROOT))],
                             cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.split()
        d = out[-1] if out else ""
    except Exception:
        pass
    dates[a["id"]] = d or today
DATES.write_text(json.dumps(dict(sorted(dates.items())), indent=1) + "\n")

def words(a): return len(" ".join(p for s in a["sections"] for p in s["paragraphs"]).split())
def mins(a): return max(2, round(words(a) / 220))
def body_html(a):
    h = []
    for s in a["sections"]:
        h.append(f"<h2>{esc(s['heading'])}</h2>" + "".join(f"<p>{esc(p)}</p>" for p in s["paragraphs"]))
    if a.get("lessons"):
        h.append("<h2>Lessons</h2><ul>" + "".join(f"<li>{esc(x)}</li>" for x in a["lessons"]) + "</ul>")
    return "".join(h)

STYLE = """
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;background:#0b0a09;color:#f2eee6;font:17px/1.7 Georgia,'Times New Roman',serif}
header{display:flex;align-items:center;gap:10px;padding:14px 20px;border-bottom:1px solid rgba(255,255,255,.1);font:600 16px system-ui,sans-serif}
header a{color:inherit;text-decoration:none;display:flex;align-items:center;gap:10px}header img{width:32px;height:32px;border-radius:9px}
main{max-width:680px;margin:0 auto;padding:28px 20px 70px}
.eyebrow{font:600 12px system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#d8b878}
h1{font-size:clamp(28px,6vw,40px);line-height:1.15;margin:10px 0 12px;letter-spacing:-.01em}
h2{font-size:23px;margin:34px 0 6px}.lede{font-size:19px;color:#cfc9bd}
.cta{display:inline-block;margin:14px 0;padding:13px 20px;border-radius:14px;background:#d8b878;color:#0b0a09;text-decoration:none;font:600 15px system-ui,sans-serif}
.nums{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:22px 0}
.nums div{border:1px solid rgba(255,255,255,.12);border-radius:14px;padding:12px 14px}.nums b{display:block;font-size:19px}
.nums span{font:12.5px system-ui,sans-serif;color:#a8a296}
.game{border:1px solid rgba(216,184,120,.4);border-radius:16px;padding:16px 18px;margin:34px 0 10px;background:rgba(216,184,120,.06)}
.game h3{margin:0 0 6px;font:600 13px system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#d8b878}
.game ol{margin:8px 0 12px;padding-left:20px}
.src{font:14px system-ui,sans-serif;color:#a8a296}.src a{color:#d8b878}
.end{margin-top:40px;padding-top:20px;border-top:1px solid rgba(255,255,255,.1);font:14px system-ui,sans-serif;color:#a8a296}
.end a{color:#d8b878}
"""

def page(a):
    url = f"{BASE}story/{a['id']}.html"
    desc = a["summary"]
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "description": desc,
          "datePublished": dates[a["id"]], "mainEntityOfPage": url, "image": BASE + "icons/og.png",
          "publisher": {"@type": "Organization", "name": "BizIn", "logo": {"@type": "ImageObject", "url": BASE + "icons/logo-256.png"}}}
    nums = "".join(f"<div><b>{esc(n['value'])}</b><span>{esc(n['label'])}</span></div>" for n in a.get("keyNumbers", []))
    d = a.get("decision") or {}
    game = ""
    if d.get("choices"):
        game = ('<div class="game"><h3>What would you do?</h3><p>' + esc(d.get("situation")) + '</p><ol>' +
                "".join(f"<li>{esc(c)}</li>" for c in d["choices"]) +
                '</ol><a class="cta app" href="../learn.html?read=' + esc(a["id"]) + '&src=story-page">See what really happened in BizIn</a></div>')
    srcs = "".join(f'<li><a href="{esc(s.get("url"))}" rel="noopener nofollow">{esc(s.get("title"))}</a></li>' for s in a.get("sources", []))
    ai = '<p class="src">AI-researched: written by a program from the sources listed below, with automatic number checks. Not reviewed by a person.</p>' if a.get("auto") else ""
    tag = f'{esc(a.get("industry"))} · {mins(a)} min read' + (f' · {esc(a.get("status"))}' if a.get("status") else "")
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(a['title'])} | BizIn</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article"><meta property="og:site_name" content="BizIn">
<meta property="og:title" content="{esc(a['title'])}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}icons/og.png">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{BASE}icons/og.png">
<link rel="icon" type="image/png" sizes="32x32" href="../icons/favicon-32.png">
<link rel="alternate" type="application/rss+xml" title="BizIn stories" href="../feed.xml">
<meta name="theme-color" content="#0b0a09">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{STYLE}</style></head>
<body>
<header><a href="../index.html"><img src="../icons/logo-96.png" alt="">BizIn</a></header>
<main><article>
<div class="eyebrow">{tag}</div>
<h1>{esc(a['title'])}</h1>
<p class="lede">{esc(desc)}</p>
{ai}<a class="cta app" href="../learn.html?read={esc(a['id'])}&amp;src=story-page">Open in the BizIn app</a>
<div class="nums">{nums}</div>
{body_html(a)}
{game}
<h2>Sources</h2><ul class="src">{srcs}</ul>
<div class="end"><p>This story comes from <a href="../index.html">BizIn</a>, a free daily business-learning app for Indian founders.
Want to republish it? Free, with credit to BizIn and a link back to this page; keep the text as written.
Stories are also available as an <a href="../feed.xml">RSS feed</a>.</p>
<a class="cta app" href="../index.html?src=story-page">Get BizIn, free</a></div>
</article></main>
<script>
(function () {{   // pass the source tag on (for example ?src=ecell-newsletter) so installs can be traced to where the link was shared
  var s = (new URLSearchParams(location.search).get("src") || "").toLowerCase().replace(/[^a-z0-9_-]/g, "").slice(0, 30);
  if (!s) return;
  document.querySelectorAll("a.app").forEach(function (a) {{ a.href = a.href.replace(/([?&])src=[^&]*/, "$1src=" + s); if (a.href.indexOf("src=") < 0) a.href += (a.href.indexOf("?") < 0 ? "?" : "&") + "src=" + s; }});
}})();
</script>
</body></html>
"""

for a in stories:
    (OUT / f"{a['id']}.html").write_text(page(a))

def rfc822(d):
    return email.utils.format_datetime(datetime.datetime.fromisoformat(d + "T06:30:00+05:30"))

def feed(items, title, path, selfname):
    items = sorted(items, key=lambda a: (dates[a["id"]], a["id"]), reverse=True)[:20]
    now = rfc822(dates[items[0]["id"]]) if items else rfc822(today)          # newest item, so two builds of the same stories match
    x = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom"><channel>',
         f"<title>{esc(title)}</title><link>{BASE}</link><description>Free business stories for Indian founders. Republish with credit to BizIn and a link back to the original page.</description>",
         f'<language>en-in</language><lastBuildDate>{now}</lastBuildDate><atom:link href="{BASE}{selfname}" rel="self" type="application/rss+xml"/>']
    for a in items:
        url = f"{BASE}story/{a['id']}.html"
        ai = ' This story is AI-researched and was not reviewed by a person.' if a.get('auto') else ''
        foot = f'<p><em>Originally published on <a href="{url}">BizIn</a>. Republished with credit; please keep the link back.{ai}</em></p>'
        full = f"<p>{esc(a['summary'])}</p>" + body_html(a) + foot
        cats = "".join(f"<category>{esc(c)}</category>" for c in [a.get("industry")] + list(a.get("topics", [])) if c)
        x.append(f"<item><title>{esc(a['title'])}</title><link>{url}</link><guid isPermaLink=\"true\">{url}</guid>"
                 f"<pubDate>{rfc822(dates[a['id']])}</pubDate><description>{esc(a['summary'])}</description>{cats}"
                 f"<content:encoded><![CDATA[{full}]]></content:encoded></item>")
    x.append("</channel></rss>\n")
    (ROOT / path).write_text("\n".join(x))

feed(stories, "BizIn: stories", "feed.xml", "feed.xml")
feed([a for a in stories if a.get("kind") == "failure"], "BizIn: failure stories", "feed-failures.xml", "feed-failures.xml")

urls = [BASE, BASE + "learn.html", BASE + "jargon.html", BASE + "reports.html", BASE + "about.html"] + [f"{BASE}story/{a['id']}.html" for a in stories]
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'] + [f"<url><loc>{u}</loc></url>" for u in urls] + ["</urlset>\n"]
(ROOT / "sitemap.xml").write_text("\n".join(sm))
print(f"{len(stories)} story pages, 2 feeds, sitemap with {len(urls)} urls")
