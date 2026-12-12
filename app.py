"""Kindify demo: type an Arabic comment, see what the three models decide.

    python app.py        then open http://127.0.0.1:7860
"""
import gradio as gr
from kindify_predict import Kindify

K = Kindify()

# Test-set Toxic F1 (99,759 texts): Phase F of Milestone3_Notebook.ipynb and the MARBERTv2 re-training record.
MODELS = {
    "LR": ("Logistic Regression", "TF-IDF + MARBERTv2 vectors · Milestone 3", 0.736),
    "SVM": ("Linear SVM", "TF-IDF + MARBERTv2 vectors · Milestone 3", 0.734),
    "MARBERTv2": ("MARBERTv2", "fine-tuned transformer · Milestone 2 settings", 0.765),
}
SVM_RANGE = 2.0      # SVM margins are drawn on a -2 … +2 scale

CSS = """
.gradio-container {max-width: 1080px !important; margin: auto;}
#hdr {text-align:center; padding: 8px 0 2px;}
#hdr h1 {font-size: 2.1rem; margin: 0; letter-spacing: .5px; color: #f3f4f6;}
#hdr p {color: #9ca3af; margin: 6px 0 0;}
#box textarea {font-size: 1.35rem !important; line-height: 1.8 !important; direction: rtl; text-align: right;}
.kf-banner {border-radius: 14px; padding: 16px 20px; color: #fff; display:flex; align-items:center; justify-content:space-between; margin-bottom: 14px;}
.kf-banner b {font-size: 1.35rem;}
.kf-grid {display:grid; grid-template-columns: repeat(3, 1fr); gap: 14px;}
@media (max-width: 820px) {.kf-grid {grid-template-columns: 1fr;}}
.kf-card {border: 1px solid #374151; border-radius: 14px; padding: 16px; background: #1f2937; box-shadow: 0 2px 8px rgba(0,0,0,.35);}
.kf-card h3 {margin: 0; font-size: 1.1rem; color:#f9fafb;}
.kf-sub {color:#9ca3af; font-size: .82rem; margin: 2px 0 12px;}
.kf-pill {display:inline-block; padding: 6px 14px; border-radius: 999px; font-weight: 700; font-size: 1rem;}
.kf-bar {position: relative; height: 12px; border-radius: 6px; background: #374151; margin: 14px 0 6px; overflow: visible;}
.kf-fill {height: 100%; border-radius: 6px;}
.kf-th {position:absolute; top:-5px; width: 2px; height: 22px; background:#f9fafb;}
.kf-nums {display:flex; justify-content:space-between; color:#d1d5db; font-size:.85rem;}
.kf-f1 {margin-top: 10px; color:#9ca3af; font-size:.8rem; border-top: 1px dashed #374151; padding-top: 8px;}
.kf-empty {color:#9ca3af; text-align:center; padding: 28px; border: 2px dashed #374151; border-radius: 14px;}
"""
# Open in dark mode: Gradio switches its theme to dark when the page URL has ?__theme=dark.
DARK_JS = """() => { const u = new URL(window.location); if (u.searchParams.get('__theme') !== 'dark') { u.searchParams.set('__theme', 'dark'); window.location.replace(u.href); } }"""
RED, GREEN, AMBER = "#ef4444", "#22c55e", "#f59e0b"


def card(key, v):
    name, sub, f1 = MODELS[key]
    toxic = v["toxic"]; s, th = v["score"], v["threshold"]
    if v["score_type"] == "probability":
        pos, tpos = s * 100, th * 100
        nums = f"<span>probability of Toxic <b>{s:.3f}</b></span><span>threshold {th:.3f}</span>"
    else:
        to_pct = lambda x: (max(-SVM_RANGE, min(SVM_RANGE, x)) + SVM_RANGE) / (2 * SVM_RANGE) * 100
        pos, tpos = to_pct(s), to_pct(th)
        nums = f"<span>SVM margin <b>{s:+.3f}</b></span><span>threshold {th:+.3f}</span>"
    col = RED if toxic else GREEN
    pill = f"<span class='kf-pill' style='background:{col}26;color:{col}'>{'● Toxic' if toxic else '● Safe'}</span>"
    return (f"<div class='kf-card'><h3>{name}</h3><div class='kf-sub'>{sub}</div>{pill}"
            f"<div class='kf-bar'><div class='kf-fill' style='width:{pos:.1f}%;background:{col}'></div>"
            f"<div class='kf-th' style='left:calc({tpos:.1f}% - 1px)' title='threshold'></div></div>"
            f"<div class='kf-nums'>{nums}</div><div class='kf-f1'>Test Toxic F1: <b>{f1:.3f}</b></div></div>")


def classify(text):
    if not text or not text.strip():
        return "<div class='kf-empty'>Type an Arabic comment above and press <b>Check</b>.</div>"
    r = K.predict([text])[0]
    votes, n = sum(v["toxic"] for v in r.values()), len(r)
    if votes == n: col, title = RED, "Toxic"
    elif votes == 0: col, title = GREEN, "Safe"
    else: col, title = AMBER, "Models disagree"
    banner = (f"<div class='kf-banner' style='background:{col}'><b>{title}</b>"
              f"<span>{votes} of {n} models say Toxic</span></div>")
    missing = "" if "MARBERTv2" in r else "<p style='color:#6b7280'>Fine-tuned MARBERTv2 is not loaded (marbert_S4 folder not found).</p>"
    return banner + "<div class='kf-grid'>" + "".join(card(k, v) for k, v in r.items()) + "</div>" + missing


with gr.Blocks(title="Kindify") as demo:
    gr.HTML("<div id='hdr'><h1>🛡️ Kindify</h1><p>Arabic toxic content detection · three models, one comment</p></div>")
    with gr.Row():
        with gr.Column(scale=5):
            box = gr.Textbox(label="Arabic comment (any dialect)", lines=3, elem_id="box", placeholder="اكتب تعليقًا هنا…", rtl=True)
        with gr.Column(scale=1, min_width=160):
            btn = gr.Button("Check", variant="primary", size="lg")
            clear = gr.ClearButton(box, value="Clear")
    out = gr.HTML(classify(""))
    gr.Examples(["يا ابن الكلب", "صباح الخير يا أصدقائي، يوم سعيد للجميع", "انت انسان فاشل وما تفهم شي",
                 "الحكومة الفاشلة دمرت البلد"], inputs=box, label="Try an example")
    with gr.Accordion("How to read the results", open=False):
        gr.Markdown(
            "- Each model gives a **score**; the text is **Toxic** for that model when the score is at or above its "
            "**threshold** (black line on the bar), chosen on validation data to maximise F1.\n"
            "- LR and MARBERTv2 give a probability (0–1). The SVM gives a margin (distance from its decision boundary), drawn on a −2 … +2 scale.\n"
            "- Trained on the HAYAA dataset (40% Toxic training set S4). The models follow HAYAA's labels: for example, "
            "'فاشل' (failure) is labelled Toxic in only 44% of training texts, so mild insults without slurs are often scored Safe.")
    btn.click(classify, box, out); box.submit(classify, box, out); clear.click(lambda: classify(""), None, out)

if __name__ == "__main__":
    demo.launch(theme=gr.themes.Soft(primary_hue="indigo", radius_size="lg"), css=CSS, js=DARK_JS)
