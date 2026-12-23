"""Kindify: score Arabic texts with the project models.

- MARBERTv2 (the app's main model): J13 (retraining/j13_out/marbert_j13), the Milestone 3 model (marbert_S4,
  fine-tuned on S4 with Milestone 2's settings) trained further twice on targeted data (J11, then J13). If it is
  missing, J11 and then marbert_S4 are used. Each folder carries its own threshold (kindify_threshold.json).
- Logistic Regression and Linear SVM (Milestone 3): hybrid features = tuned word + char TF-IDF
  plus frozen MARBERTv2 sentence vectors (mean of the last layer), loaded from milestone3/kindify_m3/models/kindify_hybrid.joblib.
- MARBERTv2-S4 (ensembles=True): the Milestone 3 checkpoint, used only inside the Weighted and Contextual Ensembles
  (kindify/ensemble), which were calibrated on its scores.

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

ROOT = Path(__file__).resolve().parents[1]   # project root
MODEL_FILE = ROOT / "milestone3" / "kindify_m3" / "models" / "kindify_hybrid.joblib"
S4_DIRS = [ROOT / "milestone3" / "kindify_m3" / "models" / "marbert_S4", Path.home() / "kindify_cache" / "marbert_S4"]
FT_DIRS = [ROOT / "retraining" / "j13_out" / "marbert_j13",     # J13: the app's MARBERTv2
           ROOT / "retraining" / "j11_out" / "marbert_j11"] + S4_DIRS
BASE_ENCODER_ID = "UBC-NLP/MARBERTv2"
BASE_ENCODER_REVISION = "6f218da63c9249f14dedc87cde07fdb374bf7094"     # Safetensors conversion commit
BASE_TOKENIZER_REVISION = "fe88db9db8ccdb0c4e1627495f405c44a5f89066"   # its parent; tokenizer files unchanged
MARBERT_FT_THRESHOLD = 0.7778909802436829     # Milestone 2 metadata.json, "MARBERTv2|S4|42"; used if a model folder has no kindify_threshold.json


def prep(x, ya=True, punct=True, alef=True, ta=False):
    # Same as the notebooks: unify alef forms, ى to ي, collapse whitespace. Punctuation is always kept:
    # `punct` is accepted only because the saved model's settings (bundle["prep"]) include it, and it has no effect.
    x = str(x)
    if alef: x = re.sub("[أإآٱ]", "ا", x)
    if ya: x = x.replace("ى", "ي")
    if ta: x = x.replace("ة", "ه")
    return re.sub(r"\s+", " ", x).strip()


class ModelArtifactError(RuntimeError):
    """A required model bundle or checkpoint is missing or incompatible."""


class Kindify:
    def __init__(self, hybrid=True, ensembles=False):
        """hybrid=False: MARBERTv2 only. LR/SVM and their frozen encoder are not loaded, which saves about 1 GB of
        memory; the bundle is still read for the preprocessing settings.
        ensembles=True (the app): also loads LR/SVM and MARBERTv2-S4, the inputs of the Weighted and Contextual Ensembles."""
        hybrid = hybrid or ensembles
        self.hybrid = hybrid
        self.last_frozen = None
        if not MODEL_FILE.is_file():
            raise ModelArtifactError(f"Hybrid model bundle not found: {MODEL_FILE}")
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.b = joblib.load(MODEL_FILE)
        missing = {"marbert", "max_length", "prep", "word_vec", "char_vec", "marbert_scaler", "models"}.difference(self.b)
        if missing or not {"LR", "SVM"}.issubset(self.b.get("models", {})):
            raise ModelArtifactError(f"Hybrid model bundle is incomplete (missing: {', '.join(sorted(missing)) or 'LR/SVM'}).")
        if self.b["marbert"] != BASE_ENCODER_ID:
            raise ModelArtifactError(f"Hybrid bundle expects base encoder {BASE_ENCODER_ID!r}; found {self.b['marbert']!r}.")
        ft = next((d for d in FT_DIRS if (d / "config.json").exists()), None)
        if not hybrid and ft is None:
            raise ModelArtifactError("No fine-tuned MARBERTv2 checkpoint found (retraining/j13_out/marbert_j13); see the README.")
        if hybrid:
            self._load_encoder()
        self.ft_dir = ft
        self.ft = AutoModelForSequenceClassification.from_pretrained(ft).float().eval() if ft else None
        self.ft_tok = AutoTokenizer.from_pretrained(ft) if ft else None
        # A saved fine-tuned model carries its own threshold, chosen on validation (J11: 0.845).
        info = ft / "kindify_threshold.json" if ft else None
        self.ft_threshold = json.loads(info.read_text(encoding="utf-8"))["threshold"] if info and info.exists() else MARBERT_FT_THRESHOLD
        self.s4 = self.s4_tok = None
        if ensembles:
            s4 = next((d for d in S4_DIRS if (d / "config.json").exists()), None)
            if s4 is None:
                raise ModelArtifactError("The ensembles need the Milestone 3 checkpoint marbert_S4; see the README.")
            self.s4 = AutoModelForSequenceClassification.from_pretrained(s4).float().eval()
            self.s4_tok = AutoTokenizer.from_pretrained(s4)
            self.s4_threshold = json.loads((s4 / "kindify_threshold.json").read_text(encoding="utf-8"))["threshold"]

    def _load_encoder(self):
        # Base encoder pinned to the official Safetensors conversion (from a 22 Dec revision): the default branch
        # has only a pickle file, which recent PyTorch refuses to load. Local snapshots are used when complete.
        from transformers import AutoModel, AutoTokenizer
        from huggingface_hub.constants import HF_HUB_CACHE
        snaps = Path(HF_HUB_CACHE) / f"models--{BASE_ENCODER_ID.replace('/', '--')}" / "snapshots"
        enc_snap, tok_snap = snaps / BASE_ENCODER_REVISION, snaps / BASE_TOKENIZER_REVISION
        cached_enc = enc_snap if all((enc_snap / n).is_file() for n in ("config.json", "model.safetensors")) else None
        cached_tok = tok_snap if all((tok_snap / n).is_file() for n in ("config.json", "tokenizer_config.json", "vocab.txt")) else None
        self.tok = AutoTokenizer.from_pretrained(str(cached_tok) if cached_tok else BASE_ENCODER_ID,
                                                 **({"local_files_only": True} if cached_tok else {"revision": BASE_TOKENIZER_REVISION}))
        self.enc = AutoModel.from_pretrained(str(cached_enc) if cached_enc else BASE_ENCODER_ID,
                                             **({"local_files_only": True} if cached_enc else {"revision": BASE_ENCODER_REVISION}),
                                             use_safetensors=True).float().eval()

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
    def _finetuned(self, texts, model=None, tok=None):
        model, tok = (model or self.ft), (tok or self.ft_tok)
        out = []
        for t in self._batches(texts):
            e = tok(t, return_tensors="pt", padding=True, truncation=True, max_length=self.b["max_length"])
            out.append(torch.softmax(model(**e).logits.float(), -1)[:, 1].numpy())
        return np.concatenate(out)

    def predict(self, texts, ft_texts=None):
        """texts: list of raw strings. Returns one dict per text: {model: {toxic, score, threshold, score_type}}.
        ft_texts: optional texts for MARBERTv2 only (the J11 model was trained with emojis; LR and SVM were not)."""
        t = [prep(x, **self.b["prep"]) for x in texts]
        res = [dict() for _ in t]
        if self.hybrid:
            self._hybrid(t, res)
        if self.ft is not None:
            ft_t = t if ft_texts is None else [prep(x, **self.b["prep"]) for x in ft_texts]
            for r, v in zip(res, self._finetuned(ft_t)):
                r["MARBERTv2"] = {"toxic": bool(v >= self.ft_threshold), "score": float(v), "threshold": self.ft_threshold, "score_type": "probability"}
        if self.s4 is not None:      # S4 as the ensembles were calibrated: text without emojis
            for r, v in zip(res, self._finetuned(t, self.s4, self.s4_tok)):
                r["S4"] = {"toxic": bool(v >= self.s4_threshold), "score": float(v), "threshold": self.s4_threshold, "score_type": "probability"}
        return res

    def _hybrid(self, t, res):
        tf = sparse.hstack([self.b["word_vec"].transform(t), self.b["char_vec"].transform(t)]).tocsr()
        self.last_frozen = self._embed(t)          # raw frozen vectors: the Contextual Ensemble's embedding LR uses them
        emb = self.b["marbert_scaler"].transform(self.last_frozen.copy()) / np.sqrt(768)
        for name, mdl in self.b["models"].items():
            X = sparse.hstack([tf, sparse.csr_matrix(mdl["alpha"] * emb)]).tocsr()
            clf = mdl["clf"]
            if list(getattr(clf, "classes_", [0, 1])) != [0, 1]:
                raise ModelArtifactError(f"{name}: class order is not [0, 1]; the score direction would be ambiguous.")
            s = clf.predict_proba(X)[:, 1] if name == "LR" else clf.decision_function(X)
            for r, v in zip(res, s):
                r[name] = {"toxic": bool(v >= mdl["threshold"]), "score": float(v), "threshold": mdl["threshold"], "score_type": mdl["score"]}
