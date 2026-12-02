"""Weekly AI jargon: adds up to 3 new business terms picked from recent headlines.

For each candidate term the script searches the web (Tavily), then Gemini must define it using
ONLY those pages. A term is added only if the term appears in a fetched page, is not already in
the dictionary, and has a source URL. Added terms are labelled 'Added automatically by AI' with the source.
Needs TAVILY_API_KEY and GEMINI_API_KEY. Usage: python3 drafts/auto_jargon.py
"""
import re, json, os, pathlib, re, sys, urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
TAGS = ["Basics", "Profit & Margins", "Cash", "Pricing", "Customers", "Marketing", "Sales", "Online Selling", "Startups",
        "Funding", "Ownership", "Banking & Loans", "Accounting", "Tax & GST", "Legal", "Hiring & Team", "Operations", "Strategy"]
MAX_NEW, MAX_AUTO = 3, 150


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
    for wait in (0, 20):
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



def gemini(prompt):
    key = os.environ["GEMINI_API_KEY"]
    for m in model_candidates():
        try:
            r = post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                     {"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}},
                     {"x-goog-api-key": key})
            return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            print(f"gemini {m} failed: {e}")
    return None


def existing_terms():
    bt = (ROOT / "terms_base.js").read_text(); bt = bt[bt.index("window.BASE_TERMS ="):]
    names = {t[0].lower() for t in json.loads(bt[bt.index("["):bt.rindex("]") + 1])}
    more = ROOT / "terms_more.js"
    if more.exists():                      # also skip terms already in the big dictionary
        mt = more.read_text(); mt = mt[mt.index("window.MORE_TERMS ="):]
        names |= {t[0].lower() for t in json.loads(mt[mt.index("["):mt.rindex("]") + 1])}
    auto = ROOT / "terms_auto.js"
    return names, auto


def main():
    if not os.environ.get("TAVILY_API_KEY") or not os.environ.get("GEMINI_API_KEY"):
        print("Skipped: keys not set"); return
    news = (ROOT / "news.js").read_text()
    heads = [h["title"] for h in json.loads(news[news.index("["):news.rindex("]") + 1])][:60]
    names, auto = existing_terms()
    at = auto.read_text()
    body = at[at.index("window.AUTO_TERMS ="):]
    cur = json.loads(body[body.index("["):body.rindex("]") + 1])
    names |= {t[0].lower() for t in cur}
    if len(cur) >= MAX_AUTO:
        print("Auto-term limit reached"); return
    picked = gemini(f"""From these Indian business headlines, list up to 6 business, finance, startup or legal TERMS (jargon a
small-business owner might not know, e.g. "SPAC", "down round", "GST input credit") that appear or are clearly
implied. Skip company names, people, places and general words. Skip these terms already in our dictionary: {sorted(names)[:200]}.
Return JSON: {{"terms": ["...", "..."]}}\n\nHEADLINES\n""" + "\n".join(heads))
    added = 0
    for term in (picked or {}).get("terms", [])[:6]:
        if added >= MAX_NEW or term.lower() in names:
            continue
        try:
            res = post("https://api.tavily.com/search", {"query": f"what is {term} business meaning India", "search_depth": "basic",
                       "max_results": 5, "include_raw_content": False}, {"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"})
        except Exception as e:
            print(f"search failed for {term}: {e}"); continue
        docs = [r for r in res.get("results", []) if r.get("content") and term.split("(")[0].strip().lower() in r["content"].lower()]
        if not docs:
            print(f"{term}: not found in any source, skipped"); continue
        src = "\n\n".join(f"[{i + 1}] {d['url']}\n{d['content'][:1500]}" for i, d in enumerate(docs[:3]))
        out = gemini(f"""Define the business term "{term}" for an Indian small-business owner, using ONLY the sources below.
Return JSON: {{"term": str, "full": str (full form or ""), "tags": [1-2 of {TAGS}], "meaning": str (1-2 plain sentences),
"example": str (one short Indian example using ₹ if there is a number; do not invent real company facts), "source": int}}
If the sources do not clearly define it, return {{"term": ""}}.\n\nSOURCES\n{src}""")
        if not out or not out.get("term") or not 1 <= out.get("source", 0) <= len(docs[:3]):
            print(f"{term}: no clear definition, skipped"); continue
        tags = [t for t in out.get("tags", []) if t in TAGS][:2] or ["Basics"]
        cur.append([out["term"], out.get("full", ""), tags, out["meaning"], out["example"], docs[out["source"] - 1]["url"]])
        names.add(out["term"].lower()); added += 1
        print(f"added: {out['term']}")
    if added:
        auto.write_text("/* Terms added automatically by drafts/auto_jargon.py: [term, full form, [tags], meaning, example, source url] */\n"
                        "window.AUTO_TERMS = " + json.dumps(cur, ensure_ascii=False, indent=1) + ";\n")
    print(f"{added} new terms ({datetime.now(timezone.utc):%Y-%m-%d})")


if __name__ == "__main__":
    main()
