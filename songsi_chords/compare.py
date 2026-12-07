"""Check 2 of the plan: generate the chords chords-db has and see whether our choice includes its voicings.

    python -m songsi_chords.compare path/to/guitar.json
"""
from __future__ import annotations

import collections
import sys

from . import chordsdb
from .theory import parse
from .rank import best, ranked
from .voicing import TUNING


def db_symbol(key: str, suffix: str) -> str:
    if suffix == "major":
        return key
    if suffix == "minor":
        return key + "m"
    if suffix.startswith("m/"):
        return key + suffix
    return key + suffix


def absolute(v: dict) -> tuple[int, ...]:
    b = v["baseFret"]
    return tuple(f if f <= 0 or b == 1 else f + b - 1 for f in v["frets"])


def lowest_is_bass(frets, chord) -> bool:
    notes = [(TUNING[s] + f, s) for s, f in enumerate(frets) if f >= 0]
    return (min(notes)[0] - chord.root) % 12 == chord.bass


def main(path: str) -> None:
    db = chordsdb.load(path)
    stats = collections.Counter()
    ranks = []
    misses = []
    for key, types in db.items():
        for suffix, vs in types.items():
            if suffix == "alt":
                continue
            sym = db_symbol(key, suffix)
            chord = parse(sym)
            order = ranked(chord)
            top = [v.frets for v in best(chord)]
            index = {v.frets: i for i, v in enumerate(order)}
            stats["chords"] += 1
            for i, v in enumerate(vs):
                fr = absolute(v)
                found = fr in index
                stats["voicings"] += 1
                stats["found" if found else "not generated"] += 1
                if found:
                    ranks.append(index[fr])
                    stats["in our four"] += fr in top
                if i == 0:
                    stats["first"] += 1
                    if found:
                        stats["first generated"] += 1
                        if fr in top:
                            stats["first in our four"] += 1
                        else:
                            misses.append((sym, fr, top))
    for k, n in stats.items():
        print(f"{k:>22}: {n}")
    if ranks:
        ranks.sort()
        print("median rank of chords-db voicings we generate:", ranks[len(ranks) // 2])
    for m in misses[:40]:
        print(m)


if __name__ == "__main__":
    main(sys.argv[1])
