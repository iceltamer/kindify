"""Copy of the official logo without the stray cut-out pixels around its edge. Shapes and colours are unchanged."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
R = Path(__file__).resolve().parents[1]
im = np.array(Image.open(R / "assets/brand/kindify_logo.png").convert("RGBA")).astype(float)
solid = im[..., 3] > 128
solid = nd.binary_opening(solid, iterations=4)
lab, n = nd.label(solid); keep = lab == 1 + np.argmax(nd.sum(solid, lab, range(1, n + 1)))
keep = nd.binary_erosion(nd.binary_fill_holes(keep), iterations=2)
im[..., 3] = np.minimum(im[..., 3], np.clip(nd.gaussian_filter(keep.astype(float), 1.0) * 255, 0, 255))
ys, xs = np.where(im[..., 3] > 4)
out = Image.fromarray(im.astype("uint8")).crop((xs.min() - 6, ys.min() - 6, xs.max() + 7, ys.max() + 7))
out.save(R / "public/logo.png"); print(out.size, "components", n)
bg = Image.new("RGBA", out.size, "#100d1c"); bg.alpha_composite(out); bg.resize((out.width // 2, out.height // 2)).save(R / "output/logo_check.png")
