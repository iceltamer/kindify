"""95% bootstrap intervals (2,000 resamples, seed 42) of HAYAA test Toxic F1 for MARBERTv2 S4 (M3), J11 and J13,
from their saved test scores and thresholds. Output: results/retraining/test_f1_ci.csv"""
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[2]
y = pd.read_parquet(Path.home() / "kindify_cache" / "clean_v1.parquet", columns=["label", "split"]).query("split == 'test'").label.values
runs = {"MARBERTv2-S4 (M3)": ("results/retraining/hayaa_test_scores_before.npy", 0.7247241139411926),
        "J11": ("results/j11_baseline/j11_test.npy", 0.8453049659729004),
        "J13": ("retraining/j13_out/test_j13.npy", 0.7103714346885681)}
rng = np.random.default_rng(42); idx = [rng.integers(0, len(y), len(y)) for _ in range(2000)]
rows = []
for k, (f, t) in runs.items():
    p = np.load(R / f) >= t
    def f1(i):
        tp = np.sum(p[i] & (y[i] == 1)); return 2 * tp / (p[i].sum() + (y[i] == 1).sum())
    b = np.array([f1(i) for i in idx]); full = f1(np.arange(len(y)))
    rows.append({"Model": k, "Toxic F1": full, "95% low": np.percentile(b, 2.5), "95% high": np.percentile(b, 97.5)})
d = pd.DataFrame(rows); d.to_csv(R / "results" / "retraining" / "test_f1_ci.csv", index=False); print(d)
