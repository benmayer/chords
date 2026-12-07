"""Writes shapes with their difficulty level, for the app's test of its copy of rank.difficulty: every chords-db
shape on C and F#, and 50 generated shapes of each level.

    python tools/levels_fixture.py ~/Files/Projects/songsi/app/assets/chords/guitar.json out/songsi/v1 \\
        ~/Files/Projects/songsi/app/test/fixtures/chord_levels.json
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, ".")
from songsi_chords.approved import absolute
from songsi_chords.rank import difficulty
from songsi_chords.theory import KEYS
from songsi_chords.voicing import Voicing

db_path, out, dest = (Path(a) for a in sys.argv[1:4])


def level(v: dict) -> int:
    b = v["baseFret"]
    return difficulty(Voicing(absolute(v), tuple(v["fingers"]), tuple(x if b == 1 else x + b - 1 for x in v["barres"])))


rows = []
db = json.loads(db_path.read_text())
for key in ("C", "F#"):
    for vs in db[key].values():
        rows += [{**v, "level": level(v)} for v in vs]
by_level: dict[int, list] = {1: [], 2: [], 3: [], 4: []}
for key in KEYS:
    for vs in json.loads((out / f"{key.replace('#', 's')}.json").read_text()).values():
        for v in vs:
            by_level[level(v)].append({**v, "level": level(v)})
rnd = random.Random(5)
for vs in by_level.values():
    rows += rnd.sample(vs, min(50, len(vs)))
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text("[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n]\n")
print(f"{dest}: {len(rows)} shapes")
