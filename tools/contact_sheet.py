"""Check 4 of the plan: a page drawing generated shapes the way the app does, for Ben to review. First the chords
the local renditions use, then every new type on one root, then a sample of slash chords. A shape jguitar also
lists is marked (local check 3); the others need Ben's yes.

    python tools/contact_sheet.py out/songsi/v1 reference/chord-collection/chords.complete.json \
        <songsi>/pipeline/data/renditions out/contact-sheet.html
"""
import collections
import html
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, ".")
from songsi_chords import chordsdb
from songsi_chords.build import ALIASES, TYPES
from songsi_chords.theory import KEYS, NOTE_PC, parse

out, coll_path, renditions, dest = (Path(a) for a in sys.argv[1:5])
gen = {k: json.loads((out / f"{k.replace('#', 's')}.json").read_text()) for k in KEYS}
coll = json.loads(coll_path.read_text())


def ident(c):
    return c.root, c.notes, c.required, c.bass


theirs = collections.defaultdict(set)
for name, vs in coll.items():
    try:
        c = parse(name)
    except Exception:
        continue
    for v in vs:
        theirs[ident(c)].add(tuple(-1 if p == "x" else int(p) for p in v["positions"]))

# the app's diagram geometry (chord_card.dart), in its 50.815 x 49 box
GX, GY, SX, SS, FY, FS, LINE, DOT, BAR = 7.26, 8.17, 1.512, 6.6543, 0.3025, 7.8642, 0.605, 3.0247, 2.117


def svg(v: dict) -> str:
    p = [f'<g transform="translate({GX},{GY})">']
    for i in range(6):
        p.append(f'<rect x="{SX + i * SS - LINE / 2:.3f}" y="{FY}" width="{LINE}" height="{5 * FS:.3f}"/>')
    for j in range(6):
        h = LINE * 2.9 if j == 0 and v["baseFret"] == 1 else LINE
        p.append(f'<rect x="{SX}" y="{FY + j * FS - LINE / 2:.3f}" width="{5 * SS:.3f}" height="{h:.3f}"/>')
    for fret in v["barres"]:
        on = [i for i in range(6) if v["frets"][i] >= fret]
        y = FY + (fret - .5) * FS
        x0, x1 = SX + on[0] * SS - SX, SX + on[-1] * SS + SX
        p.append(f'<rect x="{x0:.3f}" y="{y - BAR:.3f}" width="{x1 - x0:.3f}" height="{2 * BAR:.3f}" rx="{BAR}"/>')
    for i, f in enumerate(v["frets"]):
        x = SX + i * SS
        if f <= 0:
            y = FY - 3.6
            if f == 0:
                p.append(f'<circle cx="{x:.3f}" cy="{y}" r="1.3" fill="none" stroke="currentColor" '
                         f'stroke-width="{LINE}"/>')
            else:
                p.append(f'<path d="M{x - 1.2:.3f} {y - 1.2}l2.4 2.4m0-2.4l-2.4 2.4" stroke="currentColor" '
                         f'stroke-width="{LINE}"/>')
            continue
        if f in v["barres"]:
            continue
        cy = FY + (f - .5) * FS
        p.append(f'<circle cx="{x:.3f}" cy="{cy:.3f}" r="{DOT}"/>')
        if v["fingers"][i]:
            p.append(f'<text x="{x:.3f}" y="{cy + 1.4:.3f}" class="n">{v["fingers"][i]}</text>')
    if v["baseFret"] > 1:
        p.append(f'<text x="{36.296 + 1:.3f}" y="{FY + .5 * FS + 1.4:.3f}" class="b">{v["baseFret"]}</text>')
    p.append("</g>")
    return f'<svg viewBox="0 0 50.815 49" aria-hidden="true">{"".join(p)}</svg>'


def absolute(v):
    b = v["baseFret"]
    return tuple(f if f <= 0 or b == 1 else f + b - 1 for f in v["frets"])


def card(sym: str, key: str, name: str, note: str = "") -> str:
    vs = gen[key][name]
    known = theirs.get(ident(parse(sym)), set())
    cells = []
    for i, v in enumerate(vs, 1):
        agree = absolute(v) in known
        a = absolute(v)
        fr = ("-" if max(a) >= 10 else "").join("x" if f < 0 else str(f) for f in a)
        cells.append(
            f'<button class="shape{" ok" if agree else ""}" data-id="{html.escape(sym)} #{i} {fr}" '
            f'aria-pressed="false" title="{fr}">{svg(v)}<span class="fr">{fr}</span>'
            f'<span class="tag">{"in jguitar" if agree else "new"}</span></button>')
    sub = f'<span class="note">{html.escape(note)}</span>' if note else ""
    return f'<article><h3>{html.escape(sym)}{sub}</h3><div class="row">{"".join(cells)}</div></article>'


def lookup(sym: str):
    m = re.match(r"^([A-G][#b]?)([^/]*)(?:/([A-G][#b]?))?$", sym)
    r, t, b = m.groups()
    t = ALIASES.get(t, t)
    key = KEYS[NOTE_PC[r]]
    name = t if not b else {"major": "", "minor": "m"}.get(t, t) + "/" + KEYS[NOTE_PC[b]]
    return key, name


uses = collections.Counter()
for f in renditions.glob("*.json"):
    for x in json.loads(f.read_text())["chords"]:
        uses[x["symbol"]] += 1
songs = []
for sym, n in uses.most_common():
    try:
        key, name = lookup(sym)
    except (AttributeError, KeyError):
        continue
    if name in gen[key]:
        songs.append(card(sym, key, name, f"{n} uses"))

db_types = set(chordsdb.load(sys.argv[5])["C"]) if len(sys.argv) > 5 else set()
new_types = [t for t in TYPES if t not in db_types and t in gen["C"]]
types = [card("C" + t, "C", t) for t in new_types]

random.seed(7)
slash = [(k, n) for k in KEYS for n in gen[k] if "/" in n]
sample = [card(k + ({"": "", "m": "m"}.get(n.split("/")[0], n.split("/")[0])) + "/" + n.split("/")[1], k, n)
          for k, n in sorted(random.sample(slash, 48))]

agree = sum(1 for k in KEYS for n, vs in gen[k].items() for v in vs
            if absolute(v) in theirs.get(ident(parse(k + ({"major": "", "minor": "m"}.get(n.split("/")[0], n.split("/")[0]))
                                                     + ("/" + n.split("/")[1] if "/" in n else ""))), set()))
total = sum(len(vs) for k in KEYS for vs in gen[k].values())
chords = sum(len(gen[k]) for k in KEYS)

page = Path("tools/contact_sheet.html").read_text()
for k, v in {"SONGS": "".join(songs), "TYPES": "".join(types), "SLASH": "".join(sample),
             "N_SONGS": str(len(songs)), "N_TYPES": str(len(types)), "N_CHORDS": f"{chords:,}",
             "N_VOICINGS": f"{total:,}", "N_SLASH": f"{len(slash):,}", "N_AGREE": f"{agree / total:.0%}"}.items():
    page = page.replace("{{" + k + "}}", v)
dest.write_text(page)
print(f"{dest}: {len(songs)} song chords, {len(types)} types, {len(sample)} slash chords")
