"""English texting abbreviations, expanded before translation (English spans only; Franco is left to the converter).
General internet abbreviations only, written without looking at any test set. 'ur' is ambiguous (your / you're):
'you are' is used before an adjective-like word, 'your' otherwise."""
SLANG = {
    "u": "you", "r": "are", "ya": "you", "yu": "you", "y": "why", "plz": "please", "pls": "please", "thx": "thanks",
    "ty": "thank you", "idk": "i don't know", "idc": "i don't care", "imo": "in my opinion", "btw": "by the way",
    "omg": "oh my god", "lol": "laughing", "lmao": "laughing", "stfu": "shut up", "gtfo": "get out", "wtf": "what the hell",
    "smh": "shaking my head", "tbh": "to be honest", "ngl": "not going to lie", "bc": "because", "cuz": "because",
    "coz": "because", "bcz": "because", "dont": "don't", "cant": "can't", "wont": "won't", "im": "i'm", "ive": "i've",
    "youre": "you're", "ur": "your", "urself": "yourself", "ppl": "people", "msg": "message", "b4": "before",
    "gr8": "great", "2day": "today", "2morrow": "tomorrow", "luv": "love", "wanna": "want to", "gonna": "going to",
    "gotta": "have to", "kinda": "kind of", "dunno": "don't know", "nvm": "never mind", "k": "ok", "kk": "ok", "iam": "i am", "ima": "i am going to", "2nite": "tonight", "w8": "wait",
}
ADJ_HINT = ("stupid", "dumb", "ugly", "idiot", "loser", "fat", "trash", "useless", "smart", "nice", "kind", "beautiful",
            "great", "good", "bad", "crazy", "weird", "annoying", "pathetic", "disgusting", "funny", "the", "a", "so", "such")


def expand(tokens):
    out, changes = [], []
    for i, t in enumerate(tokens):
        lt = t.lower()
        if lt == "ur":
            nxt = tokens[i + 1].lower() if i + 1 < len(tokens) else ""
            rep = "you are" if nxt in ADJ_HINT else "your"
        else:
            rep = SLANG.get(lt)
        if rep:
            changes.append((t, rep)); out.extend(rep.split())
        else:
            out.append(t)
    return out, changes


def expand_one(tok, nxt=""):
    lt = tok.lower()
    if lt == "ur":
        return "you are" if nxt.lower() in ADJ_HINT else "your"
    return SLANG.get(lt)
