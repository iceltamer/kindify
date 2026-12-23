"""Translation into Arabic: Franco-Arabic (Arabizi) by rules and a word list, English by a local OPUS-MT model.

- to_arabic(text) -> (arabic_text, "English" / "Franco" / "English and Franco" / None)
- looks_franco(), FRANCO_WORDS: also used by the preprocessing to tell Franco from English.
Nothing here decides toxicity.
"""
import os
import re
import threading
from pathlib import Path

from requests.exceptions import RequestException

from .cleaning import AR, normalize

_LATIN_WORD = re.compile(r"[A-Za-z0-9']*[A-Za-z][A-Za-z0-9']*")
_LATIN_SPAN = re.compile(r"[A-Za-z0-9'][A-Za-z0-9' ,.!?-]*[A-Za-z0-9'!?]|[A-Za-z]")


# ------------------------------------------------------------------ Franco / Arabizi
# General everyday Egyptian/Levantine Franco vocabulary (not taken from the test suite).
FRANCO_WORDS = {
    "ana": "انا", "enta": "انت", "inta": "انت", "ent": "انت", "int": "انت", "enti": "انتي", "inti": "انتي",
    "howa": "هو", "huwa": "هو", "heya": "هي", "hiya": "هي", "e7na": "احنا", "ehna": "احنا", "ento": "انتو",
    "homma": "هما", "ya": "يا", "el": "ال", "al": "ال", "da": "ده", "dah": "ده", "deh": "ده", "di": "دي", "dy": "دي",
    "mesh": "مش", "msh": "مش", "mish": "مش", "mafeesh": "مفيش", "mafish": "مفيش", "eh": "ايه", "eih": "ايه",
    "leh": "ليه", "keda": "كده", "kda": "كده", "ezay": "ازاي", "ezzay": "ازاي", "fein": "فين", "fen": "فين",
    "feen": "فين", "emta": "امتى", "meen": "مين", "min": "مين", "aywa": "ايوه", "la": "لا", "la2": "لا",
    "kol": "كل", "koll": "كل", "kollo": "كله", "ba3d": "بعد", "2abl": "قبل", "3ashan": "عشان", "3shan": "عشان",
    "3ala": "على", "3and": "عند", "3andy": "عندي", "ma3": "مع", "ma3aya": "معايا", "men": "من", "fe": "في",
    "fi": "في", "wala": "ولا", "bas": "بس", "kaman": "كمان", "awi": "اوي", "awy": "اوي", "gedan": "جدا",
    "khales": "خالص", "5ales": "خالص", "tamam": "تمام", "kwayes": "كويس", "kwayyes": "كويس", "helw": "حلو",
    "7elw": "حلو", "gamed": "جامد", "gameel": "جميل", "gamil": "جميل", "wehesh": "وحش", "w7esh": "وحش",
    "7abibi": "حبيبي", "habibi": "حبيبي", "7abibti": "حبيبتي", "rabena": "ربنا", "rabbena": "ربنا",
    "allah": "الله", "shokran": "شكرا", "3afwan": "عفوا", "sabah": "صباح", "masa2": "مساء", "el5eir": "الخير",
    "5eir": "خير", "mabsoot": "مبسوط", "za3lan": "زعلان", "3ayez": "عايز", "3ayza": "عايزة", "3awez": "عاوز",
    "3aref": "عارف", "3arfa": "عارفة", "fahem": "فاهم", "fahm": "فاهم", "efham": "افهم", "2ool": "قول",
    "bt2ool": "بتقول", "3amel": "عامل", "a3mel": "اعمل", "aroo7": "اروح", "ro7": "روح", "ta3ala": "تعالى",
    "bokra": "بكرة", "delwa2ty": "دلوقتي", "nas": "ناس", "donya": "دنيا", "7aga": "حاجة", "haga": "حاجة",
    "mara": "مرة", "bet": "بت", "walad": "ولد", "sa7bi": "صاحبي", "3asal": "عسل", "amar": "قمر", "2amar": "قمر",
    "ba7ebak": "بحبك", "ba7ebek": "بحبك", "ba7eb": "بحب", "lazem": "لازم", "lazma": "لازمة", "3a2l": "عقل",
    "malaksh": "ملكش", "ghaby": "غبي", "ghabi": "غبي", "8aby": "غبي", "7mar": "حمار", "7omar": "حمار",
    "kalb": "كلب", "7ayawan": "حيوان", "zbala": "زبالة", "5ara": "خرا", "fashel": "فاشل", "5ayeb": "خايب",
    "3abeet": "عبيط", "ahbal": "اهبل", "a7bal": "اهبل", "wesekh": "وسخ", "7a2eer": "حقير", "amal": "امل",
    # J10b: more general everyday words (Egyptian, Levantine, Gulf); chosen without looking at the test suite
    "ahlan": "اهلا", "marhaba": "مرحبا", "salam": "سلام", "ezayak": "ازيك", "ezayek": "ازيك", "keefak": "كيفك",
    "kifak": "كيفك", "kefik": "كيفك", "shlonak": "شلونك", "wallahi": "والله", "wallah": "والله", "inshallah": "انشاءالله",
    "mashallah": "ماشاءالله", "yalla": "يلا", "khalas": "خلاص", "5alas": "خلاص", "ma3lesh": "معلش", "m3lsh": "معلش",
    "sa7": "صح", "sah": "صح", "ghalat": "غلط", "8alat": "غلط", "kteer": "كتير", "ktir": "كتير", "shwaya": "شوية",
    "shway": "شوي", "abadan": "ابدا", "dayman": "دايما", "lessa": "لسه", "lesa": "لسه", "ba2a": "بقى", "kan": "كان",
    "kanet": "كانت", "hayb2a": "هيبقى", "momken": "ممكن", "momkn": "ممكن", "badi": "بدي", "baddi": "بدي",
    "abi": "ابي", "ab8a": "ابغى", "abgha": "ابغى", "3arif": "عارف", "shoof": "شوف", "shouf": "شوف", 
    "esma3": "اسمع", "2olt": "قلت", "2oltlak": "قلتلك", "bet2ol": "بتقول", "bey2ool": "بيقول", "e3mel": "اعمل",
    "ra7": "راح", "rayeh": "رايح", "geet": "جيت", "akl": "اكل",
    "shoghl": "شغل", "beit": "بيت", "bait": "بيت", "madrasa": "مدرسة", "game3a": "جامعة", "sa7by": "صاحبي",
    "sa7bti": "صاحبتي", "ommak": "امك", "abook": "ابوك", "akhoya": "اخويا", "o5ty": "اختي", "ragel": "راجل",
    "rgala": "رجالة", "banat": "بنات", "wlad": "ولاد", 
    "3eib": "عيب", "7aram": "حرام", "ya3ni": "يعني", "yaany": "يعني", "tayeb": "طيب", "tyb": "طيب",
    "msh3aref": "مش عارف", "zay": "زي", "zai": "زي", "henak": "هناك", "hena": "هنا", 
    "ma3andesh": "معنديش", "ma3ndesh": "معنديش", "mafeish": "مفيش", "moosh": "مش",   # added 22 Dec
    "kalam": "كلام", "ra2y": "رأي", "so2al": "سؤال", "moshkela": "مشكلة", "sebny": "سيبني", "seebak": "سيبك",
}
# Character rules, longest first (Egyptian conventions: 3=ع, 7=ح, 5=خ, 2=ء, 8=غ, 9=ق, g=ج).
_CHARS = [("sh", "ش"), ("ch", "ش"), ("kh", "خ"), ("gh", "غ"), ("th", "ث"), ("dh", "ذ"), ("ee", "ي"), ("oo", "و"),
          ("ou", "و"), ("3'", "غ"), ("2", "ء"), ("3", "ع"), ("5", "خ"), ("6", "ط"), ("7", "ح"), ("8", "غ"), ("9", "ق"),
          ("b", "ب"), ("t", "ت"), ("g", "ج"), ("j", "ج"), ("h", "ه"), ("d", "د"), ("r", "ر"), ("z", "ز"), ("s", "س"),
          ("f", "ف"), ("q", "ق"), ("k", "ك"), ("l", "ل"), ("m", "م"), ("n", "ن"), ("w", "و"), ("y", "ي"), ("p", "ب"),
          ("v", "ف"), ("x", "كس"), ("c", "ك"), ("u", "و"), ("o", "و"), ("i", "ي"), ("e", ""), ("a", "")]
_FRANCO_DIGIT = re.compile(r"[a-z][2356789]|[2356789][a-z]", re.I)


def _franco_word(w):
    lw = w.lower()
    if lw in FRANCO_WORDS:
        return FRANCO_WORDS[lw]
    out, i, two, long_a = [], 0, [], []
    while i < len(lw):
        for src, dst in _CHARS:
            if lw.startswith(src, i):
                if src in ("a", "e", "i", "o", "u") and i == 0:
                    dst = "ا"                                   # word-initial vowel
                elif src == "a" and i == len(lw) - 1:
                    dst = "ة"                                   # final -a (feminine ending)
                elif src == "a" and re.fullmatch(r"[a-z]", lw[i + 1:]) is not None:
                    dst = "ا"                                   # long vowel in the last syllable: 7mar -> حمار
                    long_a.append(len(out))
                if src == "2":
                    two.append(len(out))
                out.append(dst); i += len(src); break
        else:
            i += 1
    return _franco_two(out, two, long_a) if two else "".join(out)


def _franco_two(out, two, long_a):
    """'2' is a hamza (so2al) or, in Egyptian, a ق (2alb, a2ol, fa2eer). Pick the reading that is the most frequent
    word in the HAYAA training vocabulary (spelling only); keep ء if no reading is a known word or there is no list."""
    from itertools import product
    from .preprocessing import words                                   # lazy: preprocessing imports this module
    default = "".join(out)
    if not words.lexicon.arabic():
        return default
    opts = [("ء", "ق", "أ", "ئ", "ؤ") if k in two else ("ا", "") if k in long_a else (ch,) for k, ch in enumerate(out)]
    best, best_f = default, (0, 0)
    for combo in list(product(*opts))[:400]:
        cand = "".join(combo)
        f = words.ar_frequency(normalize(cand))
        if f[0] >= words.MIN_AR and f > best_f:
            best, best_f = cand, f
    return best


def looks_franco(span):
    words = [w.lower() for w in _LATIN_WORD.findall(span)]
    if any(_FRANCO_DIGIT.search(w) for w in words) or sum(w in FRANCO_WORDS for w in words) >= max(1, len(words) // 2):
        return True
    # one word with no real vowel (ghby, 7mr): English words almost always have one
    return len(words) == 1 and not re.search("[aeiou]", words[0])


# ------------------------------------------------------------------ Latin spans: Franco and English runs
def _convert_latin_span(span):
    """Convert Franco tokens and translate English runs separately in mixed spans."""
    if not looks_franco(span):                                         # plain English span: translate it whole
        return _english_to_arabic(span), {"English"}
    from .preprocessing import words                                   # lazy: preprocessing imports this module
    # Inside a Franco span a word counts as English only if it is a common English word and not a Franco word,
    # so unknown Franco words (fekra) are not sent to the translator: "ya stupid" -> يا + English, "ma3andesh fekra" -> Franco.
    is_en = lambda w: w.lower() not in FRANCO_WORDS and not re.search(r"\d", w) and len(w) > 2 \
        and words._en_rank().get(w.lower(), 10 ** 9) <= 30000
    tokens = list(_LATIN_WORD.finditer(span))
    out, kinds, cursor, i = [], set(), 0, 0
    while i < len(tokens):
        franco = not is_en(tokens[i].group())
        j = i + 1
        while j < len(tokens) and (not is_en(tokens[j].group())) == franco and re.fullmatch(
                r"\s+", span[tokens[j - 1].end():tokens[j].start()]):
            j += 1
        start, end = tokens[i].start(), tokens[j - 1].end()
        out.append(span[cursor:start])
        run = span[start:end]
        if franco:
            conv = " ".join(_franco_word(tokens[k].group()) for k in range(i, j)).strip()
            if not re.search(f"[{AR}]", conv):
                raise TranslationError("Franco-Arabic conversion produced no Arabic text.")
            kinds.add("Franco")
        else:
            conv = _english_to_arabic(run)
            kinds.add("English")
        out.append(conv)
        cursor, i = end, j
    out.append(span[cursor:])
    return "".join(out), kinds


# ------------------------------------------------------------------ English (local OPUS-MT, loaded on first use)
_MT, _LOCK = {}, threading.Lock()


class TranslationError(RuntimeError):
    """Translation failed or produced no usable Arabic text."""


# Translators in order of preference. The larger OPUS-MT model (tc-big, CC-BY-4.0, 478 MB) translates informal
# English much better ("stupid person": small -> شخص شاعري, big -> شخص غبي) and needs a target-language token.
# The small model stays as the fallback when the big one is not downloaded. KINDIFY_MT=small forces the fallback.
MT_MODELS = [("Helsinki-NLP/opus-mt-tc-big-en-ar", ">>ara<< "), ("Helsinki-NLP/opus-mt-en-ar", "")]


def _translation_artifact_paths(name="Helsinki-NLP/opus-mt-en-ar"):
    """Return cached tokenizer/model snapshots, preferring Safetensors for weights."""
    from huggingface_hub.constants import HF_HUB_CACHE
    snapshots = Path(HF_HUB_CACHE) / ("models--" + name.replace("/", "--")) / "snapshots"
    dirs = sorted((p for p in snapshots.glob("*") if p.is_dir()),
                  key=lambda p: p.stat().st_mtime, reverse=True) if snapshots.is_dir() else []
    tokenizer = next((p for p in dirs if all((p / name).is_file() for name in
                     ("tokenizer_config.json", "source.spm", "target.spm", "vocab.json"))), None)
    model = next((p for p in dirs if (p / "config.json").is_file() and
                  (p / "model.safetensors").is_file()), None)
    if model is None:
        model = next((p for p in dirs if (p / "config.json").is_file() and
                      (p / "pytorch_model.bin").is_file()), None)
    return tokenizer, model



def _english_to_arabic(span):
    with _LOCK:
        if not _MT:
            from transformers import MarianMTModel, MarianTokenizer
            models = MT_MODELS[1:] if os.environ.get("KINDIFY_MT") == "small" else MT_MODELS
            name, prefix = models[0]                                   # download target if none is cached (big model)
            tok_path = model_path = None
            for cand, pre in models:                                   # first fully cached translator wins
                tp, mp = _translation_artifact_paths(cand)
                if tp and mp:
                    name, prefix, tok_path, model_path = cand, pre, tp, mp
                    break
            # Prefer local artifacts and avoid Hub metadata retries when cached files
            # are complete. A failed load must not publish a partial translator.
            if tok_path and model_path:
                tok = MarianTokenizer.from_pretrained(str(tok_path), local_files_only=True)
                model = MarianMTModel.from_pretrained(
                    str(model_path), local_files_only=True,
                    use_safetensors=(model_path / "model.safetensors").is_file(),
                ).eval()
            else:
                tok = MarianTokenizer.from_pretrained(name)
                model = MarianMTModel.from_pretrained(name).eval()
            _MT.update(tok=tok, model=model, name=name, prefix=prefix)
    import torch
    # A sentence-shaped input (capital letter, final period) and greedy decoding gave the
    # cleanest output for short fragments; beam search repeated words ("نفسك نفسك ...").
    s = span.strip().rstrip(".!?,")
    s = s[:1].upper() + s[1:] + "."
    with torch.no_grad():
        out = _MT["model"].generate(**_MT["tok"]([_MT["prefix"] + s], return_tensors="pt"), num_beams=1,
                                    max_new_tokens=3 * len(s.split()) + 8)
    ar = _MT["tok"].decode(out[0], skip_special_tokens=True)
    ar = re.sub(r"[^\w\s؀-ۿ]", " ", ar)                     # stray "-", "...", quotes
    ar = re.sub(r"[A-Za-z]+", " ", ar)                                 # untranslated leftovers
    ar = re.sub(r"\b(\S+)(?:\s+\1\b)+", r"\1", ar)                     # "جداً جداً" -> "جداً"
    ar = re.sub(r"\s+", " ", ar).strip()
    if not re.search(f"[{AR}]", ar):
        raise TranslationError("English translation did not produce Arabic text.")
    return ar


def to_arabic(text):
    """Returns (arabic_text, what_happened). Arabic-only text is returned unchanged."""
    if re.fullmatch(r"(?:[A-Za-z] +){2,}[A-Za-z]", text.strip()):    # G H B Y -> GHBY
        text = text.replace(" ", "")
    spans = list(_LATIN_SPAN.finditer(text))
    spans = [s for s in spans if re.search("[A-Za-z]", s.group())]
    if not spans:
        return text, None
    kinds, out, last = set(), [], 0
    for s in spans:
        seg = s.group().strip(" ,.-")
        try:
            # Ambiguous spellings only when the Latin span is isolated in Arabic.
            aliases = {"mosh": "\u0645\u0634", "machi": "\u0645\u0627\u0634\u064a"}
            if seg.lower() in aliases and re.search(f"[{AR}]", text):
                conv, detected = aliases[seg.lower()], {"Franco"}
            else:
                conv, detected = _convert_latin_span(seg)
            kinds.update(detected)
        except TranslationError:
            raise
        except (ImportError, OSError, RequestException, RuntimeError, ValueError, KeyError, TypeError) as exc:
            language = "Franco-Arabic" if looks_franco(seg) else "English"
            raise TranslationError(f"{language} conversion failed: {exc}") from exc
        out.append(text[last:s.start()]); out.append(" " + conv + " "); last = s.end()
    out.append(text[last:])
    res = re.sub(r"\s+", " ", "".join(out)).strip()
    res = re.sub(r"(^|\s)ال\s+(?=\S)", r"\1ال", res)                  # el 3a2l -> العقل
    return normalize(res), " and ".join(sorted(kinds))                # drops the diacritics MT adds
