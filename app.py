"""Kindify | لُطف demo: type a comment; three predictors give their verdicts and the answer is their majority (2 of 3).

    python app.py        then open http://127.0.0.1:7860

Predictors: MARBERTv2 (J13, kindify/models.py), the Weighted Ensemble and the Contextual Ensemble (kindify/ensemble).
No phrase rules override the models,
and successful runs are saved only on this computer, in the Run History tab
(data/kindify_history.sqlite3; clear it there or delete the file).

The input layer in kindify/ (cleaning.py: input checks and cleaning; preprocessing/: disguised words, typos,
slang; translation.py: English/Franco -> Arabic) is NOT
part of the evaluated models.
"""
import base64
import html
import sqlite3
import threading
from pathlib import Path

import gradio as gr

from kindify import cleaning, ensemble, translation
from kindify.history import HistoryStore
from kindify.models import Kindify
from kindify.preprocessing import process

BASE = Path(__file__).resolve().parent
LOGO = BASE / "assets" / "kindify_logo.png"

# Name, description, reported score (MARBERTv2: retraining/j13_out/j13_results.csv; ensembles: their own validation reports).
MODELS = {
    "MARBERTv2": ("MARBERTv2 (J13)", "Fine-tuned transformer, retrained with contrast pairs",
                  "HAYAA test Toxic F1 (99,759 texts): 0.748"),
    "Weighted": ("Weighted Ensemble", "Calibrated LR + SVM + MARBERTv2-S4 (weights 0.1 / 0.1 / 0.8)",
                 "HAYAA validation Toxic F1 (798 texts): 0.711"),
    "Contextual": ("Contextual Ensemble", "Weighted Ensemble + local SVM + embedding LR",
                   "HAYAA sample Toxic F1 (500 texts): 0.725"),
}
ORDER = ["MARBERTv2", "Weighted", "Contextual"]   # the answer is the majority of these three verdicts
BANNER = {"Toxic": "#7f1d3f", "Non-toxic": "#16a34a", "Unsupported": "#4b5563"}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');

:root { --kf-purple:#8b5cf6; --kf-purple-dark:#6d28d9; --kf-bg:#100d1c; --kf-panel:#1c1730; --kf-border:#393052; }

.gradio-container {max-width:1120px!important;margin:auto!important;background:var(--kf-bg)!important;color:#f5f3ff!important}
body,.gradio-container {background:var(--kf-bg)!important}

#kf-header{padding:22px 0 12px}
#kf-brand{display:flex;align-items:center;justify-content:center;gap:14px;direction:ltr}
#kf-brand-text{display:flex;flex-direction:column;align-items:center;width:max-content}
#kf-logo{display:block;width:83px;height:83px;object-fit:contain;margin:0}
#kf-header h1{font-family:'Cairo',sans-serif!important;font-size:2.45rem;font-weight:800;letter-spacing:.3px;color:#c4b5fd;margin:0}
#kf-header p{color:#c4bfd4;margin:7px 0 0;font-size:1rem;text-align:center;width:100%}

#kf-input textarea{font-size:1.2rem!important;line-height:1.8!important;direction:rtl;text-align:right}

.kf-banner{border-radius:14px;padding:16px 20px;color:white;display:flex;align-items:center;justify-content:space-between;gap:12px;margin:8px 0 14px;font-weight:700}
.kf-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:13px}
.kf-card{border:1px solid var(--kf-border);border-radius:14px;padding:16px;background:var(--kf-panel);box-shadow:0 3px 12px #0003}
.kf-card h3{margin:0;color:#f5f3ff;font-size:1.08rem}.kf-sub{color:#b8afcf;font-size:.82rem;margin:4px 0 12px}
.kf-pill{display:inline-block;padding:6px 13px;border-radius:999px;font-weight:700}
.kf-bar{position:relative;height:10px;border-radius:7px;background:#393052;margin:14px 0 7px;overflow:visible}
.kf-fill{height:100%;border-radius:7px}.kf-th{position:absolute;top:-5px;width:2px;height:20px;background:#fff}
.kf-nums{display:flex;justify-content:space-between;gap:8px;color:#ddd6f3;font-size:.8rem;flex-wrap:wrap}
.kf-explain{color:#e9e3f7;font-size:.88rem;line-height:1.55;margin-top:12px;border-top:1px solid var(--kf-border);padding-top:10px}
.kf-note{color:#b8afcf;font-size:.82rem;line-height:1.55}
.kf-empty{color:#c4bfd4;text-align:center;padding:26px;border:1px dashed #625481;border-radius:14px}
.kf-translation{direction:rtl;text-align:right;background:#211a38;border:1px solid #51406f;border-radius:10px;padding:12px;margin-bottom:14px;color:#f5f3ff}
button.primary{background:var(--kf-purple)!important;border-color:var(--kf-purple)!important}
button.primary:hover{background:var(--kf-purple-dark)!important}
footer{display:none!important}
"""

EMPTY = "<div class='kf-empty'>Your classification results will appear here.</div>"
NOTE = ("<p class='kf-note'>Each card shows one predictor's score and threshold; the result is the majority of the "
        "three verdicts. They are not a claim about which words caused the prediction. "
        "A Non-toxic result does not guarantee that a comment is harmless. "
        "Input checks, input processing, cleaning and translation are a demo layer around the model, "
        "not part of the evaluated models.</p>")


def header_html():
    logo = ""
    if LOGO.is_file():
        logo = f"<img id='kf-logo' src='data:image/png;base64,{base64.b64encode(LOGO.read_bytes()).decode()}' alt='Kindify logo'>"
    return ("<div id='kf-header'><div id='kf-brand'>"
            "<div id='kf-brand-text'><h1>Kindify | <bdi dir='rtl'>لُطف</bdi></h1>"
            "<p>Arabic dialect toxicity detection</p></div>"
            f"{logo}</div></div>")


# Models load on the first click, so the page opens quickly.
K = None
_LOCK = threading.Lock()


HISTORY = None
_HISTORY_LOCK = threading.Lock()


def get_history():
    global HISTORY
    with _HISTORY_LOCK:
        if HISTORY is None:
            HISTORY = HistoryStore()
    return HISTORY


def get_predictor():
    global K
    with _LOCK:
        if K is None:
            K = Kindify(ensembles=True)    # J13 + LR, SVM, frozen encoder and S4 for the two ensembles
    return K


def explain_one(key, r):
    score, th = r["score"], r["threshold"]
    if r["score_type"] == "probability":
        metric = f"Toxicity probability: {score:.3f}; decision threshold: {th:.3f}."
    else:
        metric = f"Decision margin: {score:+.3f}; decision boundary: {th:+.3f}."
    verdict = ("The score is at or above this model's threshold, so this model labels the input Toxic." if r["toxic"] else
               "The score is below this model's threshold, so this model labels the input Non-toxic.")
    confidence = ("The score is close to the threshold, so this result is borderline." if abs(score - th) < 0.08 else
                  "The score is separated from the threshold for this model.")
    if key == "MARBERTv2":
        evidence = " This transformer does not expose reliable word-level reasons; the explanation is based on its score and threshold."
    else:
        evidence = " Weighted parts of the score: " + ", ".join(f"{n} {v:.3f}" for n, v in r.get("contributions", {}).items()) + "."
    return f"{verdict} {metric} {confidence}{evidence}"


def card(key, r):
    name, subtitle, f1 = MODELS[key]
    score, th = r["score"], r["threshold"]
    color = "#fb7185" if r["toxic"] else "#a78bfa"
    if r["score_type"] == "probability":
        pos, tpos = score * 100, th * 100
        nums = f"<span>Probability <b>{score:.3f}</b></span><span>Threshold {th:.3f}</span>"
    else:
        pos, tpos = ((max(-2, min(2, x)) + 2) / 4 * 100 for x in (score, th))
        nums = f"<span>Margin <b>{score:+.3f}</b></span><span>Boundary {th:+.3f}</span>"
    return (f"<div class='kf-card'><h3>{html.escape(name)}</h3><div class='kf-sub'>{html.escape(subtitle)}</div>"
            f"<span class='kf-pill' style='background:{color}25;color:{color}'>{'Toxic' if r['toxic'] else 'Non-toxic'}</span>"
            f"<div class='kf-bar'><div class='kf-fill' style='width:{pos:.1f}%;background:{color}'></div>"
            f"<div class='kf-th' style='left:calc({tpos:.1f}% - 1px)'></div></div>"
            f"<div class='kf-nums'>{nums}</div><div class='kf-explain'>{html.escape(explain_one(key, r))}</div>"
            f"<div class='kf-sub'>{html.escape(f1)}</div></div>")


def banner(title, detail):
    return (f"<div class='kf-banner' style='background:{BANNER[title]}'><span>Result: {title}</span>"
            f"<span>{html.escape(detail)}</span></div>")


def model_inputs(text):
    """(text for LR/SVM, text for MARBERTv2, translated-from) through the demo layer, or None if nothing is left."""
    try:
        sent, kind = translation.to_arabic(cleaning.normalize(text))
    except translation.TranslationError:
        return None
    if cleaning.check_input(sent)[0] != "ok":
        return None
    # MARBERTv2 (J11) was trained with emojis, so it gets the text with emojis kept (J12 evaluated it this way).
    return sent, (cleaning.normalize(text, keep_emoji=True) if not kind else sent), kind


def combine(r_orig, r_proc, w):
    """Dual input: per model, score = (1 - w) * original + w * processed, w = confidence of the corrections.
    A weighted mean, never the maximum, so a disguise or a typo cannot add toxicity by itself."""
    res = {}
    for key, a in r_orig.items():
        b = r_proc[key]; s = (1 - w) * a["score"] + w * b["score"]
        res[key] = {**a, "score": s, "toxic": bool(s >= a["threshold"])}
    return res


def processing_html(proc):
    if not proc["changed"]:
        return ""
    fixes = ", ".join(f"‘{html.escape(a)}’ → ‘{html.escape(b)}’" for a, b, t, c in proc["corrections"][:6])
    kinds = ", ".join(m.replace("_", " ") for m in proc["manipulations"])
    return (f"<div class='kf-translation'><b>Input processing</b> (detected: {html.escape(kinds)}; "
            f"confidence {proc['confidence']:.2f})<br>{html.escape(proc['normalized'])}"
            + (f"<br><span class='kf-note'>{fixes}</span>" if fixes else "")
            + "<br><span class='kf-note'>Both the original and the processed text were scored; the score shown is their "
              "confidence-weighted average.</span></div>")


def predictors(k, ok):
    """The three predictors for each input path: J13's score, and the two ensembles (built on LR, SVM and S4)."""
    out = k.predict([p[0] for p in ok], ft_texts=[p[1] for p in ok])
    frozen = k.last_frozen
    res = []
    for i, (r, p) in enumerate(zip(out, ok)):
        w = ensemble.weighted(r)
        res.append({"MARBERTv2": r["MARBERTv2"], "Weighted": w, "Contextual": ensemble.contextual(p[0], frozen[i:i + 1], w)})
    return res


def predict_text(text):
    """Full app path for one text: (results of the three predictors, number of Toxic votes, processing info, inputs used)
    or None when nothing is left to classify. Used by classify() and by eval/run_dev_sets.py."""
    proc = process(text)
    paths = [model_inputs(text)] + ([model_inputs(proc["normalized"])] if proc["changed"] else [])
    ok = [p for p in paths if p]
    if not ok:
        return None
    out = predictors(get_predictor(), ok)
    results = combine(out[0], out[1], proc["confidence"]) if len(ok) == 2 else out[0]
    return results, sum(results[key]["toxic"] for key in ORDER), proc, ok


def classify(text):
    status, msg = cleaning.check_input(text or "")
    if status == "empty":
        return "<div class='kf-empty'>Enter Arabic, English, or Franco-Arabic text to begin.</div>"
    if status == "too_long":
        return "<div class='kf-empty'>Please keep the comment under 2,000 characters.</div>"
    if status == "emoji_only":
        return banner("Unsupported", "Emoji-only input: there are no words to classify.")
    if status != "ok":
        return banner("Unsupported", msg)
    # Input processing (kindify/preprocessing): undo disguises and typos (s.t.u.p.1.d, انتغبي, ڪلب ...). No word list decides
    # toxicity; the models still decide. The original and the processed text are both scored (dual input).
    try:
        got = predict_text(text)
    except Exception as exc:
        return f"<div class='kf-empty'>The models could not process this input: {html.escape(str(exc))}</div>"
    if got is None:
        return banner("Unsupported", "Nothing left to classify after translation.")
    results, votes, proc, ok = got
    sent, kind = ok[-1][0], ok[-1][2]
    title = "Toxic" if votes >= 2 else "Non-toxic"      # majority of the three predictors
    detail = f"{votes} of 3 predictors say Toxic"
    translation = ""
    if kind:
        translation = (f"<div class='kf-translation'><b>Arabic text used for classification (converted from {kind})</b>"
                       f"<br>{html.escape(sent)}</div>")
    processing = processing_html(proc)
    cards = "".join(card(key, results[key]) for key in ORDER)
    missing = ""
    history_notice = ""
    try:
        get_history().save(text, sent, kind, title, results)
    except (sqlite3.Error, OSError) as exc:
        history_notice = ("<p class='kf-note'>The result is shown, but this run could not be saved to Run History: "
                          f"{html.escape(str(exc))}</p>")
    return (banner(title, detail) + processing + translation + f"<div class='kf-grid'>{cards}</div>" + missing
            + history_notice + NOTE)


def history_html():
    try:
        rows = get_history().list_runs()
    except (sqlite3.Error, OSError) as exc:
        return f"<div class='kf-empty'>Run History is unavailable: {html.escape(str(exc))}</div>"
    if not rows:
        return "<div class='kf-empty'>No saved runs yet.</div>"
    cards = []
    for row in rows:
        scores = " · ".join(f"{html.escape(MODELS.get(k, (k,))[0])}: {'Toxic' if v['toxic'] else 'Non-toxic'} "
                            f"({v['score']:.3f}, threshold {v['threshold']:.3f})" for k, v in row["results"].items())
        used = (f"<div class='kf-note'>Text used: {html.escape(row['arabic_text'])}</div>"
                if row["arabic_text"] != row["input_text"] else "")
        cards.append(f"<div class='kf-card'><div class='kf-sub'>{html.escape(row['created_at'])} · "
                     f"{html.escape(row['input_language'])}</div><div>{html.escape(row['input_text'])}</div>{used}"
                     f"<p><b>{html.escape(row['overall'])}</b></p><div class='kf-note'>{scores}</div></div>")
    return "<div class='kf-grid'>" + "".join(cards) + "</div>"


def clear_history():
    try:
        get_history().clear()
    except (sqlite3.Error, OSError) as exc:
        return f"<div class='kf-empty'>Could not clear Run History: {html.escape(str(exc))}</div>"
    return history_html()


with gr.Blocks(title="Kindify | Arabic Toxicity Detector") as demo:
    gr.HTML(header_html())

    with gr.Tab("About Kindify"):
        gr.Markdown(
            """## A little more kindness starts with understanding.

**Kindify | لُطف** takes a closer look at messages that might hurt, insult, or upset someone. It's designed for Arabic dialects, and can also check Franco-Arabic and English by converting them to Arabic first.

**What do the results mean?**

- **Toxic:** at least two of the three predictors (MARBERTv2, the Weighted Ensemble and the Contextual Ensemble) scored the text at or above their thresholds: the wording may be insulting or hurtful.
- **Non-toxic:** at most one predictor flagged it: no strong hurtful language was detected.
- **Unsupported:** There are no real words to check (only emojis, symbols, numbers, a link or one repeated letter).

Each predictor shows its score and its threshold, chosen on validation data (MARBERTv2: 0.710).

MARBERTv2 was retrained twice after Milestone 3 (J11, then J13) with toxic/safe contrast pairs in many dialects. It now catches most threats and indirect insults in held-out pairs (83% of the newest set, 7% before), while its F1 on the HAYAA test set changed from 0.7645 to 0.748.

Words can be tricky: dialect and context matter. Treat the result as a helpful signal, not a final verdict.

Messages are analyzed on this computer. Model files may download the first time you use them. Successful classifications are saved on this computer only, in the Run History tab, where you can clear them."""
        )

    with gr.Tab("Classify"):
        with gr.Row():
            with gr.Column(scale=5):
                box = gr.Textbox(show_label=False, lines=4, elem_id="kf-input", placeholder="اكتب تعليقك هنا...", rtl=True)
                btn = gr.Button("Classify", variant="primary", size="lg")
                clear = gr.ClearButton(box, value="Clear")

        out = gr.HTML(EMPTY)

        gr.Examples([
            "السلام عليكم😊",
            "ولك انت ما بتفهم شي",
            " so stupid انت بجد",
            "واحشنييي كتيييير يا حبييييبي",
        ], inputs=box, label="Quick Picks · One-Tap Away")

        with gr.Accordion("Understanding the results", open=False):
            gr.Markdown(
                "The result is the majority vote of three predictors: MARBERTv2 (J13), the Weighted Ensemble (calibrated "
                "LR, SVM and MARBERTv2-S4 scores) and the Contextual Ensemble (the Weighted Ensemble plus a local SVM and an "
                "embedding LR). Each is Toxic if its score is at or above its own validation threshold. Input processing first undoes common disguises and typos (s.t.u.p.1.d, spaced or joined "
                "words, look-alike letters, leetspeak, texting slang such as 'u r'). It never decides toxicity itself; when it "
                "changes the text, both versions are scored and the score is their average, weighted by how confident "
                "the corrections are. Then the text is cleaned the way HAYAA's training text already is "
                "(no diacritics, tatweel, stretched letters, emojis or invisible characters); MARBERTv2 keeps emojis, because its retraining data had them. English is translated with "
                "OPUS-MT (Helsinki-NLP/opus-mt-tc-big-en-ar) and Franco-Arabic is converted with a number-to-letter converter and "
                "a word list. Translation can change slang and local meaning, so review the converted text before relying on a result.")

        btn.click(classify, box, out)
        box.submit(classify, box, out)
        clear.click(lambda: EMPTY, None, out)

    with gr.Tab("Run History"):
        gr.Markdown("Successful classifications are saved on this computer only (`data/kindify_history.sqlite3`), newest first.")
        with gr.Row():
            refresh_history = gr.Button("Refresh")
            clear_all = gr.Button("Clear history")
        history_out = gr.HTML(history_html())
        refresh_history.click(history_html, None, history_out)
        clear_all.click(clear_history, None, history_out)


if __name__ == "__main__":
    demo.queue().launch(
        server_name="127.0.0.1",
        server_port=7860,
        theme=gr.themes.Soft(primary_hue="purple", secondary_hue="violet"),
        css=CSS,
    )
