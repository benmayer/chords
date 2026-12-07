"""Chord symbols to notes: which notes a voicing must sound, which it may, and which must be lowest.

A symbol is a root, a type read part by part (as songsi's pipeline reads it: `m7add4` is a minor seventh with an
added 4th) and an optional bass. Intervals are semitones above the root.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

NOTE_PC = {
    "C": 0, "B#": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "Fb": 4, "E#": 5, "F": 5, "F#": 6,
    "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11, "Cb": 11,
}
# chords-db's root keys, and the names its slash chords give their bass
KEYS = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


@dataclass(frozen=True)
class Chord:
    root: int
    required: frozenset[int]   # intervals every voicing sounds
    optional: frozenset[int]   # intervals a voicing may leave out
    bass: int                  # interval of the lowest note: 0, or the slash note's
    added_bass: bool = False   # the slash note isn't one of the chord's own: it sounds in the bass only

    @property
    def notes(self) -> frozenset[int]:
        return self.required | self.optional

    def pcs(self, intervals) -> frozenset[int]:
        return frozenset((self.root + i) % 12 for i in intervals)


_PART = re.compile(
    r"(?:no|omit)[35]|maj|Maj|ma(?=[\dj])|min|mi(?!n)|m|M|Δ|j|dim|°|ø|aug|sus[24]?|add[#b]?\d{1,2}"
    r"|[#b+\-](?:13|11|9|6|5)(?!\d)|6/9|alt|\d{1,2}|\+|o|.")
_ADDED = {2: 2, 9: 2, 4: 5, 11: 5, 6: 9, 13: 9}
_ACC = {"#": 1, "+": 1, "b": -1, "-": -1}
_DEGREE = {2: 9, 9: 9, 4: 11, 11: 11, 6: 13, 13: 13}   # an added note's number -> its degree, for alterations
_MINUS = re.compile(r"-(?=(?:13|11|9|7|6)(?!\d)|\D|$)")


class UnknownType(ValueError):
    pass


def chord_type(q: str) -> tuple[frozenset[int], frozenset[int]]:
    """A chord type as written after the root, read part by part, as (required, optional) intervals.

    Required: the root, the third or sus note, the seventh, altered notes, added notes, the top extension.
    Optional: an unaltered fifth when there is a seventh or an added note, and the 9th (and a minor chord's 11th)
    that an 11th or 13th implies.
    """
    third, fifth, seventh = 4, 7, None
    major7 = dim = power = False
    sus: set[int] = set()
    added: dict[int, int] = {}    # degree -> interval, required
    implied: dict[int, int] = {}  # degree -> interval, optional
    omit: set[str] = set()
    fifth_altered = False

    if q in ("major", "maj", "M", ""):
        q = ""
    elif q == "minor":
        q = "m"
    if _MINUS.match(q):
        third, q = 3, q[1:]
    parts = _PART.findall(q.replace("(", "").replace(")", "").replace(",", ""))
    for i, p in enumerate(parts):
        if p.startswith(("no", "omit")):
            omit.add(p[-1])
        elif p in ("maj", "Maj", "ma", "M", "Δ", "j"):
            major7 = True
            if p in ("Δ", "j"):
                seventh = 11
        elif p in ("min", "mi", "m") or (p == "-" and i == 0):
            third = 3
        elif p in ("dim", "°", "o"):
            third, fifth, dim, fifth_altered = 3, 6, True, True
        elif p == "ø":
            third, fifth, seventh, fifth_altered = 3, 6, 10, True
        elif p in ("aug", "+"):
            fifth, fifth_altered = 8, True
        elif p == "alt":
            seventh = 10
            added.update({9: 1, 99: 3})  # b9 #9; altered fifth below
            fifth, fifth_altered = 8, True
        elif p.startswith("sus"):
            sus.add(2 if p == "sus2" else 5)
        elif p.startswith("add"):
            n, acc = int(p.lstrip("add#b")), p[3]
            if n not in _ADDED:
                raise UnknownType(q)
            added[_DEGREE[n] + (100 if acc in _ACC else 0)] = (_ADDED[n] + _ACC.get(acc, 0)) % 12
            if acc in _ACC:
                implied.pop(_DEGREE[n], None)
        elif p[0] in _ACC and p[1:].isdigit():
            n = int(p[1:])
            if n == 5:
                fifth, fifth_altered = 7 + _ACC[p[0]], True
            elif n in _ADDED:
                d = _DEGREE[n]
                added[d + 100] = (_ADDED[n] + _ACC[p[0]]) % 12
                implied.pop(d, None)
                if d in added and added[d] == _ADDED[n]:
                    added.pop(d)
                if seventh is None and n in (9, 11, 13):
                    seventh = 10
            else:
                raise UnknownType(q)
        elif p in ("6/9", "69"):
            added[13] = 9
            added[9] = 2
        elif p.isdigit():
            n = int(p)
            if n == 5:
                power = True
            elif n == 7:
                seventh = 9 if dim else 10
            elif n in (9, 11, 13):
                seventh = 10 if seventh is None else seventh
                added[n] = _ADDED[n]
                if n >= 11 and not any(d % 100 == 9 for d in added if d != 9):
                    implied[9] = 2
                if n == 13:
                    implied[11] = 5
            elif n in (2, 6):
                added[_DEGREE[n]] = _ADDED[n]
            elif n == 4:
                sus.add(5)
            else:
                raise UnknownType(q)
        elif p in (" ", "/"):
            continue
        else:
            raise UnknownType(q)

    if major7 and seventh == 10:
        seventh = 11
    for d in list(implied):
        if d in added:
            implied.pop(d)

    req = {0}
    opt: set[int] = set()
    if power:
        if added or seventh is not None or sus or third == 3:
            raise UnknownType(q)
        return frozenset({0, 7}), frozenset()
    if sus:
        req |= sus
    elif "3" not in omit:
        req.add(third)
    # with no seventh or added note, the fifth is part of the sound: C without its G is C and E
    if "5" not in omit:
        (req if fifth_altered or (seventh is None and not added) else opt).add(fifth)
    if seventh is not None:
        req.add(seventh)
    req |= set(added.values())
    opt |= set(implied.values())
    opt -= req
    return frozenset(req), frozenset(opt)


_SYMBOL = re.compile(r"^([A-G][#b]?)(.*?)(?:/([A-G][#b]?))?$")


def parse(symbol: str) -> Chord:
    """`Am7/G`: root A, a minor seventh, G lowest. A bass that isn't a chord note is added to the chord."""
    s = symbol.strip().replace("♯", "#").replace("♭", "b")
    m = _SYMBOL.match(s)
    if not m:
        raise ValueError(f"not a chord symbol: {symbol!r}")
    root = NOTE_PC[m.group(1)]
    req, opt = chord_type(m.group(2))
    bass = 0
    if m.group(3):
        bass = (NOTE_PC[m.group(3)] - root) % 12
        added = bass not in req | opt
        if bass not in req:
            req = req | {bass}
            opt = opt - {bass}
        return Chord(root, req, opt, bass, added)
    return Chord(root, req, opt, bass)
