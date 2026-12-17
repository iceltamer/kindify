# Milestone 1: problem, dataset and preprocessing

Summary of the Milestone 1 report (submitted 6 Nov 2026). The full write-up is in the final report in `reports/`.

## Problem
- **Task:** binary text classification. Each Arabic text is **Safe (0)** or **Toxic (1)**.
- **Domain:** content moderation for Arabic social media.
- **Why it's hard:**
  - Arabic is written in Modern Standard Arabic and many dialects, with informal spelling;
  - most moderation tools are built for English.
- **Objectives:**
  1. analyze a large multi-source Arabic toxicity dataset;
  2. build a preprocessing pipeline for informal, dialectal Arabic;
  3. compare a classical baseline with an Arabic transformer;
  4. evaluate with metrics suited to imbalanced data and test generalization across sources.
- **Research questions:**
  - **RQ1:** how accurately can a classifier detect toxic Arabic text across dialects and data sources?
  - **RQ2:** does Arabic-specific normalization improve classification?

## Dataset: HAYAA
- [youssefreda9/HAYAA](https://huggingface.co/datasets/youssefreda9/HAYAA) on Hugging Face.
- **Size:** 997,589 texts: 798,071 train, 99,759 validation and 99,759 test.
- **Fields:** `text`, `label` (0/1), `source` (original dataset; pipe-joined when a text appears in several), `dialect` (empty for every row).

## Exploration (training split)

| Analysis | Finding |
|---|---|
| Data quality | No missing texts, duplicates or empty rows. No links, mentions, emojis, diacritics or tatweel in a 10k sample. The dialect field is empty. |
| Class balance | 78.7% Safe, 21.3% Toxic (about 3.7 : 1), so F1, precision and recall matter more than accuracy |
| Sources | Arabic_Superset is 39% of the data. Toxic share ranges from 2.3% to 74.2% by source, so source effects must be controlled. |
| Text length | Toxic texts are longer on average (94 vs 70 characters); the median is 58 characters |
| Arabic traits | Mixed dialects (Gulf, Levantine, Moroccan, Saudi code-mixing); informal spelling; Arabizi appears transliterated into Arabic script |

## Preprocessing chosen
1. Whitespace normalization.
2. Alef normalization (أ إ آ → ا).
3. Alef maqsura normalization (ى → ي).
4. Label mapping to readable names.

**Not applied, with the reason:**
- **Removing diacritics and tatweel:** none are present.
- **Removing punctuation:** it can carry tone.
- **Removing stop words:** pronouns and negations matter in insults.
- **Stemming:** standard stemmers handle dialects poorly.

## Later corrections
Milestone 3 counted every split and found **0** hamza/alef variants (أ إ آ ٱ) in HAYAA. The data was already normalized, so the alef question could not be tested. RQ2 was redefined as ى→ي and ة→ه (see `milestone3/`).
