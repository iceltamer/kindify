"""Batches 11 + 12 pairs -> retraining/data/pairs_b11.csv (same columns as pairs_all.csv).

Rejects a pair if either text has character 3-gram similarity >= 0.35 to any test sentence (the Extreme Testing
Suite and every set in eval/), then splits by pair: 70% train / 15% validation / 15% test (seed 42).
"""
import random, sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; DATA = HERE.parent / "data"
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(DATA))
import re
def norm(x):    # same normalisation as build_pairs.py (not imported: importing it rebuilds pairs_all.csv)
    x = re.sub("[\u064b-\u0652\u0670\u0640]", "", str(x))
    x = re.sub("[\u0623\u0625\u0622\u0671]", "\u0627", x).replace("\u0649", "\u064a").replace("\u0629", "\u0647")
    x = re.sub(r"[^\w\s]", " ", x)
    return re.sub(r"\s+", " ", x).strip()
def grams(x, n=3):
    x = " " + norm(x) + " "
    return {x[i:i + n] for i in range(len(x) - n + 1)}
def jac(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0
from extreme_suite import CASES
from pairs_b11_gaps import PAIRS as P11
from pairs_b12_diverse import PAIRS as P12
PAIRS = [p + ('pairs_b11_gaps',) for p in P11] + [p + ('pairs_b12_diverse',) for p in P12]
seen = set(); PAIRS = [p for p in PAIRS if not (p[2] in seen or p[3] in seen or seen.update({p[2], p[3]}))]
tests = [c[0] if isinstance(c, (tuple, list)) else c for c in CASES]
for f in (ROOT / "eval").glob("*.csv"): tests += pd.read_csv(f).text.astype(str).tolist()
TG = [grams(t) for t in tests]
keep, rej = [], []
for i, (cat, dia, tox, safe, bt) in enumerate(PAIRS):
    sim = max(max(jac(grams(x), g) for g in TG) for x in (tox, safe))
    (rej if sim >= 0.35 else keep).append((i, cat, dia, tox, safe, sim, bt))
random.seed(42); random.shuffle(keep); n = len(keep)
rows = []
for k, (i, cat, dia, tox, safe, sim, bt) in enumerate(keep):
    split = "train" if k < 0.7 * n else "validation" if k < 0.85 * n else "test"
    for lab, txt in ((1, tox), (0, safe)):
        rows.append(dict(pair_id=11000 + i, group=11000 + i, split=split, category=cat, dialect=dia, label=lab,
                         text=txt, batch=bt, suite_sim=sim))
d = pd.DataFrame(rows); d.to_csv(DATA / "pairs_b11.csv", index=False, encoding="utf-8-sig")
print(f"{len(PAIRS)} pairs, rejected {len(rej)} as too close to a test sentence, kept {n}")
print("by dialect:", d[d.label == 1].dialect.value_counts().to_dict())
print("by category:", d[d.label == 1].category.value_counts().to_dict())
print(d.groupby(["split", "label"]).size().unstack())
