"""Switches for every normalization step, so each one can be tested on its own (ablation)."""
DEFAULT = {
    "unicode": True,            # NFKC, invisible / zero-width characters
    "latin_lookalikes": True,   # Greek/Cyrillic letters that look Latin (stυpid -> stupid)
    "arabic_lookalikes": True,  # Persian/Urdu letters that look Arabic (ی ک ہ -> ي ك ه)
    "dotless": True,            # dotless Arabic letters (ٮ ڡ ٯ ں -> ب ف ق ن)
    "separators": True,         # s.t.u.p.i.d, غ_ب_ي, st*up*id, emoji inside a word
    "spaced_letters": True,     # s t u p i d, غ ب ي
    "hashtags_mentions_urls": True,
    "latin_case": True,         # STUPID / StUpId -> stupid (English and Franco spans)
    "leetspeak": True,          # stup1d, $tupid, h4te (English spans only; Franco keeps its digits)
    "latin_repeats": True,      # stuuuupid -> stupid, but goood -> good (checked against an English word list)
    "slang": True,              # u -> you, plz -> please ... (English spans only)
    "segment_latin": True,      # youarestupid -> you are stupid (unknown tokens only)
    "segment_arabic": True,     # انتغبي -> انت غبي (unknown tokens only)
    "merge_broken": True,       # stu pid / غب ي -> stupid / غبي (only if a piece is not a word and the join is)
    "spell_latin": True,        # stupdi -> stupid (unknown tokens only, with a confidence threshold)
    "spell_arabic": True,       # غبى/غبب -> غبي (unknown tokens only, with a confidence threshold)
    "spell_min_confidence": 0.6,
}
