"""chords-db's guitar chords (github.com/tombatossals/chords-db, MIT) as {key: {suffix: [voicing]}}, keys C, C#, D,
Eb …: read from its lib/guitar.json, or from a copy already in that form."""
from __future__ import annotations

import json
from pathlib import Path

_KEYS = {"Csharp": "C#", "Fsharp": "F#"}
_FIELDS = ("frets", "fingers", "baseFret", "barres")


def load(path: Path | str) -> dict[str, dict[str, list[dict]]]:
    d = json.loads(Path(path).read_text())
    if "chords" not in d:
        return d
    return {_KEYS.get(key, key): {c["suffix"]: [{f: p[f] for f in _FIELDS} for p in c["positions"]] for c in chords}
            for key, chords in d["chords"].items()}
