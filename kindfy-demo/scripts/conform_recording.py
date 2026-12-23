"""Retimes the raw app capture to the Scene 6 beat map (config.json > recording.speedMap: [video s, capture s])."""
import json, shutil
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]
c = json.loads((R / "config.json").read_text("utf-8")); rec = json.loads((R / "assets/recording/recording.json").read_text("utf-8"))
t = np.array([f["t"] for f in rec["frames"]]); m = np.array(c["recording"]["speedMap"], float)
out = R / "public/rec"
for f in out.glob("*.jpg"): f.unlink()
n = int(m[-1, 0] * c["fps"])
for i in range(n):
    k = max(0, int(np.searchsorted(t, np.interp(i / c["fps"], m[:, 0], m[:, 1]), "right")) - 1)
    shutil.copyfile(R / "assets/recording/raw" / rec["frames"][k]["n"], out / f"{i:04d}.jpg")
print(n, "frames")
