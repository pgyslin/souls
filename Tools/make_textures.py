"""Generates the tiling noise, the scratched-metal detail and the interface textures. Output: ArtSource/Textures."""
import numpy as np, os
from PIL import Image
from scipy.ndimage import gaussian_filter
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "Textures"); os.makedirs(O, exist_ok=True)
rng = np.random.default_rng(7); N = 1024
def fbm(n, b=2.0, lo=2, hi=256):
    f = np.fft.fftfreq(n) * n; k = np.hypot(*np.meshgrid(f, f)); a = np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** b, 0)
    x = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * a).real; r = np.argsort(np.argsort(x.ravel())).reshape(n, n) / x.size; return r
A, B = fbm(N, 1.5, 2, 128), fbm(N, 1.2, 8, 400); D = fbm(N, 1.0, 40, 512)
Image.fromarray((np.stack([A, B, D], -1) * 255).astype(np.uint8)).save(f"{O}/T_Noise.png")
# Hand-forged metal: soft hammer marks, scratches and pits. R roughness, G cavity, plus a normal map.
S = np.zeros((N, N))
for _ in range(900):
    x, y, a, l = rng.random() * N, rng.random() * N, rng.random() * np.pi, rng.integers(20, 220); t = np.arange(l); np.add.at(S, ((y + t * np.sin(a)).astype(int) % N, (x + t * np.cos(a)).astype(int) % N), rng.random() * .8 + .2)
S = np.clip(gaussian_filter(S, .6, mode="wrap"), 0, 1); ham = gaussian_filter(rng.normal(size=(N, N)), 14, mode="wrap"); ham /= np.abs(ham).max(); pit = np.clip(D * 6 - 5.2, 0, 1) * (A > .45)
H = ham * 5 - S * 1.2 - pit * 1.6 + B * .5
gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2, (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2; n = np.stack([-gx, -gy, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(f"{O}/T_Forged_N.png")
rough = np.clip(.38 + A * .3 + S * .25 + pit * .4 - .1, 0, 1); cav = 1 - pit * .6 - S * .15
Image.fromarray((np.stack([cav, rough, 1 - pit * .7], -1) * 255).astype(np.uint8)).save(f"{O}/T_Forged_ARM.png")
g = .62 + .25 * A + .13 * B - pit * .3 - S * .04; Image.fromarray((np.clip(np.stack([g, g * .985, g * .96], -1), 0, 1) * 255).astype(np.uint8)).save(f"{O}/T_Forged_D.png")
print("ok")
