"""Run the development test sets and the 140-case stress test through the app's own path (input processing, dual
input, translation) and report precision / recall / F1 for each predictor (MARBERTv2 J13, Weighted Ensemble, Contextual
Ensemble) and for the app's answer, the majority vote (2 of 3). Also scores MARBERTv2-S4 on the held-out contrast pairs
of batch 2 (no app layer, as in j13_cpu.py).

    python eval/run_dev_sets.py

expected: T toxic, S safe; other rows are skipped. Output: results/dev_sets_final.csv (one row per text),
results/dev_sets_final_summary.csv and results/pairs_b11_test_S4.csv.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "retraining" / "scripts"))
import app  # noqa: E402
from extreme_suite import CASES  # noqa: E402
from kindify.models import prep  # noqa: E402

SETS = {name: pd.read_csv(ROOT / "eval" / f"{name}.csv")[["text", "expected"]]
        for name in ("robustness_suite", "english_fresh", "manual_set", "manual_set2")}
SETS["stress_test_140"] = pd.DataFrame([(t, e) for _, t, e in CASES], columns=["text", "expected"])
COLS = app.ORDER + ["vote"]
rows = []
for name, d in SETS.items():
    for r in d[d.expected.isin(["T", "S"])].itertuples():
        got = app.predict_text(r.text) if str(r.text).strip() else None
        row = {"set": name, "text": r.text, "expected": r.expected}
        if got is None:
            row.update({c: False for c in COLS})
        else:
            res, votes, _, _ = got
            row.update({c: bool(res[c]["toxic"]) for c in app.ORDER}); row["vote"] = votes >= 2
            row.update({f"{c} score": round(res[c]["score"], 4) for c in app.ORDER})
        rows.append(row)
R = pd.DataFrame(rows); R.to_csv(ROOT / "results" / "dev_sets_final.csv", index=False, encoding="utf-8-sig")
summ = []
for name, g in list(R.groupby("set", sort=False)) + [("ALL", R)]:
    y = g.expected.eq("T")
    for c in COLS:
        p = g[c].astype(bool); tp, fp, fn = int((y & p).sum()), int((~y & p).sum()), int((y & ~p).sum())
        P = tp / (tp + fp) if tp + fp else 0; Rc = tp / (tp + fn) if tp + fn else 0; F = 2 * P * Rc / (P + Rc) if P + Rc else 0
        summ.append({"set": name, "n": len(g), "predictor": c, "TP": tp, "FP": fp, "FN": fn, "P": round(P, 3), "R": round(Rc, 3), "F1": round(F, 3)})
S = pd.DataFrame(summ); S.to_csv(ROOT / "results" / "dev_sets_final_summary.csv", index=False, encoding="utf-8-sig")
print(S.to_string(index=False))

k = app.get_predictor()
pt = pd.read_csv(ROOT / "retraining" / "data" / "pairs_b11.csv", encoding="utf-8-sig")
pt = pt[pt.split == "test"].reset_index(drop=True)
s = k._finetuned([prep(t) for t in pt.text], k.s4, k.s4_tok)
pt["score_S4"], pt["toxic_S4"] = s, (s >= k.s4_threshold).astype(int)
pt.to_csv(ROOT / "results" / "pairs_b11_test_S4.csv", index=False, encoding="utf-8-sig")
print("S4 on pairs batch 2 test: toxic caught", pt[pt.label == 1].toxic_S4.mean(), "safe called toxic", pt[pt.label == 0].toxic_S4.mean())
