"""Grips players use: the shapes of the hand in chords-db and jguitar, whatever chord they make. A grip is the frets
with the lowest fretted one moved to 1, so it holds wherever the hand moves on the neck; one with an open string
can't move and keeps its frets. The generator ships a shape only when its grip is one of these, so a shape is never
one nobody plays. grips.txt is written by tools/grips.py from the collections in reference/.
"""
from __future__ import annotations

from pathlib import Path

from .theory import Chord

FILE = Path(__file__).with_name("grips.txt")


def grip(frets: tuple[int, ...]) -> tuple[int, ...]:
    fretted = [f for f in frets if f > 0]
    if 0 in frets or not fretted:
        return tuple(frets)
    lo = min(fretted)
    return tuple(f - lo + 1 if f > 0 else f for f in frets)


def write(frets: tuple[int, ...]) -> str:
    return "-".join("x" if f < 0 else str(f) for f in frets)


def read(s: str) -> tuple[int, ...]:
    return tuple(-1 if p == "x" else int(p) for p in s.split("-"))


class Grips:
    def __init__(self, grips: set[tuple[int, ...]]) -> None:
        self.grips = grips

    @classmethod
    def load(cls, path: Path = FILE) -> "Grips":
        return cls({read(line) for line in path.read_text().split() if line})

    def has(self, chord: Chord, frets: tuple[int, ...]) -> bool:
        return grip(frets) in self.grips
