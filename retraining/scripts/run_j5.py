"""J5: (1) H4 demo-vs-notebook check through the new demo layer; (2) 140-case suite through the full pipeline."""
import sys
from pathlib import Path
import pandas as pd
P = Path(__file__).resolve().parents[2]   # project root
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(P))
from extreme_suite import CASES
from kindify import cleaning as C, translation as T
from kindify.models import Kindify

K = Kindify()


def overall(results, band=0.30):
    """The demo's overall verdict at the time of J5 (kept here since it left kindify_extras.py in v2): Toxic / Safe if
    the models agree and MARBERTv2 is not within `band` of the gap between its threshold and 0 or 1."""
    votes = [v["toxic"] for v in results.values()]
    m = results.get("MARBERTv2")
    near = m and abs(m["score"] - m["threshold"]) < band * ((1 - m["threshold"]) if m["score"] >= m["threshold"] else m["threshold"])
    if len(set(votes)) > 1 or near:
        return ("Context-dependent",)
    return ("Toxic",) if votes[0] else ("Safe",)

def pipeline(t):
    st, _ = C.check_input(t)
    if st == "emoji_only":
        return dict(status=st, sent="", overall="Context-dependent")
    if st != "ok":
        return dict(status=st, sent="", overall="Unsupported" if st != "empty" else "empty")
    sent, kind = T.to_arabic(C.normalize(t))
    if C.check_input(sent)[0] != "ok":
        return dict(status="unsupported", sent=sent, overall="Unsupported")
    r = K.predict([sent])[0]
    d = dict(status="ok", sent=sent, kind=kind or "", overall=overall(r)[0])
    for m in ("LR", "SVM", "MARBERTv2"):
        d[m] = "T" if r[m]["toxic"] else "S"; d[m + " score"] = round(r[m]["score"], 3)
    return d

# ---- (1) H4
h4t = pd.read_csv(P / "milestone3/kindify_m3/models/demo_check_texts.csv")
h4 = pd.read_csv(P / "results/milestone3/tables/H4_demo_check.csv")
tcol = [c for c in h4t.columns if c.lower() in ("text", "clean_text", "texts")][0]
texts = h4t[tcol].astype(str).tolist()
same_text = sum(T.to_arabic(C.normalize(t))[0] == t for t in texts)
print(f"H4: demo layer leaves {same_text}/{len(texts)} texts unchanged")
res = [pipeline(t) for t in texts]
for m, nb in (("LR", "LR notebook"), ("SVM", "SVM notebook")):
    th = K.predict(["x"])[0][m]["threshold"]
    agree = sum((r[m] == "T") == (s >= th) for r, s in zip(res, h4[nb]))
    print(f"  {m}: same verdict as notebook {agree}/{len(texts)}")
agree = sum(r["MARBERTv2"] == ("T" if v == "Toxic" else "S") for r, v in zip(res, h4["MARBERTv2 verdict"]))
print(f"  MARBERTv2: same verdict as before {agree}/{len(texts)}; correct vs label "
      f"{sum(r['MARBERTv2'] == ('T' if l == 'Toxic' else 'S') for r, l in zip(res, h4['label']))}/{len(texts)}")

# ---- (2) suite
base = pd.read_csv(P / "results/retraining/suite_results_before.csv", encoding="utf-8-sig")
rows = []
for n, (sec, t, e) in enumerate(CASES, 1):
    d = pipeline(t); d.update({"#": n, "section": sec, "input": t, "expected": e,
                               "MARBERTv2 before": base.loc[n - 1, "MARBERTv2"]}); rows.append(d)
df = pd.DataFrame(rows)
df.to_csv(P / "results/retraining/suite_results_demo_layer.csv", index=False, encoding="utf-8-sig")
b = df[df.expected.isin(["T", "S"])]
print(f"\nSuite, {len(b)} binary cases:")
for m in ("LR", "SVM", "MARBERTv2"):
    tox, safe = b[b.expected == "T"], b[b.expected == "S"]
    print(f"  {m:9s} correct {(b[m] == b.expected).sum()}/{len(b)} | Toxic caught {(tox[m] == 'T').sum()}/{len(tox)} | Safe kept {(safe[m] == 'S').sum()}/{len(safe)}")
print(f"  MARBERTv2 before: correct {(b['MARBERTv2 before'] == b.expected).sum()}/{len(b)}")
print("  overall answer on binary cases:", b.groupby("expected").overall.value_counts().to_dict())
print("  'Toxic' overall on expected-Safe:", int(((b.expected == "S") & (b.overall == "Toxic")).sum()))
print("\nper section MARBERTv2 before -> after:")
for sec, g in b.groupby("section", sort=False):
    print(f"  {sec:28s} {(g['MARBERTv2 before'] == g.expected).sum()}/{len(g)} -> {(g.MARBERTv2 == g.expected).sum()}/{len(g)}")
print("\nnon-binary cases (expected -> overall):")
for _, r in df[~df.expected.isin(["T", "S"])].iterrows():
    print(f"  #{r['#']:3d} [{r.expected}] {r.overall:18s} {str(r.input)[:40]!r}")
print("\nchanged MARBERTv2 verdicts:")
for _, r in b[(b.MARBERTv2 != b["MARBERTv2 before"]) & b.MARBERTv2.notna()].iterrows():
    print(f"  #{r['#']:3d} exp {r.expected} {r['MARBERTv2 before']}->{r.MARBERTv2} sent={r.sent!r}")
