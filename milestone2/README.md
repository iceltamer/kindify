# Milestone 2: cleaning, models, experiments and error analysis

- **Notebook:** `Milestone2_Notebook.ipynb` (Colab, GPU for MARBERTv2).
- **Results:** `results/`, with tables, figures and `metadata.json`.

## Cleaning
These rules are used in every later milestone.
- **Near-duplicates across splits removed,** using a strict key (no links, mentions, diacritics, repeated letters or punctuation), so copies of test texts can't leak into training.
- **Training rows with conflicting labels removed,** then repeats.
- **Final sizes:** train 781,473; validation 99,317; test 99,759.
- **Validation halves:** half A is used to choose settings and thresholds, half B to compare setups.
- **The test set is scored once.**

## Models
- **Logistic Regression and Linear SVM** on TF-IDF (word 1–2 grams + character 2–5 grams).
- **MARBERTv2,** fine-tuned for 2 epochs.

## Experiments
All results are validation Toxic F1, from `results/tables/`.

| # | Question | Result |
|---|---|---|
| 1 | Which model is best? (unbalanced set S0) | MARBERTv2 0.757; SVM 0.685; LR 0.679 |
| 2 | Does augmentation to 40% Toxic help (sets S1–S3)? | No: every model lost 0.004–0.017 F1 |
| 3 | How should the 21% Toxic imbalance be handled? | Adding **real** Toxic rows from the unused training pool to reach 40% Toxic (set **S4**, 52,443 rows) helped all three models. Class weights and synthetic rows helped less. |
| 4 | How much balancing? (LR) | With real rows, F1 rises with the Toxic share: 30% 0.688, 40% 0.695, 50% 0.701. With synthetic rows it falls. S4 (40%) was used for all models. |
| 5 | Do ى→ي or punctuation removal help? (LR) | No: every change is ≤ 0.001 F1 |

## Test results (Toxic F1)
| Model | F1 |
|---|---|
| LR (S4) | 0.695 |
| SVM (S4) | 0.697 |
| **MARBERTv2 (S4)** | **0.764** |

## Error analysis
- **30 MARBERTv2 errors** were labelled by hand in 8 categories: `results/tables/error_review_labelled.csv`.
- **13 of the 30** are labelling disagreements in HAYAA rather than model mistakes. For example, "فاشل" (failure) is labelled Toxic in only 44% of rows.
