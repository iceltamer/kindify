"""Regression tests for kindify/preprocessing and the Franco converter (plain asserts; run: python eval/test_kindify_nlp.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kindify.preprocessing import process

FIXES = {   # disguised -> expected normalized text
    "u r s.t.u.p.1.d": "you are stupid", "YOU ARE STUUUUPID": "you are stupid", "youarestupid": "you are stupid",
    "you are stupdi": "you are stupid", "y0u @re 4n 1d10t": "you are an idiot", "you are ѕtυpid": "you are stupid",
    "stu pid person": "stupid person", "#youarestupid": "you are stupid", "you are stu😂pid": "you are stupid",
    "انت غ.ب.ي": "انت غبي", "انت غ ب ي": "انت غبي", "انت ڪلب": "انت كلب", "يا ٮهيم": "يا بهيم", "انتغبي": "انت غبي",
    "غب ي": "غبي", "#انت_غبي": "انت غبي", "انت غ😂بي": "انت غبي", "ﻏﺒﻲ": "غبي", "انت محترمم": "انت محترم",
    # step 135 bug fixes
    "يا ٮافه": "يا تافه", "شكرا ٮا صاحٮي": "شكرا يا صاحبي", "انت ڡاشل": "انت فاشل", "ياواطي": "يا واطي",
    "ي ا ح م ا ر": "يا حمار", "ياجماعة": "يا جماعة", "lmao that's funny": "laughing that's funny", "nooooo": "no",
    "sooo good": "so good", "gooood morning": "good morning", "Y0U 4R3 5TUP1D": "you are stupid",
}
UNCHANGED = [   # must come out exactly as typed (innocent words, negation, quotes, Franco, rare real words)
    "my class is at 9", "please assess the results", "you are not stupid", 'the word "idiot" is rude',
    "i am not stupid", "well-known fact", "enta 7mar", "shokran ya 7abibi", "انت مش غبي ابدا", "قال لي غبي وانا زعلت",
    "متخالف معك", "بيتقدر يعمل كده", "كلامك حلو", "ما شاء الله عليك",
    "it's 5pm", "see you at 10am", "the 2nd time", "ya 3m", "ياسمين", "ياكله", "ياريت", "يارب", "ياسر", "ياكل",
]
fail = 0
for src, want in FIXES.items():
    got = process(src)["normalized"]
    if got != want: fail += 1; print("FIX FAILED:", repr(src), "->", repr(got), "expected", repr(want))
for src in UNCHANGED:
    r = process(src)
    if r["normalized"].lower() != src.lower(): fail += 1; print("CHANGED:", repr(src), "->", repr(r["normalized"]))
r = process("u r s.t.u.p.1.d")
assert set(r) == {"original", "normalized", "manipulations", "corrections", "confidence", "changed"}
assert r["changed"] and 0 < r["confidence"] <= 1 and "leetspeak" in r["manipulations"]
off = process("u r s.t.u.p.1.d", cfg={"slang": False})["normalized"]
assert off.startswith("u r"), off                      # each step can be switched off
from kindify import translation as X                              # Franco '2' = ء or ق, chosen by word frequency
FRANCO2 = {"2alb": "قلب", "a2ol": "اقول", "fa2eer": "فقير", "ywaf2ak": "يوفقك", "so2al": "سؤال"}
for src, want in FRANCO2.items():
    got = X._franco_word(src)
    if got != want: fail += 1; print("FRANCO FAILED:", src, "->", got, "expected", want)
n = len(FIXES) + len(UNCHANGED) + len(FRANCO2)
print(f"{n - fail}/{n} passed")
sys.exit(1 if fail else 0)
