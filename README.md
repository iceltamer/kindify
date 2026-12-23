# Kindify | لُطف — Arabic Toxic Content Detection

**Kindify** classifies an Arabic social-media comment as **Safe** or **Toxic**. It handles Modern Standard Arabic and the major dialects, and its demo also accepts English and Franco-Arabic (Arabizi). The project compares classical machine learning with an Arabic transformer, explains when each one works and when it fails, and closes with two rounds of targeted retraining that fix much of the best model's blind spot. The demo combines three predictors and answers with their majority vote.

Course project for **Natural Language Processing (C-AI424)**, built in three milestones and a final robustness phase.

| | |
|---|---|
| **Task** | Binary text classification: Safe (0) / Toxic (1) |
| **Data** | [HAYAA](https://huggingface.co/datasets/youssefreda9/HAYAA): 997,589 Arabic comments merged from 49 published datasets, 21.3% Toxic |
| **Models** | Logistic Regression (baseline), Linear SVM, fine-tuned MARBERTv2 (advanced); in the demo: MARBERTv2 (J13), a Weighted Ensemble and a Contextual Ensemble, majority vote |
| **Best HAYAA score** | Fine-tuned MARBERTv2, test Toxic F1 **0.764** (95% CI 0.760–0.769); Milestone 3 retrain 0.7645 |
| **Best model without a GPU** | Hybrid Logistic Regression (TF-IDF + frozen MARBERTv2 vectors), test Toxic F1 **0.736** |
| **Retrained MARBERTv2, J13** (used by the demo) | Held-out contrast pairs caught: **7% → 42% (J11) → 55% / 83% (J13, old / new pairs)**, Safe look-alikes flagged 0% / 5%, test F1 0.748 |
| **Deliverables** | Gradio demo (`app.py`), notebooks, result tables, [Milestone 2 Documentation Report](reports/documents/Milestone2_Documentation_Report.docx), [final report](reports/documents/Kindify_Final_Report.docx), [presentation](reports/presentations/Kindify_Final_Presentation.pptx) |

---

## Contents
1. [Research questions and answers](#research-questions-and-answers)
2. [Results](#results)
3. [Approach](#approach)
4. [Project journey: problems and solutions](#project-journey-problems-and-solutions)
5. [Repository structure](#repository-structure)
6. [Getting started](#getting-started)
7. [The demo](#the-demo)
8. [Limitations and future work](#limitations-and-future-work)
9. [Author and references](#author-and-references)

---

## Research questions and answers

The project started with two research questions (Milestone 1). Each later milestone raised new questions that had no answer at the start; they are listed here with what we found.

| # | Question | Raised in | Answer |
|---|---|---|---|
| **RQ1** | How accurately can a classifier detect toxic Arabic text across dialects and data sources? | M1 | **It depends strongly on the source.** With a source seen in training, F1 ranges from 0.55 (NUHA) to 0.88 (Saudi code-mixing). When a source is left out of training, F1 changes by anything from 0 (Moroccan Darija) to −0.26 (NUHA), and the loss is mostly recall. One overall test score does not predict performance on a new platform or dialect. *(M3, Experiment M3-4)* |
| **RQ2** | Does Arabic letter normalization improve classification? | M1, reworded in M3 | **No.** HAYAA contains no alef/hamza variants at all (0 rows with أ إ آ ٱ), so the original question could not be tested and was reworded to ى→ي and ة→ه. Neither helps: 7 of 8 changes are smaller than the variation between training samples. Character n-grams already share those substrings. *(M2 Exp. 5, M3 Experiment M3-5)* |
| Q3 | Which model is best for Arabic toxicity? | M2 | **Fine-tuned MARBERTv2**, about 0.07 F1 above the classical models in Milestone 2. Pre-training on Arabic and dialectal tweets matters more than any data-balancing choice. *(M2 Exp. 1)* |
| Q4 | How should the 21% Toxic imbalance be handled? | M2 | **Add real Toxic examples, not synthetic ones.** Duplicates, light edits and MARBERTv2 word replacement never beat the unbalanced baseline at the same size; class weights did not help. Adding unused real Toxic rows (set S4, 40% Toxic) improved every model: +0.013 to +0.018 test F1. *(M2 Exp. 2–4)* |
| Q5 | Which text representation works best? | M3 | **A hybrid of TF-IDF and frozen MARBERTv2 sentence vectors.** Character n-grams carry almost all the TF-IDF signal; AraVec is the weakest (averaging loses word order and negation). The hybrid adds about +0.033 F1 over tuned TF-IDF, positive in 100% of 2,000 bootstrap resamples. *(M3, Experiment M3-2)* |
| Q6 | How much does hyperparameter tuning help the classical models? | M3 | **A little:** +0.015 F1 (LR) and +0.007 (SVM). The representation matters more than tuning. *(M3, Experiment M3-1)* |
| Q7 | What does the best model still miss, and why? | After M3 | **Threats and indirect insults.** On a 140-case stress test MARBERTv2 caught only 16 of 58 toxic comments. Two causes: input it had never seen (HAYAA's text has no emojis, stretched letters or Latin letters), and labels: HAYAA marks many threats and indirect insults Safe, so the model learned that. In Milestone 2, 13 of 30 hand-checked errors were already labelling disagreements. *(Retraining phase)* |
| Q8 | Can cleaning the input fix part of it, without retraining? | After M3 | **Partly.** A demo-only input layer (cleaning, Franco-Arabic conversion, English translation) raised the stress-test catch rate from 16 to 26 of 58 with no false alarms. It cannot fix what the labels taught. *(Retraining phase)* |
| Q9 | Can a small targeted dataset fix the blind spot without hurting overall accuracy? | After M3 | **Mostly.** J11: 494 hand-written toxic/safe pairs raised held-out threats caught from 0% to 54% (all held-out Toxic 7% → 42%), no Safe look-alike flagged, −0.007 HAYAA F1. J13: 281 more pairs in 8 dialects (CPU, top 4 layers trained): new held-out pairs caught 55% → 83% with Safe flagged 21% → 5%; old pairs 42% → 55%; HAYAA F1 0.757 → 0.748. *(Retraining phase)* |

---

## Results

**Test set** (99,759 comments, never used for any choice). All models trained on S4 (52,443 rows, 40% Toxic).

| Stage | Model | Representation | Toxic F1 | Precision | Recall | 95% CI |
|---|---|---|---|---|---|---|
| M2 | Logistic Regression | TF-IDF word 1–2 + char 2–5 | 0.695 | 0.671 | 0.720 | 0.690–0.700 |
| M2 | Linear SVM | TF-IDF word 1–2 + char 2–5 | 0.697 | 0.686 | 0.709 | 0.692–0.702 |
| M3 | Logistic Regression, tuned | TF-IDF word 1–3 + char_wb 1–6 | 0.703 | 0.690 | 0.717 | 0.699–0.708 |
| M3 | Linear SVM, tuned | TF-IDF word 1–3 + char_wb 1–6 | 0.703 | 0.678 | 0.730 | 0.698–0.708 |
| M3 | **Logistic Regression, tuned** | **Hybrid: TF-IDF + frozen MARBERTv2** | **0.736** | 0.717 | 0.757 | 0.732–0.741 |
| M3 | Linear SVM, tuned | Hybrid: TF-IDF + frozen MARBERTv2 | 0.734 | 0.711 | 0.760 | 0.730–0.739 |
| M2 | **MARBERTv2, fine-tuned** | — | **0.764** | 0.748 | 0.781 | 0.760–0.769 |
| After M3 | MARBERTv2 J11, retrained on targeted data | — | 0.757 | 0.722 | 0.796 | 0.753–0.762 |
| After M3 | **MARBERTv2 J13, final (demo)** | — | 0.748 | 0.731 | 0.766 | 0.743–0.753 |

- Validation-to-test gaps are all 0.008 or less, so choices made on validation carried over to the test set.
- The retrained MARBERTv2 trades 0.016 F1 on HAYAA (0.7645 → 0.748) for catching far more held-out threats and indirect insults (table below).

**Retraining, held-out contrast pairs** (batch 1: 73 Toxic + 73 Safe; batch 2: 42 + 42; never used for training):

| Model | Batch 1 Toxic caught | Batch 1 Safe called Toxic | Batch 2 Toxic caught | Batch 2 Safe called Toxic | HAYAA test F1 |
|---|---|---|---|---|---|
| MARBERTv2, Milestone 3 (S4) | 7% | 0% | — | — | 0.7645 |
| MARBERTv2 J11 | 42% | 0% | 55% | 21% | 0.757 |
| **MARBERTv2 J13** | **55%** | **0%** | **83%** | **5%** | 0.748 |

**140-case stress test** (100 cases with a clear answer): MARBERTv2 correct 58 → 64 (demo layer) → 80 (J11); toxic caught 16 → 26 → 42 of 58. Final app on the same 100 cases (P / R / F1): J13 0.980 / 0.828 / 0.897, Weighted 0.966 / 0.483 / 0.644, Contextual 0.836 / 0.879 / 0.857, majority vote 0.979 / 0.793 / 0.876.

**Final app on all hand-written sets** (339 sentences: robustness suite, English set, two manual sets, stress test; from `eval/run_dev_sets.py`):

| Predictor | Precision | Recall | F1 | False positives |
|---|---|---|---|---|
| J13 (MARBERTv2) | 0.994 | 0.913 | 0.952 | 1 |
| Weighted Ensemble | 0.927 | 0.718 | 0.809 | 11 |
| Contextual Ensemble | 0.874 | 0.892 | 0.883 | 25 |
| Majority vote (app headline) | 0.949 | 0.862 | 0.903 | 9 |

These are development sets the models were tuned against, so they are not an unbiased test.

---

## Approach

```
HAYAA (997,589)
  └─ Cleaning: cross-split near-duplicates, conflicting labels, repeats removed
       └─ Splits: train 781,473 · validation 99,317 (halves A and B) · test 99,759
            └─ Training set S4: 52,443 rows, 40% Toxic, real rows only
                 ├─ Representations: word TF-IDF · char TF-IDF · AraVec · frozen MARBERTv2 · hybrid
                 └─ Models: Logistic Regression · Linear SVM · fine-tuned MARBERTv2
                      └─ Threshold per model: best Toxic F1 on validation half A
                           └─ Comparison on half B → one final test evaluation
                                └─ Stress test → demo input layer → targeted retraining (J11, J13)
                                     └─ Demo: J13 + Weighted Ensemble + Contextual Ensemble → majority vote
```

**Evaluation rules used throughout**
- Validation half A chooses settings and thresholds; half B compares setups; the test set is scored only for the final models.
- Toxic F1 is the main metric (the classes are imbalanced); precision, recall, macro F1, PR-AUC and accuracy are reported too.
- 95% confidence intervals and paired comparisons use a 2,000-resample bootstrap.
- Test data is never used for training, thresholds or rules. The 140-case stress test is used once, as a final check.

---

## Project journey: problems and solutions

| Problem | Why it mattered | Solution | Effect |
|---|---|---|---|
| Test comments also appeared in training (near-duplicates) | Inflated, dishonest scores | Strict normalization key; cross-split duplicates and conflicting labels removed (M2) | 16,598 training rows removed; clean, comparable splits |
| Only 21% Toxic | Models under-predict Toxic | Compared copies, synthetic variants, class weights and real rows (M2) | Real rows (S4) won for every model |
| Fine-tuning results vary between runs | A lucky seed could fake a gain | Three seeds for MARBERTv2 (M2) | Every S4 run beat every baseline run |
| No alef variants in HAYAA | RQ2 could not be tested as written | Counted every split; reworded RQ2 (M3) | RQ2 answered for ى→ي and ة→ه |
| 8 GB laptop ran out of memory; MARBERTv2 vectors would take ~9 h on CPU | Experiments could not finish | Freed memory, float32, resumable runs; vectors on a Colab GPU, checked by fingerprint (M3) | All M3 experiments completed |
| AraVec download kept failing on Colab | One required representation missing | Computed locally in a separate Python 3.12 environment (M3) | Four representations compared |
| An earlier version trained on the stress-test cases | Test leakage: perfect score, no learning | Removed; strict rule that test data is never used for training (after M3) | Honest evaluation |
| Best model missed most threats and indirect insults | The demo let harmful comments through | Demo input layer, then targeted retraining with 494 pairs and fixed goals (J11), then 281 more diverse pairs (J13) | Toxic caught 16 → 42 of 58 on the stress test (J11); new held-out pairs 55% → 83% (J13) |
| No GPU left for the second retraining | J13 had to run on an 8 GB laptop | Only the top 4 layers trained, 6,000 HAYAA rows, max length 64, detached process | 144 minutes; keep rule passed |

Each milestone's README gives the full story.

---

## Repository structure

```
app.py                  Gradio demo (Kindify | لُطف)
kindify/                The classifier code, grouped by job:
  cleaning.py           input checks and HAYAA-style cleaning
  preprocessing/        undoing disguises and typos (letters, separators, spaced/joined words, slang, spelling)
  translation.py        Franco-Arabic and English → Arabic
  models.py             Kindify().predict(texts): MARBERTv2 (J13), LR, SVM and MARBERTv2-S4 in one call
  ensemble/             Weighted and Contextual Ensembles (calibration, weights, contextual.joblib)
  history.py            Run History (local SQLite)
  augment.py            noisy copies of training text
requirements.txt        Pinned package versions
assets/                 Logo
milestone1/             Problem definition, dataset, exploration, preprocessing
milestone2/             Cleaning pipeline, three models, balancing experiments, error analysis
milestone3/             Tuning, representations, held-out sources, normalization, final test, saved models
retraining/             Stress test, demo layer results, MARBERTv2 retraining (J11, J13): data, scripts, results
eval/                   Hand-written test sets, input-processing tests, run_dev_sets.py (all predictors + vote)
results/                Every result table and figure: milestone2/, milestone3/, retraining/
reports/                documents/ (Milestone 2 Documentation Report, final report, Milestone 3 report), presentations/ (final deck)
```

---

## Getting started

**Requirements:** Python 3.12 or newer. The saved classical models need scikit-learn 1.9.1 (pinned).

```bash
pip install -r requirements.txt
python app.py              # then open http://127.0.0.1:7860
```

- **LR and SVM** (inside the ensembles) work out of the box. The first run downloads `UBC-NLP/MARBERTv2` (sentence vectors) and `Helsinki-NLP/opus-mt-tc-big-en-ar` (English-to-Arabic translation, about 480 MB; the smaller `Helsinki-NLP/opus-mt-en-ar` is used instead if it is the only one cached).
- **MARBERTv2 weights** (about 326 MB each) are too large for git; they are release files. The demo needs two:
  1. **J13** (the main model): [`marbert_j13.zip`](https://github.com/iceltamer/kindify/releases/download/v1.1/marbert_j13.zip), unzip into `retraining/j13_out/` (or recreate it with `retraining/scripts/j13_cpu.py`, about 2.5 hours on a laptop CPU). If it is missing, J11 ([`marbert_j11.zip`](https://github.com/iceltamer/kindify/releases/download/v1.0/marbert_j11.zip), into `retraining/j11_out/`) is used.
  2. **MARBERTv2-S4** (inside both ensembles): [`marbert_S4.zip`](https://github.com/iceltamer/kindify/releases/download/v1.1/marbert_S4.zip), unzip into `milestone3/kindify_m3/models/` (or recreate it with `milestone3/Milestone3_Colab_MARBERT_finetune.ipynb`).

  ```bash
  curl -L -o marbert_j13.zip https://github.com/iceltamer/kindify/releases/download/v1.1/marbert_j13.zip
  python -c "import zipfile; zipfile.ZipFile('marbert_j13.zip').extractall('retraining/j13_out')"
  curl -L -o marbert_S4.zip https://github.com/iceltamer/kindify/releases/download/v1.1/marbert_S4.zip
  python -c "import zipfile; zipfile.ZipFile('marbert_S4.zip').extractall('milestone3/kindify_m3/models')"
  ```
- **Notebooks** run from their own folder. `milestone3/Milestone3_Notebook.ipynb` downloads HAYAA and caches intermediate results in `~/kindify_cache`.

```python
from kindify.models import Kindify
Kindify(ensembles=True).predict(["انت انسان محترم", "انت غبي"])   # verdict, score and threshold per model
```

---

## The demo

Type a comment in Arabic (any dialect), English or Franco-Arabic. Three predictors each show a verdict, a score against their own threshold and a short explanation:

| Predictor | What it is | Threshold |
|---|---|---|
| **MARBERTv2 (J13)** | The fine-tuned transformer after two rounds of targeted retraining | 0.710 |
| **Weighted Ensemble** | Sigmoid-calibrated LR, SVM and MARBERTv2-S4 scores, weights 0.1 / 0.1 / 0.8 | 0.175 |
| **Contextual Ensemble** | 0.4 × Weighted Ensemble + 0.2 × local TF-IDF SVM + 0.4 × LR on frozen MARBERTv2 vectors | 0.25 |

| Answer | When |
|---|---|
| **Toxic** | At least two of the three predictors say Toxic (majority vote) |
| **Non-toxic** | At most one predictor says Toxic |
| **Unsupported** | No real words: only symbols, numbers, a link, one repeated letter, or emojis only |

Run `python eval/run_dev_sets.py` to score the final app (each predictor and the vote) on the hand-written test sets.

**The input layer (`kindify/cleaning.py`, `kindify/preprocessing/`, `kindify/translation.py`) is not part of the evaluated models.** It prepares the input (removes diacritics, tatweel, stretched letters and invisible characters, joins spaced-out letters, undoes disguises and typos, converts Franco-Arabic, translates English with OPUS-MT). Every HAYAA score comes from the models alone. Successful checks are saved on this computer only, in the Run History tab (`data/kindify_history.sqlite3`), where they can be cleared.

---

## Limitations and future work

**Limitations**
- **Label noise:** HAYAA's 49 sources disagree on what is toxic (for example, "فاشل" is labelled Toxic in only 44% of rows). This caps what any model can reach.
- **Retraining:** J13 catches 83% of the newest held-out pairs but 55% of the first batch; idiomatic threats and reported speech ("he called me a donkey") are still hard. The held-out sets are small (73 + 42 Toxic sentences), so percentages are approximate.
- **Ensembles** are built on MARBERTv2-S4, not J13, and were tuned on small samples; the majority vote was measured only on hand-written sets.
- **Unseen sources:** scores drop on platforms and dialects not seen in training, mostly through lower recall.
- **Test-set reuse:** the HAYAA test set was scored in Milestone 2 and again for the final models; no choice used it, and validation–test gaps are ≤ 0.008.
- **Translation** in the demo can change slang and tone; the app shows the converted text.

**Future work**
- A few thousand more toxic/safe pairs for idiomatic threats and under-covered dialects.
- Consistent relabelling of HAYAA's disputed sources, with a written definition agreed before labelling.
- Evaluation on a second, independent Arabic dataset.

---

## Author and references

**Author:** Icel Tamer Hassan

**References**
- HAYAA dataset: `youssefreda9/HAYAA`, Hugging Face Hub. See the dataset card for its licence and the original sources.
- Abdul-Mageed, M., Elmadany, A., & Nagoudi, E. M. B. (2021). ARBERT & MARBERT: Deep Bidirectional Transformers for Arabic. *ACL 2021*. Model: `UBC-NLP/MARBERTv2`.
- Soliman, A. B., Eissa, K., & El-Beltagy, S. R. (2017). AraVec: A set of Arabic Word Embedding Models for use in Arabic NLP. *Procedia Computer Science*, 117.
- Mubarak, H., Al-Khalifa, H., & Al-Thubaity, A. (2022). Overview of OSACT5 Shared Task on Arabic Offensive Language and Hate Speech Detection. *OSACT 2022*.
- Tiedemann, J., & Thottingal, S. (2020). OPUS-MT: Building open translation services for the World. *EAMT 2020*. Models: `Helsinki-NLP/opus-mt-tc-big-en-ar` (default) and `Helsinki-NLP/opus-mt-en-ar` (fallback).
- Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR*, 12.
- Wolf, T., et al. (2020). Transformers: State-of-the-Art Natural Language Processing. *EMNLP 2020: System Demonstrations*.
- Abid, A., et al. (2019). Gradio: Hassle-Free Sharing and Testing of ML Models in the Wild. arXiv:1906.02569.
