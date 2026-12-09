"""Weekly: ask Gemini to watch recent podcast episodes and suggest short, useful clips.
Suggestions go into clips.json -> "queue". Nothing is shown in the app until it is
approved on approve.html (which moves it to "approved")."""
import json, os, re, sys, time, urllib.request, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "clips.json"
EPISODES_PER_RUN = int(os.environ.get("CLIP_EPISODES", "10"))
PER_EPISODE = 3
INDIA = {"Figuring Out", "WTF is…", "The Barbershop", "The Ranveer Show", "Think School", "The Neon Show", "Ankur Warikoo",
         "Akshat Shrivastava", "CA Rachana Ranade", "Zerodha Varsity", "Shark Tank India", "Labour Law Advisor", "Dostcast", "Backstage with Millionaires"}
INDIA_SHARE = 6   # of each run's episodes, this many come from Indian shows first

def load_episodes():
    s = (ROOT / "podcasts.js").read_text()
    data = json.loads(s[s.index("{"):s.rindex("}") + 1])
    eps = []
    for show, items in data.items():
        for e in items:
            if 15 * 60 <= (e.get("dur") or 0) <= 3 * 3600:
                eps.append({**e, "show": show})
    eps.sort(key=lambda e: e.get("date", ""), reverse=True)
    return eps

def models(key):
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": key})
    names = [m["name"].split("/")[-1] for m in json.loads(urllib.request.urlopen(req, timeout=60).read()).get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]
    lite = sorted([n for n in names if "flash" in n and not re.search(r"image|tts|live|audio|embed", n)],
                  key=lambda n: ("lite" not in n, "preview" in n))
    return lite[:4] or ["gemini-flash-lite-latest"]

PROMPT = ("You are picking short clips from this business podcast episode for Indian founders.\n"
          f"Find the {PER_EPISODE} most useful moments: a concrete lesson, tactic, number-backed insight or strong story.\n"
          "Each clip must make sense on its own, be 30-90 seconds long, and start at the beginning of a sentence.\n"
          "Skip intros, ads, sponsor reads and small talk.\n"
          "Return JSON: {\"clips\": [{\"start\": seconds, \"end\": seconds, \"title\": \"max 8 words\", "
          "\"why\": \"one plain line, max 18 words, on what the viewer learns\"}]}. Use only what is said in the video.")

def ask(key, m, ep):
    body = json.dumps({"contents": [{"parts": [
        {"file_data": {"file_uri": f"https://www.youtube.com/watch?v={ep['id']}"}},
        {"text": PROMPT}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2, "mediaResolution": "MEDIA_RESOLUTION_LOW"}}).encode()
    r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", data=body,
                               headers={"Content-Type": "application/json", "x-goog-api-key": key})
    res = json.loads(urllib.request.urlopen(r, timeout=600).read())
    return json.loads(res["candidates"][0]["content"]["parts"][0]["text"]).get("clips", [])

PICK = ("You choose podcast episodes for Biz/n, a business-learning app for Indian founders.\n"
        "From the numbered list, rank the episodes a founder would LEARN the most from: real founders or operators "
        "sharing how they built, sold, priced, hired, raised money, turned around or failed; concrete tactics and numbers.\n"
        "Rank low: celebrity chat, motivation, politics, news reaction, health, relationships, spirituality, general tech news.\n"
        "Return JSON: {\"ranked\": [numbers, best first]} with the best 20 only.\n\n")

def pick_best(key, ms, pool):
    """Gemini reads the titles and keeps the most useful business episodes. Falls back to newest first."""
    listing = "\n".join(f"{i + 1}. [{e['show']}] {e['title']}" for i, e in enumerate(pool))
    for m in ms:
        try:
            body = json.dumps({"contents": [{"parts": [{"text": PICK + listing}]}],
                               "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1}}).encode()
            r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", data=body,
                                       headers={"Content-Type": "application/json", "x-goog-api-key": key})
            res = json.loads(urllib.request.urlopen(r, timeout=120).read())
            nums = json.loads(res["candidates"][0]["content"]["parts"][0]["text"]).get("ranked", [])
            out = [pool[int(n) - 1] for n in nums if str(n).isdigit() and 0 < int(n) <= len(pool)]
            out = list({e["id"]: e for e in out}.values())
            if out:
                print("picked:", *[f"  [{e['show']}] {e['title'][:70]}" for e in out[:EPISODES_PER_RUN + 4]], sep="\n")
                return out
        except Exception as e:
            print("pick", m, "failed:", str(e)[:120])
    return pool

def main():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY missing")
    db = json.loads(OUT.read_text()) if OUT.exists() else {"queue": [], "approved": [], "rejected": []}
    done = {c["id"] for k in ("queue", "approved", "rejected") for c in db[k]}
    fresh = [e for e in load_episodes() if e["id"] not in done]
    ms = models(key)
    pool = [e for e in fresh if e.get("date", "") >= time.strftime("%Y-%m-%d", time.localtime(time.time() - 60 * 86400))][:80] or fresh[:80]
    best = pick_best(key, ms, pool)
    per, capped = {}, []
    for e in best:                                   # at most 2 episodes per show each week
        if per.get(e["show"], 0) < 2: capped.append(e); per[e["show"]] = per.get(e["show"], 0) + 1
    best = capped
    ind = [e for e in best if e["show"] in INDIA][:INDIA_SHARE]
    eps = ind + [e for e in best if e not in ind][:EPISODES_PER_RUN - len(ind)]
    added = 0
    for ep in eps:
        for m in ms:
            try:
                clips = ask(key, m, ep)
                break
            except Exception as e:
                print("  ", m, "failed:", str(e)[:120]); clips = None; time.sleep(5)
        if not clips:
            continue
        for c in clips[:PER_EPISODE]:
            try:
                s, e = int(float(c["start"])), int(float(c["end"]))
            except Exception:
                continue
            if not (20 <= e - s <= 120 and 0 <= s and e <= ep["dur"]):
                continue
            db["queue"].append({"id": ep["id"], "start": s, "end": e, "title": str(c.get("title", ""))[:80],
                                "why": str(c.get("why", ""))[:160], "show": ep["show"], "episode": ep["title"],
                                "suggested": time.strftime("%Y-%m-%d")})
            added += 1
        print(f"{ep['show']}: {ep['title'][:60]} -> {len(clips)} suggested")
    OUT.write_text(json.dumps(db, ensure_ascii=False, indent=1))
    print(f"queued {added} clips; queue now {len(db['queue'])}")

main()
