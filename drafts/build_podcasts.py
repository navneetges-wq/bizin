"""Latest podcast episodes for BizIn, from YouTube's free public channel feeds (no key needed).

Usage: python3 drafts/build_podcasts.py podcasts.js
Keeps the 15 newest videos per show (title, link, date). If a feed fails, the previous data for
that show is kept. Shows without a verified channel simply have no auto-episodes.
"""
import json, pathlib, sys, urllib.request, xml.etree.ElementTree as ET

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "podcasts.js")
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
for show, cid in CHANNELS.items():
    try:
        req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=25).read())
        eps = []
        for e in root.findall("a:entry", NS)[:15]:
            vid = e.findtext("yt:videoId", namespaces=NS)
            title = (e.findtext("a:title", namespaces=NS) or "").strip()
            if not vid or not title or "#shorts" in title.lower():
                continue
            eps.append({"title": title, "id": vid, "date": (e.findtext("a:published", namespaces=NS) or "")[:10]})
        if eps:
            result[show] = eps[:15]
            ok += 1
        print(f"{show:24} {len(eps[:15])} episodes, newest {eps[0]['date'] if eps else '-'}")
    except Exception as ex:
        print(f"{show:24} FAILED ({ex}); keeping old data")

if ok == 0 and old:
    print("All feeds failed; keeping the old file.")
    sys.exit(0)
OUT.write_text("/* Newest episodes per show from YouTube channel feeds. Updated by drafts/build_podcasts.py */\n"
               "window.EPISODES = " + json.dumps(result, ensure_ascii=False, indent=0) + ";\n")
print(f"wrote {len(result)} shows to {OUT}")
