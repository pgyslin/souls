"""Packs the opacity mask of the plants in the alpha channel of their colour texture (ArtSource/Textures/T_<plant>_D.png) and
spreads the colour of the leaves over the empty background, so that no dark rim appears at a distance.
The masks come from https://dl.polyhaven.org (CC0) and live in ArtSource/PolyHaven/Alpha and Leaves."""
import os, sys, site; sys.path.append(site.getusersitepackages())
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource"); m = lambda n: f"Models/{n}/textures/{n}_diff_1k.jpg"
def pack(n, d, a):
    c = np.asarray(Image.open(f"{R}/PolyHaven/{d}").convert("RGB"), float); k = np.asarray(Image.open(f"{R}/PolyHaven/{a}").convert("L").resize(c.shape[1::-1]), float) / 255; out = c.copy(); done = k > .5
    w0 = (k > .8).astype(float)
    for r in (2, 6, 20, 80):
        w = gaussian_filter(w0, r, mode="wrap"); f = np.stack([gaussian_filter(c[..., i] * w0, r, mode="wrap") for i in range(3)], -1) / np.maximum(w, 1e-5)[..., None]; new = ~done & (w > .02); out[new] = f[new]; done |= new
    out[~done] = c[w0 > 0].mean(0); im = Image.fromarray(out.clip(0, 255).astype(np.uint8)); im.putalpha(Image.fromarray((k * 255).astype(np.uint8))); im.save(f"{R}/Textures/T_{n}_D.png"); print(n, im.size, round(k.mean(), 2))
for n, d in (("grass_medium_01", "Alpha/grass_medium_01_dry_diff_1k.png"), ("fern_02", None), ("shrub_02", None), ("flower_gazania", None), ("flower_ursinia", None), ("flower_empodium", None), ("shrub_sorrel_01", None), ("quiver_tree_02", None)): pack(n, d or m(n), f"Alpha/{n}_alpha_1k.png")
pack("leaves", "Leaves/leaves_diff.jpg", "Leaves/leaves_alpha.png")
for a, b in (("nor_dx", "N"), ("arm", "ARM")): Image.open(f"{R}/PolyHaven/Leaves/leaves_{a}.jpg").convert("RGB").save(f"{R}/Textures/T_leaves_{b}.png")
