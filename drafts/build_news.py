"""Daily business-news feed for BizIn.

Fetches public RSS feeds, keeps only headline + link + source + date (no article text),
tags each headline with topics, merges with the existing news.js and keeps the newest 200.
Usage: python3 drafts/build_news.py news.js
"""
import email.utils, json, pathlib, re, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "news.js")
FEEDS = [
    ("Inc42", "https://inc42.com/feed/"),
    ("YourStory", "https://yourstory.com/feed"),
    ("ET Small Business", "https://economictimes.indiatimes.com/small-biz/rssfeeds/5575607.cms"),
    ("ET Startups", "https://economictimes.indiatimes.com/tech/startups/rssfeeds/78570550.cms"),
    ("Mint", "https://www.livemint.com/rss/companies"),
    ("Business Standard", "https://www.business-standard.com/rss/companies-101.rss"),
]
# topic -> keywords (lowercase, matched on word boundaries)
TOPICS = {
    "Shut-downs": ["shut down", "shuts down", "shutting down", "shutdown", "winds up", "wind up", "insolvency", "bankrupt",
                   "liquidation", "closes operations", "ceases operations", "layoff", "layoffs", "lays off"],
    "Funding": ["raises", "raised", "funding", "series a", "series b", "series c", "seed round", "pre-seed", "valuation",
                "investors", "venture", "vc fund", "unicorn", "ipo", "listing", "drhp"],
    "Pricing": ["price", "prices", "pricing", "tariff", "discount", "subscription", "fee", "fees", "cheaper", "costlier"],
    "Debt": ["debt", "loan", "loans", "default", "lender", "lenders", "nclt", "creditors", "npa"],
    "Growth": ["revenue", "profit", "growth", "expands", "expansion", "turnover", "crore", "fy25", "fy26", "fy27", "scale"],
    "Competition": ["rival", "rivals", "competition", "competitor", "market share", "takes on", "vs"],
    "Marketing": ["brand", "marketing", "campaign", "advertising", "ad spend", "influencer", "d2c"],
    "Leadership": ["ceo", "founder", "co-founder", "steps down", "appoints", "resigns", "board"],
    "Small business": ["msme", "small business", "kirana", "sme", "udyam", "mudra", "gst"],
    "Policy": ["sebi", "rbi", "government", "ministry", "regulation", "regulator", "policy", "tax", "budget"],
}
KEEP = 200
UA = {"User-Agent": "Mozilla/5.0 (compatible; BizIn news reader)"}


def tags_for(title):
    t = title.lower()
    found = [k for k, words in TOPICS.items() if any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", t) for w in words)]
    return found[:3]


def parse_date(s):
    try:
        return email.utils.parsedate_to_datetime(s).astimezone(timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)


def fetch(name, url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        root = ET.fromstring(r.read())
    items = []
    for it in root.iter("item"):
        title = re.sub(r"\s+", " ", (it.findtext("title") or "")).strip()
        link = (it.findtext("link") or "").strip()
        if not title or not link.startswith("http"):
            continue
        items.append({"title": title, "url": link, "source": name,
                      "date": parse_date(it.findtext("pubDate") or "").strftime("%Y-%m-%d"),
                      "topics": tags_for(title)})
    return items


old = []
if OUT.exists():
    txt = OUT.read_text()
    try:
        old = json.loads(txt[txt.index("["):txt.rindex("]") + 1])
    except ValueError:
        old = []

fresh, ok = [], 0
for name, url in FEEDS:
    try:
        got = fetch(name, url)
        fresh += got
        ok += 1
        print(f"{name:18} {len(got)} headlines")
    except Exception as e:  # one broken feed must not stop the others
        print(f"{name:18} FAILED: {e}")

seen, merged = set(), []
cutoff = (datetime.now(timezone.utc) - timedelta(days=45)).strftime("%Y-%m-%d")
for item in sorted(fresh + old, key=lambda x: x["date"], reverse=True):
    key = re.sub(r"[^a-z0-9]", "", item["title"].lower())[:80]
    if key in seen or item["url"] in seen or item["date"] < cutoff:
        continue
    seen.update([key, item["url"]])
    merged.append(item)
merged = merged[:KEEP]

if ok == 0 and old:
    print("All feeds failed; keeping the old file.")
    sys.exit(0)
OUT.write_text("/* Latest business headlines (title + link only). Updated by drafts/build_news.py */\n"
               f"window.NEWS_UPDATED = {json.dumps(datetime.now(timezone.utc).strftime('%Y-%m-%d'))};\n"
               "window.NEWS = " + json.dumps(merged, ensure_ascii=False, indent=0) + ";\n")
print(f"wrote {len(merged)} headlines to {OUT}")
