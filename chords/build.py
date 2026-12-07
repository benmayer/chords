"""Generates the voicings chords-db lacks and writes them as static files, one a root, and for a Figma widget.

    python -m chords.build --db guitar.json --roots out/v1 --figma out/figma/chord-data.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__
from . import chordsdb
from .approved import Approved
from .grips import Grips
from .rank import best
from .theory import KEYS, NOTE_PC, Chord, parse
from .voicing import TUNING, Voicing

# Every type generated, as written after the root, in chords-db's naming (major, minor). chords-db's own first, then
# the ones it lacks. `alt` is left out: chords-db's means a flat fifth, the usual one an altered dominant.
TYPES = [
    "major", "minor", "5", "dim", "dim7", "aug", "sus2", "sus4", "sus2sus4", "6", "m6", "69", "m69",
    "7", "m7", "maj7", "mmaj7", "7sus4", "7b5", "aug7", "7b9", "7#9", "m7b5", "maj7b5", "maj7#5", "maj7sus2",
    "mmaj7b5", "9", "m9", "maj9", "mmaj9", "9b5", "aug9", "9#11", "11", "m11", "maj11", "mmaj11", "13", "maj13",
    "add9", "madd9", "add11",
    # not in chords-db
    "sus", "6sus2", "6sus4", "7sus2", "9sus4", "13sus4", "m13", "13b9", "13#11", "7#11", "7b13", "7#5#9",
    "7b5b9", "7b9b13", "7#9b13", "m7b9", "m7#5", "m7add11", "madd11", "add#11", "maj7#11", "maj9#11", "m9b5",
    "m11b5", "mmaj7#5", "maj6", "m6add9", "add13",
]

# Spellings songs use for the types above: written -> TYPES name. Consumers map a written type through this
# before looking it up.
ALIASES = {
    "": "major", "maj": "major", "M": "major", "m": "minor", "min": "minor", "-": "minor",
    "°": "dim", "o": "dim", "°7": "dim7", "o7": "dim7", "+": "aug",
    "sus": "sus4", "7sus": "7sus4", "sus24": "sus2sus4", "2": "add9", "add2": "add9", "madd2": "madd9",
    "m(add9)": "madd9", "add4": "add11", "madd4": "madd11", "6/9": "69", "m6/9": "m69",
    "M7": "maj7", "Δ": "maj7", "Δ7": "maj7", "ma7": "maj7", "min7": "m7", "-7": "m7", "mi7": "m7",
    "ø": "m7b5", "ø7": "m7b5", "min7b5": "m7b5", "-7b5": "m7b5", "mM7": "mmaj7", "m(maj7)": "mmaj7",
    "minmaj7": "mmaj7", "+7": "aug7", "7#5": "aug7", "7+5": "aug7", "9#5": "aug9",
    "M9": "maj9", "M11": "maj11", "M13": "maj13", "min6": "m6", "-6": "m6", "min9": "m9", "-9": "m9",
    "min11": "m11", "-11": "m11", "min13": "m13", "-13": "m13", "m7add4": "m7add11", "m7(add4)": "m7add11",
    "m7(add11)": "m7add11", "maj7(#11)": "maj7#11", "M7#11": "maj7#11",
    "7(b9)": "7b9", "7(#9)": "7#9", "m7(b9)": "m7b9", "maj6": "6", "add6": "6",
    "m6add9": "m69", "add13": "6", "sus2add6": "6sus2", "6add9": "69",
    "augmaj7": "maj7#5", "+maj7": "maj7#5", "+M7": "maj7#5", "maj7+5": "maj7#5", "maj7(#5)": "maj7#5",
    "M7b5": "maj7b5", "maj7(b5)": "maj7b5", "m7(b5)": "m7b5",
}
TYPES = [t for t in TYPES if t not in ALIASES or ALIASES[t] == t]


def symbol(key: str, type_: str, bass: str | None = None) -> str:
    name = {"major": "", "minor": "m"}.get(type_, type_)
    return key + name + (f"/{bass}" if bass else "")


def db_name(type_: str, bass: str | None) -> str:
    """chords-db's name for a chord after its root key: `major`, `m7`, `/G` for C/G, `m/G`, `m7/G`."""
    if bass is None:
        return type_
    return {"major": "", "minor": "m"}.get(type_, type_) + "/" + bass


def check(v: Voicing, chord: Chord) -> None:
    """Check 1 of the plan, on every voicing written: its notes are the chord's, every required note sounds,
    the bass is lowest. A failure is a bug in the search."""
    notes = [(TUNING[s] + f) for s, f in enumerate(v.frets) if f >= 0]
    rel = {(n - chord.root) % 12 for n in notes}
    assert rel <= chord.notes, (v, chord)
    assert chord.required <= rel, (v, chord)
    assert (min(notes) - chord.root) % 12 == chord.bass, (v, chord)
    assert all(0 <= f <= 15 or f == -1 for f in v.frets), v


def generate(db: dict, approved=None) -> dict[str, dict[str, list[dict]]]:
    """Every type in TYPES on every root, plain and over each other bass note, that chords-db lacks. Given
    [approved], only the shapes it lists."""
    out: dict[str, dict[str, list[dict]]] = {k: {} for k in KEYS}
    for key in KEYS:
        have = db.get(key, {})
        for t in TYPES:
            for bass in [None] + [b for b in KEYS if NOTE_PC[b] != NOTE_PC[key]]:
                name = db_name(t, bass)
                if name in have:
                    continue
                chord = parse(symbol(key, t, bass))
                vs = best(chord, approved=approved)
                for v in vs:
                    check(v, chord)
                if vs:
                    out[key][name] = [v.to_db() for v in vs]
    return out


def write_roots(generated: dict, dest: Path) -> None:
    """The app's static files: index.json names every generated chord by root; one file a root (C.json, Cs.json
    …) holds them as guitar.json holds a key's."""
    dest.mkdir(parents=True, exist_ok=True)
    index = {k: sorted(v) for k, v in generated.items()}
    (dest / "index.json").write_text(json.dumps(index, separators=(",", ":")))
    for key, chords in generated.items():
        (dest / f"{key.replace('#', 's')}.json").write_text(json.dumps(chords, separators=(",", ":")))
    (dest / "aliases.json").write_text(json.dumps(ALIASES, ensure_ascii=False, separators=(",", ":")))


def write_figma(db: dict, generated: dict, dest: Path) -> None:
    """The widget's chord-data.json: chords-db's chords, then the generated ones, every voicing as
    [frets, fingers, baseFret, barres]."""
    out: dict[str, dict[str, list]] = {}
    for key in KEYS:
        out[key] = {}
        for source in (db.get(key, {}), generated.get(key, {})):
            for name, vs in source.items():
                out[key].setdefault(name, [[v["frets"], v["fingers"], v["baseFret"], v["barres"]] for v in vs])
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"version": __version__, "aliases": ALIASES, "chords": out},
                               ensure_ascii=False, separators=(",", ":")))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True, help="chords-db's lib/guitar.json")
    ap.add_argument("--roots", type=Path, help="folder for index.json, aliases.json and one file a root, e.g. out/v1")
    ap.add_argument("--figma", type=Path, help="the widget's chord-data.json")
    ap.add_argument("--reference", type=Path,
                    help="the collections (reference/): only shapes they list for the chord, not every known grip")
    a = ap.parse_args()
    db = chordsdb.load(a.db)
    approved = Approved.load(Path(a.db), a.reference) if a.reference else Grips.load()
    generated = generate(db, approved)
    n = sum(len(c) for c in generated.values())
    v = sum(len(x) for c in generated.values() for x in c.values())
    print(f"generated {n} chords, {v} voicings")
    if a.roots:
        write_roots(generated, a.roots)
    if a.figma:
        write_figma(db, generated, a.figma)


if __name__ == "__main__":
    main()
