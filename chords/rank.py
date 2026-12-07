"""Which voicings to show: the easiest first, then a few spread up the neck, as chord books and chords-db do."""
from __future__ import annotations

from .theory import Chord
from .voicing import TUNING, Voicing, voicings

KEEP = 4


def features(v: Voicing, chord: Chord) -> dict[str, float]:
    """What the ranking weighs, for one voicing of [chord]."""
    frets = v.frets
    sound = [s for s, f in enumerate(frets) if f >= 0]
    pcs = [((TUNING[s] + frets[s]) - chord.root) % 12 for s in sound]
    fretted = v.fretted
    lo, hi = (min(fretted), max(fretted)) if fretted else (0, 0)
    open_pos = hi <= 4
    opens = sum(1 for f in frets if f == 0)
    third = {3, 4} & set(chord.required)
    full_barre = bool(v.barres) and v.barres[0] == lo and sum(1 for f in frets if f >= lo) >= 5
    return {
        "fingers": len({f for f in v.fingers if f}),
        "strings": len(sound),
        "inner_mutes": sum(1 for s in range(sound[0], sound[-1] + 1) if frets[s] < 0),
        "top_muted": 5 - sound[-1],
        "bottom_muted": sound[0],
        "span": hi - lo,
        "barres": len(v.barres),
        "full_barre": float(full_barre),
        "root_doubled": float(pcs.count(0) >= 2),
        "third_doubled": float(any(pcs.count(t) >= 2 for t in third)),
        "optional_sounding": len(set(pcs) & chord.optional),
        "open_position": float(open_pos),
        "open_strings": opens,
        "fretted": len(fretted),
        "position": lo / 12,
        "root_on_top": float(pcs[-1] == 0),
        "e_a_shape": float(full_barre and sound[0] in (0, 1) and pcs[0] == 0),
        "highest_fret": hi / 12,
        "notes_doubled": len(pcs) - len(set(pcs)),
        "fifth_in_bass_strings": float(7 in pcs[:2] and chord.bass == 0),
        "finger_stretch": max((abs(frets[a] - frets[b]) - abs(v.fingers[a] - v.fingers[b])
                               for a in range(6) for b in range(6)
                               if frets[a] > 0 and frets[b] > 0), default=0),
    }


# fitted to chords-db's first voicings (tools/fit_rank.py); they order voicings that tie on [order]'s first keys
WEIGHTS = {
    "fingers": -0.096, "strings": 0.96, "inner_mutes": -1.794, "top_muted": -0.328, "bottom_muted": 1.38,
    "span": -0.655, "barres": -1.237, "full_barre": 1.645, "root_doubled": 1.188, "third_doubled": -0.01,
    "optional_sounding": 1.943, "open_position": 0.453, "open_strings": 0.215, "fretted": 0.464, "position": -4.191,
    "root_on_top": 0.113, "e_a_shape": -1.294, "highest_fret": -4.155, "notes_doubled": -0.053,
    "fifth_in_bass_strings": 0.577, "finger_stretch": -1.225,
}


def cost(v: Voicing, chord: Chord) -> float:
    """Lower is easier and more usual."""
    return -sum(WEIGHTS.get(k, 0.0) * x for k, x in features(v, chord).items())


def order(v: Voicing, chord: Chord) -> tuple:
    """Open position first, then no muted string inside the shape, more strings, fewer fingers, then the fitted
    cost. With these first, the shapes everyone knows come first (C x32010, G 320003, F 133211, D7/F# 200212);
    on chords-db as a whole its first voicing is in our four for 55% of chords, against 61% for the fitted cost
    alone, which picks x32013 for C and 320033 for G."""
    f = features(v, chord)
    return (not f["open_position"], f["inner_mutes"], -f["strings"], f["fingers"], cost(v, chord), v.low, v.frets)


def ranked(chord: Chord) -> list[Voicing]:
    return sorted(voicings(chord), key=lambda v: order(v, chord))


def difficulty(v: Voicing) -> int:
    """1 easy: no barre, three fingers or fewer, within three frets (C x32010, Am7 x02010). 2 standard: a barre or
    four fingers, within three frets (F 133211, Bm7 x24232). 3 hard: across four frets, or a muted string inside
    the shape. 4 extreme: across four frets with four fingers or a muted string inside, or two muted inside."""
    fretted = v.fretted
    if not fretted:
        return 1
    span = max(fretted) - min(fretted)
    sound = [s for s, f in enumerate(v.frets) if f >= 0]
    inner = sum(1 for s in range(sound[0], sound[-1]) if v.frets[s] < 0)
    fingers = len({f for f in v.fingers if f})
    if inner >= 2 or (span >= 3 and (inner or fingers == 4)):
        return 4
    if span >= 3 or inner:
        return 3
    if v.barres or fingers == 4:
        return 2
    return 1


def best(chord: Chord, keep: int = KEEP, approved=None) -> list[Voicing]:
    """The easiest voicing, then the easiest in other places on the neck (lowest frets at least three apart),
    up to [keep], easiest first and then up the neck. Extreme shapes only for a chord that has no other: they show
    how it can be played, not a shape to learn. Given [approved] (grips.Grips or approved.Approved), only shapes
    it holds."""
    shapes = [v for v in ranked(chord) if approved is None or approved.has(chord, v.frets)]
    usual = [v for v in shapes if difficulty(v) < 4]
    chosen: list[Voicing] = []
    for v in usual or shapes:
        if all(abs(v.low - c.low) >= 3 for c in chosen):
            chosen.append(v)
            if len(chosen) == keep:
                break
    return sorted(chosen, key=lambda v: (difficulty(v), v.low, v.frets))
