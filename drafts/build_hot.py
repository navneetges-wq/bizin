"""Hot news: the day's top business stories for BizIn.

Ranks this morning's headlines (or yesterday's, if today is still thin) by how many different outlets
reported the same story, skips market noise, and asks Gemini for one plain-English "why it matters" line
each. Gemini may only reason from the headline: a line that brings in a number the headline doesn't
have is dropped. If Gemini is unavailable, the list is still published without the lines.
Usage: python3 drafts/build_hot.py news.js hot.js
"""
import json, os, pathlib, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

NEWS = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "news.js")
OUT = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "hot.js")
IST = timezone(timedelta(hours=5, minutes=30))
NOISE = re.compile(r"\b(ipo|gmp|allotment|listing|sensex|nifty|share price|stocks? to buy|target price|stock market today|top gainers|top losers|horoscope|cricket)\b", re.I)
TOP = 5
BIZ = re.compile(r"\b(raises?|raised|funding|acquir\w*|acquisition|merger|stake|deal|launch\w*|startup|founder|ceo|appoints?|revenue|profit|loss|valuation|expands?|layoffs?|lays off|brand|retail|unicorn|invests?|partners?|plant|orders?|contract|market share|rival|users|customers|pricing|shuts? down|licen[cs]e|ban|bans)\b", re.I)
MACRO = re.compile(r"\b(gdp|inflation|cpi|wpi|repo rate|monetary policy|fiscal deficit|forex|rupee|bond yields?|crude|gold price|monsoon|survey|pmi|trade deficit|tax collections?|gst collections?|interest rates?|federal reserve|tariffs?|election)\b", re.I)

t = NEWS.read_text()
items = json.loads(t[t.index("window.NEWS = ") + 14:t.rindex("]") + 1])
now = datetime.now(IST)
today, yday = now.strftime("%Y-%m-%d"), (now - timedelta(days=1)).strftime("%Y-%m-%d")


def pick(day):
    pool = [x for x in items if x["date"] == day and not NOISE.search(x["title"]) and 25 <= len(x["title"]) <= 140
            and x["source"] not in ("The Guardian Business", "BBC Business") and not (MACRO.search(x["title"]) and not BIZ.search(x["title"]))]
    pool.sort(key=lambda x: (-len(set(x.get("srcs") or [x["source"]])), items.index(x)))
    return pool[:TOP]


day, label = today, "Today"
hot = pick(today)
if len(hot) < TOP or len(set(hot[0].get("srcs", []))) < 2:      # thin morning: use yesterday's, which has had a full day of coverage
    y = pick(yday)
    if len(y) >= len(hot):
        hot, day, label = y, yday, "Yesterday"

whys = {}
key = os.environ.get("GEMINI_API_KEY")
if key and hot:
    prompt = ("You write one short line for business owners on why each headline matters to a business, in plain English.\n"
              "Rules: use ONLY what the headline says; add no facts, names, numbers or dates; at most 18 words; no hype; "
              "do not repeat the headline.\nReturn JSON: {\"lines\": [string, ...]} in the same order.\n\nHEADLINES\n"
              + "\n".join(f"{i + 1}. {h['title']}" for i, h in enumerate(hot)))
    try:
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": key})
        names = [m["name"].split("/")[-1] for m in json.loads(urllib.request.urlopen(req, timeout=60).read()).get("models", [])
                 if "generateContent" in m.get("supportedGenerationMethods", [])]
        models = sorted([n for n in names if "flash" in n and "lite" in n and not re.search(r"image|tts|live|audio", n)], key=lambda n: "preview" in n)[:3] or ["gemini-flash-lite-latest"]
        for m in models:
            try:
                body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}}).encode()
                r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", data=body,
                                           headers={"Content-Type": "application/json", "x-goog-api-key": key})
                res = json.loads(urllib.request.urlopen(r, timeout=90).read())
                lines = json.loads(res["candidates"][0]["content"]["parts"][0]["text"]).get("lines", [])
                for i, (h, line) in enumerate(zip(hot, lines)):
                    line = str(line).strip()
                    nums_line, nums_head = set(re.findall(r"\d[\d.,]*", line)), set(re.findall(r"\d[\d.,]*", h["title"]))
                    if line and len(line.split()) <= 24 and nums_line <= nums_head:     # no invented numbers
                        whys[i] = line
                break
            except Exception as e:
                print("gemini", m, "failed:", e)
    except Exception as e:
        print("gemini unavailable:", e)

out = {"date": day, "label": label, "updated": now.strftime("%Y-%m-%d %H:%M IST"),
       "items": [{"title": h["title"], "url": h["url"], "source": h["source"], "outlets": len(set(h.get("srcs") or [h["source"]])),
                  "why": whys.get(i, "")} for i, h in enumerate(hot)]}
OUT.write_text("/* Hot news: the day's most-covered business stories. Built by drafts/build_hot.py */\nwindow.HOT = " + json.dumps(out, ensure_ascii=False, indent=1) + ";\n")
print(f"{label} ({day}): {len(hot)} stories, {len(whys)} with a why-line")
for x in out["items"]: print(f"  [{x['outlets']}] {x['title'][:80]}  — {x['why']}")
