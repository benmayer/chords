# songsi-chords

Guitar chord shapes for chords chords-db doesn't have, worked out from each chord's notes, in chords-db's format.
One build writes the files for the songsi app and the data for the Guitar Chords Figma widget.

The plan behind it: `docs/plans/chord-generator.md` in the songsi repo. How the app uses the files:
`docs/plans/chord-shapes-app.md` there.

## What it builds

Every chord type in `TYPES` (`songsi_chords/build.py`) on all 12 roots, plain and over each of the other 11 bass
notes, minus the chords chords-db already has. For each chord it searches every playable shape and keeps up to four,
easiest first and spread up the neck.

**It ships only grips players use.** A grip is the shape of the hand, wherever it sits on the neck: F 133211 and
C 8-10-10-9-8-8 are one grip. `songsi_chords/grips.txt` lists the 7,385 grips that chords-db and jguitar use for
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

The build needs nothing else. The reference collections are only for writing `grips.txt` and for the checks in
`tools/`. They stay on this machine, in the git-ignored `reference/` folder. Never commit or ship them:

```sh
git clone https://github.com/T-vK/chord-collection.git reference/chord-collection
git clone https://github.com/szaza/guitar-chords-db-json.git reference/guitar-chords-db-json
```

`reference/jguitar-live.json` holds chords looked up by hand on jguitar.com that the T-vK scrape lacks (it covers
62 chord types). Its format is `{"Aadd#11": ["5-4-2-2-4-x", …]}`, low E first.

chords-db comes from the songsi repo: `app/assets/chords/guitar.json`.

## Build

```sh
python -m songsi_chords.build \
  --db ~/Files/Projects/songsi/app/assets/chords/guitar.json \
  --songsi out/songsi/v1 \
  --figma out/figma/chord-data.json
```

It takes a few minutes. With `--reference reference`, it ships only the shapes the collections list for each chord,
not every known grip: fewer chords (about 6,700), every shape confirmed.

To refresh the grip list after adding to `reference/`: `python tools/grips.py <guitar.json> reference/`.

## Output

`out/songsi/v1/`, for the app (`app/lib/model/chord_shapes.dart`):
- `index.json`: every generated chord by root, `{"C": ["6sus2", "m7/G", …], …}`.
- One file a root: `C.json`, `Cs.json`, `D.json`, `Eb.json` … (chords-db's keys, `#` written `s`). Each holds that
  root's chords as chords-db holds a key's, `{"6sus2": [{frets, fingers, baseFret, barres}, …], …}`.
- `aliases.json`: written type to file name, `{"m7add4": "m7add11", "M7": "maj7", "ø": "m7b5", …}`. Map a type
  through it before looking a chord up.

Frets are low E first, -1 muted and 0 open, relative to `baseFret` when it's above 1.

`out/figma/chord-data.json`, for the Figma widget: chords-db's chords first, then the generated ones, as
`{version, aliases, chords: {key: {name: [[frets, fingers, baseFret, barres], …]}}}`.

## Publish

The songsi files are served from songsi.app/chords/v1/, on Cloudflare's CDN:

1. Build, and run the tests.
2. In the songsi repo, on a `web-` branch from staging, copy `out/songsi/v1/` to `web/public/chords/v1/`. Open a PR
   into staging.
3. It goes live with the next website deploy.

A change to the files' format goes in `v2/`, with the app pointing at it (`chordShapesUrl` in `app/lib/config.dart`),
so app versions already out keep reading `v1/`.

For the Figma widget, copy `out/figma/chord-data.json` to `widget-src/chord-data.json` in its repo.

## Tests and checks

```sh
python -m pytest
```

The tests check type parsing, aliases, and that every type on three roots builds shapes with the right notes, plus
a few known shapes and fingerings.

`tools/` holds the checks used while building it, local only:
- `grips.py`: writes `songsi_chords/grips.txt` from chords-db and the collections.
- `levels_fixture.py`: shapes with their level, for the app's test of its copy of the level rule.
- `approved.py`: how many shipped shapes each reference lists.
- `check_collection.py`: generated shapes against the T-vK scrape.
- `fit_rank.py`: fits the ranking weights (`songsi_chords/rank.py`) to chords-db's first shapes.
- `contact_sheet.py`: a page drawing the shapes the way the app does, for review by eye.
