"""Packs the scanned grounds for the terrain shader: T_G_<name>_D (colour, darkened in the hollows) and T_G_<name>_N
(R and G normal, B height). Also draws the waves of the water. Output: ArtSource/PolyHaven/GroundPacked, which the import script reads."""
import os, sys, site; sys.path.append(site.getusersitepackages())
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "PolyHaven"); O = f"{R}/GroundPacked"; os.makedirs(O, exist_ok=True)
LAYERS = "forrest_ground_01 withered_grass rocky_trail leaves_forest_ground ganges_river_pebbles mud_cracked_dry_riverbed_002 snow_02 cliff_side dark_rock mossy_rock".split()
def pack(n):
    im = lambda k: Image.open(f"{R}/Ground/{n}_{k}.jpg"); c = np.asarray(im("Diffuse").convert("RGB"), np.float32); a = np.asarray(im("arm").convert("RGB"), np.float32)[..., 0:1] / 255; q = np.asarray(im("nor_dx").convert("RGB")); d = im("Displacement"); d = np.asarray(d.convert("F") if d.mode != "RGB" else d.convert("L"), np.float32); lo, hi = np.percentile(d, (.5, 99.5)); d = np.clip((d - lo) / max(hi - lo, 1), 0, 1)
    Image.fromarray((c * (.55 + .45 * a)).clip(0, 255).astype(np.uint8)).save(f"{O}/T_G_{n}_D.jpg", quality=94, subsampling=0); Image.fromarray(np.stack([q[..., 0], q[..., 1], (d * 255).astype(np.uint8)], -1)).save(f"{O}/T_G_{n}_N.jpg", quality=95, subsampling=0)
    m = (np.asarray(im("Diffuse").convert("RGB").resize((64, 64)), float) / 255) ** 2.2; return n, m.mean((0, 1)).round(3), round(float(a.mean()), 2), round(float(d.mean()), 2)
with ThreadPoolExecutor(5) as ex:
    for r in ex.map(pack, LAYERS): print(*r)
# Waves: random crests that mostly travel one way. RG slopes, B height, tileable.
rng = np.random.default_rng(3); N = 1024; f = np.fft.fftfreq(N) * N; kx, ky = np.meshgrid(f, f); k = np.hypot(kx, ky); th = np.arctan2(ky, kx); A = np.where((k > 3) & (k < 140), k ** -1.9 * (.35 + np.cos(th - .5) ** 2), 0); F = np.fft.fft2(rng.normal(size=(N, N))) * A; h = np.fft.ifft2(F).real; h /= np.abs(h).max(); h = np.sign(h) * np.abs(h) ** .85
gx, gy = [(np.roll(h, -1, a) - np.roll(h, 1, a)) for a in (1, 0)]; s = 2.6 * np.percentile(np.hypot(gx, gy), 97); Image.fromarray((np.stack([gx / s + .5, gy / s + .5, h * .5 + .5], -1).clip(0, 1) * 255).astype(np.uint8)).save(f"{R}/../Textures/T_Waves.png")
