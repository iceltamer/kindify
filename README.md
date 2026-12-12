# Kindify: Arabic Toxic Content Detection

Course project for NLP C-AI424, by Icel Tamer Hassan.

Kindify labels an Arabic comment as **Safe (0)** or **Toxic (1)**. The repo has:

- the experiments from Milestones 2 and 3;
- the saved classical models;
- a demo that shows three models' verdicts on one comment side by side.

## Dataset

- [HAYAA](https://huggingface.co/datasets/youssefreda9/HAYAA) on the Hugging Face Hub.
  It merges several Arabic toxicity sources and is 21.3% Toxic.
- Cleaning, applied the same way in both milestones:
  - Near-duplicates across splits are removed, so validation and test do not leak into training.
  - Conflicting labels and repeats are removed from training.
- Final sizes after cleaning:

  | Split | Rows |
  |---|---|
  | Train | 781,473 |
  | Validation | 99,317 |
  | Test | 99,759 |

- Models are trained on **S4**: 52,443 training rows at 40% Toxic. This was the best balancing setting in Milestone 2.
- Model selection used validation half A. Validation half B was used to confirm choices.
- The test set was scored once, at the end.

## Results (test set, Toxic F1)

| Milestone | Model | Representation | Toxic F1 | 95% CI |
|---|---|---|---|---|
| M2 | Logistic Regression | TF-IDF word 1-2 + char 2-5 | 0.695 | 0.690–0.700 |
| M2 | Linear SVM | TF-IDF word 1-2 + char 2-5 | 0.697 | 0.692–0.702 |
| M2 | MARBERTv2 (fine-tuned) | — | **0.764** | 0.760–0.769 |
| M3 | Logistic Regression, tuned | TF-IDF word 1-3 + char_wb 1-6 | 0.703 | 0.699–0.708 |
| M3 | Linear SVM, tuned | TF-IDF word 1-3 + char_wb 1-6 | 0.703 | 0.698–0.708 |
| M3 | Logistic Regression, tuned | Hybrid: TF-IDF + frozen MARBERTv2 vectors | **0.736** | 0.732–0.741 |
| M3 | Linear SVM, tuned | Hybrid: TF-IDF + frozen MARBERTv2 vectors | 0.734 | 0.730–0.739 |

- **Tuning:** tuning the classical models and adding frozen MARBERTv2 sentence vectors gains about +0.04 F1 over Milestone 2. Paired bootstrap: +0.041 for LR and +0.037 for SVM.
- **Best model:** fine-tuned MARBERTv2 is still best overall.
- **Validation vs test:** every validation–test gap is ≤ 0.008.
- **Full tables:** `kindify_m3/tables/F4_final_comparison.csv` and `F2_paired_bootstrap.csv`.

## Repository layout

| Path | Contents |
|---|---|
| `Milestone3_Report.docx` | M3 report: preprocessing, research questions, requirement coverage, limitations, references |
| `Milestone2_Notebook.ipynb` | M2: data cleaning, LR / SVM / MARBERTv2, augmentation and balancing, error analysis |
| `Milestone3_Notebook.ipynb` | M3: tuning of LR and SVM, representation comparison, held-out sources, final test, model export |
| `Milestone3_Colab_MARBERT.ipynb` | Colab (GPU): extracts frozen MARBERTv2 sentence vectors for M3 |
| `Milestone3_Colab_MARBERT_finetune.ipynb` | Colab (GPU): re-trains the fine-tuned MARBERTv2 used by the demo |
| `Milestone3_AraVec_local.py` | Extracts averaged AraVec vectors (needs `gensim`) |
| `kindify_predict.py` | One prediction function for all three models (`Kindify().predict(texts)`) |
| `app.py` | Gradio demo |
| `kindify_m3/` | M3 tables, figures and the saved hybrid LR + SVM model (`models/kindify_hybrid.joblib`, 3 MB) |
| `kindify_results_m2/` | M2 tables, figures and `metadata.json` |

## How to run

1. Install Python 3.12+ and the packages:
   ```
   pip install -r requirements.txt
   ```
2. **Demo:**
   ```
   python app.py
   ```
   Then open the local link it prints.
   - The LR and SVM verdicts work out of the box. The first run downloads `UBC-NLP/MARBERTv2` from the Hugging Face Hub to compute the sentence vectors.
   - The fine-tuned MARBERTv2 verdict needs its weights in `kindify_m3/models/marbert_S4/` (about 326 MB, not in git). To create them, run `Milestone3_Colab_MARBERT_finetune.ipynb` on Colab, then copy the `marbert_S4` folder there. Without them, the demo shows only LR and SVM.
3. **Notebooks:**
   - Run them from the repo root.
   - `Milestone3_Notebook.ipynb` downloads HAYAA and caches intermediate results in `~/kindify_cache`.
   - The frozen MARBERTv2 and AraVec vectors come from the Colab notebook and the AraVec script. Place them in `~/kindify_cache/embeddings/`.

## Limitations

- HAYAA's sources disagree on what is toxic. For example, "فاشل" (failure) is labelled Toxic in only 44% of rows. Many model "errors" are labelling disagreements: 13 of 30 hand-checked errors in Milestone 2.
- Scores drop on sources not seen in training: from no drop (Moroccan Darija) to −0.26 F1 (NUHA). The loss is mostly in recall.
- The test set was also scored once in Milestone 2. No Milestone 3 choice used it, but it is not a fully fresh test.
- The Milestone 2 fine-tuned MARBERTv2 weights were lost and re-trained with the same settings. Test F1 is 0.7645 now vs 0.7641 in M2.

## Author

Icel Tamer Hassan

## References

- HAYAA dataset: `youssefreda9/HAYAA`, Hugging Face Hub. See the dataset card for its licence and the original sources.
- Abdul-Mageed, M., Elmadany, A., & Nagoudi, E. M. B. (2021). ARBERT & MARBERT: Deep Bidirectional Transformers for Arabic. *ACL 2021*. Model: `UBC-NLP/MARBERTv2`.
- Soliman, A. B., Eissa, K., & El-Beltagy, S. R. (2017). AraVec: A set of Arabic Word Embedding Models for use in Arabic NLP. *Procedia Computer Science*, 117.
- Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR*, 12.
- Wolf, T., et al. (2020). Transformers: State-of-the-Art Natural Language Processing. *EMNLP 2020: System Demonstrations*.
