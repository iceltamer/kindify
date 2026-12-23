"""Character-level normalization: Unicode, look-alike letters, separators, leetspeak."""
import re
import unicodedata

AR = "ء-ي"
INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060\ufeff\u00ad]")
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27bf\u2b00-\u2bff\ufe0f\u200d]")
# Greek / Cyrillic letters that look like Latin ones (NFKC does not map these)
LATIN_LOOKALIKE = str.maketrans({
    "α": "a", "ο": "o", "υ": "u", "ε": "e", "ι": "i", "κ": "k", "ν": "v", "ρ": "p", "τ": "t", "χ": "x", "у": "y",
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "і": "i", "ј": "j", "ѕ": "s", "ԁ": "d", "һ": "h",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T", "Х": "X",
    "Ι": "I", "Ο": "O", "Α": "A", "Β": "B", "Ε": "E", "Κ": "K", "Μ": "M", "Ν": "N", "Τ": "T", "Χ": "X", "Υ": "Y"})
# Persian / Urdu letters that look like Arabic ones
ARABIC_LOOKALIKE = str.maketrans({"ی": "ي", "ې": "ي", "ێ": "ي", "ے": "ي", "ک": "ك", "ڪ": "ك", "گ": "ك", "ہ": "ه",
                                  "ھ": "ه", "ۀ": "ه", "ە": "ه", "ۃ": "ة", "ٱ": "ا", "ٲ": "ا", "ٳ": "ا", "ڤ": "ف",
                                  "پ": "ب", "چ": "ج", "ژ": "ز", "ۆ": "و", "ۇ": "و", "ۈ": "و", "ٶ": "ؤ", "ٸ": "ئ"})
DOTLESS = str.maketrans({"ٮ": "ب", "ڡ": "ف", "ٯ": "ق", "ں": "ن", "ٻ": "ب", "ڽ": "ن"})   # fallback (no word list)
# A dotless letter only shows the letter's skeleton: ٮ can be ب ت ث ن ي (يا ٮافه = تافه, ٮهيم = بهيم), ڡ can be ف ق.
DOTLESS_OPTIONS = {"ٮ": "بتثني", "ڡ": "فق", "ٯ": "ق", "ں": "ن", "ٻ": "ب", "ڽ": "ن"}
DOTLESS_RE = re.compile("[" + "".join(DOTLESS_OPTIONS) + "]")


def dotless_candidates(tok, limit=625):
    """All readings of a token with each dotless letter replaced by a letter of the same skeleton."""
    outs = [""]
    for ch in tok:
        outs = [o + c for o in outs for c in DOTLESS_OPTIONS.get(ch, ch)]
        if len(outs) > limit:
            return []
    return outs
LEET = {"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "i", "|": "l", "+": "t"}
SEP = r"[.·_\-*+~|/\\^'`\"•°]"
_SEP_AR = re.compile(f"(?<=[{AR}]){SEP}+(?=[{AR}])")
_SEP_LAT = re.compile(rf"(?<=[A-Za-z]){SEP}+(?=[A-Za-z])")
_EMOJI_IN_WORD = re.compile(f"(?<=[{AR}A-Za-z])(?:{EMOJI.pattern})+(?=[{AR}A-Za-z])")
_SPACED_AR = re.compile(f"(?<!\\S)(?:[{AR}] +){{2,}}[{AR}](?!\\S)")
_SPACED_LAT = re.compile(r"(?<!\S)(?:[A-Za-z0-9@$!] +){3,}[A-Za-z0-9@$!](?!\S)")   # 4+ single characters


def unicode_clean(x):
    return INVISIBLE.sub("", unicodedata.normalize("NFKC", x))


def separators(x):
    """s.t.u.p.i.d / غ_ب_ي / st*up*id -> joined; an emoji inside a word is removed. Returns (text, changed)."""
    y = _EMOJI_IN_WORD.sub("", x)
    y = _SEP_AR.sub("", y)
    # Latin: only remove separators between single letters or inside a token that has 2+ separators,
    # so normal hyphenated words (well-known) and URLs are left alone.
    # Only separators BETWEEN characters count, so quotes around a word ("stupid") are kept (reported speech).
    inner = re.compile(rf"(?<=[A-Za-z0-9@$!]){SEP}+(?=[A-Za-z0-9@$!])")
    def lat(m):
        tok = m.group()
        if re.fullmatch(rf"(?:[A-Za-z0-9@$!]{SEP}+)+[A-Za-z0-9@$!]", tok) or len(inner.findall(tok)) >= 2:
            return inner.sub("", tok)
        return tok
    y = re.sub(r"\S+", lambda m: lat(m) if re.search("[A-Za-z]", m.group()) and "://" not in m.group() else m.group(), y)
    return y, y != x


def spaced_letters(x):
    y = _SPACED_AR.sub(lambda m: m.group().replace(" ", ""), x)
    y = _SPACED_LAT.sub(lambda m: m.group().replace(" ", ""), y)
    return y, y != x


def leet_candidates(tok):
    """All-lowercase readings of a Latin token with leet characters replaced (1 -> i and l)."""
    if not re.search(r"[A-Za-z]", tok) or not re.search(r"[0-9@$!|+]", tok):
        return []
    outs = [""]
    for ch in tok.lower():
        opts = [LEET[ch]] if ch in LEET else [ch]
        if ch == "1": opts = ["i", "l"]
        if ch == "!" : opts = ["i", ""]
        outs = [o + c for o in outs for c in opts][:64]
    return [o for o in outs if o.isalpha()]
