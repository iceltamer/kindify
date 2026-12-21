# Kindify | لُطف: Arabic Toxic Content Detection

Kindify labels an Arabic comment as **Safe** or **Toxic**. It works across dialects, and the demo also accepts English and Franco-Arabic.

It is the course project for Natural Language Processing (C-AI424), built over three milestones and a follow-up phase on robustness.

| | |
|---|---|
| **Task** | Binary text classification: Safe (0) / Toxic (1) |
| **Data** | [HAYAA](https://huggingface.co/datasets/youssefreda9/HAYAA): about 1M Arabic texts from 49 merged sources, 21.3% Toxic |
| **Models** | Logistic Regression and Linear SVM (classical); MARBERTv2 (fine-tuned transformer) |
| **Best model** | MARBERTv2, test Toxic F1 **0.765** |
| **Best classical model** | Hybrid LR (TF-IDF + frozen MARBERTv2 vectors), test Toxic F1 **0.736** |
| **Retrained MARBERTv2** (used by the demo) | Catches 42% of held-out threats and indirect insults instead of 7%, with no new false alarms; test Toxic F1 **0.757** |
| **Demo** | Gradio app: one comment in, three models' verdicts out, with an overall answer |
| **Report and slides** | `reports/Kindify_Final_Report.docx` (the presentation is kept out of the repo) |

---

## Results (test set, 99,759 texts, Toxic F1)

| Milestone | Model | Representation | Toxic F1 | 95% CI |
|---|---|---|---|---|
| M2 | Logistic Regression | TF-IDF word 1–2 + char 2–5 | 0.695 | 0.690–0.700 |
| M2 | Linear SVM | TF-IDF word 1–2 + char 2–5 | 0.697 | 0.692–0.702 |
| M2 | **MARBERTv2, fine-tuned** | — | **0.764** | 0.760–0.769 |
| M3 | Logistic Regression, tuned | TF-IDF word 1–3 + char_wb 1–6 | 0.703 | 0.699–0.708 |
| M3 | Linear SVM, tuned | TF-IDF word 1–3 + char_wb 1–6 | 0.703 | 0.698–0.708 |
| M3 | **Logistic Regression, tuned** | **Hybrid: TF-IDF + frozen MARBERTv2 vectors** | **0.736** | 0.732–0.741 |
| M3 | Linear SVM, tuned | Hybrid: TF-IDF + frozen MARBERTv2 vectors | 0.734 | 0.730–0.739 |
| After M3 | MARBERTv2, retrained on targeted data (demo model) | — | 0.757 | — |

**Main findings**
- **Hybrid features:** tuning the classical models and adding frozen MARBERTv2 sentence vectors gains about **+0.04 F1** over Milestone 2, positive in 100% of bootstrap resamples.
- **Representations:** character n-grams carry most of the TF-IDF signal. AraVec (averaged static vectors) is weakest.
- **RQ1:** performance depends strongly on the data source. It drops by 0 to 0.26 F1 on sources not seen in training.
- **RQ2:** letter normalization (ى→ي, ة→ه) neither helps nor hurts.
- **Validation vs test:** every gap is ≤ 0.008, so choices made on validation hold on test.
- **Retraining:** 494 targeted toxic/safe pairs raised held-out threats caught from 0% to 54% (all held-out Toxic 7% → 42%), with no Safe look-alike flagged and test F1 down 0.007. The goal of about 80% was not reached. See `retraining/`.

---

## Project structure

```
app.py                  Gradio demo (Kindify | لُطف)
kindify_predict.py      One prediction function for all three models: Kindify().predict(texts)
kindify_extras.py       Demo-only input layer: input checks, cleaning, English/Franco → Arabic, overall answer
requirements.txt
assets/                 Logo
milestone1/             Problem, dataset, exploration, preprocessing (summary)
milestone2/             Notebook + results: cleaning, LR / SVM / MARBERTv2, balancing, error analysis
milestone3/             Notebooks + results + saved models: tuning, representations, held-out sources, final test
retraining/             Extreme Testing Suite, demo-layer results, MARBERTv2 retraining and its results
reports/                Final report (Milestones 1–3 and the retraining)
```

Each folder has its own README with details.

---

## How to run

1. **Install** Python 3.12+ and the packages:
   ```
   pip install -r requirements.txt
   ```
2. **Run the demo:**
   ```
   python app.py
   ```
   Then open http://127.0.0.1:7860.
   - **LR and SVM** work out of the box. The first run downloads `UBC-NLP/MARBERTv2` (for the sentence vectors) and `Helsinki-NLP/opus-mt-en-ar` (for English translation).
   - **MARBERTv2** weights are not in git (about 326 MB each). The demo uses the first folder it finds:
     1. `retraining/j11_out/marbert_j11/`: the retrained model. Create it with `retraining/J11_Colab.ipynb` (needs `marbert_S4` first; see `retraining/README.md`).
     2. `milestone3/kindify_m3/models/marbert_S4/`: the Milestone 3 model. Create it with `milestone3/Milestone3_Colab_MARBERT_finetune.ipynb` on Colab.
     Without either, the demo shows LR and SVM only.
3. **Run the notebooks** from their own folder.
   - `milestone3/Milestone3_Notebook.ipynb` downloads HAYAA and caches intermediate results in `~/kindify_cache`.
   - The frozen MARBERTv2 and AraVec vectors come from the Colab notebook and the AraVec script. Place them in `~/kindify_cache/embeddings/`.

---

## The demo

- **Input:** type a comment in Arabic (any dialect), English or Franco-Arabic.
- **Output:** each model shows its verdict, its score against its threshold, and a short explanation. For LR and SVM, the explanation names the words that pushed the decision.
- **Overall answer:**

| Answer | When |
|---|---|
| **Toxic / Safe** | All three models agree, and MARBERTv2's score is not close to its threshold |
| **Context-dependent** | The models disagree, or MARBERTv2's score is within 0.15 of its threshold, or the input is emoji only |
| **Unsupported** | There are no real words: only symbols, numbers, a link or one repeated letter |

**Demo layer (`kindify_extras.py`): not part of the evaluated models**

Before the models run, the text is:
- cleaned the way HAYAA's training text already is (no diacritics, tatweel, stretched letters, emojis or invisible characters);
- translated from English with OPUS-MT;
- converted from Franco-Arabic with number-to-letter rules and a word list.

Every reported score comes from the models alone.

**Effect, on the 140-case Extreme Testing Suite:** the demo layer raised MARBERTv2 from 16 to 26 of 58 Toxic comments caught, and the retrained MARBERTv2 to **42 of 58**, with no new false alarm. Details are in `retraining/`.

---

## Limitations

- **Label disagreement:** HAYAA's sources disagree on what is toxic. For example, "فاشل" (failure) is labelled Toxic in only 44% of rows. In Milestone 2, 13 of 30 hand-checked errors were labelling disagreements.
- **Missed toxicity:** HAYAA labels most threats and indirect insults as Safe, so the models often miss them. Retraining on targeted data helped (7% → 42% caught on held-out sentences) but did not reach the 80% goal; idiomatic threats and dialects with few examples are still missed.
- **Unseen sources:** scores drop on sources not seen in training, mostly through lower recall.
- **Test set reuse:** the test set was also scored once in Milestone 2. No Milestone 3 choice used it, but it is not a fully fresh test.
- **Translation:** it can change slang or tone, so check the converted text the demo shows.
- **Retrained weights:** the Milestone 2 fine-tuned MARBERTv2 weights were lost and re-trained with the same settings (test F1 0.7645 now vs 0.7641 then).

---

## Author

Icel Tamer Hassan

## References

- HAYAA dataset: `youssefreda9/HAYAA`, Hugging Face Hub. See the dataset card for its licence and the original sources.
- Abdul-Mageed, M., Elmadany, A., & Nagoudi, E. M. B. (2021). ARBERT & MARBERT: Deep Bidirectional Transformers for Arabic. *ACL 2021*. Model: `UBC-NLP/MARBERTv2`.
- Soliman, A. B., Eissa, K., & El-Beltagy, S. R. (2017). AraVec: A set of Arabic Word Embedding Models for use in Arabic NLP. *Procedia Computer Science*, 117.
- Tiedemann, J., & Thottingal, S. (2020). OPUS-MT: Building open translation services for the World. *EAMT 2020*. Model: `Helsinki-NLP/opus-mt-en-ar`.
- Mubarak, H., et al. (2022). Overview of OSACT5 shared task on Arabic offensive language and hate speech detection. *OSACT 2022*.
- Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR*, 12.
- Wolf, T., et al. (2020). Transformers: State-of-the-Art Natural Language Processing. *EMNLP 2020: System Demonstrations*.
