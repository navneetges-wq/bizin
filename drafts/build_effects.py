"""Build effects_more.js (extra business-psychology effects) from drafts/terms_src/effects_new.json.
Usage: python3 drafts/build_effects.py drafts/terms_src/effects_new.json effects_more.js
Skips names already in effects.js and prints how many each group has in total."""
import json, pathlib, re, sys, collections
SRC, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
ROOT = pathlib.Path(__file__).resolve().parent.parent
b = (ROOT / "effects.js").read_text(); b = b[b.index("window.EFFECTS_BASE ="):]
base = json.loads(b[b.index("["):b.rindex("]") + 1])
seen = {re.sub(r"[^a-z]", "", e[0].lower()) for e in base}
out = []
for e in json.loads(SRC.read_text()):
    k = re.sub(r"[^a-z]", "", e["name"].lower())
    if k in seen or e["group"] not in ("Selling", "Customers", "Decisions", "Teams", "Pricing"): continue
    seen.add(k); out.append([e["name"], e["group"], e["effect"], e["use"]])
tot = collections.Counter([e[1] for e in base] + [e[1] for e in out])
print(len(out), "new effects;", dict(tot))
OUT.write_text("/* Extra business-psychology effects: [name, group, what happens, how to use it] */\nwindow.MORE_EFFECTS = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("],[", "],\n[") + ";\n")
