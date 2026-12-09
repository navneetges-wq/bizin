"""Latest podcast episodes for BizIn, from YouTube's free public channel feeds (no key needed).

Usage: python3 drafts/build_podcasts.py podcasts.js
Keeps the 15 newest videos per show (title, link, date). If a feed fails, the previous data for
that show is kept. Shows without a verified channel simply have no auto-episodes.
"""
import json, pathlib, sys, urllib.request, xml.etree.ElementTree as ET

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "podcasts.js")
import json as _json
DUR_FILE = pathlib.Path(__file__).resolve().parent / "durations.json"      # video id -> seconds, so each video is looked up once
DUR = _json.loads(DUR_FILE.read_text()) if DUR_FILE.exists() else {}
# show name (must match learn.html) -> YouTube channel id (each verified by reading its latest videos)
CHANNELS = {
    "Figuring Out": "UCzwCEE_PchiBULMnAJqhGVg",
    "WTF is…": "UCnC8SAZzQiBGYVSKZ_S3y4Q",
    "The Barbershop": "UCWx7JXxm2xkTabER32I0GZg",
    "The Ranveer Show": "UCPxMZIFE856tbTfdkdjzTSQ",
    "Think School": "UCKZozRVHRYsYHGEyNKuhhdA",
    "The Neon Show": "UC3uDbJrPwK1X5jog7PT4gMw",
    "Ankur Warikoo": "UCRzYN32xtBf3Yxsx5BvJWJw",
    "My First Million": "UCyaN6mg5u8Cjy2ZI4ikWaug",
    "How I Built This": "UCNSfrxNEmCruNtjIzxCBHjg",
    "Acquired": "UCyFqFYfTW2VoIQKylJ04Rtw",
    "Founders": "UCQ-rrUCsJLNjFdPtKq0YOfA",
    "Business Wars": "UCITkVkBhTD2brbJlblojKUg",
    "Lenny's Podcast": "UC6t1O76G0jYXOAoYCm153dA",
    "Masters of Scale": "UCiemDAS1bXMBTx3jIIOukFg",
    "Invest Like the Best": "UCpQBb0fToph3jrDulwz1iUQ",
    "20VC": "UCf0PBRjhf0rF8fWBIxTuoWA",
    "The Diary of a CEO": "UCGq-a57w-aPwyi3pW7XLiHw",
    "The Tim Ferriss Show": "UCznv7Vf9nBdJYvBagFdAHWw",
    "Y Combinator": "UCcefcZRL2oaA_uBNeo5UOWg",
    "Alex Hormozi": "UCUyDOdBWhC1MCxEjC46d-zw",
    "Rory Sutherland": "UCEePqHKIhYvzahSPVvMRA3w",
    "April Dunford": "UCucNuc_Myj4xCQN7gUXhH-g",
    "Chris Voss": "UCk7jHqdlFFDBhC1QIFqi54w",
    "Jeremy Miner": "UCQ5mWx_XYGRbpcV8zjGhorg",
    "Science of People": "UCj9QBB4bNTv29f4oFIreNmw",
    "Modern MBA": "UCbzVRTkX3bzNZuBd9In4XyA",
    "Company Man": "UCQMyhrt92_8XM0KgZH6VnRg",
    "Harvard Business Review": "UCWo4IA01TXzBeGJJKWHOG9g",
    "Wendover Productions": "UC9RM-iSvTu1uPJb8X5yp3EQ",
    "ColdFusion": "UC4QZ_LsYcvcq7qOsOhpAX4A",
    "Stanford GSB": "UCGwuxdEeCf0TIA2RbPOj-8g",
    "The Plain Bagel": "UCFCEuCsyWP0YkP3CZ3Mr01Q",
    "Patrick Boyle": "UCASM0cgfkJxQ1ICmRilfHLw",
    "Aswath Damodaran": "UCLvnJL8htRR1T9cbSccaoVw",
    "CA Rachana Ranade": "UCe3qdG0A_gr-sEdat5y2twQ",
    "Zerodha Varsity": "UCQXwgooTlP6tk2a-u6vgyUA",
    "Akshat Shrivastava": "UCqW8jxh4tH1Z1sWPbkGWL4g",
    "Simon Sinek": "UCPmfPl-BsCd3wmE8i45LAoA",
    "Codie Sanchez": "UC5fI3kxC-ewZ6ZXEYgznM7g",
    "Dan Martell": "UCA-mWX9CvCTVFWRMb9bKc9w",
    "Shark Tank India": "UC6vd-JCD7Z_FuF8N5LTydPA",
    "Vinh Giang": "UC9K9Wnz6t4cLnCdTzAVrXqQ",
    "Jefferson Fisher": "UCXjnpu6lK0HoUyOMh2ZBwhQ",
    "Matt Abrahams": "UC5rhde2RHYNSF8aYKO-OHlw",
    "a16z": "UC9cn0TuPq4dnbTY-CBsm8XA",
    "Sequoia Capital": "UCWrF0oN6unbXrWsTN7RctTw",
    "Asianometry": "UC1LpsuAUaKoMzzJSEt5WImw",
    "Labour Law Advisor": "UCVOTBwF0vnSxMRIbfSE_K_g",
    "Dostcast": "UCpeRzRS1b1NvY4og1huE7jw",
    "Backstage with Millionaires": "UCnpekFV93kB1O0rVqEKSumg",
    "McKinsey & Company": "UCQMqUlg362Hhar_iCZ9tcjQ",
    "The Leadership Podcast": "UCOuQh7R9e0VoHIfQit1QdlA",
    "MIT Sloan": "UCtlOAjz5Pn3-nBPDZdLPeLw",
    "Wharton School": "UCIf6t3gpKr_D46xuWlj9UAQ",
    "INSEAD": "UC9aeQQ-NqjHS3nfiod2PMSA",
    "Atlassian": "UCmM5yxBJKu-JMJ3Js2wE6vw",
}
import re, time
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "en", "Cookie": "CONSENT=YES+1"}
MIN_SECONDS = 10 * 60          # podcasts page: only full-length episodes (10 minutes or more)
KEEP_PER_SHOW = 40


def duration(vid):
    """Length in seconds from the watch page (read only until it shows up), or None."""
    try:
        r = urllib.request.urlopen(urllib.request.Request("https://www.youtube.com/watch?v=" + vid, headers=HEADERS), timeout=25)
        buf = ""
        while len(buf) < 3_000_000:
            chunk = r.read(200_000).decode("utf8", "ignore")
            if not chunk:
                break
            buf += chunk
            m = re.search(r'"lengthSeconds":"(\d+)"', buf)
            if m:
                return int(m.group(1))
    except Exception:
        pass
    return None


SHORTS_ONLY = {
    "Neil Patel": "UCl-Zrl0QhF66lu1aGXaTbfw",
    "Leila Hormozi": "UCZuY75gOI808Rqyr6LgxVww",
    "Finance With Sharan": "UCBI57iTXtmJoaI6Ht7MgcfA",
    "Nikhil Kamath": "UCRv4waLxgUN0Z-yb2I1Fq4A",
    "CNBC Make It": "UCvJJ_dzjViJCoLf5uKUTwoA",
    "Business Insider": "UCHJuQZuzapBh-CuhRYxIZrg",
    "Varun Mayya": "UCsQoiOrh7jzKmE8NBofhTnQ",
    "Ali Abdaal": "UChfo46ZNOV-vtehDc25A1Ug",
    "Dan Koe": "UCWXYDYv5STLk-zoxMP2I1Lw",
    "Pranjal Kamra": "UCNXapAc8mXTwW82MTncdfzQ",
    "GaryVee": "UCctXZhXmG-kf3tlIXgVZUlw",
}
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}

old = {}
if OUT.exists():
    t = OUT.read_text()
    try:
        old = json.loads(t[t.index("{"):t.rindex("}") + 1])
    except ValueError:
        pass

result, ok = dict(old), 0
short_cands = []          # every recent video, including Shorts, for the Shorts feed
for show, cid in CHANNELS.items():
    try:
        req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=25).read())
        eps = []
        for e in root.findall("a:entry", NS)[:15]:
            vid = e.findtext("yt:videoId", namespaces=NS)
            title = (e.findtext("a:title", namespaces=NS) or "").strip()
            if not vid or not title:
                continue
            short_cands.append({"title": title.replace("#shorts", "").replace("#Shorts", "").strip(), "id": vid, "show": show,
                                "date": (e.findtext("a:published", namespaces=NS) or "")[:10]})
            if "#shorts" in title.lower():
                continue
            eps.append({"title": title, "id": vid, "date": (e.findtext("a:published", namespaces=NS) or "")[:10]})
        if eps:
            merged = {e["id"]: e for e in old.get(show, [])}
            merged.update({e["id"]: e for e in eps[:15]})
            for e in merged.values():
                if e["id"] not in DUR:
                    d = duration(e["id"]); time.sleep(0.15)
                    if d is not None:
                        DUR[e["id"]] = d
                if e["id"] in DUR:
                    e["dur"] = DUR[e["id"]]
            result[show] = sorted(merged.values(), key=lambda e: e["date"], reverse=True)[:KEEP_PER_SHOW]
            ok += 1
        print(f"{show:24} {len(eps[:15])} in feed, {len(result.get(show, []))} kept, newest {eps[0]['date'] if eps else '-'}")
    except Exception as ex:
        print(f"{show:24} FAILED ({ex}); keeping old data")


# ---- keep only business-relevant episodes ----
import re
BLOCK = re.compile(r"\b(relationship|dating|marriage|wedding|horoscope|astrology|spiritual|religion|meditation|yoga|diet|weight loss|fitness|workout|skincare|recipe|vlog|"
                   r"cricket|football|movie|trailer|celebrity|gossip|song|music video|rest|sleep|depress|anxiety|trauma|grief|divorce|parenting|self[- ]love|manifest)\b", re.I)
ALLOW = re.compile(r"\b(business|businesses|company|companies|startup|startups|founder|founders|entrepreneur|entrepreneurs|brand|marketing|market|markets|sales|sell|selling|customer|customers|"
                   r"client|clients|revenue|profit|pricing|price|invest|investor|investing|investment|money|finance|financial|economy|economic|leader|leaders|leadership|manager|management|ceo|boss|"
                   r"hire|hiring|career|negotiate|negotiation|deal|deals|strategy|product|pitch|funding|venture|vc|ipo|stock|stocks|tax|bank|banking|loan|credit|salary|jobs?|employee|employees|"
                   r"team|corporate|retail|ecommerce|industry|consumer|growth|scale|cash|debt|crypto|wealth|rich|millionaire|billionaire|billion|ai|tech|supply chain|gst|profit|loss|competition|"
                   r"entrepreneurship|history behind|story behind|case study|jobless|unemployment|gillette|gilette|cost|budget|valuation|equity|shares|trade|trading|export|import|inflation|gdp|rbi|sebi|bankruptcy|acquisition|merger|monopoly|moat)\b", re.I)
CORE = {"Alex Hormozi", "April Dunford", "Chris Voss", "Jeremy Miner", "Modern MBA", "Company Man", "Harvard Business Review", "Wendover Productions", "ColdFusion",
        "Stanford GSB", "The Plain Bagel", "Patrick Boyle", "Aswath Damodaran", "CA Rachana Ranade", "Zerodha Varsity", "Akshat Shrivastava", "Codie Sanchez", "Dan Martell",
        "Shark Tank India", "a16z", "Sequoia Capital", "Asianometry", "Labour Law Advisor", "Y Combinator", "20VC", "My First Million", "Acquired", "Think School", "How I Built This",
        "Varun Mayya", "Dan Koe", "Neil Patel", "Leila Hormozi", "Finance With Sharan", "Nikhil Kamath", "McKinsey & Company", "The Leadership Podcast", "Masters of Scale", "Lenny's Podcast", "Invest Like the Best", "Business Wars", "Founders", "WTF is…"}
def relevant(show, title):
    if BLOCK.search(title): return False
    return True if show in CORE else bool(ALLOW.search(title))
removed = []
for show in list(result):
    keep = [e for e in result[show] if relevant(show, e["title"]) and e.get("dur", 0) >= MIN_SECONDS]
    removed += [(show, e["title"]) for e in result[show] if not relevant(show, e["title"])]
    result[show] = keep
print(f"removed {len(removed)} off-topic episodes")
for sh, t in removed[:14]: print("  -", sh, "|", t[:70])

# ---- Shorts feed: business videos under 3 minutes, newest first, channels mixed ----
seen_ids = {c["id"] for c in short_cands}
for show, cid in list(CHANNELS.items()) + list(SHORTS_ONLY.items()):
    try:
        req = urllib.request.Request("https://www.youtube.com/feeds/videos.xml?playlist_id=UUSH" + cid[2:], headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=25).read())
        n = 0
        for e in root.findall("a:entry", NS):
            vid = e.findtext("yt:videoId", namespaces=NS); title = (e.findtext("a:title", namespaces=NS) or "").strip()
            if not vid or not title or vid in seen_ids:
                continue
            seen_ids.add(vid); n += 1
            short_cands.append({"title": re.sub(r"\s*#\w+", "", title).strip() or title, "id": vid, "show": show,
                                "date": (e.findtext("a:published", namespaces=NS) or "")[:10]})
        print(f"shorts list {show:24} +{n}")
    except Exception as ex:
        print(f"shorts list {show:24} none ({str(ex)[:30]})")
SHORTS_OUT = OUT.with_name("shorts.js")
old_shorts = []
if SHORTS_OUT.exists():
    t = SHORTS_OUT.read_text()
    try:
        old_shorts = json.loads(t[t.index("["):t.rindex("]") + 1])
    except ValueError:
        pass
for c in short_cands:
    if c["id"] not in DUR:
        d = duration(c["id"]); time.sleep(0.15)
        if d is not None:
            DUR[c["id"]] = d
from datetime import date as _date, timedelta as _td
cutoff = (_date.today() - _td(days=120)).isoformat()
pool = {x["id"]: x for x in old_shorts}
for c in short_cands:
    d = DUR.get(c["id"])
    if d and 8 <= d <= 180 and relevant(c["show"], c["title"]):
        pool[c["id"]] = dict(c, dur=d)
pool = [x for x in pool.values() if x["date"] >= cutoff and relevant(x["show"], x["title"])]
pool.sort(key=lambda x: x["date"], reverse=True)
by_show, order = {}, []
for x in pool:
    by_show.setdefault(x["show"], []).append(x)
while any(by_show.values()) and len(order) < 900:        # round-robin so one channel never takes over the feed
    for sh in list(by_show):
        if by_show[sh]:
            order.append(by_show[sh].pop(0))
PEOPLE = {   # founders and creators to tag when a title mentions them
    "Nikhil Kamath": ["nikhil kamath"], "Nithin Kamath": ["nithin kamath"], "Kunal Shah": ["kunal shah"], "Deepinder Goyal": ["deepinder"], "Ashneer Grover": ["ashneer"],
    "Ritesh Agarwal": ["ritesh agarwal"], "Aman Gupta": ["aman gupta"], "Bhavish Aggarwal": ["bhavish"], "Peyush Bansal": ["peyush"], "Anupam Mittal": ["anupam mittal"],
    "Sridhar Vembu": ["vembu"], "Sachin Bansal": ["sachin bansal"], "Mukesh Bansal": ["mukesh bansal"], "Ronnie Screwvala": ["screwvala"], "Vijay Shekhar Sharma": ["vijay shekhar"],
    "Harshil Mathur": ["harshil mathur"], "Varun Mayya": ["varun mayya"], "Shantanu Deshpande": ["shantanu deshpande"], "Ghazal Alagh": ["ghazal alagh"], "Naveen Tewari": ["naveen tewari"],
    "Sanjeev Bikhchandani": ["bikhchandani"], "Nandan Nilekani": ["nilekani"], "Ratan Tata": ["ratan tata"], "Kiran Mazumdar-Shaw": ["mazumdar"], "Falguni Nayar": ["falguni"],
    "Vineeta Singh": ["vineeta singh"], "Narayana Murthy": ["narayana murthy"], "Rajiv Bajaj": ["rajiv bajaj"], "Harsh Mariwala": ["mariwala"], "Raj Shamani": ["raj shamani"],
    "Ankur Warikoo": ["warikoo"], "Ranveer Allahbadia": ["ranveer allahbadia", "beerbiceps"], "Ishan Sharma": ["ishan sharma"], "Sharan Hegde": ["sharan hegde"],
    "Pranjal Kamra": ["pranjal kamra"], "Akshat Shrivastava": ["akshat shrivastava"], "Sahil Bloom": ["sahil bloom"], "Alex Hormozi": ["hormozi"], "Gary Vaynerchuk": ["gary vee", "garyvee", "vaynerchuk"],
    "Steven Bartlett": ["steven bartlett"], "Codie Sanchez": ["codie sanchez"], "Justin Welsh": ["justin welsh"], "Ali Abdaal": ["ali abdaal"], "Dan Koe": ["dan koe"],
    "Mukesh Ambani": ["mukesh ambani", "ambani"], "Elon Musk": ["elon musk"], "Warren Buffett": ["buffett"],
}
CHANNEL_PERSON = {"Nikhil Kamath": "Nikhil Kamath", "Varun Mayya": "Varun Mayya", "Alex Hormozi": "Alex Hormozi", "Codie Sanchez": "Codie Sanchez", "Ankur Warikoo": "Ankur Warikoo",
                  "Akshat Shrivastava": "Akshat Shrivastava", "Finance With Sharan": "Sharan Hegde", "Ali Abdaal": "Ali Abdaal", "Dan Koe": "Dan Koe", "Pranjal Kamra": "Pranjal Kamra",
                  "GaryVee": "Gary Vaynerchuk", "The Diary of a CEO": "Steven Bartlett", "Figuring Out": "Raj Shamani", "The Ranveer Show": "Ranveer Allahbadia"}
CATS = [
    ("Founders", r"\b(founder|co-founder|ceo|built|started|startup story|my company)\b", {"WTF is…", "Figuring Out", "The Barbershop", "The Neon Show", "Nikhil Kamath", "Shark Tank India", "Founders", "How I Built This", "Masters of Scale"}),
    ("Money", r"\b(money|invest\w*|salary|wealth|rich|stock|stocks|sip|mutual fund|tax|crore|lakh|rupee|loan|debt|savings?|portfolio|finance|financial|retire\w*)\b",
     {"Finance With Sharan", "Akshat Shrivastava", "CA Rachana Ranade", "Zerodha Varsity", "The Plain Bagel", "Patrick Boyle", "Aswath Damodaran", "Pranjal Kamra", "Ankur Warikoo"}),
    ("Sales & marketing", r"\b(sales|sell|selling|marketing|brand\w*|customers?|pricing|price|ads?|advertis\w*|content|viral|offer|leads?|close|closing)\b",
     {"Alex Hormozi", "Jeremy Miner", "Neil Patel", "April Dunford", "GaryVee", "Leila Hormozi"}),
    ("Negotiation", r"\b(negotiat\w*|persuad\w*|conversation|communicat\w*|ask for|say no|objection)\b", {"Chris Voss", "Jefferson Fisher", "Vinh Giang", "Matt Abrahams"}),
    ("Startups & AI", r"\b(startups?|vc|venture|funding|raise|unicorn|ai|chatgpt|tech|saas|product)\b",
     {"Y Combinator", "a16z", "Sequoia Capital", "20VC", "Lenny's Podcast", "Varun Mayya", "Invest Like the Best"}),
    ("Leadership", r"\b(leader\w*|team|hire|hiring|manager|culture|habit\w*|productiv\w*|discipline|mindset|focus)\b",
     {"Harvard Business Review", "The Leadership Podcast", "McKinsey & Company", "Simon Sinek", "Ali Abdaal", "Dan Koe", "Leila Hormozi", "Stanford GSB"}),
]
INDIAN = {"Figuring Out", "WTF is…", "The Barbershop", "The Ranveer Show", "Think School", "The Neon Show", "Ankur Warikoo", "Akshat Shrivastava", "CA Rachana Ranade", "Zerodha Varsity",
          "Shark Tank India", "Labour Law Advisor", "Dostcast", "Backstage with Millionaires", "Finance With Sharan", "Nikhil Kamath", "Varun Mayya", "Pranjal Kamra"}
for x in order:
    t = x["title"].lower()
    people = sorted({name for name, keys in PEOPLE.items() if any(k in t for k in keys)} | ({CHANNEL_PERSON[x["show"]]} if x["show"] in CHANNEL_PERSON else set()))
    cats = [c for c, rx, chans in CATS if x["show"] in chans or re.search(rx, t)]
    if people and "Founders" not in cats: cats.insert(0, "Founders")
    if x["show"] in INDIAN or re.search(r"\b(india|indian|crore|lakh|₹|rupee)\b", t): cats.append("India")
    x["cats"] = cats or ["Business"]
    if people: x["people"] = people
if order:
    SHORTS_OUT.write_text("/* Business YouTube Shorts (under 3 minutes) for the Shorts feed. Updated by drafts/build_podcasts.py */\n"
                          "window.SHORTS = " + json.dumps(order, ensure_ascii=False, indent=0) + ";\n")
print(f"shorts: {len(order)} videos from {len({x['show'] for x in order})} channels")

if ok == 0 and old:
    print("All feeds failed; keeping the old file.")
    sys.exit(0)
OUT.write_text("/* Newest episodes per show from YouTube channel feeds. Updated by drafts/build_podcasts.py */\n"
               "window.EPISODES = " + json.dumps(result, ensure_ascii=False, indent=0) + ";\n")
DUR_FILE.write_text(_json.dumps(DUR))
print(f"wrote {len(result)} shows to {OUT}")
