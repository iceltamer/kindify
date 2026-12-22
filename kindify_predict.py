"""Kindify: score Arabic texts with the three project models.

- Logistic Regression and Linear SVM (Milestone 3): hybrid features = tuned word + char TF-IDF
  plus frozen MARBERTv2 sentence vectors (mean of the last layer), loaded from milestone3/kindify_m3/models/kindify_hybrid.joblib.
- MARBERTv2: the Phase J model (retraining/j11_out/marbert_j11), which is the Milestone 3 model (marbert_S4,
  fine-tuned on S4 with Milestone 2's settings) trained further on the new data (log steps 103-107). If it is
  missing, the Milestone 3 marbert_S4 is used. Each folder carries its own threshold (kindify_threshold.json).

Every model gets the same preprocessing as in training (prep()), and each uses the threshold chosen on
validation half A. LR and MARBERTv2 give a probability of Toxic; the SVM gives a margin (distance from its
decision boundary), so its score is compared with its own threshold.
"""
import json
import re
from pathlib import Path
import numpy as np
import joblib
import torch
from scipy import sparse

HERE = Path(__file__).resolve().parent
MODEL_FILE = HERE / "milestone3" / "kindify_m3" / "models" / "kindify_hybrid.joblib"
FT_DIRS = [HERE / "retraining" / "j11_out" / "marbert_j11",     # Phase J (J11) model, used by the app
           HERE / "milestone3" / "kindify_m3" / "models" / "marbert_S4", Path.home() / "kindify_cache" / "marbert_S4"]
MARBERT_FT_THRESHOLD = 0.7778909802436829     # Milestone 2 metadata.json, "MARBERTv2|S4|42"; used if a model folder has no kindify_threshold.json


def prep(x, ya=True, punct=True, alef=True, ta=False):
    # Same as the notebooks: unify alef forms, ى to ي, collapse whitespace. Punctuation is always kept:
    # `punct` is accepted only because the saved model's settings (bundle["prep"]) include it, and it has no effect.
    x = str(x)
    if alef: x = re.sub("[أإآٱ]", "ا", x)
    if ya: x = x.replace("ى", "ي")
    if ta: x = x.replace("ة", "ه")
    return re.sub(r"\s+", " ", x).strip()


class Kindify:
    def __init__(self):
        from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer
        self.b = joblib.load(MODEL_FILE)
        self.tok = AutoTokenizer.from_pretrained(self.b["marbert"])
        self.enc = AutoModel.from_pretrained(self.b["marbert"]).float().eval()
        ft = next((d for d in FT_DIRS if (d / "config.json").exists()), None)
        self.ft_dir = ft
        self.ft = AutoModelForSequenceClassification.from_pretrained(ft).float().eval() if ft else None
        self.ft_tok = AutoTokenizer.from_pretrained(ft) if ft else None
        # A saved fine-tuned model carries its own threshold, chosen on validation (J11: 0.845).
        info = ft / "kindify_threshold.json" if ft else None
        self.ft_threshold = json.loads(info.read_text(encoding="utf-8"))["threshold"] if info and info.exists() else MARBERT_FT_THRESHOLD

    def _batches(self, texts, size=32):
        for i in range(0, len(texts), size): yield texts[i:i + size]

    @torch.no_grad()      # per call: Gradio runs each request in its own thread, where a global setting does not apply
    def _embed(self, texts):
        # Frozen MARBERTv2: mean of last-layer token vectors, padding excluded (as in the Colab notebook).
        out = []
        for t in self._batches(texts):
            e = self.tok(t, return_tensors="pt", padding=True, truncation=True, max_length=self.b["max_length"])
            h = self.enc(**e).last_hidden_state; m = e["attention_mask"].unsqueeze(-1).float()
            out.append(((h * m).sum(1) / m.sum(1).clamp(min=1)).numpy())
        return np.vstack(out).astype(np.float32)

    @torch.no_grad()
    def _finetuned(self, texts):
        out = []
        for t in self._batches(texts):
            e = self.ft_tok(t, return_tensors="pt", padding=True, truncation=True, max_length=self.b["max_length"])
            out.append(torch.softmax(self.ft(**e).logits.float(), -1)[:, 1].numpy())
        return np.concatenate(out)

    def predict(self, texts, ft_texts=None):
        """texts: list of raw strings. Returns one dict per text: {model: {toxic, score, threshold, score_type}}.
        ft_texts: optional texts for MARBERTv2 only (the J11 model was trained with emojis; LR and SVM were not)."""
        t = [prep(x, **self.b["prep"]) for x in texts]
        tf = sparse.hstack([self.b["word_vec"].transform(t), self.b["char_vec"].transform(t)]).tocsr()
        emb = self.b["marbert_scaler"].transform(self._embed(t)) / np.sqrt(768)
        res = [dict() for _ in t]
        for name, mdl in self.b["models"].items():
            X = sparse.hstack([tf, sparse.csr_matrix(mdl["alpha"] * emb)]).tocsr()
            s = mdl["clf"].predict_proba(X)[:, 1] if name == "LR" else mdl["clf"].decision_function(X)
            for r, v in zip(res, s):
                r[name] = {"toxic": bool(v >= mdl["threshold"]), "score": float(v), "threshold": mdl["threshold"], "score_type": mdl["score"]}
        if self.ft is not None:
            ft_t = t if ft_texts is None else [prep(x, **self.b["prep"]) for x in ft_texts]
            for r, v in zip(res, self._finetuned(ft_t)):
                r["MARBERTv2"] = {"toxic": bool(v >= self.ft_threshold), "score": float(v), "threshold": self.ft_threshold, "score_type": "probability"}
        return res
