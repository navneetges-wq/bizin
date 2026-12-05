"""Daily business-news feed for BizIn.

Fetches public RSS feeds, keeps only headline + link + source + date (no article text),
tags each headline with topics, merges with the existing news.js and keeps the newest 200.
Usage: python3 drafts/build_news.py news.js
"""
import email.utils, html, json, pathlib, re, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "news.js")
FEEDS = [
    ("Inc42", "https://inc42.com/feed/"),
    ("YourStory", "https://yourstory.com/feed"),
    ("ET Small Business", "https://economictimes.indiatimes.com/small-biz/rssfeeds/5575607.cms"),
    ("ET Startups", "https://economictimes.indiatimes.com/tech/startups/rssfeeds/78570550.cms"),
    ("ET Startups", "https://economictimes.indiatimes.com/small-biz/startups/rssfeeds/11993034.cms"),
    ("ET Industry", "https://economictimes.indiatimes.com/industry/rssfeeds/13352306.cms"),
    ("Mint", "https://www.livemint.com/rss/companies"),
    ("Mint", "https://www.livemint.com/rss/industry"),
    ("Business Standard", "https://www.business-standard.com/rss/companies-101.rss"),
    ("Business Standard", "https://www.business-standard.com/rss/economy-102.rss"),
    ("BusinessLine", "https://www.thehindubusinessline.com/companies/feeder/default.rss"),
    ("BusinessLine", "https://www.thehindubusinessline.com/economy/feeder/default.rss"),
    ("Indian Express", "https://indianexpress.com/section/business/feed/"),
    ("BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("Mint Technology", "https://www.livemint.com/rss/technology"),
    ("Mint Economy", "https://www.livemint.com/rss/economy"),
    ("BusinessLine Tech", "https://www.thehindubusinessline.com/info-tech/feeder/default.rss"),
    ("BusinessLine Agri", "https://www.thehindubusinessline.com/economy/agri-business/feeder/default.rss"),
    ("BusinessLine Logistics", "https://www.thehindubusinessline.com/economy/logistics/feeder/default.rss"),
    ("BS Technology", "https://www.business-standard.com/rss/technology-108.rss"),
    ("BS Industry", "https://www.business-standard.com/rss/industry-217.rss"),
    ("ET Auto", "https://economictimes.indiatimes.com/industry/auto/rssfeeds/64829342.cms"),
    ("ET Retail", "https://economictimes.indiatimes.com/industry/cons-products/rssfeeds/13358759.cms"),
    ("ET Jobs", "https://economictimes.indiatimes.com/jobs/rssfeeds/107115.cms"),
    ("Indian Express Tech", "https://indianexpress.com/section/technology/feed/"),
    ("Inc42 Startups", "https://inc42.com/buzz/feed/"),
    ("ET Companies", "https://economictimes.indiatimes.com/news/company/rssfeeds/2143429.cms"),
    ("The Hindu Business", "https://www.thehindu.com/business/feeder/default.rss"),
    ("Business Today", "https://www.businesstoday.in/rssfeeds?id=home"),
    ("Business Today", "https://www.businesstoday.in/rssfeeds?id=225346"),
    ("Entrackr", "https://entrackr.com/rss"),
    ("TechCrunch Startups", "https://techcrunch.com/category/startups/feed/"),
]
# topic -> keywords (lowercase, matched on word boundaries)
TOPICS = {
    "Shut-downs": ["shut down", "shuts down", "shutting down", "shutdown", "shuts", "closure", "winds up", "wind up", "insolvency", "bankrupt",
                   "liquidation", "ceases operations", "layoff", "layoffs", "lays off", "sacks", "job cuts"],
    "Funding": ["raises", "raised", "funding", "series a", "series b", "series c", "seed", "pre-seed", "valuation", "investors", "investment",
                "venture", "vc ", "unicorn", "stake", "backed", "round"],
    "Pricing": ["price", "prices", "pricing", "tariff", "discount", "subscription", "fee", "fees", "cheaper", "costlier", "hike", "inflation", "mrp", "cost"],
    "Debt": ["debt", "loan", "loans", "default", "lender", "lenders", "nclt", "creditors", "npa", "borrow", "bond", "credit", "bank"],
    "Growth": ["revenue", "profit", "growth", "expands", "expansion", "turnover", "crore", "fy25", "fy26", "fy27", "sales", "results", "quarter",
               "earnings", "loss", "margin", "surge", "jumps", "doubles"],
    "Competition": ["rival", "rivals", "competition", "competitor", "market share", "takes on", "vs", "battle", "war", "challenge"],
    "Brands & retail": ["brand", "retail", "fmcg", "consumer", "d2c", "store", "stores", "shopping", "launch", "launches", "marketing", "campaign", "ad "],
    "Leadership": ["ceo", "founder", "co-founder", "steps down", "appoints", "resigns", "board", "chairman", "md ", "promoter", "exits"],
    "Tech & AI": ["ai", "artificial intelligence", "tech", "software", "app", "digital", "data", "cloud", "startup", "startups", "platform", "saas"],
    "Small business": ["msme", "small business", "kirana", "sme", "udyam", "mudra", "gst", "shopkeeper", "trader", "traders", "self-employed"],
    "Policy": ["sebi", "rbi", "government", "ministry", "regulation", "regulator", "policy", "tax", "budget", "rules", "law", "court", "supreme court"],
    "Markets": ["sensex", "nifty", "shares", "stock", "stocks", "rupee", "fii", "ipo", "listing", "drhp", "gmp", "allotment", "subscription status"],
    "Autos": ["car", "cars", "ev", "electric vehicle", "suv", "motorcycle", "two-wheeler", "tesla", "maruti", "tata motors", "mahindra"],
    "Jobs & work": ["jobs", "hiring", "layoffs", "salary", "employees", "workplace", "recruit", "attrition", "gig"],
    "World business": ["us ", "china", "uk ", "europe", "global", "tariff", "trade war", "oil", "fed "],
}
KEEP = 900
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
        title = html.unescape(html.unescape(re.sub(r"\s+", " ", (it.findtext("title") or "")).strip()))
        link = (it.findtext("link") or "").strip()
        if not title or not link.startswith("http"):
            continue
        items.append({"title": title, "url": link, "source": name,
                      "date": parse_date(it.findtext("pubDate") or "").astimezone(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d"),   # Indian date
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

for o in old: o["title"] = html.unescape(o["title"])
seen, merged = set(), []
cutoff = (datetime.now(timezone.utc) - timedelta(days=120)).strftime("%Y-%m-%d")
for item in sorted(fresh + old, key=lambda x: x["date"], reverse=True):
    key = re.sub(r"[^a-z0-9]", "", item["title"].lower())[:80]
    if key in seen or item["url"] in seen or item["date"] < cutoff:
        continue
    seen.update([key, item["url"]])
    merged.append(item)
OFFTOPIC = re.compile(r"\b(horoscope|astrology|zodiac|celebrity|bollywood|actor|actress|box office|web series|cricket|ipl|football|premier league|t20|test match|world cup|olympic|"
                      r"recipe|weather|earthquake|murder|rape|accident|stabbed|arrested for|dies at|obituary|wedding|engagement|divorce|kiss|dating|wife|husband|actor's|celebrity's|bollywood|fashion week|red carpet|trailer|reality show)\b", re.I)
STOP = set("the a an and or of to in on for at by with from as is are was were be been it its this that these those into over after before about up down out new says say said will may could how why what who when where than more less not no vs".split())
def keywords(t):
    t = re.sub(r"[^a-z0-9 ]", " ", t.lower().replace("'s", ""))
    return {w for w in t.split() if len(w) > 2 and w not in STOP}
def same_story(a, b):
    """Headlines from different outlets about the same event: most of the shorter one's key words appear in the other."""
    if not a or not b: return False
    inter = len(a & b)
    return inter >= 3 and inter / min(len(a), len(b)) >= 0.6
unique, seen_kw = [], []
for it in merged:                      # newest first: keep the first outlet that reported it, and count the others
    if OFFTOPIC.search(it["title"]): continue
    kw = keywords(it["title"])
    base = max(0, len(seen_kw) - 400)
    hit = next((j for j in range(len(seen_kw) - 1, base - 1, -1) if same_story(kw, seen_kw[j])), None)
    if hit is not None:
        srcs = set(unique[hit].get("srcs") or [unique[hit]["source"]])
        srcs.update(it.get("srcs") or [it["source"]])
        unique[hit]["srcs"] = sorted(srcs)
        continue
    it.setdefault("srcs", [it["source"]])
    seen_kw.append(kw); unique.append(it)
print(f"removed {len(merged) - len(unique)} repeated stories")
merged = unique

IPO = re.compile(r"\b(ipo|gmp|listing|drhp|allotment|sensex|nifty|stock market|share price|shares of)\b", re.I)
BIZ = re.compile(r"\b(raises?|raised|funding|acquir\w*|acquisition|merger|merges?|stake|deal|launch\w*|startup|start-up|founder|ceo|cfo|appoints?|steps down|revenue|profit|loss|valuation|"
                 r"expands?|expansion|layoffs?|lays off|brand|d2c|retail|e-?commerce|unicorn|series [a-e]|seed|pre-seed|invests?|investment|bets?|pivot|shuts? down|shutdown|"
                 r"partners?|partnership|joint venture|plant|factory|orders?|contract|wins|market share|rival|takes on|subscribers|users|customers|pricing|price hike|price cut)\b", re.I)
MACRO = re.compile(r"\b(gdp|inflation|cpi|wpi|repo rate|rbi policy|monetary policy|fiscal deficit|current account|forex reserves?|rupee|dollar index|bond yields?|crude|brent|"
                   r"gold price|silver price|monsoon|survey|report says|data shows|index rises|index falls|pmi|exports rise|imports|trade deficit|budget|tax collections?|gst collections?|"
                   r"interest rates?|bank of england|federal reserve|fed |ecb|chancellor|prime minister|tariffs?|election)\b", re.I)
GLOBAL = {"The Guardian Business", "BBC Business", "TechCrunch Startups"}
def score(it):
    t = it["title"]
    return (2 if BIZ.search(t) else 0) - (1 if MACRO.search(t) else 0)
capped, cnt_ipo, cnt_macro, per_src = [], 0, 0, {}
for it in sorted(merged, key=lambda x: (x["date"], score(x)), reverse=True):    # newest day first; within a day, business stories first
    t = it["title"]
    if IPO.search(t):
        if cnt_ipo >= KEEP * 0.06: continue
        cnt_ipo += 1
    if it["source"] == "The Guardian Business": continue
    if MACRO.search(t) and not BIZ.search(t):
        if cnt_macro >= KEEP * 0.25: continue
        cnt_macro += 1
    cap = 0.03 if it["source"] in GLOBAL else 0.10
    if per_src.get(it["source"], 0) >= KEEP * cap: continue
    per_src[it["source"]] = per_src.get(it["source"], 0) + 1
    capped.append(it)
merged = capped[:KEEP]

if ok == 0 and old:
    print("All feeds failed; keeping the old file.")
    sys.exit(0)
OUT.write_text("/* Latest business headlines (title + link only). Updated by drafts/build_news.py */\n"
               f"window.NEWS_UPDATED = {json.dumps(datetime.now(timezone.utc).strftime('%Y-%m-%d'))};\n"
               "window.NEWS = " + json.dumps(merged, ensure_ascii=False, indent=0) + ";\n")
print(f"wrote {len(merged)} headlines to {OUT}")
