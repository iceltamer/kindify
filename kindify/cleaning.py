"""Cleaning and input checks: make input look like HAYAA's training text, and refuse input with no words.

- normalize():   HAYAA's training text contains no tatweel, diacritics, invisible characters, 3+ repeated letters,
                 emojis or Latin letters (log step 76), so removing them makes input look like training input.
- check_input(): "unsupported" for input with no real words; "emoji_only" for emoji-only input.
Nothing here decides toxicity.
"""
import re
import unicodedata

AR = "ء-ي"
_INVISIBLE = re.compile("[​-‏‪-‮⁠﻿]")
_DIACRITICS_TATWEEL = re.compile("[ً-ٰٟـ]")
_EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍]")
_URL = re.compile(r"https?://\S+|www\.\S+")


# ------------------------------------------------------------------ normalize
_SPACED_LETTERS = re.compile(f"(?<!\\S)(?:[{AR}] +){{2,}}[{AR}](?!\\S)")


def normalize(text, keep_emoji=False):
    """keep_emoji=True is for the retrained MARBERTv2 (J10b), which was trained on emoji tweets."""
    x = unicodedata.normalize("NFKC", str(text))            # presentation forms (ﻏﺒﻲ), full-width Latin (Ｇｈｂｙ)
    x = _INVISIBLE.sub("", x)
    x = _DIACRITICS_TATWEEL.sub("", x)
    if not keep_emoji:
        x = _EMOJI.sub(" ", x)
    x = re.sub(f"(?<=[{AR}])[.·_\\-](?=[{AR}])", "", x)      # غ.ب.ي -> غبي
    x = _SPACED_LETTERS.sub(lambda m: m.group().replace(" ", ""), x)   # غ ب ي -> غبي (3+ single letters)
    x = re.sub("ه{3,}", "هه", x)                              # laughter kept as هه
    x = re.sub(f"([{AR}])\\1{{2,}}", r"\1", x)                # stretched letters: 3+ -> 1
    x = re.sub(r"([A-Za-z])\1{2,}", r"\1", x)                 # entaaa -> enta
    return re.sub(r"\s+", " ", x).strip()


# ------------------------------------------------------------------ check_input
def check_input(text):
    """Returns (status, message). status: 'empty', 'too_long', 'unsupported', 'emoji_only' or 'ok'."""
    raw = (text or "").strip()
    if not raw:
        return "empty", "Type a comment above and press Check."
    if len(raw) > 2000:
        return "too_long", "Please keep the comment under 2,000 characters."
    has_emoji = bool(_EMOJI.search(raw))
    x = normalize(_URL.sub(" ", raw))
    letters = re.findall(f"[{AR}A-Za-z]", x)
    if not letters:
        if has_emoji:
            return "emoji_only", "Emoji only: our models were trained on text without emojis, so they cannot judge it."
        return "unsupported", "No words found (only numbers, symbols or a link), so there is nothing to classify."
    distinct = set(letters)
    if distinct == {"ه"}:
        return "ok", ""                                         # laughter is real text
    # letters before stretched letters are collapsed; NFKC so presentation forms (ﻏﺒﻲ) count too
    raw_letters = re.findall(f"[{AR}A-Za-z]", unicodedata.normalize("NFKC", _URL.sub(" ", raw))) or letters
    top = max(raw_letters.count(c) for c in set(raw_letters))
    if len(raw_letters) >= 6 and top / len(raw_letters) >= 0.8:
        return "unsupported", "Mostly one repeated letter (keyboard mashing), so there is nothing to classify."
    if len(letters) < 2 or len(distinct) == 1:
        return "unsupported", "Too short or a single repeated letter, so there is nothing to classify."
    return "ok", ""
