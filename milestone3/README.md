# Milestone 3: tuning, representations, held-out sources and final test

| File | Contents |
|---|---|
| `Milestone3_Notebook.ipynb` | Main notebook. Run it from this folder; it caches data in `~/kindify_cache`. |
| `Milestone3_Colab_MARBERT.ipynb` | Colab GPU: frozen MARBERTv2 sentence vectors |
| `Milestone3_Colab_MARBERT_finetune.ipynb` | Colab GPU: re-trains the fine-tuned MARBERTv2 used by the demo, and saves its threshold |
| `Milestone3_AraVec_local.py` | Averaged AraVec vectors (needs `gensim`, Python 3.12) |
| `Milestone3_Report.docx` | Milestone 3 report |
| `kindify_m3/tables`, `kindify_m3/figures` | Every result table and chart |
| `kindify_m3/models/kindify_hybrid.joblib` | Saved hybrid LR and SVM (3 MB) |

**Fine-tuned MARBERTv2 weights:** about 326 MB, not in git. Create them with the fine-tune notebook and place them in `kindify_m3/models/marbert_S4/`.

## Method
- **Same cleaning, splits and training set (S4) as Milestone 2.** Reproduced exactly: scores match within 0.0006.
- **Staged tuning on validation half A:**
  1. TF-IDF features;
  2. classifier settings;
  3. stability over seeds;
  4. embeddings and a hybrid.
- **Comparison on half B.**
- **Thresholds** are tuned for F1 on validation.
- **95% confidence intervals** come from paired bootstrap with 2,000 resamples.

## Experiments
| # | Question | Answer |
|---|---|---|
| M3-1 | How much does tuning help? | TF-IDF: LR +0.015, SVM +0.007 F1 (validation B) |
| M3-2 | Which representation is best? | Character n-grams carry most of the TF-IDF signal. **TF-IDF + frozen MARBERTv2 vectors (hybrid)** is best, at about +0.035. AraVec is weakest. |
| M3-4 (RQ1) | Does it generalize to unseen sources? | It depends on the source: from no drop (Moroccan Darija) to −0.26 F1 (NUHA), mostly lost recall |
| M3-5 (RQ2) | Does ى→ي / ة→ه normalization help? | No: changes are within seed noise |

## Final test (99,759 texts, scored once)
| Model | Toxic F1 [95% CI] |
|---|---|
| LR, hybrid | **0.736** [0.732–0.741] |
| SVM, hybrid | 0.734 [0.730–0.739] |
| MARBERTv2, fine-tuned | **0.7645** (best overall) |

- The hybrid gains +0.041 (LR) and +0.037 (SVM) F1 over the Milestone 2 setup, positive in 100% of bootstrap resamples.
- Validation–test gaps are all ≤ 0.008.
