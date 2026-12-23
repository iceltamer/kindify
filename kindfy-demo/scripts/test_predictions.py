"""Run every scripted comment through the app's own classify() and save the real results."""
import json, re, sys
from app_isolated import app, DEMO
sys.stdout.reconfigure(encoding="utf-8")
G = {
"scene6": ["إنت فاشل","إنت فااااشل","إنت غ ب ي","إنت غ.ب.ي","محتواك جميل جدًا","الفيديو محتاج تحسين شوية","أنا مش متفق معاك","عاش يا بطل","إنت مش غبي"],
"scene2": ["بجد المحتوى جميل أوي ❤️","عاش، كمل!","بحب فيديوهاتك جدًا","إنت بجد فاكر نفسك مين؟","مفيش حد طايقك أصلاً"],
"scene3": ["إنت فاشل ومش هتنجح","شكلك يضحك بجد","إنت غبي ولا بتستعبط؟","محدش مهتم بيك","محتواك زبالة","إنت شخص مستفز جدًا","روح شوفلك حاجة مفيدة","مفيش حد بيحبك","إنت عبييييط","إنت غ ب ي","يا فاااااشل","إنت غ.ب.ي","بطل تنزل بقى","إنت مقرف","امسح الأكونت أحسن"],
"scene7": ["عاش، كمل ❤️","بجد المحتوى جميل","عندي اقتراح ممكن يحسن الفيديو","مستني الفيديو الجاي","أنا مختلف معاك بس بحترم رأيك"]}
out = {}
for g, ts in G.items():
    for t in ts:
        h = app.classify(t)
        m = re.search(r"Result: ([\w-]+)</span><span>(.*?)</span>", h)
        out.setdefault(g, []).append({"text": t, "result": m[1] if m else None, "detail": m[2] if m else h[:200]})
        print(g, "|", t, "|", m[1] if m else "?", "|", m[2] if m else h[:200], flush=True)
(DEMO / "assets/recording/predictions.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
