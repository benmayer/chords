# chords

Guitar chord shapes for the chords [chords-db](https://github.com/tombatossals/chords-db) doesn't have, worked out
from each chord's notes, in chords-db's format. One build writes them as static files an app can load a root at a
time, and as data for a Guitar Chords Figma widget.

## Update the chords an app shows

1. Get the generator and chords-db's chords (the ones an app bundles; the build leaves them out):

   ```sh
   git clone https://github.com/benmayer/chords && cd chords
   uv sync
   curl -LO https://raw.githubusercontent.com/tombatossals/chords-db/master/lib/guitar.json
   ```

2. Make the change: a chord type in `TYPES` or a spelling in `ALIASES` (`chords/build.py`), or a rule (see below).
   Run `uv run pytest`.
3. Build straight into the folder the app serves the files from. `--roots` is that folder; the build writes the
   same 14 files into it every time (`index.json`, `aliases.json`, one file a root) and touches nothing else:

   ```sh
   uv run python -m chords.build --db guitar.json --roots <app repo>/<served folder>/v1
   ```

   Keep `v1` while the files' format stays the same. A format change goes in `v2`, with the app pointing at it, so
   app versions already out keep reading `v1`.
4. In the app's repo, check the diff and publish it the way that repo publishes its static files.

For the Figma widget, add `--figma <widget repo>/widget-src/chord-data.json`.

A full build takes a few minutes and prints how many chords and shapes it wrote.

## What it builds

Every chord type in `TYPES` (`chords/build.py`) on all 12 roots, plain and over each of the other 11 bass
notes, minus the chords chords-db already has. For each chord it searches every playable shape and keeps up to four,
easiest first and spread up the neck.

**It ships only grips players use.** A grip is the shape of the hand, wherever it sits on the neck: F 133211 and
C 8-10-10-9-8-8 are one grip. `chords/grips.txt` lists the 7,385 grips that chords-db and jguitar use for
any chord, and a shape ships only when its grip is one of them. The notes come from the chord, so this works for
chord types jguitar doesn't have.

Each shape gets a level, and a chord's shapes are listed easiest first, then up the neck:
1. Easy: no barre, three fingers or fewer, within three frets.
2. Standard: a barre or four fingers, within three frets.
3. Hard: across four frets, or a muted string inside the shape.
4. Extreme: across four frets with four fingers or a muted string inside, or two muted strings inside. Only for a
   chord that has no easier shape: they show how it can be played, not a shape to learn.

The current build has 7,843 chords and 17,680 shapes. 71% of the shapes are ones jguitar lists for that chord.

The rules a shape must meet:
- It plays only the chord's notes, plus the slash bass note.
- Every required note sounds. The fifth is optional when the chord has a seventh or an added note, and so are the
  9th under an 11th or 13th and the 11th under a 13th. The root always sounds.
- The bass is the lowest note. A slash note that isn't one of the chord's own sounds in the bass only: D7sus4/E with
  an E on top would be D9sus4/E.
- Frets 0 to 15, because the app's guitar samples stop at fret 15.
- Fretted notes fit within four frets.
- At least four strings sound (three for a power chord).
- Open strings only when the whole shape is within the first four frets.
- It can be fingered with four fingers. A barre is drawn across the strings at its fret, as the Figma widget draws
  it.

## Setup

Python 3.11 or later. The generator itself has no dependencies.

```sh
uv sync                      # or: pip install pytest numpy
```

The build reads chords-db's chords, to leave them out and to put them first in the Figma data:

```sh
curl -LO https://raw.githubusercontent.com/tombatossals/chords-db/master/lib/guitar.json
```

It needs nothing else. The reference collections are only for writing `grips.txt` and for the checks in `tools/`.
They stay on your machine, in the git-ignored `reference/` folder; don't commit or ship them:

```sh
git clone https://github.com/T-vK/chord-collection.git reference/chord-collection
git clone https://github.com/szaza/guitar-chords-db-json.git reference/guitar-chords-db-json
```

`reference/jguitar-live.json` holds chords looked up by hand on jguitar.com that the T-vK scrape lacks (it covers
62 chord types). Its format is `{"Aadd#11": ["5-4-2-2-4-x", …]}`, low E first.

## Build options

`--roots` and `--figma` as above; either can be left out. With `--reference reference`, it ships only the shapes the collections list for each chord,
not every known grip: fewer chords (about 6,700), every shape confirmed.

To refresh the grip list after adding to `reference/`: `python tools/grips.py <guitar.json> reference/`.

## Output

The `--roots` folder, static files that an app loads a root at a time:
- `index.json`: every generated chord by root, `{"C": ["6sus2", "m7/G", …], …}`.
- One file a root: `C.json`, `Cs.json`, `D.json`, `Eb.json` … (chords-db's keys, `#` written `s`). Each holds that
  root's chords as chords-db holds a key's, `{"6sus2": [{frets, fingers, baseFret, barres}, …], …}`.
- `aliases.json`: written type to file name, `{"m7add4": "m7add11", "M7": "maj7", "ø": "m7b5", …}`. Map a type
  through it before looking a chord up.

Frets are low E first, -1 muted and 0 open, relative to `baseFret` when it's above 1.

The `--figma` file, for the Figma widget: chords-db's chords first, then the generated ones, as
`{version, aliases, chords: {key: {name: [[frets, fingers, baseFret, barres], …]}}}`.

## Tests and checks

```sh
uv run pytest
```

The tests check type parsing, aliases, and that every type on three roots builds shapes with the right notes, plus
a few known shapes and fingerings.

`tools/` holds the checks used while building it, local only:
- `grips.py`: writes `chords/grips.txt` from chords-db and the collections.
- `levels_fixture.py`: shapes with their level, for the app's test of its copy of the level rule.
- `approved.py`: how many shipped shapes each reference lists.
- `check_collection.py`: generated shapes against the T-vK scrape.
- `fit_rank.py`: fits the ranking weights (`chords/rank.py`) to chords-db's first shapes.
