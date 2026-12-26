"""Limestone of Les Gisants: T_H_GisantStone_* (carved, weathered, spotted with lichen) and T_H_GisantBare_* (fresh break, coarse grain) from scanned rock.
Usage: python Tools/blender/boss_Gisants_tex.py"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from make_hero_textures import lin, srgb, load, save, blur, cavity, ROOT
from PIL import Image
S = 2048; rng = np.random.default_rng(6); P = ROOT + "/ArtSource/PolyHaven/Textures/"
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def noise(cell, oct_=4, seed=0):
    """Fractal noise that repeats at the edges, made by filtering white noise in the frequency domain."""
    f = np.hypot(np.fft.fftfreq(S)[:, None], np.fft.rfftfreq(S)[None]) * S; f0 = S / cell; g = np.where(f < f0 * .4, 0, (np.maximum(f, 1) / f0) ** -1.7) * (f < f0 * 2 ** oct_)
    n = np.fft.irfft2(np.fft.rfft2(np.random.default_rng(seed).standard_normal((S, S))) * g, (S, S)); return ((n - n.mean()) / n.std()).astype(np.float32)
def spots(n, r0, r1, seed):
    """Crusts of lichen: discs with a ragged edge. Returns the cover and the rim, both 0 to 1."""
    q = np.random.default_rng(seed); w = np.zeros((S, S), np.float32); rim = w.copy(); e = noise(46, 5, seed + 9) * .16; c0 = q.random((9, 2)) * S
    for i in range(n):
        c = (c0[q.integers(9)] + q.normal(0, 190, 2)) % S; r = q.uniform(r0, r1) * (q.random() ** 1.6 + .25); R = int(r * 1.7) + 2; y, x = (np.arange(-R, R + 1) + int(c[0])) % S, (np.arange(-R, R + 1) + int(c[1])) % S; ix = np.ix_(y, x)
        d = np.hypot(*np.meshgrid(np.arange(-R, R + 1), np.arange(-R, R + 1), indexing="ij")) / r + e[ix]; w[ix] = np.maximum(w[ix], smooth(1., .88, d)); rim[ix] = np.maximum(rim[ix], np.exp(-((d - .84) / .10) ** 2))
    return w, rim
def rock(name):
    d = P + name + "/" + name; f = lambda a: a.resize((S, S), Image.LANCZOS); c = lin(np.asarray(f(Image.open(d + "_Diffuse.jpg").convert("RGB")), np.float32) / 255).mean(2); r = np.asarray(f(Image.open(d + "_arm.jpg").convert("RGB")), np.float32)[..., 1] / 255; n = np.asarray(f(Image.open(d + "_nor_dx.jpg").convert("RGB")), np.float32) / 255 * 2 - 1
    lo = blur(np.pad(c, 200, mode="wrap")[::4, ::4], 30); lo = np.asarray(Image.fromarray(lo).resize((S + 400, S + 400), Image.BICUBIC))[200:-200, 200:-200]; return c / np.maximum(lo, .02), r, n
def slope(h, k): return np.stack([-(np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k], -1)
def make(name, src, keep, pits, grain, crust):
    c, r, n = rock(src); h = noise(500, 7, 1) * .10 + noise(60, 5, 2) * .05 * grain + noise(9, 2, 3) * .035 * grain; p = smooth(1.55, 2.3, noise(26, 3, 4)) * pits; h = h - p * .5; tone = np.clip(c, .3, 1.8) ** .55 * (1 + .09 * noise(420, 5, 5)) * (1 - .42 * p); col = np.stack([tone * a for a in (1.02, 1., .955)], -1)
    warm = smooth(.4, 1.8, noise(300, 4, 6))[..., None]; col = col * (1 - warm * .20 * np.array([.3, .8, 1.7])); cover = np.zeros((S, S), np.float32)
    if crust:
        for k, tint, seed in ((150, (.95, .93, .82), 11), (70, (.78, .50, .13), 12), (90, (.36, .39, .27), 13), (60, (.12, .12, .115), 14)):  # Pale grey, ochre, green grey, black.
            w, rim = spots(k, 14, 62, seed); w *= smooth(-.9, .4, noise(12, 3, seed)) * .55 + .33; col = col * (1 - w[..., None]) + np.array(tint) * (tone * (.85 + .35 * rim))[..., None] * w[..., None]; h += w * .10 + rim * .05; cover = np.maximum(cover, w)
    N = n[..., :2] * keep + slope(h, 3.5); N = np.dstack([N, np.sqrt(np.clip(1 - (N ** 2).sum(-1), .05, 1))]); N /= np.linalg.norm(N, axis=-1, keepdims=True); col *= .5 / col.mean(); lo, hi = np.percentile(h, (1, 99))
    save(srgb(np.clip(col, 0, 1)), f"T_H_{name}_D"); save(N * .5 + .5, f"T_H_{name}_N"); save(np.stack([np.clip((h - lo) / (hi - lo), 0, 1), np.clip(.80 + (r - r.mean()) * .4 + cover * .10, 0, 1), cavity(h)], -1), f"T_H_{name}_M")
if __name__ == "__main__": make("GisantStone", "concrete_moss", .35, 1., 1., True); make("GisantBare", "rock_face_03", .75, .5, 2.4, False)
