"""Weekly AI story writer for BizIn.

Picks the next company from QUEUE that has no story yet, researches it with Tavily,
asks Gemini to write a long article that may ONLY use the fetched sources, then runs
automatic checks. The story is published (saved to drafts/ and built into articles.js)
only if every check passes; otherwise nothing is published and the reason is logged.

Needs env vars TAVILY_API_KEY and GEMINI_API_KEY (GitHub repo secrets).
Optional: GEMINI_MODEL (default gemini-3.5-flash, falls back to gemini-3.5-flash-lite).
Usage: python3 drafts/auto_story.py [--dry-run]
"""
import re, json, os, pathlib, re, subprocess, sys, urllib.request
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
LOG = HERE / "auto_log.md"
DRY = "--dry-run" in sys.argv
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""   # write this queue id now
BRIEF = "--brief" in sys.argv   # daily short brief (about 500 words, 3-4 sections) instead of the long weekly story

# (id, company, kind, status for failures, industry hint)
QUEUE = [
    ("physicswallah", "Physics Wallah", "case", None, "Education"),
    ("zepto", "Zepto", "case", None, "Quick commerce"),
    ("lenskart", "Lenskart", "case", None, "Eyewear retail"),
    ("meesho", "Meesho", "case", None, "E-commerce"),
    ("urbancompany", "Urban Company", "case", None, "Home services"),
    ("groww", "Groww", "case", None, "Investing app"),
    ("nykaa", "Nykaa", "case", None, "Beauty retail"),
    ("rapido", "Rapido", "case", None, "Ride-hailing"),
    ("paytm", "Paytm", "failure", "Crisis", "Payments"),
    ("blusmart", "BluSmart", "failure", "Shut down", "EV ride-hailing"),
    ("bira91", "Bira 91", "failure", "Crisis", "Beer"),
    ("gomechanic", "GoMechanic", "failure", "Crisis", "Car services"),
    ("haldirams", "Haldiram's", "case", None, "Snacks"),
    ("stayzilla", "Stayzilla", "failure", "Shut down", "Travel"),
    ("peppertap", "PepperTap", "failure", "Shut down", "Online grocery"),
    ("chaayos", "Chaayos", "case", None, "Cafés"),
    ("tinyowl", "TinyOwl", "failure", "Shut down", "Food delivery"),
    ("paperboat", "Paper Boat", "case", None, "Beverages"),
    ("hike", "Hike Messenger", "failure", "Shut down", "Messaging"),
    ("licious", "Licious", "case", None, "Meat delivery"),
    ("bharatpe", "BharatPe", "failure", "Crisis", "Fintech"),
    ("wowmomo", "Wow! Momo", "case", None, "Quick-service food"),
    ("doodhwala", "Doodhwala", "failure", "Shut down", "Milk delivery"),
    ("mamaearth", "Mamaearth", "case", None, "D2C personal care"),
    ("localbanya", "LocalBanya", "failure", "Shut down", "Online grocery"),
    ("bisleri", "Bisleri", "case", None, "Packaged water"),
]
TOPICS = ["Pricing", "Competition", "Growth", "Funding", "Debt", "Marketing", "Branding", "Operations",
          "Leadership", "Strategy", "Crisis", "Customers"]


def log(msg):
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    line = f"- {stamp}: {msg}"
    print(line)
    if not DRY:
        with LOG.open("a") as f:
            f.write(line + "\n")


def model_candidates():
    """Env override first, then flash models this key can actually call (newest first)."""
    import os, json, urllib.request
    out = [os.environ["GEMINI_MODEL"]] if os.environ.get("GEMINI_MODEL") else []
    try:
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                                     headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
        ms = json.loads(urllib.request.urlopen(req, timeout=60).read()).get("models", [])
        names = [m["name"].split("/")[-1] for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])]
        good = [n for n in names if "flash" in n and not re.search(r"image|tts|live|audio|thinking|exp|vision|robotics|computer|8b", n)]
        good.sort(key=lambda n: (("lite" not in n), ("preview" in n), [-int(x) for x in re.findall(r"\d+", n)]))  # free tier only covers the Flash-Lite model
        out += good[:3]
        print("Gemini models available:", good[:4])
    except Exception as e:
        print("could not list models:", e)
        out += ["gemini-2.5-flash", "gemini-2.0-flash"]
    out += ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
    return list(dict.fromkeys(out))


def post(url, body, headers):
    import time, urllib.error
    last = None
    for wait in (0, 20, 45):                                # the free Gemini tier often answers 503 at busy times
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
            with urllib.request.urlopen(req, timeout=150) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code not in (500, 502, 503, 504): raise
            last = e
        except (TimeoutError, urllib.error.URLError) as e:
            last = e
    raise last



# ---------- research ----------
def research(company, kind, brief=False):
    key = os.environ["TAVILY_API_KEY"]
    angle = "why it failed shut down" if kind == "failure" else "strategy growth decisions"
    queries = [f"{company} India company history founders", f"{company} revenue profit loss crore FY",
               f"{company} {angle}", f"{company} key decision analysis"]
    if brief:
        queries = [f"{company} India latest news business", f"{company} {angle}"]
    docs, seen = [], set()
    for q in queries:
        try:
            res = post("https://api.tavily.com/search",
                       {"query": q, "search_depth": "basic" if brief else "advanced", "max_results": 5, "include_raw_content": True},
                       {"Authorization": f"Bearer {key}"})
        except Exception as e:
            log(f"Tavily search failed for '{q}': {e}")
            continue
        for r in res.get("results", []):
            url = r.get("url", "")
            text = (r.get("raw_content") or r.get("content") or "").strip()
            if not url or re.search(r"/(topic|topics|tag|tags|page|category|author|search)/", url) or url in seen or len(text) < 400 or "wikipedia.org" in url and len(docs) > 8:
                continue
            seen.add(url)
            docs.append({"url": url, "title": r.get("title", url), "text": re.sub(r"\s+", " ", text)[:4500 if brief else 5000]})
    return docs[:7 if brief else 9]


# ---------- writing ----------
SCHEMA_HINT = """Return JSON with exactly these keys:
{"title": str (max 70 chars), "industry": str, "topics": [2-4 of %s],
 "summary": str (2 sentences), "keyNumbers": [{"label": str, "value": str}] (3-5, each copied from a source),
 "sections": [{"heading": str, "paragraphs": [str, ...]}] (5-7 sections),
 %s"lessons": [4-6 one-sentence lessons], "tryThis": [3-4 concrete actions for a small Indian business],
 "decision": {"year": str, "situation": str (second person), "choices": [3 options], "actual": 0|1|2, "what": str, "lesson": str},
 "sources": [list of source numbers you used, at least 4]}"""


def write(company, kind, status, docs, longer=False, brief=False):
    key = os.environ["GEMINI_API_KEY"]
    sources = "\n\n".join(f"[{i + 1}] {d['title']} ({d['url']})\n{d['text']}" for i, d in enumerate(docs))
    extra = '"warningSigns": [4-5 warning signs a small business owner could spot], ' if kind == "failure" else ""
    if brief:
        prompt = f"""You write short, careful business briefs for Indian founders and small-business owners.
Write a brief about {company}{' (a ' + status.lower() + ' story)' if status else ''}, focused on what happened recently and why it matters.

RULES
- Use ONLY facts found in the numbered sources below. Never add facts, numbers or dates from memory.
- If sources disagree, say so. If something isn't in the sources, leave it out.
- Plain English, short sentences, explain jargon. Use ₹ and lakh/crore where the source does.
- Write in your own words. No copied sentences. At most one direct quote under 15 words.
- Body length: {'600-750' if longer else '500-650'} words across 4 sections (MINIMUM 500 words: each section needs 3 full paragraphs of 3-4 sentences). Count before answering; too short will be rejected.
- No made-up people or anecdotes. Use "alleged" for allegations.

Return JSON with exactly these keys:
{{"title": str (max 70 chars), "industry": str, "topics": [2-3 of {TOPICS}],
 "summary": str (2 sentences), "keyNumbers": [{{"label": str, "value": str}}] (2-3, each copied from a source),
 "sections": [{{"heading": str, "paragraphs": [str, ...]}}] (3-4 sections),
 {extra}"lessons": [3-4 one-sentence lessons], "tryThis": [2-3 concrete actions for a small Indian business],
 "decision": {{"year": str, "situation": str (second person), "choices": [3 options], "actual": 0|1|2, "what": str, "lesson": str}},
 "sources": [list of source numbers you used, at least 3]}}

SOURCES
{sources}"""
    else:
      prompt = f"""You write careful, medium-length business case studies for Indian founders and small-business owners.
Write about {company}{' (a ' + status.lower() + ' story)' if status else ''}.

RULES
- Use ONLY facts found in the numbered sources below. Never add facts, numbers or dates from memory.
- If sources disagree, say so. If something isn't in the sources, leave it out.
- Plain English, short sentences, explain jargon. Use ₹ and lakh/crore where the source does.
- Write in your own words. No copied sentences. At most one direct quote under 15 words.
- Body length: {'1,300-1,600' if longer else '1,100-1,400'} words across the sections (MINIMUM 1,000).
- No made-up people or anecdotes. Use "alleged" for allegations.

{SCHEMA_HINT % (TOPICS, extra)}

SOURCES
{sources}"""
    models = model_candidates()
    last = None
    for m in dict.fromkeys(models):
        try:
            res = post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                       {"contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4, "maxOutputTokens": 6000 if brief else 16000}},
                       {"x-goog-api-key": key})
            text = res["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text), m
        except Exception as e:
            last = e
            log(f"Gemini {m} failed: {e}")
    raise RuntimeError(f"all models failed: {last}")


# ---------- checks ----------
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def norm_nums(s):
    return {n.replace(",", "") for n in NUM.findall(s)}


def check(a, docs, kind, company="", brief=False):
    problems = []
    need = ["title", "industry", "topics", "summary", "keyNumbers", "sections", "lessons", "tryThis", "decision", "sources"]
    problems += [f"missing {k}" for k in need if not a.get(k)]
    if problems:
        return problems, 0
    if kind == "failure" and not a.get("warningSigns"):
        problems.append("missing warningSigns")
    body = " ".join(p for s in a["sections"] for p in s.get("paragraphs", []))
    words = len(body.split())
    if words < (400 if brief else 850):
        problems.append(f"too short ({words} words)")
    if not (3 if brief else 5) <= len(a["sections"]) <= (5 if brief else 9):
        problems.append(f"{len(a['sections'])} sections")
    src = [i for i in a["sources"] if isinstance(i, int) and 1 <= i <= len(docs)]
    need_src = 3 if brief else 4
    if len(set(src)) < need_src:
        problems.append(f"fewer than {need_src} valid sources")
    mentions = sum(1 for d in docs if company.lower().split()[0] in d["text"].lower())
    if mentions < (2 if brief else 4):
        problems.append(f"company named in only {mentions} sources")
    d = a["decision"]
    if len(d.get("choices", [])) != 3 or d.get("actual") not in (0, 1, 2):
        problems.append("bad decision")
    # every number must appear in the fetched source text (ignores small numbers like 1-31 and years list order)
    pool = norm_nums(" ".join(x["text"] for x in docs))
    def missing(text):
        return [n for n in norm_nums(text) if n not in pool and not (n.isdigit() and int(n) <= 31)]
    kn_bad = [k["value"] for k in a["keyNumbers"] if missing(k["value"])]
    if kn_bad:
        problems.append(f"key numbers not in sources: {kn_bad}")
    body_nums = [n for n in norm_nums(body) if not (n.isdigit() and int(n) <= 31)]
    body_bad = missing(body)
    if body_nums and len(body_bad) / len(body_nums) > 0.08:
        problems.append(f"{len(body_bad)} of {len(body_nums)} numbers in the text are not in the sources: {body_bad[:8]}")
    if any(t not in TOPICS for t in a["topics"]):
        a["topics"] = [t for t in a["topics"] if t in TOPICS] or ["Strategy"]
    return problems, words


def expand(a, docs, company):
    """Second pass: the free Flash-Lite model often writes too little. Ask it to deepen every section, sources only."""
    sources = "\n\n".join(f"[{i + 1}] {d['title']} ({d['url']})\n{d['text']}" for i, d in enumerate(docs))
    draft = json.dumps({k: a.get(k) for k in ("title", "industry", "topics", "summary", "keyNumbers", "sections", "warningSigns", "lessons", "tryThis", "decision", "sources") if a.get(k) is not None}, ensure_ascii=False)
    out = gemini_json(f"""This JSON case study about {company} is too short. Rewrite it LONGER and return the same JSON keys.
- Keep every fact it has. Add more detail ONLY from the numbered sources below: dates, numbers, decisions, what changed and why.
- Every section must have 3 or 4 paragraphs of 3 to 4 sentences. Use 6 or 7 sections. The body must be 1,100 to 1,400 words.
- Plain English for Indian founders, short sentences, explain any jargon. No made-up people or quotes. Use "alleged" for allegations.
- "sources" must list the numbers of the sources you used (at least 4).

DRAFT
{draft}

SOURCES
{sources}""")
    return out if isinstance(out, dict) and out.get("sections") else a


def gemini_json(prompt):
    key = os.environ["GEMINI_API_KEY"]
    for m in model_candidates():
        try:
            res = post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                       {"contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}},
                       {"x-goog-api-key": key})
            return json.loads(res["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            log(f"Gemini {m} failed while finding a company: {e}")
    return None


def discover(done_ids, brief=False):
    """When the fixed list runs out, pick a new Indian company from this week's headlines."""
    news = (ROOT / "news.js").read_text()
    heads = json.loads(news[news.index("["):news.rindex("]") + 1])
    lines = [h["title"] for h in heads if set(h["topics"]) & {"Shut-downs", "Funding", "Growth", "Debt", "Pricing", "Competition"}][:50]
    tried = set()
    if LOG.exists():
        tried = {m.lower() for m in re.findall(r"UTC: ([^:]+?): (?:NOT published|only)", LOG.read_text())}
    have_names = {json.loads(p.read_text()).get("company", "").lower() for p in HERE.glob("*.json")}
    out = gemini_json(f"""From these Indian business headlines, list up to FIVE different well-known Indian companies (or companies with a big India
business), best first, that each deserve a {'short brief: in the news in the last few days, with a clear business lesson' if brief else 'long case study: well covered in the news over several years, not just this week'}.
Do NOT include any of these, already covered: {sorted(have_names | tried)}.
For each say whether it is a "case" (a success or strategy story) or a "failure" (shut down, insolvent, or in deep crisis; then set status to "Shut down", "In insolvency" or "Crisis").
Return JSON: {{"companies": [{{"company": str, "kind": "case"|"failure", "status": str|null, "industry": str}}]}}.

HEADLINES
""" + "\n".join(lines))
    for c in (out or {}).get("companies", []) if isinstance(out, dict) else []:
        name = (c.get("company") or "").strip()
        cid = re.sub(r"[^a-z0-9]", "", name.lower())
        if not cid or cid in done_ids or name.lower() in have_names | tried:
            continue
        kind = "failure" if c.get("kind") == "failure" else "case"
        return (cid, name, kind, (c.get("status") or "Crisis") if kind == "failure" else None, c.get("industry") or "Business")
    return None


def main():
    have = set()                                            # only long stories count: a short brief does not block a full story
    for p in HERE.glob("*.json"):
        try:
            j = json.loads(p.read_text())
        except Exception:
            continue
        if isinstance(j, dict) and j.get("sections") and (BRIEF or not j.get("brief")):
            have.add(p.stem)
    fails = {}
    if LOG.exists():
        for m in re.findall(r"UTC: ([^:]+?): NOT published", LOG.read_text()):
            fails[m.strip().lower()] = fails.get(m.strip().lower(), 0) + 1
    if not os.environ.get("TAVILY_API_KEY") or not os.environ.get("GEMINI_API_KEY"):
        log("Skipped: TAVILY_API_KEY / GEMINI_API_KEY secrets are not set")
        return
    if BRIEF:
        today = datetime.now(timezone.utc).strftime("%Y%m%d")
        if list(HERE.glob(f"*-{today}.json")):
            log("Brief: today's brief already exists, skipped")
            return
    todo = [q for q in QUEUE if q[0] not in have and fails.get(q[1].lower(), 0) < 2] if not BRIEF else []   # two failed tries: move on
    if ONLY:
        todo = [q for q in QUEUE if q[0] == ONLY]
        if not todo:
            log(f"--only {ONLY}: not in the queue")
            return
    if not todo:
        found = discover(have, BRIEF)
        if not found:
            log("No new company found in this week's headlines")
            return
        todo = [found]
        log(f"Chose a new company from the news: {found[1]}")
    aid, company, kind, status, industry = todo[0]
    docs = research(company, kind, BRIEF)
    if len(docs) < (3 if BRIEF else 5):
        log(f"{company}: only {len(docs)} usable sources found, not published")
        return
    a, model = write(company, kind, status, docs, brief=BRIEF)
    problems, words = check(a, docs, kind, company, BRIEF)
    if any(p.startswith("too short") for p in problems):
        a, model = write(company, kind, status, docs, longer=True, brief=BRIEF)
        problems, words = check(a, docs, kind, company, BRIEF)
    if not BRIEF and any(p.startswith("too short") or p.endswith(" sections") for p in problems):   # short or too few sections: one deeper rewrite
        a = expand(a, docs, company)
        problems, words = check(a, docs, kind, company, BRIEF)
    if problems:
        log(f"{company}: NOT published ({'; '.join(problems)})")
        return
    a.update({
        "id": aid + ("-" + datetime.now(timezone.utc).strftime("%Y%m%d") if BRIEF else ""), "brief": BRIEF, "kind": kind, "company": company, "auto": True,
        "researched": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "sources": [{"title": docs[i - 1]["title"], "url": docs[i - 1]["url"]} for i in dict.fromkeys(a["sources"]) if 1 <= i <= len(docs)],
    })
    if kind == "failure":
        a["status"] = status
    if DRY:
        print(json.dumps(a, ensure_ascii=False, indent=1)[:3000])
        return
    (HERE / f"{a['id']}.json").write_text(json.dumps(a, ensure_ascii=False, indent=1))
    subprocess.run([sys.executable, "-I", str(HERE / "build_articles.py"), str(HERE), str(ROOT / "articles.js")], check=True)
    log(f"{company}: published ({words} words, {len(a['sources'])} sources, model {model})")


if __name__ == "__main__":
    main()
