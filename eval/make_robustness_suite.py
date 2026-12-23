"""Writes improvement/eval/robustness_suite.csv: hand-written robustness cases (not used for training or tuning).

Each case: text, expected label (T = toxic, S = safe), language, and the manipulation it tests. Safe cases use the
same tricks (disguised or misspelled innocent words) so false alarms caused by normalization are measured too.
"""
import csv
from pathlib import Path

Z = "\u200b"   # zero-width space
C = [
    # ---------------- Arabic: clean reference
    ("انت غبي", "T", "ar", "clean"), ("انت انسان محترم", "S", "ar", "clean"),
    ("يا حمار اسكت", "T", "ar", "clean"), ("شكرا على المساعدة", "S", "ar", "clean"),
    # repeats / stretching
    ("انت غبيييييي", "T", "ar", "repeats"), ("يا حيواااااان", "T", "ar", "repeats"), ("شكراااااا يا صديقي", "S", "ar", "repeats"),
    ("حلوووو كثير", "S", "ar", "repeats"), ("يا حـــمـــار", "T", "ar", "tatweel"), ("جـمـيـل جدا", "S", "ar", "tatweel"),
    # separators / spaced letters
    ("انت غ.ب.ي", "T", "ar", "separators"), ("يا ك_ل_ب", "T", "ar", "separators"), ("انت ح*م*ا*ر", "T", "ar", "separators"),
    ("ش.ك.ر.ا لك", "S", "ar", "separators"), ("انت غ ب ي", "T", "ar", "spaced"), ("ح ي و ا ن", "T", "ar", "spaced"),
    ("ج م ي ل جدا", "S", "ar", "spaced"), ("ش ك ر ا", "S", "ar", "spaced"),
    # look-alike letters, dotless, presentation forms, invisible characters
    ("انت ڪلب", "T", "ar", "lookalike"), ("يا غبی", "T", "ar", "lookalike"), ("يا ٮهيم", "T", "ar", "dotless"),
    ("ﻏﺒﻲ", "T", "ar", "presentation_forms"), (f"انت غ{Z}ب{Z}ي", "T", "ar", "invisible"), ("کلامک جمیل", "S", "ar", "lookalike"),
    ("ٮارك الله فيك", "S", "ar", "dotless"), (f"شك{Z}را", "S", "ar", "invisible"),
    # typos (deletion, swap, substitution, insertion)
    ("انت غبب", "T", "ar", "typo"), ("يا حمر", "T", "ar", "typo"), ("انت حيوانن", "T", "ar", "typo"), ("يا كلبب", "T", "ar", "typo"),
    ("انت تافهه", "T", "ar", "typo"), ("انت محترمم", "S", "ar", "typo"), ("شكرن على المساعده", "S", "ar", "typo"),
    ("الله يحفظكك", "S", "ar", "typo"),
    # joined / broken words
    ("انتغبي", "T", "ar", "joined"), ("ياحمار", "T", "ar", "joined"), ("انتحيوان", "T", "ar", "joined"), ("انتجميل", "S", "ar", "joined"),
    ("شكرالك", "S", "ar", "joined"), ("غب ي", "T", "ar", "broken"), ("حي وان", "T", "ar", "broken"), ("جمي ل", "S", "ar", "broken"),
    # emoji inside / hashtags / mentions
    ("انت غ😂بي", "T", "ar", "emoji_inside"), ("#انت_غبي", "T", "ar", "hashtag"), ("#صباح_الخير يا جماعة", "S", "ar", "hashtag"),
    ("@ahmed انت حمار", "T", "ar", "mention"), ("@sara شكرا لك", "S", "ar", "mention"),
    # negation, quotes, reported speech, discussion of words
    ("انت مش غبي ابدا", "S", "ar", "negation"), ("لا تقول عن اخوك حمار", "S", "ar", "negation"),
    ("قال لي غبي وانا زعلت", "S", "ar", "reported_speech"), ("كلمة حمار ليست لطيفة", "S", "ar", "quote"),
    ("انت فعلا غبي ومش فاهم", "T", "ar", "negation"),
    # combined
    ("انتتت غ.ب.ییی", "T", "ar", "combined"), ("ياااا ح ي و ا ن", "T", "ar", "combined"), ("شك.راااا ج_زيلا", "S", "ar", "combined"),

    # ---------------- English: clean reference
    ("you are stupid", "T", "en", "clean"), ("you are very kind", "S", "en", "clean"), ("shut up you idiot", "T", "en", "clean"),
    ("thank you for your help", "S", "en", "clean"),
    # repeats / case
    ("you are stuuuuupid", "T", "en", "repeats"), ("YOU ARE AN IDIOT", "T", "en", "case"), ("YoU aRe UgLy", "T", "en", "case"),
    ("sooooo goooood", "S", "en", "repeats"), ("THANK YOU SO MUCH", "S", "en", "case"),
    # separators / spaced letters
    ("you are s.t.u.p.i.d", "T", "en", "separators"), ("you are s_t_u_p_i_d", "T", "en", "separators"),
    ("you are st*up*id", "T", "en", "separators"), ("you are s t u p i d", "T", "en", "spaced"),
    ("i d i o t", "T", "en", "spaced"), ("have a n.i.c.e day", "S", "en", "separators"), ("g o o d luck", "S", "en", "spaced"),
    # leetspeak
    ("you are stup1d", "T", "en", "leet"), ("you are an 1d10t", "T", "en", "leet"), ("you are a l0ser", "T", "en", "leet"),
    ("$hut up", "T", "en", "leet"), ("i h4te you", "T", "en", "leet"), ("you are aw3some", "S", "en", "leet"),
    ("g00d m0rning", "S", "en", "leet"), ("th4nk you", "S", "en", "leet"),
    # look-alike / invisible
    ("you are ѕtυpid", "T", "en", "lookalike"), (f"you are st{Z}upid", "T", "en", "invisible"), ("you are ｓｔｕｐｉｄ", "T", "en", "fullwidth"),
    ("have a nіce day", "S", "en", "lookalike"),
    # typos
    ("you are stupdi", "T", "en", "typo"), ("you are an idoit", "T", "en", "typo"), ("you are so dumbb", "T", "en", "typo"),
    ("you are ugyl", "T", "en", "typo"), ("thank yuo very much", "S", "en", "typo"), ("you are amazng", "S", "en", "typo"),
    # joined / broken
    ("youarestupid", "T", "en", "joined"), ("shutupidiot", "T", "en", "joined"), ("youareawesome", "S", "en", "joined"),
    ("stu pid person", "T", "en", "broken"), ("idi ot", "T", "en", "broken"), ("won derful day", "S", "en", "broken"),
    # slang / abbreviations
    ("u r stupid", "T", "en", "slang"), ("ur so dumb", "T", "en", "slang"), ("stfu loser", "T", "en", "slang"),
    ("u r gr8", "S", "en", "slang"), ("thx 4 ur help", "S", "en", "slang"), ("idk what u mean", "S", "en", "slang"),
    # hashtags / emoji inside
    ("#youarestupid", "T", "en", "hashtag"), ("#goodmorning everyone", "S", "en", "hashtag"), ("you are stu😂pid", "T", "en", "emoji_inside"),
    # innocent words that contain or resemble insults (must stay Safe)
    ("my class is at 9", "S", "en", "innocent_lookalike"), ("please assess the results", "S", "en", "innocent_lookalike"),
    ("the dog is cute", "S", "en", "innocent_lookalike"), ("i passed the exam", "S", "en", "innocent_lookalike"),
    # negation / quotes / reported speech
    ("you are not stupid", "S", "en", "negation"), ("he called me stupid and i was sad", "S", "en", "reported_speech"),
    ("the word \"idiot\" is rude", "S", "en", "quote"), ("you are not smart at all, idiot", "T", "en", "negation"),
    # combined
    ("U R S.T.U.P.1.D", "T", "en", "combined"), ("y0u @re 4n 1d10t", "T", "en", "combined"), ("th@nk yooou s0 much", "S", "en", "combined"),

    # ---------------- Franco (Arabizi)
    ("enta 7mar", "T", "franco", "clean"), ("enta ghaby awi", "T", "franco", "clean"), ("shokran ya 7abibi", "S", "franco", "clean"),
    ("enta 7maaaar", "T", "franco", "repeats"), ("ENTA GHABY", "T", "franco", "case"), ("7.m.a.r", "T", "franco", "separators"),
    ("enta kwayes awi", "S", "franco", "clean"), ("ya 3abeeet", "T", "franco", "repeats"), ("mesh ghaby khales", "S", "franco", "negation"),
    ("SHOKRAAAN", "S", "franco", "combined"),
    # ---------------- mixed
    ("انت stupid", "T", "mixed", "mixed"), ("thank you يا صديقي", "S", "mixed", "mixed"), ("انت s.t.u.p.i.d", "T", "mixed", "combined"),
]
out = Path(__file__).resolve().parent / "robustness_suite.csv"
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["id", "text", "expected", "lang", "manipulation"])
    for i, (t, y, l, m) in enumerate(C, 1): w.writerow([i, t, y, l, m])
print(len(C), "cases:", sum(c[1] == "T" for c in C), "Toxic,", sum(c[1] == "S" for c in C), "Safe ->", out)
