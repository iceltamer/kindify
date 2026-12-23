"""Word lists used to decide whether a token is a real word, and to split or correct unknown tokens.

- Arabic: word counts from HAYAA's *training* split (built by tools/build_ar_vocab.py, kept local).
  No validation or test text is used. If the file is missing, the Arabic word steps are skipped.
- English: the word list that ships with `wordninja` (ranked by frequency). If it is missing, the English word
  steps are skipped.
"""
import gzip, math
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


@lru_cache(maxsize=1)
def arabic():
    p = DATA / "ar_vocab.tsv.gz"
    if not p.exists():
        return {}
    out = {}
    with gzip.open(p, "rt", encoding="utf-8") as f:
        for line in f:
            w, c = line.rstrip("\n").split("\t"); out[w] = int(c)
    return out


@lru_cache(maxsize=1)
def english():
    """word -> cost (-log probability, Zipf by rank, as wordninja uses). Lower = more common."""
    try:
        import wordninja
        lm = wordninja.DEFAULT_LANGUAGE_MODEL
        return dict(lm._wordcost)
    except Exception:
        return {}


def ar_cost(w):
    v = arabic(); n = v.get(w, 0)
    return None if n == 0 else -math.log(n / 1e7)
