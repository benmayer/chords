import pytest

from songsi_chords.build import ALIASES, TYPES, check, symbol
from songsi_chords.rank import best
from songsi_chords.theory import parse
from songsi_chords.voicing import finger, voicings


def test_types_read_as_written():
    c = parse("Cm7add4")
    assert c.required == {0, 3, 5, 10} and c.optional == {7}
    c = parse("A6sus2")
    assert c.required == {0, 2, 9}
    assert parse("Aadd#11").required == {0, 4, 6}
    assert parse("Am7b9").required == {0, 1, 3, 10}
    assert parse("C13").optional == {2, 5, 7}


def test_slash_bass_is_lowest_and_added():
    c = parse("Am7/G")
    assert c.bass == 10
    c = parse("C/B")
    assert c.bass == 11 and 11 in c.required


def test_an_added_bass_sounds_in_the_bass_only():
    shapes = {v.frets for v in voicings(parse("D7sus4/E"))}
    assert (0, 0, 0, 0, 1, 3) in shapes
    assert (0, 0, 0, 0, 1, 0) not in shapes   # the E on top makes it D9sus4/E
    assert (3, 3, 2, 0, 1, 0) in {v.frets for v in voicings(parse("C/G"))}   # G is C's own: it can double


def test_aliases_name_the_same_notes():
    for written, name in ALIASES.items():
        a, b = parse("C" + written), parse(symbol("C", name))
        assert (a.required, a.optional) == (b.required, b.optional), written


@pytest.mark.parametrize("t", TYPES)
def test_every_type_has_voicings_that_pass_the_theory_check(t):
    for key in ("C", "F#", "Bb"):
        chord = parse(symbol(key, t))
        vs = best(chord)
        assert vs, symbol(key, t)
        for v in vs:
            check(v, chord)


def test_open_chords_come_first():
    assert best(parse("C"))[0].frets == (-1, 3, 2, 0, 1, 0)
    assert best(parse("Am"))[0].frets == (-1, 0, 2, 2, 1, 0)


def test_fingering():
    assert finger((1, 3, 3, 2, 1, 1)) == ((1, 3, 4, 2, 1, 1), (1,))      # F barre
    assert finger((0, 2, 2, 1, 0, 0)) == ((0, 2, 3, 1, 0, 0), ())         # E
    assert finger((-1, -1, 5, 5, 5, 6))[1] == (5,)                        # index across the lowest fret
    assert finger((-1, 3, -1, -1, 1, 0)) is None                          # two muted strings side by side
    assert finger((1, 3, 3, 3, -1, 3)) is None                            # five notes, no barre the app can draw


def test_difficulty():
    from songsi_chords.rank import difficulty
    from songsi_chords.voicing import Voicing
    shape = lambda frets: Voicing(frets, *finger(frets))
    assert difficulty(shape((-1, 3, 2, 0, 1, 0))) == 1   # C
    assert difficulty(shape((1, 3, 3, 2, 1, 1))) == 2    # F
    assert difficulty(shape((-1, 4, 6, 7, 6, 4))) == 4  # four fingers across four frets
    shapes = best(parse("C"))
    assert [difficulty(v) for v in shapes] == sorted(difficulty(v) for v in shapes)


def test_grips_hold_anywhere_on_the_neck():
    from songsi_chords.grips import Grips, grip
    assert grip((1, 3, 3, 2, 1, 1)) == grip((8, 10, 10, 9, 8, 8)) == (1, 3, 3, 2, 1, 1)
    assert grip((-1, 3, 2, 0, 1, 0)) == (-1, 3, 2, 0, 1, 0)   # an open string can't move
    grips = Grips.load()
    assert grips.has(parse("F"), (1, 3, 3, 2, 1, 1)) and grips.has(parse("C"), (8, 10, 10, 9, 8, 8))


def test_extreme_shapes_only_when_there_is_no_other():
    from songsi_chords.rank import difficulty
    for sym in ("C", "Am7/G", "Cm7add4", "Aadd#11", "Bbm7b5/E"):
        levels = [difficulty(v) for v in best(parse(sym))]
        assert 4 not in levels or set(levels) == {4}, sym
