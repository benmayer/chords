"""How many generated voicings a reference also lists: chords-db (songsi's guitar.json), jguitar (T-vK's scrape)
and szaza's copy of it. A voicing counts when a reference has the same frets for a chord with the same notes and
bass, under any name (Am7/G and C6/G are one chord). Local only: the references stay in reference/.

    python tools/approved.py out/songsi/v1 guitar.json reference/
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, ".")
from songsi_chords.theory import KEYS, NOTE_PC, parse

out, db_path, ref = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])


def ident(sym):
    c = parse(sym)
    return c.pcs(c.notes), (c.root + c.bass) % 12


def absolute(v):
    b = v["baseFret"]
    return tuple(f if f <= 0 or b == 1 else f + b - 1 for f in v["frets"])


refs = {name: collections.defaultdict(set) for name in ("chords-db", "jguitar", "szaza")}
shapes = {name: set() for name in refs}
skipped = collections.Counter()


def add(name, sym, frets):
    shapes[name].add(frets)
    try:
        refs[name][ident(sym)].add(frets)
    except Exception:
        skipped[name] += 1


for key, types in json.loads(db_path.read_text()).items():
    for suf, vs in types.items():
        t = {"major": "", "minor": "m"}.get(suf, suf)
        for v in vs:
            add("chords-db", key + t, absolute(v))
for sym, vs in json.loads((ref / "chord-collection/chords.complete.json").read_text()).items():
    for v in vs:
        add("jguitar", sym, tuple(-1 if p == "x" else int(p) for p in v["positions"]))
fret = {**{str(i): i for i in range(10)}, **{chr(97 + i): 10 + i for i in range(13)}, "x": -1}
for f in (ref / "guitar-chords-db-json").glob("*/*.json"):
    d = json.loads(f.read_text())
    m = re.match(r"^(.*?)(?:_([a-g]#?))?$", f.stem)
    t = {"major": "", "minor": "m"}.get(m.group(1), m.group(1))
    bass = "/" + m.group(2).upper() if m.group(2) else ""
    for p in d["positions"]:
        add("szaza", d["key"] + t + bass, tuple(fret[c] for c in p["frets"]))

song_syms = collections.Counter()
for f in Path("/Users/ben-macbook-air/Files/Projects/songsi/pipeline/data/renditions").glob("*.json"):
    for x in json.loads(f.read_text())["chords"]:
        song_syms[x["symbol"]] += 1

stats = collections.Counter()
per_chord = collections.Counter()
by_ref = collections.Counter()
approved = {}
for key in KEYS:
    for name, vs in json.loads((out / f"{key.replace('#', 's')}.json").read_text()).items():
        t, _, bass = name.partition("/")
        sym = key + {"major": "", "minor": "m"}.get(t, t) + (f"/{bass}" if bass else "")
        idt = ident(sym)
        ok = []
        for v in vs:
            fr = absolute(v)
            who = [r for r in refs if fr in refs[r].get(idt, ())]
            anywhere = [r for r in refs if fr in shapes[r]]
            stats["voicings"] += 1
            stats["approved"] += bool(who)
            stats["shape listed under another chord only"] += bool(anywhere) and not who
            for r in who:
                by_ref[r] += 1
            ok.append(bool(who))
        approved[sym] = ok
        per_chord["chords"] += 1
        per_chord["all approved" if all(ok) else "some approved" if any(ok) else "none approved"] += 1
print(dict(stats))
print(dict(per_chord))
print("approved by:", dict(by_ref), "names not parsed:", dict(skipped))
Path("out/approved.json").write_text(json.dumps(approved))
