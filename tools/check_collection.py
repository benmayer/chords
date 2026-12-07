"""Check 3 of the plan: is each generated voicing in T-vK/chord-collection (jguitar's, scraped)? Local only: the
collection lives in reference/, git-ignored, and nothing of it is written out.

    python tools/check_collection.py out/songsi/v1 reference/chord-collection/chords.complete.json
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, ".")
from songsi_chords.theory import KEYS, parse

out, coll = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())


def ident(c):
    return c.root, c.notes, c.required, c.bass


theirs = collections.defaultdict(set)
for name, vs in coll.items():
    try:
        c = parse(name)
    except Exception:
        continue
    for v in vs:
        theirs[ident(c)].add(tuple(-1 if p == "x" else int(p) for p in v["positions"]))

stats = collections.Counter()
by_type = collections.defaultdict(collections.Counter)
disagree = []
for key in KEYS:
    for name, vs in json.loads((out / f"{key.replace('#', 's')}.json").read_text()).items():
        t, _, bass = name.partition("/")
        sym = key + {"major": "", "minor": "m"}.get(t, t) + (f"/{bass}" if bass else "")
        c = parse(sym)
        known = theirs.get(ident(c))
        kind = "slash" if bass else t
        if known is None:
            stats["chords they lack"] += 1
            by_type[kind]["they lack"] += 1
            continue
        stats["chords both have"] += 1
        for i, v in enumerate(vs):
            b = v["baseFret"]
            frets = tuple(f if f <= 0 or b == 1 else f + b - 1 for f in v["frets"])
            hit = frets in known
            stats["voicings in theirs" if hit else "voicings not in theirs"] += 1
            by_type[kind]["in" if hit else "not in"] += 1
            if not hit:
                disagree.append((sym, frets))
for k, n in stats.items():
    print(f"{k:>24}: {n}")
for t, s in sorted(by_type.items(), key=lambda x: -x[1]["not in"]):
    print(f"  {t:10} {dict(s)}")
Path("out/disagree.json").write_text(json.dumps(disagree))
