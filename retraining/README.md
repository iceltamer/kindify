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
- **Cleaning:** removes what HAYAA's training text never contains (diacritics, tatweel, stretched letters, emojis, invisible characters).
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

## 3. Retraining MARBERTv2 (in progress)
- **Why:** HAYAA labels most threats and indirect insults as Safe, so the model learned that.
- **Plan:** continue training the current model on:
  - strictly relabelled threats;
  - new emoji tweets (OSACT5);
  - about 300 toxic/safe pairs in several dialects.
- **Testing:**
  - on a held-out 15% of the new pairs, against goals set before training;
  - on HAYAA's test set;
  - once on the suite.

Results will be added here.
