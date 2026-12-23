"""Synthesises every Kindify-video sound as its own stem, then mixes them. All audio is original (numpy, no samples).
Put a real recording at assets/audio/sigh.wav (mono/stereo) to replace the synthetic inhale+sigh; it starts at sigh.inhale[0]."""
import json, subprocess
from pathlib import Path
import numpy as np
from scipy import signal as sg
from scipy.io import wavfile
R = Path(__file__).resolve().parents[1]; C = json.loads((R / "config.json").read_text("utf-8")); A = R / "assets/audio"
SR = 48000; FPS = C["fps"]; N = SR * C["frames"] // FPS; rng = np.random.default_rng(7); T = np.arange(N) / SR
fs = lambda f: f / FPS
stems = {k: np.zeros((N, 2)) for k in C["audio"]["levels_db"]}
def add(st, x, t, g=1.0, pan=0.0):
    i = int(t * SR); n = min(len(x), N - i)
    if n <= 0: return
    if x.ndim == 1: x = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1) * 1.2
    stems[st][i:i + n] += x[:n] * g
tt = lambda d: np.arange(int(d * SR)) / SR
env = lambda pts: np.interp(T, [p[0] for p in pts], [p[1] for p in pts])[:, None]
def bp(x, lo, hi, o=2): return sg.sosfilt(sg.butter(o, [lo, hi], "band", fs=SR, output="sos"), x, axis=0)
def lp(x, f, o=2): return sg.sosfilt(sg.butter(o, f, "low", fs=SR, output="sos"), x, axis=0)
def reverb(x, d=1.8, wet=0.25):
    ir = rng.standard_normal((int(d * SR), 2)) * np.exp(-tt(d) * 5 / d)[:, None]; ir = lp(ir, 4200); ir /= np.sqrt((ir ** 2).sum(0))
    return x + wet * np.stack([sg.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def piano(m, d=3.2, v=1.0):
    t = tt(d); f = hz(m); y = sum(np.sin(2 * np.pi * f * k * np.sqrt(1 + 0.0004 * k * k) * t + k) * np.exp(-t * (1.0 + 0.55 * k) * (f / 262) ** 0.35) / k ** 1.75 for k in range(1, 8))
    y += 0.05 * lp(rng.standard_normal(len(t)), 900) * np.exp(-t * 60); return y * v * np.minimum(1, t / 0.006) * np.minimum(1, (d - t) / 0.3)
def pad(ms, d, a=1.2, r=1.5):
    t = tt(d); y = np.zeros((len(t), 2))
    for m in ms:
        for c, de in ((0, -0.05), (1, 0.05)): y[:, c] += sum(np.sin(2 * np.pi * hz(m + de * s) * k * t + s * k) / k ** 2.1 for k in (1, 2, 3) for s in (-1, 1.3))
    return y / len(ms) / 2 * (np.minimum(1, t / a) * np.minimum(1, (d - t) / r))[:, None]
def chime(ms, d=0.9, gap=0.09, v=1.0):
    y = np.zeros(int((d + gap * len(ms)) * SR)); t = tt(d)
    for i, m in enumerate(ms):
        s = int(i * gap * SR); y[s:s + len(t)] += (np.sin(2 * np.pi * hz(m) * t) + 0.3 * np.sin(4 * np.pi * hz(m) * t) * np.exp(-t * 9) + 0.12 * np.sin(2 * np.pi * 3.01 * hz(m) * t) * np.exp(-t * 16)) * np.exp(-t * 5.5) * np.minimum(1, t / 0.004)
    return y * v * 0.6
def click(v=1.0, f=2600):
    t = tt(0.05); return v * bp(rng.standard_normal(len(t)), f * 0.6, f * 1.7) * np.exp(-t * 190) * 2.2 + v * 0.25 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 120)
def whoosh(d=0.8, lo=300, hi=2400, v=1.0):
    t = tt(d); x = rng.standard_normal(len(t)); a = np.sin(np.pi * (t / d) ** 0.8) ** 2; m = t / d; return v * a * (bp(x, lo, lo * 2.5) * (1 - m) + bp(x, hi * 0.5, hi) * m) * 1.4
def formant_noise(d, f0, f1, amp, voiced=0.0, pitch=(190, 130), bright=1.0):
    """Breath: noise (plus an optional faint voice) through formants gliding f0 -> f1. amp: envelope over 0..1."""
    n = int(d * SR); t = tt(d); W, H = 2048, 512; f = np.fft.rfftfreq(W, 1 / SR); x = rng.standard_normal(n + W); p = np.interp(np.arange(n + W) / (n + W), [0, 0.15, 1], [pitch[0] * 0.94, pitch[0], pitch[1]]) * (1 + 0.006 * lp(rng.standard_normal(n + W), 6) * 40)
    ph = 2 * np.pi * np.cumsum(p) / SR; v = sum(np.sin(k * ph) / k ** 1.1 for k in range(1, 22)); y = np.zeros(n + W); w = np.hanning(W)
    for i in range(0, n, H):
        u = i / n; e = sum(g * np.exp(-0.5 * ((f - (a + (b - a) * u)) / bw) ** 2) for a, b, g, bw in zip(f0, f1, (1, 0.75, 0.42 * bright, 0.2 * bright), (170, 230, 420, 900))) + 0.035 * np.exp(-f / 5000)
        y[i:i + W] += np.fft.irfft((np.fft.rfft(x[i:i + W] * w) + voiced * np.exp(-3.0 * u) * 14 * np.fft.rfft(v[i:i + W] * w) / 10) * e) * w
    return y[:n] / 1.5 * amp(np.linspace(0, 1, n))

# ambience: room tone
br = lp(np.cumsum(rng.standard_normal((N, 2)), 0) * 0.02, 600); br = sg.sosfilt(sg.butter(2, 60, "high", fs=SR, output="sos"), br, axis=0); br /= br.std() * 5
stems["ambience"] += br * env([[0, 0], [0.5, 1], [13, 1], [22, 0.5], [26.3, 0.4], [29, 0], [48, 0], [49.5, 0.8], [57, 0.6], [60, 0]])
# music
M = np.zeros((N, 2)); cur = stems["music"]; prog = [(50, [62, 66, 69, 74]), (49, [61, 64, 69, 73]), (47, [59, 62, 66, 71]), (43, [59, 62, 67, 74])]
def bar(t, ch, d=3.2, v=1.0, arp=True, order=(0, 1, 2, 3, 2, 1)):
    b, ns = ch; add("music", pad([b, *ns[:3]], d + 1.4), t, 0.34 * v); add("music", piano(b, 3.8, 0.75), t, 0.5 * v, -0.15)
    if arp:
        for i, k in enumerate(order): add("music", piano(ns[k] , 2.4, 0.5 + 0.12 * (i == 0)), t + i * d / len(order) + rng.uniform(0, 0.012), 0.5 * v, 0.25 * np.sin(i))
for i in range(4): bar(0.25 + i * 3.2, prog[i % 4], v=1.0)
stems["music"] *= env([[0, 1], [8.8, 1], [10.6, 0.45], [13.0, 0.0], [60, 0]])
hold = stems["music"].copy(); stems["music"][:] = 0
t = T; swell = env([[12, 0], [13.5, 0.35], [20, 0.7], [26, 1.15], [26.4, 1.15], [26.45, 0]])
dr = sum(np.sin(2 * np.pi * f * t + p) * (0.7 + 0.3 * np.sin(2 * np.pi * r * t)) * g for f, p, r, g in ((36.71, 0, .11, .8), (73.42, 1, .17, .7), (77.78, 2, .13, .42), (110.0, .4, .19, .3), (116.5, 1.4, .23, .26)))
stems["music"] += np.stack([dr, np.roll(dr, 600)], 1) * swell * 0.3 + pad([50, 51, 57], 14.5, 7, 0.05).repeat(1, 0)[:0].sum()
hold += stems["music"]; stems["music"][:] = 0
bar(29.1, (43, [59, 62, 67, 71]), 2.9, 0.9, order=(0, 2, 3, 2)); bar(32.0, (45, [61, 64, 69, 73]), 3.0, 0.95, order=(0, 1, 2, 3))
for i, ch in enumerate([(50, [62, 66, 69, 74]), (47, [59, 62, 66, 71]), (43, [59, 62, 67, 71]), (45, [57, 61, 64, 69])]): bar(35.0 + i * 3.1, ch, 3.1, 0.62)
stems["music"] *= env([[0, 1], [45.8, 1], [48.0, 0.3], [49, 0.0], [60, 0]])
hold += stems["music"]; stems["music"][:] = 0
add("music", pad([50, 57, 62, 66], 8.2, 2.2, 1.5), 47.6, 0.5); add("music", pad([43, 55, 59, 62], 3.6, 1.2, 1.2), 53.6, 0.42)
stems["music"] *= env([[0, 1], [51.0, 1], [51.7, 0.5], [54.4, 0.5], [55.2, 1], [60, 1]])
for i, m in enumerate((55, 62, 66, 69)): add("music", piano(m, 3, 0.6), 55.0 + i * 0.22, 0.5, (i - 1.5) * 0.15)
for i, m in enumerate((38, 50, 57, 62, 66, 74)): add("music", piano(m, 4.2, 0.8), 56.35 + i * 0.05, 0.55, (i - 2.5) * 0.12)
add("music", pad([50, 57, 62, 66], 3.8, 0.6, 2.2), 56.2, 0.4)
stems["music"] = reverb(hold + stems["music"], 2.4, 0.4) * env([[0, 1], [58.6, 1], [59.95, 0]])
# keyboard
k = 0.12
while k < 1.78: add("keyboard", click(rng.uniform(0.5, 0.9), rng.uniform(1500, 2600)), k, 1, 0.1); k += rng.uniform(0.09, 0.2)
for a, b, n in ((0.4, 1.65, 11), (3.98, 4.5, 6), (6.25, 6.75, 11)):
    for q in np.linspace(a, b, n): add("keyboard", click(rng.uniform(0.3, 0.55), 2000), 35 + q + rng.uniform(0, 0.02))
# clicks and app feedback
for q in (fs(126), 37.5, 39.95, 42.15): add("clicks", click(1.0, 2300), q); add("clicks", click(0.6, 3000), q + 0.075)
for q, ms in ((37.72, (69, 65)), (40.1, (69, 65)), (42.28, (69, 74))): add("clicks", chime(ms, 0.6, 0.08, 0.35), q)
add("clicks", chime((76, 79, 81), 0.25, 0.05, 0.12), 37.55)
# notifications: calm at first, then tighter, lower and more dissonant
add("notifications", chime((81, 86)), fs(58))
for i, c in enumerate(C["first"]): add("notifications", chime((81, 86) if c["ok"] else (77, 76), 0.7, 0.08, 0.7), fs(c["f"]), 1, 0.2)
for f in (332, 346, 358, 368, 377, 384): add("notifications", chime((77, 76), 0.4, 0.07, 0.4), fs(f), 1, rng.uniform(-.5, .5))
for j, (key, v) in enumerate((("hateBirths", 0.8), ("extraBirths", 0.42), ("floodBirths", 0.5))):
    for i, f in enumerate(C[key]): b = 77 - (i % 4) - 2 * (j == 2); add("notifications", chime((b, b - 1), 0.45, 0.06, v), fs(f), 1, rng.uniform(-.85, .85))
add("notifications", chime((72, 71), 0.8, 0.05, 0.9), fs(C["floodBirths"][-1]) + 0.05)
# heartbeat
q = 14.6
while q < 26.3:
    u = (q - 14.6) / 11.7
    for d, v in ((0, 1.0), (0.17 - 0.04 * u, 0.65)): z = tt(0.22); add("heartbeat", v * np.sin(2 * np.pi * (46 * z + 16 * (1 - np.exp(-z * 30)) / 30 * 2)) * np.exp(-z * 17) * np.minimum(1, z / 0.004), q + d, 0.3 + 0.75 * u)
    q += 60 / (70 + 56 * u)
# breathing: phase shared with src/lib.ts breath()
fr = np.arange(C["frames"]); ph = np.concatenate([[0], np.cumsum(np.interp(fr, *zip(*C["breathRate"])) / FPS)])[:-1]
f = 470
while f < C["black"]:
    h = np.floor(ph[f] * 2 + 1e-9); e = f
    while e < C["black"] and np.floor(ph[e] * 2 + 1e-9) == h: e += 1
    lv = np.interp(f, [470, 620, 790], [0.12, 0.42, 0.85]); inh = int(h) % 2 == 0; d = (e - f) / FPS + 0.03
    if d > 0.15: add("breathing", formant_noise(d, (520, 1650, 2900, 5200) if inh else (720, 1250, 2500, 4300), (620, 1900, 3200, 5600) if inh else (560, 1050, 2300, 4000), lambda u: np.sin(np.pi * u ** (0.8 if inh else 0.55)) ** 1.2, bright=1.3), fs(f), lv * (0.8 if inh else 1.0))
    f = e
i0, i1 = map(fs, C["sigh"]["inhale"]); e0, e1 = map(fs, C["sigh"]["exhale"]); real = A / "sigh.wav"
if real.exists():
    sr, x = wavfile.read(real); x = x.astype(float) / (np.iinfo(x.dtype).max if x.dtype.kind == "i" else 1); add("breathing", sg.resample_poly(x, SR, sr, axis=0), i0, 0.9)
else:
    add("breathing", formant_noise(i1 - i0, (430, 1500, 2700, 5000), (640, 1900, 3200, 5800), lambda u: u ** 1.1 * np.minimum(1, (1 - u) / 0.12), bright=1.2), i0, 0.72)
    add("breathing", formant_noise(e1 - e0 + 0.25, (760, 1280, 2550, 4200), (470, 900, 2250, 3700), lambda u: np.minimum(1, u / 0.05) * (1 - u) ** 1.35 * (1 + 0.15 * np.sin(np.pi * u)), voiced=0.38, pitch=(200, 126)), e0, 1.3)
stems["breathing"] = reverb(stems["breathing"], 0.5, 0.1)
# transitions
for a, v, d in ((5.75, 0.35, 0.6), (10.65, 0.3, 0.5), (24.6, 0.9, 1.8), (33.6, 0.45, 1.3), (42.95, 0.3, 0.7), (47.5, 0.3, 1.0), (54.9, 0.3, 1.2)): add("transitions", whoosh(d, v=v), a)
for r in C["conceptRemovals"]: add("transitions", whoosh(0.5, 700, 5200, 0.28), fs(r)); add("transitions", chime((86, 90, 93), 0.5, 0.05, 0.13), fs(r) + 0.1)
for i in range(10): add("transitions", chime((86 + (i * 5) % 12, 93 + (i * 7) % 9), 0.8, 0.07, 0.085), fs(C["dissolveStart"] + i * C["dissolveStep"]), 1, rng.uniform(-.7, .7))
# logo
add("logo", chime((62, 69, 74, 78), 2.6, 0.11, 0.6), 29.35); add("logo", chime((74, 78, 81, 86), 2.6, 0.1, 0.5), 56.35); stems["logo"] = reverb(stems["logo"], 2.2, 0.45)
# silence in Scene 4: every stem is hard-gated from the cut to black until Scene 5
g = np.ones(N); a, b = int(fs(C["black"]) * SR), int(fs(C["scenes"]["s5"][0]) * SR); r = int(0.004 * SR); g[a - r:a] = np.linspace(1, 0, r); g[a:b] = 0
mix = np.zeros((N, 2)); (A / "stems").mkdir(parents=True, exist_ok=True)
for k, x in stems.items():
    x = x * g[:, None] * 10 ** (C["audio"]["levels_db"][k] / 20) * 0.5; stems[k] = x; mix += x
def loud(x):
    p = A / "_t.wav"; wavfile.write(p, SR, x.astype(np.float32)); o = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; p.unlink(); o = o[o.rindex("Summary"):]
    return float(o.split("I:")[1].split()[0]), float(o.split("Peak:")[1].split()[0])
G = 10 ** ((C["audio"]["master_lufs"] - loud(mix)[0]) / 20); mix *= G; lim = 10 ** ((C["audio"]["true_peak_db"] - 0.4) / 20)
pk = np.abs(mix).max(1); need = np.minimum(1, lim / np.maximum(pk, 1e-9)); w = int(0.006 * SR); from scipy.ndimage import minimum_filter1d, uniform_filter1d
mix *= uniform_filter1d(minimum_filter1d(need, 2 * w + 1), w)[:, None]
for k, x in stems.items(): wavfile.write(A / "stems" / f"{k}.wav", SR, (np.clip(x * G, -1, 1) * 32767).astype(np.int16))
wavfile.write(A / "master.wav", SR, (mix * 32767).astype(np.int16)); print("LUFS / true peak", loud(mix), "min limiter gain", round(float(need.min()), 2))
rms = lambda x, a, b: round(20 * np.log10(np.sqrt((x[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9), 1)
print("silence", rms(mix, 26.41, 28.98), "| exhale", rms(stems["breathing"] * G, e0, e0 + 1), "vs music", rms(stems["music"] * G, e0, e0 + 1))
for s in range(0, 60, 5): print(s, {k: rms(x * G, s, s + 5) for k, x in stems.items() if rms(x * G, s, s + 5) > -60}, "MIX", rms(mix, s, s + 5))
