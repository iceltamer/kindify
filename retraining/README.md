# After Milestone 3: robustness testing and retraining

## 1. Extreme Testing Suite
A hand-made set of **140 hard comments**, used only as a final check: never for training, thresholds or rules. It covers:
- Egyptian indirect insults;
- other dialects;
- Franco-Arabic, English and code-switching;
- disguised spelling;
- emojis, negation and threats;
- very short and very long texts;
- nonsense input.

| File | Contents |
|---|---|
| `scripts/extreme_suite.py` | The 140 cases with their expected answers |
| `suite_results_before.csv` | Models on the raw text |
| `suite_results_demo_layer.csv` | Models after the demo layer (cleaning and translation) |

## 2. Demo layer (`kindify_extras.py`, in the project root)
This layer is **not part of the evaluated models**. It only prepares the input and summarises the three verdicts.
- **Cleaning:** removes what HAYAA's training text never contains (diacritics, tatweel, stretched letters, emojis, invisible characters) and joins spaced-out letters ("غ ب ي" → "غبي"). Emojis can be kept for the retrained MARBERTv2.
- **English → Arabic:** OPUS-MT. **Franco → Arabic:** number-to-letter rules and a word list.
- **Answers:**
  - **Unsupported** for input with no real words;
  - **Context-dependent** when the models disagree, when the score is near the threshold, or for emoji-only input.

**Suite results, MARBERTv2 (100 Toxic/Safe cases):**

| | Before | With the demo layer |
|---|---|---|
| Correct | 58 | 64 |
| Toxic caught | 16 of 58 | 26 of 58 |

No Safe comment receives an overall "Toxic" answer.

## 3. Retraining MARBERTv2
**Why:** HAYAA labels most threats and indirect insults as Safe, so MARBERTv2 learned to let them pass. The demo layer cannot change that; only training can.

**New data** (`data/`). Only our own pairs are in the repo: `data/pairs_all.csv` (every sentence with its label, category, dialect and split) and the 10 batch files `data/pairs_b*.py` they are built from (`scripts/build_pairs.py`). The other files stay local, because they hold other datasets' text:
- `osact5_new.csv`: rebuild with `scripts/build_osact5.py`, which downloads OSACT5 from Hugging Face (it needs the cleaned HAYAA data to remove overlaps);
- `j8_relabel.csv` and `hayaa_exclude.csv`: HAYAA training rows with their new labels (from `scripts/j8_v2.py`).
The training scripts (`j11a_lr.py`, `j11_marbert.py`) read all four files, so a full rerun needs these local files too. The relabels came from a manual review and can't be rebuilt automatically; their counts and rules are described below.

What the new data contains:
- **494 toxic/safe pairs** (988 sentences) in Egyptian and other dialects. Each pair uses the same words with opposite meaning (a threat against a person vs. the same words about an object), so the model has to learn meaning. Drafts with character 3-gram similarity ≥ 0.35 to any suite case were rejected. Split by idea group: 70% train, 15% validation, **15% held-out test**.
- **90 HAYAA training rows** matching strict threat patterns, relabelled with an agreed definition: 60 Toxic, 29 Safe, 1 dropped.
- **4,929 OSACT5 tweets** with emojis, which HAYAA lacks; Twitter placeholders (`URL`, `@USER`) removed.
- **Leak checks:** nothing matches HAYAA's validation or test data; one HAYAA training row that duplicated a held-out test sentence was excluded.

**Goals, fixed before training** (on the held-out pairs): about 80% of Toxic caught; at most 10% of Safe look-alikes called Toxic; HAYAA test F1 drop of at most 0.01.

**Steps**
1. **Cheap test (`scripts/j11a_lr.py`, `J11a_Colab.ipynb`):** the hybrid LR retrained with the new data. The refit reproduces the Milestone 3 scores exactly. Results: `kindify_j11a_results.csv`.
2. **MARBERTv2 (`scripts/j11_marbert.py`, `J11_Colab.ipynb`; the run with its output: `J11_Colab_run.ipynb`):** the Milestone 3 model trained further on 48,839 rows: 40,000 HAYAA rows so it doesn't forget, the relabels, OSACT5 once, and the pairs ×5. Learning rate 1e-5, 2 epochs, epoch and threshold chosen on validation only. Output: `j11_out/` (the model folder `marbert_j11/` is not in git).
3. **Evaluation (`scripts/j12_evaluate.py`):** one table and the suite run once. Results: `j12_table.csv`, `suite_results_j11.csv`, `j11_out/j11_pairs_test.csv` (every held-out sentence, before and after).

**Results** (held-out pairs: 73 Toxic, 73 Safe)

| Model | HAYAA test F1 | Toxic caught | Threats | Indirect | Safe called Toxic |
|---|---|---|---|---|---|
| Hybrid LR, Milestone 3 | 0.736 | 7% | 0% | 11% | 0% |
| Hybrid LR + new data | 0.731 | 33% | 36% | 31% | 4% |
| MARBERTv2, Milestone 3 | 0.764 | 7% | 0% | 11% | 0% |
| **MARBERTv2 retrained** | **0.757** | **42%** | **54%** | **36%** | **0%** |

**Suite, run once (MARBERTv2, 100 Toxic/Safe cases):**

| | Milestone 3 model | Retrained |
|---|---|---|
| Correct, raw input | 58 | 74 |
| Correct, with the demo layer | 64 | **80** |
| Toxic caught, with the demo layer | 26 of 58 | **42 of 58** |

No new false alarm. Two of the three goals were met; the main one, about 80% caught, was not (42%). Still missed: idiomatic threats and dialects with few pairs (Iraqi, Moroccan). The plan chose about 200,000 HAYAA rows for retraining; 40,000 were used, and since the F1 change stayed inside its limit the model was kept.

The demo now uses the retrained MARBERTv2; LR and SVM are still the Milestone 3 models.

![Held-out Toxic caught, before and after](j12_caught.png)
