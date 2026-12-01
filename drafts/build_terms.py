"""Build terms_more.js (the extra jargon dictionary) from the written drafts.

Usage: python3 drafts/build_terms.py drafts/terms_src terms_more.js

Inputs in the source folder:
  A.json ... F.json            topic entries {term, full, tags, meaning, example}
  negotiation_source.txt       lines  number|term|definition   (definitions kept word for word)
  negotiation_examples.json    {"number": "example"}
Checks: allowed tags only, no empty fields, sensible lengths, no duplicates (against the
hand-written 140 terms in jargon.html and against each other). Prints a report.
"""
import json, pathlib, re, sys

SRC = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2])
ROOT = pathlib.Path(__file__).resolve().parent.parent
TOPICS = ["Basics", "Profit & Margins", "Cash", "Pricing", "Customers", "Marketing", "Sales", "Online Selling", "Startups",
          "Funding", "Ownership", "Banking & Loans", "Accounting", "Tax & GST", "Legal", "Hiring & Team", "Operations", "Strategy"]
NEG = "Negotiation"
SUBS = [(25, "Foundations"), (50, "Preparation"), (75, "Offers & value"), (100, "Deal tactics"), (125, "Hardball"),
        (150, "Listening & questions"), (175, "Biases"), (200, "Power & trust"), (225, "Culture & teams"),
        (250, "Disputes & ADR"), (275, "Game theory"), (300, "Ethics & law"), (325, "Contracts")]
# negotiation terms that also belong to a main topic
EXTRA_TOPIC = {"Indemnity": "Legal", "Liquidated damages": "Legal", "Force majeure": "Legal", "Condition precedent": "Legal",
               "Unconscionability": "Legal", "Undue influence": "Legal", "Material adverse change (MAC)": "Legal",
               "Heads of terms": "Legal", "Exclusivity": "Legal", "Without prejudice": "Legal", "Settlement privilege": "Legal",
               "Principal-agent problem": "Ownership", "Social capital": "Strategy", "Signaling": "Strategy",
               "Asymmetric information": "Strategy", "Winner's curse": "Strategy", "Stakeholder mapping": "Strategy",
               "Weighted scoring model": "Strategy", "Endowment effect": "Customers", "Anchoring": "Pricing",
               "Contrast effect": "Pricing", "Reactive devaluation": "Customers", "Exploding offer": "Sales",
               "Cherry-picking": "Sales", "Bait and switch": "Sales", "False scarcity": "Sales"}


def key(s):
    k = re.sub(r"[^a-z0-9]", "", s.lower())
    return k[:-1] if k.endswith("s") and len(k) > 4 else k


base = open(ROOT / "terms_base.js").read()
base = base[base.index("window.BASE_TERMS ="):]
taken = {key(t[0]) for t in json.loads(base[base.index("["):base.rindex("]") + 1])}
print(f"{len(taken)} hand-written terms already in the dictionary")

out, dropped = [], []


# entries the writers themselves flagged as not standard terms; renames to the usual name
DROP = {"nondisclosure agreement (nda)", "memorandum of understanding (mou)", "anchor content", "category approval", "bridge to profitability", "product-line profitability", "customer profitability"}
RENAME = {"Concierge test": "Concierge MVP"}


def add(term, full, tags, meaning, example, where):
    term, full, meaning, example = (str(x or "").strip() for x in (term, full, meaning, example))
    term = RENAME.get(term, term)
    if term.lower() in DROP:
        dropped.append((term, where, "not a standard term")); return
    if not (2 <= len(term) <= 60 and 20 <= len(meaning) <= 330 and 15 <= len(example) <= 260):
        dropped.append((term, where, "length")); return
    if key(term) in taken:
        dropped.append((term, where, "duplicate")); return
    taken.add(key(term))
    out.append([term, full, tags, meaning, example])


# 1) negotiation (from the glossary you supplied)
ex = {}
for f in ("negotiation_examples.json", "negotiation_examples2.json"):
    if (SRC / f).exists():
        ex.update(json.loads((SRC / f).read_text()))
lines = []
for f in ("negotiation_source.txt", "negotiation_source2.txt"):
    if (SRC / f).exists():
        lines += (SRC / f).read_text().splitlines()
if lines:
    for line in sorted((l for l in lines if l.strip()), key=lambda l: int(l.split("|", 1)[0])):
        num, term, meaning = line.split("|", 2)
        n = int(num); sub = next(name for lim, name in SUBS if n <= lim)
        full = ""
        m = re.match(r"^(.{6,70}?)[;:]\s+(.*)$", meaning)
        if term.isupper() and m:
            full, meaning = m.group(1), m.group(2)[0].upper() + m.group(2)[1:]
        tags = [NEG, f"{NEG} › {sub}"] + ([EXTRA_TOPIC[term]] if term in EXTRA_TOPIC else [])
        add(term, full, tags, meaning, ex.get(num, ""), f"negotiation #{n}")

# 2) topic entries from the helpers
for f in sorted(SRC.glob("[A-F].json")):
    for e in json.loads(f.read_text()):
        tags = [t for t in e.get("tags", []) if t in TOPICS]
        if not tags:
            dropped.append((e.get("term", "?"), f.name, "bad tags")); continue
        add(e.get("term"), e.get("full"), tags[:2], e.get("meaning"), e.get("example"), f.name)

# 3) report
print(f"\n{len(out)} new terms ready, {len(dropped)} dropped")
for t, w, why in dropped[:40]:
    print(f"  dropped {t!r} ({w}): {why}")
counts = {t: sum(1 for e in out if t in e[2]) for t in TOPICS + [NEG]}
for t, c in counts.items():
    print(f"  {t:18} {c:4}  {'OK' if c >= 50 else 'LOW'}")

OUT.write_text("/* Extra jargon terms: [term, full form, [tags], meaning, example]. Built by drafts/build_terms.py */\n"
               "window.MORE_TERMS = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("],[", "],\n[") + ";\n")
print(f"\nwrote {OUT} ({OUT.stat().st_size // 1024} KB)")
