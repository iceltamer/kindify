"""J13 (CPU, laptop): continue J11 with the new contrast pairs (batches 11 + 12), training only the top layers.

Why CPU and partial: no Colab GPU; a full fine-tune of MARBERTv2 on a CPU would take many hours. Training only the
top 4 encoder layers + pooler + classifier keeps it to minutes and changes less of what J11 learned.

Training set (one epoch, shuffled, seed 42):
  - 6,000 HAYAA training rows (stratified, 40% toxic like S4), J8 relabels applied, so the model does not forget;
  - 1,000 OSACT5 emoji tweets (keeps the emoji knowledge from J11);
  - old pairs' train split (694 texts) x1 (J11 already saw them x5);
  - new pairs' train split (retraining/data/pairs_b11.csv, 394 texts) x3.
Settings: start from retraining/j11_out/marbert_j11; layers 0-7 and embeddings frozen; AdamW lr 3e-5, weight decay
0.01, 10% warmup, batch 16, max length 64 for training (128 for scoring, as J11), clipping 1.0.
Threshold: best F1 on validation A + the validation splits of old and new pairs (the same rule as J11).
Scored for the record: validation B, HAYAA test, the test splits of old and new pairs. J11's scores come from
results/j11_baseline. Keep rule (fixed before the run): J13 replaces J11 only if HAYAA test F1 drops by no more than
0.01 and the pairs test (old + new) catches more toxic cases with at most 10% of safe look-alikes called toxic.
Every stage is saved (retraining/j13_out), so a stopped run resumes.
"""
import hashlib, json, os, re, time, warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import f1_score, precision_recall_curve, precision_score, recall_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "retraining" / "data"; CACHE = Path.home() / "kindify_cache"
J11 = ROOT / "retraining" / "j11_out" / "marbert_j11"; J11_TH = 0.8453049659729004
BASE = ROOT / "results" / "j11_baseline"
OUT = ROOT / "retraining" / "j13_out"; MD = OUT / "marbert_j13"; OUT.mkdir(parents=True, exist_ok=True)
SEED = 42
CFG = dict(hayaa_rows=6000, osact_rows=1000, old_pairs_times=1, new_pairs_times=3, train_layers=4, lr=3e-5,
           weight_decay=0.01, warmup=0.1, batch=16, train_max_length=64, score_max_length=128, epochs=1,
           threads=max(1, (os.cpu_count() or 2) - 2))
torch.set_num_threads(CFG["threads"]); torch.manual_seed(SEED)
t0 = time.time()
log = lambda *a: print(f"[{(time.time() - t0) / 60:5.1f} min]", *a, flush=True)


def prep(x):     # same as J11 (alef and ya normalised)
    x = re.sub("[أإآٱ]", "ا", str(x)).replace("ى", "ي")
    return re.sub(r"\s+", " ", x).strip()


def best_threshold(y, s):
    p, r, t = precision_recall_curve(y, s); f = 2 * p * r / np.clip(p + r, 1e-12, None)
    i = int(np.nanargmax(f[:-1])); return float(t[i]), float(f[i])


# ------------------------------------------------------------------ data
c = pd.read_parquet(CACHE / "clean_v1.parquet", columns=["t", "label", "key", "split"])
train, val, test = (c[c.split == s].drop(columns="split").reset_index(drop=True) for s in ("train", "validation", "test"))
del c
halfA, halfB = train_test_split(val, test_size=0.5, random_state=SEED, stratify=val.label)
ls = lambda d: train_test_split(d, train_size=20000, random_state=SEED, stratify=d.label)[0].reset_index(drop=True)
valA, valB = ls(halfA), ls(halfB)
FP = {"valA": "9bf70c6a9e9cf7d618fd1033c1869c1c", "valB": "b251650ce0f5f5f75ef1b46d38373909",
      "test": "9d80f51153b34fa3b9e0653241200030"}
for k, d in {"valA": valA, "valB": valB, "test": test}.items():
    assert hashlib.md5("\n".join(d.t).encode("utf-8")).hexdigest() == FP[k], f"{k} differs from Milestone 3"

j8 = pd.read_csv(DATA / "hayaa_relabel_rows.csv")
jl = j8[j8.action != "drop from training"]
lab = dict(zip(train.key.iloc[jl.train_row], jl.new_label.astype(int))); drop = set(train.key.iloc[j8.train_row[j8.action == "drop from training"]])
xr = pd.read_csv(DATA / "hayaa_exclude_rows.csv"); drop |= set(train.key.iloc[xr.train_row])
pool = train[~train.key.isin(drop)].copy()
pool.loc[pool.key.isin(lab), "label"] = pool.loc[pool.key.isin(lab), "key"].map(lab).astype(int)
nt = int(CFG["hayaa_rows"] * 0.4)
hay = pd.concat([pool[pool.label == 1].sample(nt, random_state=SEED),
                 pool[pool.label == 0].sample(CFG["hayaa_rows"] - nt, random_state=SEED)])
del train, pool, val, halfA, halfB
osact = pd.read_csv(DATA / "osact5_new.csv").sample(CFG["osact_rows"], random_state=SEED)
old = pd.read_csv(DATA / "pairs_all.csv").assign(set="old"); new = pd.read_csv(DATA / "pairs_b11.csv").assign(set="new")
pairs = pd.concat([old, new], ignore_index=True); pairs["t"] = pairs.text.map(prep); osact["t"] = osact.text.map(prep)
PS = {s: pairs[pairs.split == s].reset_index(drop=True) for s in ("train", "validation", "test")}
tr_old, tr_new = PS["train"][PS["train"].set == "old"], PS["train"][PS["train"].set == "new"]
TR = pd.concat([hay[["t", "label"]], osact[["t", "label"]]] + [tr_old[["t", "label"]]] * CFG["old_pairs_times"]
               + [tr_new[["t", "label"]]] * CFG["new_pairs_times"], ignore_index=True).sample(frac=1, random_state=SEED)
log(f"training set {len(TR):,} rows ({TR.label.mean():.1%} toxic): HAYAA {len(hay):,}, OSACT5 {len(osact):,}, "
    f"old pairs {len(tr_old)} x{CFG['old_pairs_times']}, new pairs {len(tr_new)} x{CFG['new_pairs_times']}; threads {CFG['threads']}")

# ------------------------------------------------------------------ model
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup
tok = AutoTokenizer.from_pretrained(J11)


def predict(net, texts, cache=None):
    if cache is not None and Path(cache).exists():
        return np.load(cache)
    texts = list(texts); order = np.argsort([len(t) for t in texts], kind="stable"); out = np.zeros(len(texts)); net.eval()
    for n, b in enumerate(range(0, len(order), 64)):
        idx = order[b:b + 64]
        enc = tok([texts[i] for i in idx], return_tensors="pt", padding=True, truncation=True, max_length=CFG["score_max_length"])
        with torch.no_grad():
            out[idx] = torch.softmax(net(**enc).logits.float(), -1)[:, 1].numpy()
        if n % 200 == 0 and len(texts) > 5000: log(f"    scored {min(b + 64, len(texts)):,}/{len(texts):,}")
    if cache is not None: np.save(cache, out)
    return out


INFO = MD / "kindify_threshold.json"
if INFO.exists():
    log("J13 already trained; loading it")
    net = AutoModelForSequenceClassification.from_pretrained(MD).float()
else:
    net = AutoModelForSequenceClassification.from_pretrained(J11).float()
    n_layers = net.config.num_hidden_layers
    for name, p in net.named_parameters():
        m = re.search(r"encoder\.layer\.(\d+)\.", name)
        p.requires_grad = bool((m and int(m.group(1)) >= n_layers - CFG["train_layers"]) or "pooler" in name or "classifier" in name)
    params = [p for p in net.parameters() if p.requires_grad]
    log(f"training {sum(p.numel() for p in params) / 1e6:.1f}M of {sum(p.numel() for p in net.parameters()) / 1e6:.1f}M weights")
    texts, labels = TR.t.tolist(), torch.tensor(TR.label.to_numpy()); bs = CFG["batch"]
    steps = CFG["epochs"] * int(np.ceil(len(texts) / bs))
    opt = torch.optim.AdamW(params, lr=CFG["lr"], weight_decay=CFG["weight_decay"])
    sch = get_linear_schedule_with_warmup(opt, int(CFG["warmup"] * steps), steps)
    net.train(); tot = 0.0
    for b in range(0, len(texts), bs):
        enc = tok(texts[b:b + bs], return_tensors="pt", padding=True, truncation=True, max_length=CFG["train_max_length"])
        loss = net(**enc, labels=labels[b:b + bs]).loss
        opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sch.step()
        tot += loss.item() * len(enc["input_ids"])
        if (b // bs) % 50 == 0: log(f"  {min(b + bs, len(texts)):,}/{len(texts):,} rows, loss {tot / min(b + bs, len(texts)):.4f}")
    sel = np.r_[predict(net, valA.t), predict(net, PS["validation"].t)]
    th, f = best_threshold(np.r_[valA.label, PS["validation"].label], sel)
    MD.mkdir(parents=True, exist_ok=True); net.half().save_pretrained(MD); tok.save_pretrained(MD); net.float()
    import transformers
    INFO.write_text(json.dumps({"threshold": th, "sel_F1": f, "train_loss": tot / len(texts), "settings": CFG,
                                "started_from": "marbert_j11", "versions": {"torch": torch.__version__,
                                "transformers": transformers.__version__}}, indent=1), encoding="utf-8")
    log(f"saved {MD}: threshold {th:.4f}, best F1 on valA + pairs validation {f:.4f}")

# ------------------------------------------------------------------ J11 vs J13
th13 = json.loads(INFO.read_text(encoding="utf-8"))["threshold"]
s13 = {"valB": predict(net, valB.t, OUT / "valB_j13.npy"), "test": predict(net, test.t, OUT / "test_j13.npy"),
       "ptest": predict(net, PS["test"].t, OUT / "pairs_test_j13.npy")}
del net; import gc; gc.collect()
j11net = AutoModelForSequenceClassification.from_pretrained(J11).float()
s11 = {"valB": np.load(BASE / "j11_valB.npy"), "test": np.load(BASE / "j11_test.npy"),
       "ptest": predict(j11net, PS["test"].t, OUT / "pairs_test_j11.npy")}
PT = PS["test"]; rows = []
for name, s, th in (("J11", s11, J11_TH), ("J13", s13, th13)):
    ps = s["ptest"] >= th
    r = {"Model": name, "Threshold": th, "HAYAA test F1": f1_score(test.label, s["test"] >= th),
         "HAYAA test precision": precision_score(test.label, s["test"] >= th), "HAYAA test recall": recall_score(test.label, s["test"] >= th),
         "HAYAA val B F1": f1_score(valB.label, s["valB"] >= th)}
    for nm, m in (("all pairs", PT.label >= 0), ("old pairs", PT.set == "old"), ("new pairs", PT.set == "new")):
        r[f"{nm}: toxic caught"] = ps[m & (PT.label == 1)].mean(); r[f"{nm}: safe called toxic"] = ps[m & (PT.label == 0)].mean()
    rows.append(r); PT[f"score_{name}"] = s["ptest"]; PT[f"toxic_{name}"] = ps.astype(int)
res = pd.DataFrame(rows).set_index("Model").T
res.to_csv(OUT / "j13_results.csv", encoding="utf-8-sig")
PT[["set", "category", "dialect", "label", "text", "score_J11", "toxic_J11", "score_J13", "toxic_J13"]].to_csv(
    OUT / "j13_pairs_test.csv", index=False, encoding="utf-8-sig")
a, b = rows
keep = (b["HAYAA test F1"] >= a["HAYAA test F1"] - 0.01 and b["all pairs: toxic caught"] > a["all pairs: toxic caught"]
        and b["all pairs: safe called toxic"] <= 0.10)
(OUT / "keep_rule.json").write_text(json.dumps({"j13_replaces_j11": bool(keep)}, indent=1), encoding="utf-8")
print(res.round(3).to_string()); log(f"keep rule: J13 {'REPLACES' if keep else 'does NOT replace'} J11")
