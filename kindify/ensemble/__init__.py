"""The Weighted and Contextual Ensembles shown in the app next to MARBERTv2 (J13).

Both were calibrated on the Milestone 3 checkpoint MARBERTv2-S4, so they use its score (results["S4"]), not J13's.
- Weighted Ensemble (weighted.json): sigmoid-calibrated LR, SVM and S4 scores, weights 0.1 / 0.1 / 0.8, threshold 0.1745,
  chosen on separate HAYAA validation rows.
- Contextual Ensemble (contextual.joblib, SHA-256 checked): 0.4 x the Weighted Ensemble score + 0.2 x a local word/char
  TF-IDF SVM + 0.4 x an LR on frozen MARBERTv2 vectors (the local LR has weight 0), each sigmoid-calibrated; cutoff 0.25.
No fitting happens here; the files are used as delivered.
"""
import hashlib
import io
import json
import math
from functools import lru_cache
from pathlib import Path

import joblib
from scipy.special import expit, logit

HERE = Path(__file__).resolve().parent
WEIGHTED = json.loads((HERE / "weighted.json").read_text(encoding="utf-8"))
CONTEXTUAL = HERE / "contextual.joblib"
CONTEXTUAL_SHA256 = "102fa655c1459f84fc17acc8a2871d7a56f8d7680d16e9168baa47702f2afc99"
LABELS = {"ensemble": "Weighted Ensemble", "localSVM": "Local SVM", "localLR": "Local LR", "embeddingLR": "Embedding LR"}


def weighted(results):
    """results: one text's scores from Kindify.predict (needs LR, SVM and S4)."""
    parts = {}
    for name, key, w, (a, b) in zip(("LR", "SVM", "MARBERTv2-S4"), ("LR", "SVM", "S4"), WEIGHTED["weights"],
                                    WEIGHTED["calibration"], strict=True):
        x = float(results[key]["score"])
        if key != "SVM":                       # probabilities enter as logits; the SVM margin as it is
            x = logit(min(1 - 1e-6, max(1e-6, x)))
        parts[name] = float(w * expit(a * x + b))
    score, th = math.fsum(parts.values()), WEIGHTED["threshold"]
    return {"score": score, "threshold": th, "toxic": bool(score >= th), "score_type": "probability", "contributions": parts}


@lru_cache(maxsize=1)
def _mix():
    data = CONTEXTUAL.read_bytes()
    if hashlib.sha256(data).hexdigest() != CONTEXTUAL_SHA256:
        raise ValueError("contextual.joblib differs from the validated file.")
    return joblib.load(io.BytesIO(data))


def contextual(clean_text, frozen, blend):
    """clean_text: the cleaned (translated) text; frozen: its raw frozen MARBERTv2 vector, shape (1, 768);
    blend: the Weighted Ensemble result for the same text."""
    models, cfg = _mix()
    parts = {}
    for name, w in zip(cfg["order"], cfg["weights"], strict=True):
        if w == 0:
            continue
        if name == "ensemble":
            v = blend["score"]
        else:
            model, sigmoid = models[name]
            X = frozen if name == "embeddingLR" else models["tfidf"].transform([clean_text])
            v = float(sigmoid.predict_proba(model.decision_function(X).reshape(-1, 1))[0, 1])
        parts[LABELS[name]] = w * v
    score, th = math.fsum(parts.values()), cfg["thresholds"]["mix"]
    return {"score": score, "threshold": th, "toxic": bool(score >= th), "score_type": "probability", "contributions": parts}
