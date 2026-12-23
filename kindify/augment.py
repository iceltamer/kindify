"""Noisy copies of texts for training (applied to Safe AND Toxic texts alike, so noise itself does not mean toxic).

Each function takes (text, rng) and returns a new text; `augment` picks one or two at random.
"""
import random
import re

from .preprocessing.chars import AR

_LEET_OUT = {"o": "0", "i": "1", "e": "3", "a": "4", "s": "5", "t": "7"}
_AR_LOOK = {"ي": "ی", "ك": "ک", "ه": "ہ", "ب": "ٮ", "ف": "ڡ", "ق": "ٯ", "ن": "ں"}
_LAT_LOOK = {"a": "а", "e": "е", "o": "о", "p": "р", "c": "с", "x": "х", "i": "і"}
_WORD = re.compile(f"[{AR}A-Za-z]{{3,}}")


def _pick_word(x, rng):
    ws = list(_WORD.finditer(x))
    return rng.choice(ws) if ws else None


def _on_word(x, rng, fn):
    m = _pick_word(x, rng)
    return x if m is None else x[:m.start()] + fn(m.group()) + x[m.end():]


def repeat(x, rng):      return _on_word(x, rng, lambda w: (lambda i: w[:i] + w[i] * rng.randint(2, 5) + w[i + 1:])(rng.randrange(len(w))))
def delete(x, rng):      return _on_word(x, rng, lambda w: (lambda i: w[:i] + w[i + 1:])(rng.randrange(len(w))))
def swap(x, rng):        return _on_word(x, rng, lambda w: (lambda i: w[:i] + w[i + 1] + w[i] + w[i + 2:])(rng.randrange(len(w) - 1)))
def case(x, rng):        return "".join(ch.upper() if rng.random() < 0.5 else ch.lower() for ch in x)
def symbols(x, rng):     return _on_word(x, rng, lambda w: rng.choice([".", "_", "*", "-"]).join(w))
def spaces(x, rng):      return _on_word(x, rng, lambda w: " ".join(w))
def join_words(x, rng):  return re.sub(r"\s+", "", x, count=rng.randint(1, 3))
def leet(x, rng):        return _on_word(x, rng, lambda w: "".join(_LEET_OUT.get(ch, ch) if rng.random() < 0.6 else ch for ch in w))
def lookalike(x, rng):   return _on_word(x, rng, lambda w: "".join({**_AR_LOOK, **_LAT_LOOK}.get(ch, ch) for ch in w))
def emoji_inside(x, rng): return _on_word(x, rng, lambda w: (lambda i: w[:i] + rng.choice("😂🙂🔥") + w[i:])(rng.randrange(1, len(w))))

ALL = [repeat, delete, swap, case, symbols, spaces, join_words, leet, lookalike, emoji_inside]


def augment(x, rng=None, k=None):
    rng = rng or random.Random(0)
    fns = rng.sample(ALL, k or rng.choice([1, 1, 2]))
    for f in fns: x = f(x, rng)
    return x
