"""Kindify input processing: undo the ways people disguise or mistype words before the models see the text.

    from kindify.preprocessing import process
    r = process("u r s.t.u.p.1.d")
    r["normalized"]      -> "you are stupid"
    r["manipulations"]   -> ["separators", "leetspeak", "slang"]
    r["corrections"]     -> [(from, to, type, confidence), ...]
    r["confidence"]      -> lowest confidence of the corrections made (1.0 if only exact rules applied)
    r["changed"]         -> True if the text needed normalization

Rules:
- Nothing here decides toxicity. There is no toxic word list: word steps use general word lists (HAYAA training
  vocabulary for Arabic, the wordninja frequency list for English) and only touch tokens that are NOT known words.
- Stop words, negation (not, مش, ما, لا), quotes and punctuation are kept.
- Every step can be switched off through cfg (see config.DEFAULT), for ablation tests.
"""
import re

from .. import cleaning, translation
from . import chars, slang, words
from .config import DEFAULT

_URL_EMAIL = re.compile(r"https?://\S+|www\.\S+|\b[\w.+-]+@[\w-]+\.[\w.]+\b")
_HASHTAG = re.compile(r"#([\w\u0600-\u06FF]+)")
_MENTION = re.compile(r"(?<!\S)@([A-Za-z0-9_]{2,})")
_EDGE = re.compile(r"^([\"'«»“”‘’()\[\]{}.,;:?!،؟]*)(.*?)([\"'«»“”‘’()\[\]{}.,;:?!،؟]*)$")
_LATIN_CORE = re.compile(r"[A-Za-z0-9@$!|+']*[A-Za-z][A-Za-z0-9@$!|+']*|[A-Za-z0-9@$!|+]*[0-9@$!|+][A-Za-z][A-Za-z0-9@$!|+]*")
_AR_TOKEN = re.compile("[ء-ي\u064b-\u0652\u0640]+")
_NUMBER_UNIT = re.compile(r"\d+(?:am|pm|st|nd|rd|th|s|k|m|x|h|hr|hrs|min|mins|gb|mb|kb|kg|km|cm|mm|g|l|ml)", re.I)
# Vocative يا written joined to the next word (ياواطي, ياحبيبي). Not split: forms of the verb يأكل / يأخذ / يأتي.
_YA_VERB = ("ياكل", "ياخد", "ياخذ", "ياتي", "يامر")


def _known_en_word(w):
    return len(w) >= 2 and words.known_en(w)


def _leet(core):
    """stup1d -> stupid, h4te -> hate, $hit -> shit. Only when a reading is a real English word."""
    if core.lower() in translation.FRANCO_WORDS:
        return None
    for cand in chars.leet_candidates(core):
        for c in (cand, words.collapse_repeats_en(cand) or cand):
            if (len(c) >= 3 and words.known_en(c)) or (len(c) == 2 and words.common_en(c, 2000)):
                return c
    return None


def _merge(tokens, known, piece_ok, alphabet_re, man, cor):
    """Join broken words (stu pid, غب ي); punctuation between two tokens blocks a join."""
    groups = words.merge_groups([t[1] for t in tokens], known, piece_ok, alphabet_re)
    groups = [(i, j) for i, j in groups if all(not tokens[k][2] and not tokens[k + 1][0] for k in range(i, j))]
    if not groups: return tokens
    out, k = [], 0
    for i, j in groups:
        out.extend(tokens[k:i])
        a = " ".join(t[1] for t in tokens[i:j + 1]); b = "".join(t[1] for t in tokens[i:j + 1])
        cor.append((a, b, "broken_word", 0.9)); out.append([tokens[i][0], b, tokens[j][2]]); k = j + 1
    man.add("broken_word")
    return out + tokens[k:]


def _dotless(text, cor):
    """Dotless letters (يا ٮافه): per word, the reading that is the most frequent real word in the HAYAA training
    vocabulary (spelling only; nothing about toxicity). Without the word list, or with no known reading, a fixed map."""
    def fix(m):
        tok = m.group()
        if not chars.DOTLESS_RE.search(tok): return tok
        fallback = tok.translate(chars.DOTLESS)
        if not words.lexicon.arabic(): return fallback
        scored = [(words.ar_frequency(cleaning.normalize(c)), c) for c in chars.dotless_candidates(tok)]
        scored = [s for s in scored if s[0] > (0, 0)]
        if not scored: return fallback
        (best_n, _), best = max(scored, key=lambda s: s[0])
        total = sum(n for (n, _), _ in scored)
        conf = best_n / total if best_n else 0.7               # share of the readings seen as whole words; stem only: 0.7
        cor.append((tok, best, "dotless", round(max(conf, 0.5), 3)))
        return best
    return re.sub(r"\S+", fix, text)


def _franco_repeats(tok):
    """Stretched Franco word: shorten runs of 3+ to 2 or 1 letters, preferring a known Franco word; otherwise keep two
    of a stretched e/o (ee = ي, oo = و) and one of anything else. (The app's normalize() would cut every run to one.)"""
    if not re.search(r"(.)\1\1", tok): return None
    for cand in (re.sub(r"(.)\1{2,}", r"\1\1", tok), re.sub(r"(.)\1{2,}", r"\1", tok)):
        if cand in translation.FRANCO_WORDS: return cand
    return re.sub(r"(.)\1{2,}", r"\1", re.sub(r"([eo])\1{2,}", r"\1\1", tok))


def _latin_span(tokens, c, man, cor):
    """tokens: list of [prefix, core, suffix] for consecutive Latin tokens. Edits cores in place / returns new list."""
    # 1) leetspeak (before deciding Franco vs English: '5' is Franco خ but 'h4te' is English)
    franco_ctx = translation.looks_franco(" ".join(t[1] for t in tokens))
    if c["leetspeak"]:
        for t in tokens:
            if re.search(r"[0-9@$!|+]", t[1]) and not _NUMBER_UNIT.fullmatch(t[1]):     # 5pm, 2nd, 10k are not leet
                r = _leet(t[1])
                if r and not (franco_ctx and len(r) < 3):     # ya 3m (يا عم) is Franco, not 'ya em'
                    cor.append((t[1], r, "leetspeak", 1.0)); man.add("leetspeak"); t[1] = r
    if c["latin_case"]:
        for t in tokens:
            if t[1] != t[1].lower():
                man.add("case"); t[1] = t[1].lower()
    if c["slang"]:                                            # gr8, b4, 2day: digits here are not Franco letters
        for t in tokens:
            # gr8 / b4 (digits) and thx / pls (no vowel) would otherwise make the span look Franco
            if (re.search(r"\d", t[1]) or not re.search("[aeiou]", t[1])) and t[1] in slang.SLANG and t[1] not in translation.FRANCO_WORDS:
                rep = slang.SLANG[t[1]]; cor.append((t[1], rep, "slang", 1.0)); man.add("slang"); t[1] = rep
    span = " ".join(t[1] for t in tokens)
    if translation.looks_franco(span):
        if c["latin_repeats"]:                                # 3abeeeet -> 3abeet (عبيط), 7maaar -> 7mar
            for t in tokens:
                r = _franco_repeats(t[1])
                if r and r != t[1]:
                    cor.append((t[1], r, "repeats", 1.0)); man.add("repeats"); t[1] = r
        return tokens                                         # Franco: the converter handles it (digits are letters)
    # 2) English: repeats, broken words, slang, joined words, spelling
    if c["latin_repeats"]:
        for t in tokens:
            r = words.collapse_repeats_en(t[1])
            if r and r != t[1]:
                cor.append((t[1], r, "repeats", 1.0)); man.add("repeats"); t[1] = r
    if c["merge_broken"] and len(tokens) > 1:
        tokens = _merge(tokens, _known_en_word, lambda t: words.common_en(t) or t in ("a", "i") or t in slang.SLANG, r"[a-z]+", man, cor)
    for t in tokens:                                          # unknown token: spelling first if short, else split
        if not t[1].isalpha() or t[1] in slang.SLANG: continue   # slang is expanded below (lmao is not 'mao')
        if c["spell_latin"] and not words.known_en(t[1]):
            r = words.dedup(t[1], words.known_en)
            if r:
                cor.append((t[1], r, "spelling", 0.9)); man.add("spelling"); t[1] = r; continue
        order = ["spell", "segment"] if len(t[1]) < 8 else ["segment", "spell"]
        for kind in order:
            if kind == "segment" and c["segment_latin"]:
                parts = words.segment_en(t[1])
                if parts:
                    j = " ".join(parts); cor.append((t[1], j, "joined_words", 0.85)); man.add("joined_words"); t[1] = j; break
            if kind == "spell" and c["spell_latin"]:
                r = words.correct_en(t[1], c["spell_min_confidence"])
                if r:
                    cor.append((t[1], r[0], "spelling", round(r[1], 3))); man.add("spelling"); t[1] = r[0]; break
    if c["slang"]:
        for k, t in enumerate(tokens):
            nxt = tokens[k + 1][1].split()[0] if k + 1 < len(tokens) and tokens[k + 1][1] else ""
            ws = t[1].split()
            for q, w in enumerate(ws):
                rep = slang.expand_one(w, ws[q + 1] if q + 1 < len(ws) else nxt)
                if rep:
                    cor.append((w, rep, "slang", 1.0)); man.add("slang"); ws[q] = rep
            t[1] = " ".join(ws)
    return tokens


def _split_ya(w):
    """ياواطي -> يا واطي when the word after يا is at least 10 times more common alone than joined (HAYAA training
    counts). Confidence: share of the separate word in the two counts. Returns (text, confidence) or None."""
    if not w.startswith("يا") or len(w) < 5 or w.startswith(_YA_VERB): return None
    voc = words.lexicon.arabic(); rest = w[2:]
    joined, alone = voc.get(w, 0), voc.get(rest, 0)
    if not words.known_ar_exact(rest) or alone < 10 * joined: return None
    return "يا " + rest, round(alone / (alone + joined), 3)


def _arabic_token(tok, c, man, cor):
    w = cleaning.normalize(tok)                                       # same form as the vocabulary (no tatweel, no stretching)
    if not w or not words.lexicon.arabic():
        return tok
    if c["segment_arabic"]:
        r = _split_ya(w)
        if r:
            cor.append((w, r[0], "joined_words", r[1])); man.add("joined_words"); return r[0]
    if words.known_ar(w):
        return tok
    if c["spell_arabic"]:
        r = words.dedup(w, words.known_ar)
        if r:
            cor.append((w, r, "spelling", 0.9)); man.add("spelling"); return r
    steps = [("segment", c["segment_arabic"]), ("spell", c["spell_arabic"])]
    if len(w) < 7: steps.reverse()                             # short unknown word: more likely a typo than two words
    for kind, on in steps:
        if not on: continue
        if kind == "segment":
            parts = words.segment_ar(w)
            if parts:
                j = " ".join(parts); cor.append((w, j, "joined_words", 0.85)); man.add("joined_words"); return j
        else:
            r = words.correct_ar(w, c["spell_min_confidence"])
            if r:
                cor.append((w, r[0], "spelling", round(r[1], 3))); man.add("spelling"); return r[0]
    return tok


def process(text, cfg=None):
    c = {**DEFAULT, **(cfg or {})}
    original = "" if text is None else str(text)
    x, man, cor = original, set(), []

    def step(name, flag, fn):
        nonlocal x
        if c.get(flag, True):
            y = fn(x)
            if y != x: man.add(name); x = y

    step("unicode", "unicode", chars.unicode_clean)
    step("lookalike_letters", "latin_lookalikes",
         lambda s: re.sub(r"\S+", lambda m: m.group().translate(chars.LATIN_LOOKALIKE)
                          if re.search("[A-Za-z]", m.group()) else m.group(), s))
    step("lookalike_letters", "arabic_lookalikes", lambda s: s.translate(chars.ARABIC_LOOKALIKE))
    step("dotless_letters", "dotless", lambda s: _dotless(s, cor))
    if c["hashtags_mentions_urls"]:
        step("url_email", "hashtags_mentions_urls", lambda s: _URL_EMAIL.sub(" ", s))
        step("hashtag", "hashtags_mentions_urls", lambda s: _HASHTAG.sub(lambda m: " " + m.group(1).replace("_", " ") + " ", s))
        step("mention", "hashtags_mentions_urls",
             lambda s: _MENTION.sub(lambda m: m.group() if _leet(m.group()) else " ", s))
    step("separators", "separators", lambda s: chars.separators(s)[0])
    step("spaced_letters", "spaced_letters", lambda s: chars.spaced_letters(s)[0])

    # token pass: group consecutive Latin tokens into spans, Arabic tokens one by one
    toks = [list(_EDGE.match(t).groups()) for t in x.split()]
    if c["merge_broken"] and words.lexicon.arabic():
        kn = lambda w: words.known_ar(cleaning.normalize(w))          # pieces: stems allowed; the join must be an exact word
        toks = _merge(toks, lambda w: words.known_ar_exact(cleaning.normalize(w)), lambda w: kn(w) and len(cleaning.normalize(w)) > 1,
                      "[ء-ي\u0640]+", man, cor)
    out, i = [], 0
    while i < len(toks):
        if _LATIN_CORE.fullmatch(toks[i][1] or "-"):
            j = i
            while j < len(toks) and _LATIN_CORE.fullmatch(toks[j][1] or "-"): j += 1
            out.extend(_latin_span([t[:] for t in toks[i:j]], c, man, cor)); i = j
        else:
            t = toks[i]
            if _AR_TOKEN.fullmatch(t[1] or "-"):
                t = [t[0], _arabic_token(t[1], c, man, cor), t[2]]
            out.append(t); i += 1
    x = re.sub(r"\s+", " ", " ".join("".join(t) for t in out)).strip()
    confs = [cc[3] for cc in cor]
    return {"original": original, "normalized": x, "manipulations": sorted(man), "corrections": cor,
            "confidence": min(confs) if confs else 1.0, "changed": x != re.sub(r"\s+", " ", original).strip()}
