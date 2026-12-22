"""Kindify | لُطف demo: type a comment, see what the three models decide.

    python app.py        then open http://127.0.0.1:7860

Runs the models the report evaluates (kindify_predict.py). No phrase rules override the models,
and nothing typed is saved.

The demo layer in kindify_extras.py (input checks, cleaning, English/Franco translation and the
overall answer) is NOT part of the evaluated models.
"""
import base64
import html
import threading
from pathlib import Path

import gradio as gr

import kindify_extras as X
from kindify_predict import Kindify, prep

BASE = Path(__file__).resolve().parent
LOGO = BASE / "assets" / "kindify_logo.png"

# Test-set Toxic F1 (99,759 texts): Phase F of Milestone3_Notebook.ipynb for LR/SVM; J12 (log step 106) for MARBERTv2 (J11).
MODELS = {
    "MARBERTv2": ("MARBERTv2", "Primary fine-tuned transformer, retrained in Phase J", 0.757),
    "LR": ("Logistic Regression", "Hybrid TF-IDF + MARBERTv2 vectors", 0.736),
    "SVM": ("Linear SVM", "Hybrid TF-IDF + MARBERTv2 vectors", 0.734),
}
ORDER = ["MARBERTv2", "LR", "SVM"]
BANNER = {"Toxic": "#7f1d3f", "Safe": "#16a34a", "Context-dependent": "#4c1d95", "Unsupported": "#4b5563"}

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
NOTE = ("<p class='kf-note'>These explanations describe each model's threshold-based decision. "
        "They are not a claim about which words caused the prediction. "
        "A Safe result does not guarantee that a comment is harmless. "
        "Input checks, cleaning, translation and the overall result are a demo layer around the models, "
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


def get_predictor():
    global K
    with _LOCK:
        if K is None:
            K = Kindify()
    return K


def word_signals(k, key, text, toxic):
    """Strongest word-level TF-IDF contributions of a linear model (LR/SVM) for this text.
    Read-only use of the saved model; the score itself comes from kindify_predict.py."""
    m = k.b["models"].get(key)
    if m is None:
        return []
    vec = k.b["word_vec"]
    names = vec.get_feature_names_out()
    row = vec.transform([prep(text, **k.b["prep"])])
    coef = m["clf"].coef_.reshape(-1)[:len(names)]
    contrib = row.multiply(coef).tocsr()
    items = sorted(zip(contrib.indices, contrib.data), key=lambda x: abs(x[1]), reverse=True)
    want = (lambda c: c > 0) if toxic else (lambda c: c < 0)
    return [str(names[i]) for i, c in items if want(c) and len(str(names[i]).strip()) >= 2][:3]


def explain_one(key, r, terms):
    score, th = r["score"], r["threshold"]
    if r["score_type"] == "probability":
        metric = f"Toxicity probability: {score:.3f}; decision threshold: {th:.3f}."
    else:
        metric = f"Decision margin: {score:+.3f}; decision boundary: {th:+.3f}."
    verdict = ("The score is at or above this model's threshold, so this model labels the input Toxic." if r["toxic"] else
               "The score is below this model's threshold, so this model labels the input Safe.")
    confidence = ("The score is close to the threshold, so this result is borderline." if abs(score - th) < 0.08 else
                  "The score is separated from the threshold for this model.")
    if terms:
        quoted = ", ".join(f"‘{t}’" for t in terms)
        evidence = (f" Strongest word-level signals supporting this decision: {quoted}." if r["toxic"] else
                    f" Strongest word-level signals pushing toward Safe: {quoted}.")
    elif key == "MARBERTv2":
        evidence = " This transformer does not expose reliable word-level reasons; the explanation is based on its score and threshold."
    else:
        evidence = " No strong readable word-level signals were found; the model also uses character and MARBERTv2 embedding features."
    return f"{verdict} {metric} {confidence}{evidence}"


def card(key, r, terms):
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
            f"<span class='kf-pill' style='background:{color}25;color:{color}'>{'Toxic' if r['toxic'] else 'Safe'}</span>"
            f"<div class='kf-bar'><div class='kf-fill' style='width:{pos:.1f}%;background:{color}'></div>"
            f"<div class='kf-th' style='left:calc({tpos:.1f}% - 1px)'></div></div>"
            f"<div class='kf-nums'>{nums}</div><div class='kf-explain'>{html.escape(explain_one(key, r, terms))}</div>"
            f"<div class='kf-sub'>Reported test Toxic F1: {f1:.3f}</div></div>")


def banner(title, detail):
    return (f"<div class='kf-banner' style='background:{BANNER[title]}'><span>Overall result: {title}</span>"
            f"<span>{html.escape(detail)}</span></div>")


def classify(text):
    status, msg = X.check_input(text or "")
    if status == "empty":
        return "<div class='kf-empty'>Enter Arabic, English, or Franco-Arabic text to begin.</div>"
    if status == "too_long":
        return "<div class='kf-empty'>Please keep the comment under 2,000 characters.</div>"
    if status == "emoji_only":
        return banner("Context-dependent", "Emoji-only input: the models were trained on text without emojis.")
    if status != "ok":
        return banner("Unsupported", msg)
    sent, kind = X.to_arabic(X.normalize(text))
    if X.check_input(sent)[0] != "ok":
        return banner("Unsupported", "Nothing left to classify after translation.")
    try:
        k = get_predictor()
        # MARBERTv2 (J11) was trained with emojis, so it gets the text with emojis kept (J12 evaluated it this way).
        ft_sent = X.normalize(text, keep_emoji=True) if not kind else sent
        results = k.predict([sent], ft_texts=[ft_sent])[0]
    except Exception as exc:
        return f"<div class='kf-empty'>The models could not process this input: {html.escape(str(exc))}</div>"

    title, reason = X.overall(results)
    detail = f"The text needs context: {reason}." if title == "Context-dependent" else "MARBERTv2, LR and SVM agree."
    translation = ""
    if kind:
        translation = (f"<div class='kf-translation'><b>Arabic text used for classification (converted from {kind})</b>"
                       f"<br>{html.escape(sent)}</div>")
    cards = "".join(card(key, results[key], word_signals(k, key, sent, results[key]["toxic"]))
                    for key in ORDER if key in results)
    missing = ("<p class='kf-note'>No fine-tuned MARBERTv2 checkpoint (marbert_j11 or marbert_S4) was found, so only LR and SVM are shown.</p>"
               if "MARBERTv2" not in results else "")
    return banner(title, detail) + translation + f"<div class='kf-grid'>{cards}</div>" + missing + NOTE


with gr.Blocks(title="Kindify | Arabic Toxicity Detector") as demo:
    gr.HTML(header_html())

    with gr.Tab("About Kindify"):
        gr.Markdown(
            """## A little more kindness starts with understanding.

**Kindify | لُطف** takes a closer look at messages that might hurt, insult, or upset someone. It's designed for Arabic dialects, and can also check Franco-Arabic and English by converting them to Arabic first.

**What do the results mean?**

- **Safe:** No strong hurtful language was detected.
- **Toxic:** The wording may be insulting or hurtful.
- **Context-dependent:** The models disagree or the score is close to the threshold, so the situation could change the meaning. Emoji-only input is also shown as Context-dependent.
- **Unsupported:** There are no real words to check (only symbols, numbers, a link or one repeated letter).

MARBERTv2 was retrained after Milestone 3 (Phase J) with extra examples of threats and indirect insults. It now catches far more of them, while its F1 on the HAYAA test set changed only from 0.764 to 0.757.

Words can be tricky: dialect and context matter. Treat the result as a helpful signal, not a final verdict.

Messages are analyzed on this computer. Model files may download the first time you use them. Nothing you type is saved."""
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
                "Each model compares its score with its validation threshold. The overall result is Toxic or Safe when "
                f"all three models agree and MARBERTv2's score is not close to its threshold (within {X.CONTEXT_BAND:.0%} of the gap "
                "from the threshold to 0 or to 1); otherwise it "
                "is Context-dependent. Before the models, the text is cleaned the way HAYAA's training text already is "
                "(no diacritics, tatweel, stretched letters, emojis or invisible characters); MARBERTv2 keeps emojis, because its retraining data had them. English is translated with "
                "OPUS-MT (Helsinki-NLP/opus-mt-en-ar) and Franco-Arabic is converted with a number-to-letter converter and "
                "a word list. Translation can change slang and local meaning, so review the converted text before relying on a result.")

        btn.click(classify, box, out)
        box.submit(classify, box, out)
        clear.click(lambda: EMPTY, None, out)


if __name__ == "__main__":
    demo.queue().launch(
        server_name="127.0.0.1",
        server_port=7860,
        theme=gr.themes.Soft(primary_hue="purple", secondary_hue="violet"),
        css=CSS,
    )
