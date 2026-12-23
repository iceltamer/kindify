"""Kindify | لُطف: Arabic toxic-content detection. The code, grouped by job:

- cleaning.py      input checks and HAYAA-style cleaning
- preprocessing/   undoing disguises and typos (dotless and look-alike letters, separators, spaced or joined words,
                   slang, spelling); process(text) is the entry point
- translation.py   Franco-Arabic and English -> Arabic
- models.py        loading and running MARBERTv2, Logistic Regression and Linear SVM
- history.py       Run History (local SQLite)
- augment.py       noisy copies of training text (v2 training data)
"""
