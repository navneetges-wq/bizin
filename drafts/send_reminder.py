"""8 AM morning reminder for Biz/n via OneSignal.

Sends one push to everyone who turned on reminders and has not opened Biz/n today (tag last_open != today).
The message carries today's top Hot news headline. Needs the repo secret ONESIGNAL_REST_KEY.
"""
import json, os, pathlib, sys, uuid, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

APP_ID = "08500105-6bc6-4b42-b878-2e76bb97638a"
key = os.environ.get("ONESIGNAL_REST_KEY", "").strip()
if not key:
    print("ONESIGNAL_REST_KEY is not set; nothing sent."); sys.exit(0)
IST = timezone(timedelta(hours=5, minutes=30))
now = datetime.now(IST)
today = now.strftime("%Y%m%d")
TEST = TEST
# GitHub starts scheduled jobs hours late, so OneSignal holds the push and delivers it at exactly 8:00 AM IST.
eight = now.replace(hour=8, minute=0, second=0, microsecond=0)
if TEST:
    when = None
elif now < eight:
    when = eight
elif now < eight.replace(hour=10, minute=30):
    when = None                       # a little late: send now
else:
    print("Past 10:30 AM IST; skipping today's morning reminder."); sys.exit(0)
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
    **({"included_segments": ["Total Subscriptions"]} if TEST else {"filters": [{"field": "tag", "key": "last_open", "relation": "!=", "value": today}]}),
    "headings": {"en": "Good morning ☀️"},
    "contents": {"en": text},
    "url": "https://navneetges-wq.github.io/bizin/",
    **({"send_after": when.isoformat()} if when else {}),
    **({} if TEST else {"idempotency_key": str(uuid.uuid5(uuid.NAMESPACE_URL, "bizin-morning-" + today))}),   # one reminder a day, even if two jobs run
    "web_push_topic": "bizin-morning-" + today + ("-test" if TEST else ""),
}
last = None
for scheme in ("Key", "Basic"):          # new keys (os_v2_...) use Key, older REST keys use Basic
    req = urllib.request.Request("https://api.onesignal.com/notifications?c=push", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": scheme + " " + key})
    try:
        print("sent with", scheme, urllib.request.urlopen(req, timeout=60).read().decode()[:400]); sys.exit(0)
    except urllib.error.HTTPError as e:
        last = (e.code, e.read().decode()[:400])
        if e.code != 401 and e.code != 403: break
print("OneSignal error", *last); sys.exit(1)
