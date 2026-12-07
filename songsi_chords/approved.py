"""Approved shapes: the ones chords-db, jguitar (T-vK's scrape, plus reference/jguitar-live.json for chords
looked up on the site that the scrape lacks) or szaza's copy of it list for a chord with the
same notes and bass, under any name (Am7/G and C6/G are one chord). The collections stay on this machine, in the
git-ignored reference/ folder.
"""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

from . import chordsdb
from .theory import Chord, parse

Key = tuple[frozenset[int], int]
_FRET = {**{str(i): i for i in range(10)}, **{chr(97 + i): 10 + i for i in range(13)}, "x": -1}


def key(c: Chord) -> Key:
    return c.pcs(c.notes), (c.root + c.bass) % 12


def absolute(v: dict) -> tuple[int, ...]:
    b = v["baseFret"]
    return tuple(f if f <= 0 or b == 1 else f + b - 1 for f in v["frets"])


class Approved:
    def __init__(self) -> None:
        self.by_chord: dict[Key, set[tuple[int, ...]]] = collections.defaultdict(set)
        self.sources: dict[tuple[Key, tuple[int, ...]], set[str]] = collections.defaultdict(set)

    def add(self, source: str, symbol: str, frets: tuple[int, ...]) -> None:
        try:
            k = key(parse(symbol))
        except Exception:
            return
        self.by_chord[k].add(frets)
        self.sources[(k, frets)].add(source)

    def has(self, chord: Chord, frets: tuple[int, ...]) -> bool:
        return frets in self.by_chord.get(key(chord), ())

    def shapes(self, chord: Chord) -> set[tuple[int, ...]]:
        return self.by_chord.get(key(chord), set())

    @classmethod
    def load(cls, chords_db: Path, reference: Path) -> "Approved":
        a = cls()
        for k, types in chordsdb.load(chords_db).items():
            for suffix, vs in types.items():
                if suffix == "alt":
                    continue
                t = {"major": "", "minor": "m"}.get(suffix, suffix)
                for v in vs:
                    a.add("chords-db", k + t, absolute(v))
        jg = reference / "chord-collection/chords.complete.json"
        if jg.exists():
            for symbol, vs in json.loads(jg.read_text()).items():
                for v in vs:
                    a.add("jguitar", symbol, tuple(-1 if p == "x" else int(p) for p in v["positions"]))
        live = reference / "jguitar-live.json"
        if live.exists():
            for symbol, shapes in json.loads(live.read_text()).items():
                if symbol.startswith("_"):
                    continue
                for shape in shapes:
                    a.add("jguitar", symbol, tuple(-1 if p == "x" else int(p) for p in shape.split("-")))
        for f in sorted((reference / "guitar-chords-db-json").glob("*/*.json")):
            d = json.loads(f.read_text())
            m = re.match(r"^(.*?)(?:_([a-g]#?))?$", f.stem)
            t = {"major": "", "minor": "m"}.get(m.group(1), m.group(1))
            bass = "/" + m.group(2).upper() if m.group(2) else ""
            for p in d["positions"]:
                a.add("szaza", d["key"] + t + bass, tuple(_FRET[c] for c in p["frets"]))
        return a
