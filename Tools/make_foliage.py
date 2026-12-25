"""Packs the opacity mask of the Poly Haven plants in the alpha channel of their colour texture (ArtSource/Textures/T_<plant>_D.png).
The masks come from https://dl.polyhaven.org (CC0) and live in ArtSource/PolyHaven/Alpha."""
import os, sys, site; sys.path.append(site.getusersitepackages())
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource")
for n, d in (("grass_medium_01", "Alpha/grass_medium_01_dry_diff_1k.png"), ("fern_02", "Models/fern_02/textures/fern_02_diff_1k.jpg"), ("shrub_02", "Models/shrub_02/textures/shrub_02_diff_1k.jpg")):
    c = Image.open(f"{R}/PolyHaven/{d}").convert("RGB"); a = Image.open(f"{R}/PolyHaven/Alpha/{n}_alpha_1k.png").convert("L").resize(c.size); c.putalpha(a); c.save(f"{R}/Textures/T_{n}_D.png"); print(n, c.size, a.getextrema())
