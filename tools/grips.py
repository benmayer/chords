"""Writes songsi_chords/grips.txt: every grip in chords-db and the collections in reference/, local only.

    python tools/grips.py ~/Files/Projects/songsi/app/assets/chords/guitar.json reference/
"""
import sys
from pathlib import Path

sys.path.insert(0, ".")
from songsi_chords.approved import Approved
from songsi_chords.grips import FILE, grip, write



class Every(Approved):
    """Every shape the collections list, whether or not this package reads its chord's name: a grip is a grip."""
    shapes: set = set()

    def add(self, source, symbol, frets):
        self.shapes.add(frets)


grips = {grip(f) for f in Every.load(Path(sys.argv[1]), Path(sys.argv[2])).shapes}
FILE.write_text("".join(write(g) + "\n" for g in sorted(grips)))
print(f"{FILE}: {len(grips)} grips")
