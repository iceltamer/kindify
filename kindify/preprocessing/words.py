"""Word-level repairs for UNKNOWN tokens only: split joined words, merge broken words, correct typos.

A token that is already a known word is never changed, so innocent words cannot be turned into other words.
Every repair is returned with a type and a confidence so the app (and the tests) can see what happened.
"""
import math
import re
from . import lexicon

AR_LETTERS = "ءآأؤإئابةتثجحخدذرزسشصضطظعغفقكلمنهوي"
MIN_AR = 3          # an Arabic word must have been seen at least this often in HAYAA training text to count as known
MIN_AR_PIECE = 30   # pieces of a split / correction targets must be at least this common


def known_ar_exact(w): return lexicon.arabic().get(w, 0) >= MIN_AR


# Arabic attaches conjunctions, prepositions, the article and pronouns to words (وبالجامعة, علاقتنا), so a word list
# of whole tokens misses many real words. A token also counts as known if a stem left after removing these is known.
AR_PREFIXES = sorted(["و", "ف", "ب", "ل", "ك", "ال", "وال", "بال", "فال", "كال", "لل", "وبال", "ولل", "س", "وس", "لي", "ي", "ت", "ن",
                     # dialect verb prefixes (Egyptian/Levantine بيكتب، حيروح، هيعمل، ماقلتش)
                     "بي", "بت", "بن", "حي", "حت", "حن", "هي", "هت", "هن", "ح", "ه", "م", "ما", "وما", "وبي", "وحي"], key=len, reverse=True)
AR_SUFFIXES = sorted(["ه", "ها", "هم", "هن", "هما", "ك", "كم", "كن", "ي", "ني", "نا", "ات", "ون", "ين", "ان", "ة", "وا", "تم", "تي", "ته", "تها", "تهم", "يه", "يها", "هو", "لي", "لك", "له", "لها"], key=len, reverse=True)


@__import__("functools").lru_cache(maxsize=50000)
def known_ar(w):
    """Known whole word, or prefix/suffix + known stem."""
    if known_ar_exact(w): return True
    for p in [""] + AR_PREFIXES:
        if not w.startswith(p): continue
        rest = w[len(p):]
        for s in [""] + AR_SUFFIXES:
            if (p or s) and rest.endswith(s):
                stem = rest[:len(rest) - len(s)] if s else rest
                if len(stem) >= 3 and known_ar_exact(stem): return True
    return False
def ar_frequency(w):
    """(exact count, best stem count) of an Arabic token in the HAYAA training vocabulary; compare as a tuple, so a
    whole word that was seen beats a stem match."""
    voc = lexicon.arabic(); best = 0
    for p in [""] + AR_PREFIXES:
        if not w.startswith(p): continue
        rest = w[len(p):]
        for s in [""] + AR_SUFFIXES:
            if (p or s) and rest.endswith(s):
                stem = rest[:len(rest) - len(s)] if s else rest
                if len(stem) >= 3: best = max(best, voc.get(stem, 0))
    return voc.get(w, 0), best


def known_en(w): return w in lexicon.english()


@__import__("functools").lru_cache(maxsize=1)
def _en_rank():
    e = lexicon.english(); return {w: i for i, w in enumerate(sorted(e, key=e.get))}


def common_en(w, max_rank=5000):
    """Short pieces (<= 3 letters) count as words only if common: the word list also holds fragments (stu, ot)."""
    return known_en(w) and (len(w) > 3 or _en_rank().get(w, 10 ** 9) <= max_rank)


def dedup(tok, known):
    """kalbb / كلبب / dumbb -> one copy of a doubled letter removed, if that gives a known word (an extra key press)."""
    for i in range(len(tok) - 1, 0, -1):
        if tok[i] == tok[i - 1]:
            c = tok[:i] + tok[i + 1:]
            if known(c): return c
    return None


# ---------------------------------------------------------------- segmentation (dynamic programming)
def _segment(tok, cost, max_len=15, min_piece=2):
    n = len(tok); best = [(0.0, -1)] + [(math.inf, -1)] * n
    for i in range(1, n + 1):
        for j in range(max(0, i - max_len), i):
            piece = tok[j:i]
            if len(piece) < min_piece: continue
            c = cost(piece)
            if c is not None and best[j][0] + c < best[i][0]:
                best[i] = (best[j][0] + c, j)
    if best[n][0] == math.inf: return None
    out, i = [], n
    while i > 0:
        j = best[i][1]; out.append(tok[j:i]); i = j
    return out[::-1]


BOUND = {"وال", "بال", "فال", "كال", "لل", "ولل", "الا", "يات", "تهم", "اتهم", "وهم", "وها", "واا", "الت", "والم"}


def segment_ar(tok):
    v = lexicon.arabic()
    if not v or len(tok) < 5 or known_ar(tok): return None
    # a 2-letter piece must be a frequent word (يا، لك، في): rarer 2-letter "words" are mostly fragments
    ok = lambda p: v.get(p, 0) >= (5000 if len(p) == 2 else 300) and p not in BOUND
    cost = lambda p: (-math.log(v[p] / 1e7) if ok(p) else None)
    parts = _segment(tok, cost)
    return parts if parts and 2 <= len(parts) <= max(2, len(tok) // 3) else None


def segment_en(tok):
    e = lexicon.english()
    if not e or len(tok) < 6 or known_en(tok): return None
    cost = lambda p: (e[p] if p in e and (len(p) > 1 or p in ("a", "i")) else None)
    parts = _segment(tok, cost, max_len=20, min_piece=1)
    if not parts or len(parts) < 2 or len(parts) > max(2, len(tok) // 3): return None
    if any(len(p) == 1 and p not in ("a", "i") for p in parts): return None
    return parts


# ---------------------------------------------------------------- spelling (Damerau-Levenshtein distance 1, SymSpell-style)
def _edits1(w, alphabet, substitute=True):
    splits = [(w[:i], w[i:]) for i in range(len(w) + 1)]
    out = set()
    for a, b in splits:
        if b: out.add(a + b[1:])                                  # deletion (stupidd -> stupid)
        if len(b) > 1: out.add(a + b[1] + b[0] + b[2:])          # transposition (stupdi -> stupid)
        for c in alphabet:
            if b and substitute: out.add(a + c + b[1:])           # substitution
            out.add(a + c + b)                                    # insertion (stpid -> stupid)
    out.discard(w)
    return out


def correct_ar(tok, min_conf):
    v = lexicon.arabic()
    if not v or len(tok) < 4 or known_ar(tok): return None
    # no letter substitutions in Arabic: they turned real but rare words into other words (تستجوب -> تستجيب)
    # Deletion only of the LAST letter: deleting inside a word turned rare real words into others (متخالف -> متخلف).
    eds = {tok[:-1]} | {tok[:i] + c + tok[i:] for i in range(len(tok) + 1) for c in AR_LETTERS} \
        | {tok[:i] + tok[i + 1] + tok[i] + tok[i + 2:] for i in range(len(tok) - 1)}
    eds.discard(tok)
    cands = {c: v[c] for c in eds if v.get(c, 0) >= MIN_AR_PIECE}
    if not cands: return None
    best = max(cands, key=cands.get); conf = cands[best] / sum(cands.values())
    return (best, conf) if conf >= min_conf else None


def correct_en(tok, min_conf):
    e = lexicon.english()
    if not e or len(tok) < 4 or known_en(tok): return None
    cands = {c: math.exp(-e[c]) for c in _edits1(tok, "abcdefghijklmnopqrstuvwxyz") if c in e}
    if not cands: return None
    best = max(cands, key=cands.get); conf = cands[best] / sum(cands.values())
    return (best, conf) if conf >= min_conf else None


def collapse_repeats_en(tok):
    """stuuuupid -> stupid, goooood -> good: try 2 then 1 copies of each run of 3+, keep the first real word."""
    if not re.search(r"([a-z])\1\1", tok): return None
    two = re.sub(r"([a-z])\1{2,}", r"\1\1", tok); one = re.sub(r"([a-z])\1{2,}", r"\1", tok)
    known = [c for c in dict.fromkeys((two, one, re.sub(r"([a-z])\1+", r"\1", tok))) if known_en(c)]
    if not known: return one
    # nooooo -> no, not the rare word 'noo': a later reading wins only if it is 10x more common (gooood stays good)
    rank = lambda c: _en_rank().get(c, 10 ** 9); best = known[0]
    for c in known[1:]:
        if rank(c) * 10 < rank(best): best = c
    return best


def merge_groups(cores, known, piece_ok, alphabet_re, max_join=4):
    """Index groups to merge: neighbours are joined when the join is a word and at least one piece is not
    (stu pid, غب ي). Two real words are never joined (i am, يا غبي). Returns [(start, end_inclusive), ...]."""
    groups, i = [], 0
    while i < len(cores):
        best = None
        j = i + 1
        while j < len(cores) and j < i + max_join and all(re.fullmatch(alphabet_re, t or "-") for t in cores[i:j + 1]):
            if known("".join(cores[i:j + 1])) and not all(piece_ok(t) for t in cores[i:j + 1]):
                best = j
            j += 1
        if best is not None:
            groups.append((i, best)); i = best + 1
        else:
            i += 1
    return groups
