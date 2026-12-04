"""8 AM morning reminder for Biz/n via OneSignal.

Sends one push to everyone who turned on reminders and has not opened Biz/n today (tag last_open != today).
The message carries today's top Hot news headline. Needs the repo secret ONESIGNAL_REST_KEY.
"""
import json, os, pathlib, sys, urllib.request
from datetime import datetime, timedelta, timezone

APP_ID = "08500105-6bc6-4b42-b878-2e76bb97638a"
key = os.environ.get("ONESIGNAL_REST_KEY", "").strip()
if not key:
    print("ONESIGNAL_REST_KEY is not set; nothing sent."); sys.exit(0)
today = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y%m%d")
top = ""
try:
    t = pathlib.Path("hot.js").read_text()
    h = json.loads(t[t.index("window.HOT = ") + 13:t.rindex("}") + 1])
    if h.get("items"): top = h["items"][0]["title"]
except Exception as e:
    print("no hot news:", e)
text = (f"🔥 Hot today: {top[:90]}" + ("…" if len(top) > 90 else "") + " Keep your streak going.") if top else "Today's business lesson is ready. Keep your streak going 🔥"
body = {
    "app_id": APP_ID,
    "target_channel": "push",
    **({"included_segments": ["Total Subscriptions"]} if os.environ.get("TEST") == "1" else {"filters": [{"field": "tag", "key": "last_open", "relation": "!=", "value": today}]}),
    "headings": {"en": "Good morning ☀️"},
    "contents": {"en": text},
    "url": "https://navneetges-wq.github.io/bizin/",
    "web_push_topic": "bizin-morning-" + today + ("-test" if os.environ.get("TEST") == "1" else ""),
}
req = urllib.request.Request("https://api.onesignal.com/notifications?c=push", data=json.dumps(body).encode(),
                             headers={"Content-Type": "application/json", "Authorization": "Key " + key})
try:
    print(urllib.request.urlopen(req, timeout=60).read().decode()[:400])
except urllib.error.HTTPError as e:
    print("OneSignal error", e.code, e.read().decode()[:400]); sys.exit(1)
