"""Every playable voicing of a chord on a guitar in standard tuning, with fingers and barres.

Frets here are absolute, low E string first: -1 muted, 0 open.
"""
from __future__ import annotations

from dataclasses import dataclass

from .theory import Chord

TUNING = (40, 45, 50, 55, 59, 64)   # E2 A2 D3 G3 B3 E4, as MIDI notes
MAX_FRET = 15                       # the app's guitar samples reach fret 15
SPAN = 3                            # fretted notes within four frets, as jguitar keeps them


@dataclass(frozen=True)
class Voicing:
    frets: tuple[int, ...]
    fingers: tuple[int, ...]
    barres: tuple[int, ...]   # absolute frets

    @property
    def fretted(self) -> list[int]:
        return [f for f in self.frets if f > 0]

    @property
    def low(self) -> int:
        """The lowest fretted fret, 0 when every sounding string is open."""
        return min(self.fretted, default=0)

    @property
    def base_fret(self) -> int:
        """The diagram's top row, as chords-db sets it: 1 when the shape fits the first four frets."""
        return 1 if max(self.fretted, default=0) <= 4 else self.low

    def to_db(self) -> dict:
        """chords-db's form: frets and barres relative to baseFret when it is above 1."""
        b = self.base_fret
        rel = (lambda f: f) if b == 1 else (lambda f: f - b + 1 if f > 0 else f)
        return {"frets": [rel(f) for f in self.frets], "fingers": list(self.fingers), "baseFret": b,
                "barres": [rel(f) for f in self.barres]}


def sounding(frets) -> list[int]:
    return [TUNING[s] + f for s, f in enumerate(frets) if f >= 0]


def candidates(chord: Chord) -> list[tuple[int, ...]]:
    """Fret combinations whose notes are the chord's, every required note sounding, the bass lowest, within
    four frets, at least four strings sounding (three for a power chord), open strings only when every fret is
    within the first four."""
    pcs = chord.pcs(chord.notes)
    required = chord.pcs(chord.required)
    bass = (chord.root + chord.bass) % 12
    min_strings = 3 if chord.required == {0, 7} else 4
    options = [[f for f in range(MAX_FRET + 1) if (TUNING[s] + f) % 12 in pcs] for s in range(6)]
    out: list[tuple[int, ...]] = []

    def walk(s: int, frets: list[int], lo: int, hi: int, have: frozenset[int], n: int, low: int) -> None:
        if n + (6 - s) < min_strings:
            return
        if s == 6:
            # an open string only on a diagram with the nut: under a shape higher up it reads as a mistake
            if hi > 4 and 0 in frets:
                return
            # an added bass note above the bass would be another chord tone: D7sus4/E with an E on top is D9sus4/E
            if chord.added_bass and sum(1 for i, f in enumerate(frets) if f >= 0 and (TUNING[i] + f) % 12 == bass) > 1:
                return
            if have >= required and low % 12 == bass:
                out.append(tuple(frets))
            return
        frets.append(-1)
        walk(s + 1, frets, lo, hi, have, n, low)
        frets.pop()
        for f in options[s]:
            if f > 0:
                nlo, nhi = min(lo, f), max(hi, f)
                if nhi - nlo > SPAN:
                    continue
            else:
                nlo, nhi = lo, hi
            note = TUNING[s] + f
            frets.append(f)
            walk(s + 1, frets, nlo, nhi, have | {note % 12}, n + 1, min(low, note))
            frets.pop()

    walk(0, [], 99, -1, frozenset(), 0, 999)
    return out


def finger(frets: tuple[int, ...]) -> tuple[tuple[int, ...], tuple[int, ...]] | None:
    """Fingers 1-4 for a fret combination, and its barres (absolute frets); None when it can't be played.

    A barre holds every string at its fret, and is drawn across the outermost of them, as the Figma widget draws
    it. The index can lie across the lowest fret over strings fretted higher, which other fingers hold; another
    finger lies flat only across neighbouring strings all at its fret. Fingers go up with the fret. A muted string
    between sounding ones has a fretted neighbour, whose finger damps it, and no muted neighbour.
    """
    sound = [s for s, f in enumerate(frets) if f >= 0]
    for s in range(sound[0] + 1, sound[-1]):
        if frets[s] < 0 and (frets[s + 1] < 0 or (frets[s - 1] <= 0 and frets[s + 1] <= 0)):
            return None
    fretted = sorted((f, s) for s, f in enumerate(frets) if f > 0)
    if not fretted:
        return (tuple(0 for _ in frets), ())
    lo, hi = fretted[0][0], fretted[-1][0]
    at = {}
    for f, s in fretted:
        at.setdefault(f, []).append(s)

    def can_barre(f: int) -> bool:
        ss = at[f]
        if len(ss) < 2:
            return False
        between = range(ss[0], ss[-1] + 1)
        if f == lo:
            return all(frets[s] >= f for s in between)
        return len(ss) <= 4 and all(frets[s] == f for s in between)

    options = [f for f in sorted(at) if can_barre(f)]
    usable = []
    for mask in range(1 << len(options)):
        barres = [f for i, f in enumerate(options) if mask >> i & 1]
        groups = [at[f] for f in barres] + [[s] for f, s in fretted if f not in barres]
        if len(groups) > 4:
            continue
        groups.sort(key=lambda g: (frets[g[0]], g[0]))
        nums = _numbers([frets[g[0]] for g in groups])
        if nums is not None:
            usable.append((groups, barres, nums))
    if not usable:
        return None
    # as few barres as fit, but the index across the lowest fret when three strings or more share it under
    # higher notes (xx5556), and one finger across four strings or more side by side at one fret
    wants_lo = len(at[lo]) >= 3 and hi > lo and lo in options
    wide = [f for f in options if f != lo and len(at[f]) >= 4]
    groups, barres, nums = min(usable, key=lambda u: (
        (lo not in u[1]) if wants_lo else 0,
        sum(1 for f in wide if f not in u[1]),
        len(u[1]), len(u[0])))
    fingers = [0] * 6
    for g, n in zip(groups, nums):
        for s in g:
            fingers[s] = n
    return tuple(fingers), tuple(barres)


def _numbers(group_frets: list[int]) -> list[int] | None:
    """Finger numbers for groups in fret order: from 1, one apart, a finger skipped across a gap of two frets
    when one is spare. None when two fingers would stretch more than a fret past their numbers' distance."""
    k = len(group_frets)
    spare = 4 - k
    nums = [1]
    for a, b in zip(group_frets, group_frets[1:]):
        step = 1
        if b - a >= 2 and spare > 0:
            skip = min(b - a - 1, spare)
            step += skip
            spare -= skip
        nums.append(nums[-1] + step)
    for i in range(k):
        for j in range(i + 1, k):
            if group_frets[j] - group_frets[i] > (nums[j] - nums[i]) + 1:
                return None
    return nums


def voicings(chord: Chord) -> list[Voicing]:
    out = []
    for frets in candidates(chord):
        fb = finger(frets)
        if fb is not None:
            out.append(Voicing(frets, *fb))
    return out
