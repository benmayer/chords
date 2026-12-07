"""Fits rank.WEIGHTS to chords-db: a softmax over each chord's candidates, chords-db's voicings the positives,
its first voicing weighted most. Trains on half the roots and reports the other half.

    python tools/fit_rank.py path/to/guitar.json
"""
import json
import sys

import numpy as np

sys.path.insert(0, ".")
from songsi_chords import chordsdb, rank
from songsi_chords.compare import absolute, db_symbol
from songsi_chords.theory import parse
from songsi_chords.voicing import voicings

db = chordsdb.load(sys.argv[1])
FIRST_ONLY = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
names = None
groups = []   # (key, X, positive weights, frets, chord)
for key, types in db.items():
    for suffix, vs in types.items():
        if suffix == "alt":
            continue
        chord = parse(db_symbol(key, suffix))
        cands = voicings(chord)
        if not cands:
            continue
        index = {v.frets: i for i, v in enumerate(cands)}
        y = np.zeros(len(cands))
        for i, v in enumerate(vs):
            j = index.get(absolute(v))
            if j is not None:
                y[j] += 1.0 if i == 0 else FIRST_ONLY
        if not y.any():
            continue
        feats = [rank.features(v, chord) for v in cands]
        names = names or list(feats[0])
        X = np.array([[f[n] for n in names] for f in feats])
        groups.append((key, X, y, cands, chord, absolute(vs[0])))

train_keys = set(list(db)[::2])
train = [g for g in groups if g[0] in train_keys]
mu = np.concatenate([g[1] for g in train]).mean(0)
sd = np.concatenate([g[1] for g in train]).std(0) + 1e-9
w = np.zeros(len(names))
Zs = [((X - mu) / sd, y / y.sum()) for _, X, y, *_ in train]
lr, l2 = 0.5, 1e-3
for step in range(400):
    grad = l2 * w
    loss = 0.0
    for Z, y in Zs:
        s = Z @ w
        m = s.max()
        p = np.exp(s - m)
        z = p.sum()
        p /= z
        loss -= y @ (s - m - np.log(z))
        grad -= (y @ Z - p @ Z) / len(Zs)
    w -= lr * grad
    if step % 100 == 0:
        print(step, round(loss / len(Zs), 4))
weights = {n: float(round(w[i] / sd[i], 3)) for i, n in enumerate(names)}

rank.WEIGHTS.clear()
rank.WEIGHTS.update(weights)
for part, keys in (("train", train_keys), ("held out", set(db) - train_keys)):
    n = hit = top1 = 0
    for key, X, y, cands, chord, first in groups:
        if key not in keys:
            continue
        frets = {v.frets for v in cands}
        if first not in frets:
            continue
        n += 1
        best = rank.best(chord)
        hit += first in [v.frets for v in best]
        top1 += rank.ranked(chord)[0].frets == first
    print(f"{part}: chords-db's first voicing in our four {hit}/{n} ({hit / n:.0%}), our first {top1}/{n}")
print("WEIGHTS =", json.dumps(weights, indent=4))
