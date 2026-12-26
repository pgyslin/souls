"""Prepares the textures of the playable characters.
Scanned materials (ambientCG, CC0) become T_H_<Name>_D/_N/_M: colour with its mean brought to mid grey so that any tint can be applied,
normal, and a mask packing height (R), roughness (G) and cavity (B).
Ornament strips, emblems, fur and feathers are drawn here as height fields."""
import numpy as np, os, sys, glob, math, concurrent.futures as cf
from PIL import Image, ImageFilter
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); A = ROOT + "/ArtSource/AmbientCG/"; O = ROOT + "/ArtSource/Hero/"
os.makedirs(O, exist_ok=True)
lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4); srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - .055)
def load(p, mode="RGB"): return np.asarray(Image.open(p).convert(mode), np.float32) / 255
def save(a, n, mode=None): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), mode).save(O + n + ".png", compress_level=3)
def blur(a, r):
    """Separable Gaussian blur of a float image, edges repeated."""
    n = int(r * 3 + 1); k = np.exp(-.5 * (np.arange(-n, n + 1) / r) ** 2); k = (k / k.sum()).astype(np.float32); a = np.asarray(a, np.float32)
    for ax in (0, 1):
        q = np.pad(a, [(n, n) if i == ax else (0, 0) for i in (0, 1)], mode="edge"); c = np.zeros_like(a)
        for i, w in enumerate(k): c += w * (q[i:i + a.shape[0]] if ax == 0 else q[:, i:i + a.shape[1]])
        a = c
    return a
def cavity(h, r=6):
    pad = 32; q = np.pad(h, pad, mode="wrap"); d = (h - blur(q, r)[pad:-pad, pad:-pad]); return np.clip(.5 + d / (d.std() * 5 + 1e-6), 0, 1)
def pack(src, name=None, desat=0., contrast=1., mask=False):
    d = A + src + "/"; n = name or src; c = lin(load(d + "Color.jpg")); h = load(d + "Displacement.jpg", "L") if os.path.exists(d + "Displacement.jpg") else np.full(c.shape[:2], .5, np.float32)
    g = c.mean(2, keepdims=True); c = g + (c - g) * (1 - desat); m = g.mean(); c = np.clip(.5 * (c / m) ** contrast, 0, 1); c *= .5 / c.mean(); c = np.clip(c, 0, 1)
    r = load(d + "Roughness.jpg", "L"); lo, hi = np.percentile(h, 1), np.percentile(h, 99); h = np.clip((h - lo) / max(hi - lo, 1e-3), 0, 1)
    save(srgb(c), f"T_H_{n}_D"); N = load(d + "NormalGL.jpg"); N[..., 1] = 1 - N[..., 1]; save(N, f"T_H_{n}_N"); M = [h, r, cavity(h)]
    if mask: M.append(load(d + "Opacity.jpg", "L")); save(np.stack(M, -1), f"T_H_{n}_M", "RGBA")
    else: save(np.stack(M, -1), f"T_H_{n}_M")
    return f"{n} mean {m:.3f} rough {r.mean():.2f}"
SETS = dict(Linen="Fabric030", Weave="Fabric061", Canvas="Fabric066", Tweed="Fabric045", Velvet="Fabric023", OldVelvet="Fabric028", Plush="Fabric029", Fine="Fabric019", Satin="Fabric032", Twill="Fabric077", Quilt="Fabric048", Knit="Fabric085", Wool="Fabric063",
    LeatherWorn="Leather033C", LeatherOld="Leather033A", LeatherGrain="Leather030", LeatherBlack="Leather026", LeatherCracked="Leather014", LeatherScale="Leather008", LeatherSmooth="Leather034D",
    Steel="Metal061B", SteelWorn="Metal052C", SteelStain="Metal049C", SteelPit="Metal062C", Iron="Metal059C", Blued="Metal046B", Gold="Metal048C", Bronze="Metal047B", Verdigris="Metal058B", RustSpot="Metal053B", Mail="Chainmail004", MailFine="Chainmail002")
# --- Ornament: every line is a string of small domes, which gives rounded, hand chased relief. ---
class Relief:
    def __init__(s, w, h, wrap=True): s.w, s.h_, s.wrap = w, h, wrap; s.z = np.zeros((h, w), np.float32)
    def dome(s, x, y, r, lift=0., k=1.):
        R = int(r + 2); x0, y0 = int(x), int(y); ys = np.arange(max(0, y0 - R), min(s.h_, y0 + R + 1)); xs = np.arange(x0 - R, x0 + R + 1)
        if not s.wrap: xs = xs[(xs >= 0) & (xs < s.w)]
        if not len(ys) or not len(xs): return
        d2 = (xs[None] - x) ** 2 + (ys[:, None] - y) ** 2; v = np.where(d2 < r * r, lift + k * np.sqrt(np.maximum(r * r - d2, 0)), 0); ix = np.ix_(ys, xs % s.w); s.z[ix] = np.maximum(s.z[ix], v)
    def line(s, P, r, lift=0., k=1.):
        P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(2, int(L[-1] / max(1., r.max() * .18))); t = np.linspace(0, L[-1], n)
        for x, y, q in zip(np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1]), np.interp(t, L, r)):
            if q > .6: s.dome(x, y, q, lift, k)
    def leaf(s, x, y, a, l, w, bend=0.):
        """Leaf with a raised rim, a hollow and a vein."""
        t = np.linspace(0, 1, 26); q = a + bend * t; dx = np.cumsum(np.cos(q)) / 26 * l; dy = np.cumsum(np.sin(q)) / 26 * l; ww = w * np.sin(np.pi * t ** .75) ** .8
        nx, ny = -np.sin(q), np.cos(q); [s.line(np.stack([x + dx + e * nx * ww * .5, y + dy + e * ny * ww * .5], 1), np.maximum(.7, ww * .30), 0, .8) for e in (-1, 1)]; s.line(np.stack([x + dx, y + dy], 1), np.maximum(.6, ww * .14), w * .10, 1.)
def scroll(R, y0, H, period, flip=1, leaves=True):
    """Acanthus scroll: a waving stem with a leafy spiral in each hollow."""
    n = max(1, round(R.w / period)); p = R.w / n; t = np.linspace(0, R.w, 60 * n); c = y0 + H / 2; amp = H * .27
    R.line(np.stack([t, c + flip * amp * np.cos(t / p * 2 * np.pi)], 1), H * .040)
    for i in range(2 * n):
        s = 1 if i % 2 == 0 else -1; cx = (i + .5 - .02) * p / 2 + p / 4; cy = c - flip * s * -amp * .28; q = np.linspace(0, 1, 90); a0 = -np.pi / 2 * s * flip + np.pi; tu = 1.55; a = a0 + s * flip * q * tu * 2 * np.pi; rr = H * .36 * (1 - q) ** .85 + H * .035
        X, Y = cx + np.cos(a) * rr, cy + np.sin(a) * rr; R.line(np.stack([X, Y], 1), H * (.036 * (1 - q) + .014)); R.dome(X[-1], Y[-1], H * .062, 0, 1.1)
        if leaves:
            for j in range(6, 74, 8): f = 1 - q[j]; R.leaf(X[j], Y[j], a[j] + s * flip * .75, H * .26 * f + H * .05, H * .105 * f + H * .02, s * flip * 1.2)
        R.leaf(cx - p * .20, c + flip * s * amp * .55, -flip * s * .5, H * .30, H * .12, -flip * s * 1.0)
def knot(R, y0, H, period, r=.075):
    n = max(1, round(R.w / period)); p = R.w / n; t = np.linspace(0, R.w, 400 * n); c = y0 + H / 2; A_ = H * .30
    for k in range(3):
        ph = k * 2 * np.pi / 3; y = c + A_ * np.sin(t / p * 2 * np.pi + ph); over = np.sin(t / p * 3 * np.pi * 2 / 2 + k * np.pi) * .5 + .5; P = np.stack([t, y], 1)
        for a in range(0, len(t) - 1, 4): b = min(len(t), a + 6); R.line(P[a:b], H * r, H * .05 * over[a]); 
        for e in (-1, 1): R.line(np.stack([t, y + e * H * r * .95], 1), H * .018, H * .06)
def border(R, y0, H, r=.035, kind="line"):
    for f in (.045, .955):
        y = y0 + H * f; t = np.linspace(0, R.w, 200)
        if kind == "line": R.line(np.stack([t, t * 0 + y], 1), H * r, 0, 1.2)
        if kind == "bead": n = int(R.w / (H * .10)); [R.dome((i + .5) * R.w / n, y, H * .043, 0, 1.2) for i in range(n)]
        if kind == "rope": n = int(R.w / (H * .09)); [R.line([((i - .5) * R.w / n, y + H * .035), ((i + .7) * R.w / n, y - H * .035)], H * .027, 0, 1.2) for i in range(n)]
def trims():
    """2048 square, eight strips of 256 that repeat along U."""
    W = 2048; H = 256; R = Relief(W, W); y = lambda i: i * H
    scroll(R, y(0) + 10, H - 20, 420); border(R, y(0), H)
    knot(R, y(1) + 14, H - 28, 340); border(R, y(1), H, kind="rope")
    n = 14; p = W / n
    for i in range(n): # Leaves in pairs on both sides of a stem.
        [R.leaf((i + .1) * p, y(2) + H / 2, e * .75, p * 1.05, H * .21, -e * .7) for e in (-1, 1)]; R.dome((i + .12) * p, y(2) + H / 2, H * .05, 0, 1.2)
    R.line([(0, y(2) + H / 2), (W, y(2) + H / 2)], H * .025); border(R, y(2), H, kind="bead")
    n = 12; p = W / n; q = [(0, .82), (0, .18), (.80, .18), (.80, .66), (.36, .66), (.36, .44), (.56, .44)]  # Greek key.
    for i in range(n): P = [((i + .06 + a * .98) * p, y(3) + H * (.14 + .72 * b)) for a, b in q]; [R.line([a, b], H * .042, 0, 1.) for a, b in zip(P, P[1:])]; R.line([P[0], ((i + 1.06) * p, P[0][1])], H * .042)
    border(R, y(3), H)
    rng = np.random.default_rng(4); n = 20; p = W / n  # Runes.
    for i in range(n):
        x, a, b = (i + .5) * p, y(4) + H * .22, y(4) + H * .78; w = p * .28; R.line([(x - w * .6, a), (x - w * .6, b)], H * .034)
        for _ in range(rng.integers(2, 4)): u, v = rng.choice(np.linspace(0, 1, 5), 2); R.line([(x - w * .6, a + (b - a) * u), (x + w, a + (b - a) * v)], H * .030)
        if rng.random() < .4: R.line([(x + w, a + (b - a) * .15), (x + w, b)], H * .030)
    border(R, y(4), H, kind="bead")
    n = 28; p = W / n; [R.line([((i - .7) * p, y(5) + H * .88), ((i + .7) * p, y(5) + H * .12)], H * .155, 0, 1.1) for i in range(n)]  # Rope.
    n = 9; p = W / n  # Roundels between lozenges.
    for i in range(n):
        x, c = (i + .5) * p, y(6) + H / 2; a = np.linspace(0, 2 * np.pi, 60); [R.line(np.stack([x + np.cos(a) * H * r, c + np.sin(a) * H * r], 1), H * .022, 0, 1.2) for r in (.36, .13)]; [R.leaf(x + np.cos(b) * H * .12, c + np.sin(b) * H * .12, b, H * .22, H * .12) for b in np.arange(8) * np.pi / 4]; R.dome(x, c, H * .07, 0, 1.2)
        for e in (-1, 1): R.leaf(x + p / 2, c, e * np.pi / 2, H * .34, H * .14); R.leaf(x + p / 2, c, np.pi / 2 - e * np.pi / 2, H * .22, H * .12)
    border(R, y(6), H, kind="rope")
    scroll(R, y(7) + 6, H - 12, 300, -1, False); [R.dome(rng.uniform(0, W), y(7) + H * rng.uniform(.12, .88), H * rng.uniform(.012, .022)) for _ in range(260)]; border(R, y(7), H, kind="bead")
    return R.z / (H * .16)
def relief_maps(z, name, strength=6., alpha=None):
    z = np.clip(z, 0, 1.3); z = blur(z / 1.3, .8) * 1.3; gx = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) * strength; gy = (np.roll(z, -1, 0) - np.roll(z, 1, 0)) * strength; n = np.stack([-gx, -gy, np.ones_like(z)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); save(n * .5 + .5, name + "_N")
    m = np.clip(z / .35, 0, 1); hollow = np.clip(1 - (blur(np.clip(z, 0, 1), 9) - z) * 2.6 - (1 - m) * .35, 0, 1); save(np.stack([np.clip(z, 0, 1), m, hollow], -1), name + "_M")
# --- Emblems: sixteen signs of 1024 pixels, white on black, that players can choose. ---
def emblems():
    S = 1024; W = Relief(S * 4, S * 4, False); c = lambda i: ((i % 4 + .5) * S, (i // 4 + .5) * S); P = lambda a, r, i: (c(i)[0] + math.cos(a) * r * S, c(i)[1] + math.sin(a) * r * S)
    def ring(i, r, w): a = np.linspace(0, 2 * np.pi, 160); W.line([P(b, r, i) for b in a], w * S)
    def ray(i, a, r0, r1, w): W.line([P(a, r0, i), P(a, r1, i)], [w * S, .002 * S])
    for k in range(16): ray(0, k * np.pi / 8, .15, .42 if k % 2 == 0 else .32, .034)       # Sun
    ring(0, .13, .022); W.dome(*c(0), .075 * S)
    x, y = c(1)                                                                               # Wolf fang star
    for k in range(3): a = -np.pi / 2 + k * 2 * np.pi / 3; W.leaf(*P(a, .03, 1), a, S * .40, S * .16)
    ring(1, .40, .016); ring(1, .22, .010)
    x, y = c(2); [W.leaf(x, y + S * .30, -np.pi / 2 + e * .62, S * .52, S * .13, -e * .9) for e in (-1, -.5, .5, 1)]; W.leaf(x, y + S * .34, -np.pi / 2, S * .72, S * .15); W.line([(x, y + S * .30), (x, y + S * .44)], S * .018)  # Leaf
    x, y = c(3); W.line([(x, y - S * .40), (x, y + S * .30)], [S * .012, S * .034]); W.line([(x - S * .17, y + S * .16), (x + S * .17, y + S * .16)], S * .020); W.dome(x, y + S * .36, S * .040); [W.leaf(x + e * S * .05, y + S * .10, -np.pi / 2 + e * .5, S * .42, S * .11, e * -.4) for e in (-1, 1)]  # Sword
    x, y = c(4); a = np.linspace(0, 2 * np.pi, 120); W.line(np.stack([x + np.cos(a) * S * .40, y + np.sin(a) * S * .20 * (1 + .0 * a)], 1), S * .020); ring(4, .14, .020); W.dome(x, y, S * .075); [ray(4, b, .24, .42, .014) for b in np.linspace(-np.pi * .85, -np.pi * .15, 7)]  # Eye
    x, y = c(5); W.line([(x, y - S * .42), (x, y + S * .42)], S * .034); W.line([(x - S * .28, y - S * .14), (x + S * .28, y - S * .14)], S * .034); ring(5, .20, .016); [W.dome(*P(b, .42, 5), S * .030) for b in (0, np.pi)]  # Cross
    x, y = c(6); [W.line([(x + e * S * .30, y + S * .34), (x + e * S * .08, y - S * .02), (x + e * S * .26, y - S * .38)], [S * .012, S * .034, S * .004]) for e in (-1, 1)]; W.dome(x, y, S * .07); ring(6, .13, .014)  # Horns
    x, y = c(7); [W.line([P(b, .10 + .30 * t, 7) for t, b in zip(np.linspace(0, 1, 40), k * np.pi / 3 + np.linspace(0, 1.4, 40))], np.linspace(.030, .004, 40) * S) for k in range(6)]; W.dome(x, y, S * .06)  # Rift
    x, y = c(8); W.line([(x - S * .30, y - S * .12), (x + S * .30, y - S * .12)], S * .07); W.line([(x - S * .14, y + S * .02), (x + S * .14, y + S * .02)], S * .05); W.line([(x - S * .22, y + S * .20), (x + S * .22, y + S * .20)], S * .045); [W.dome(x + d * S, y - S * .32 - abs(d) * S * .2, S * .022) for d in (-.16, 0, .16)]  # Anvil
    x, y = c(9); a = np.linspace(-2.6, .35, 80); W.line(np.stack([x + np.cos(a) * S * .30 + S * .02, y + np.sin(a) * S * .30 + S * .02], 1), np.linspace(.004, .046, 80) * S); W.line([(x + S * .27, y + S * .08), (x - S * .26, y + S * .42)], S * .018)  # Sickle
    ring(10, .40, .018); ring(10, .33, .008); [ray(10, k * np.pi / 6, .395, .28 if k % 3 == 0 else .34, .014) for k in range(12)]; ray(10, -np.pi / 2, 0, .26, .020); ray(10, .45, 0, .18, .024); W.dome(*c(10), S * .035)  # Clock
    x, y = c(11); [W.leaf(x + e * S * .03, y + S * .10 - k * S * .07, -np.pi / 2 + e * (1.45 - k * .22), S * (.42 - k * .03), S * .085, -e * .55) for e in (-1, 1) for k in range(5)]; W.dome(x, y - S * .10, S * .055); W.leaf(x, y - S * .02, np.pi / 2, S * .36, S * .13)  # Wings
    x, y = c(12); a = np.linspace(0, 2 * np.pi, 200); W.line(np.stack([x + np.sin(a) * S * .30, y - np.cos(a) * S * .16 + S * .06], 1), S * .026); [W.line([(x + d * S, y + S * .02), (x + d * S * 1.25, y - S * (.34 if d == 0 else .28))], [S * .035, S * .006]) for d in (-.26, -.13, 0, .13, .26)]; [W.dome(x + d * S * 1.25, y - S * (.36 if d == 0 else .30), S * .024) for d in (-.26, -.13, 0, .13, .26)]  # Crown
    x, y = c(13); W.dome(x, y - S * .10, S * .20, 0, .7); W.line([(x, y + S * .02), (x, y + S * .20)], S * .12, 0, .7); [W.dome(x + e * S * .09, y - S * .08, S * .0) for e in (-1, 1)]  # Skull, eyes carved below
    for e in (-1, 1):
        yy, xx = np.ogrid[:S * 4, :S * 4]; m = ((xx - x - e * S * .085) / .058) ** 2 + ((yy - y + S * .07) / .066) ** 2 < S * S; W.z[m] = 0
    yy, xx = np.ogrid[:S * 4, :S * 4]; W.z[(np.abs(xx - x) < S * .022) & (np.abs(yy - y - S * .06) < S * .035)] = 0
    for d in (-.06, 0, .06): W.z[(np.abs(xx - x - d * S) < S * .008) & (np.abs(yy - y - S * .22) < S * .075)] = 0
    [W.leaf(*P(k * np.pi / 4, .05, 14), k * np.pi / 4, S * (.38 if k % 2 == 0 else .24), S * .10) for k in range(8)]; ring(14, .30, .012); W.dome(*c(14), S * .055)  # Compass rose
    x, y = c(15); [W.line([(x + S * .30 * math.sin(t * 6.3 + e * np.pi / 2 * 2), y - S * .40 + S * .80 * t) for t in np.linspace(0, 1, 90)], S * .026) for e in (0, 1)]; W.dome(x, y - S * .42, S * .035); W.dome(x, y + S * .42, S * .035)  # Twin snakes
    z = W.z / (S * .06); relief_maps(z, "T_H_Emblems", 5.)
def damask():
    """Brocade: a pomegranate in an ogee frame, half drop repeat, satin on a dull ground. 2048 square, two motifs across."""
    W = 2048; H = W // 2; R = Relief(W, W * 2)
    def motif(x, y, k):
        up = -np.pi / 2; [R.leaf(x + e * k * 10, y + k * 60, up + e * a, k * l, k * w, -e * b) for a, l, w, b in ((.22, 250, 74, .1), (.62, 230, 66, .7), (1.05, 190, 56, 1.1)) for e in (-1, 1)]; R.leaf(x, y + k * 70, up, k * 300, k * 92)
        for e in (-1, 1):  # Scrolls and falling leaves.
            q = np.linspace(0, 1, 90); a = up + e * (1.0 + q * 7.4); r = k * (120 * (1 - q) ** .8 + 10); cx, cy = x + e * k * 175, y + k * 150; X, Y = cx - e * np.cos(a * e) * 0 + np.cos(a) * r, cy + np.sin(a) * r; R.line(np.stack([X, Y], 1), k * (15 * (1 - q) + 6)); R.dome(X[-1], Y[-1], k * 20, 0, 1.1); [R.leaf(X[j], Y[j], a[j] + e * .7, k * 105 * (1 - q[j]) + 16, k * 40 * (1 - q[j]) + 8, e * 1.1) for j in (8, 24, 40)]; R.leaf(x + e * k * 20, y + k * 130, -up - e * .55, k * 220, k * 60, e * .8)
        R.dome(x, y + k * 95, k * 34, 0, 1.); R.leaf(x, y + k * 130, -up, k * 210, k * 62); [R.dome(x + d * k, y + k * 385 + abs(d) * -.5 * k, k * 13, 0, 1.2) for d in (-52, -26, 0, 26, 52)]
    for i in range(5):
        for j in range(3): motif(H * j + (H / 2 if i % 2 else 0), H * (i - .5) + 380, 1.22)
    t = np.linspace(0, W * 2, 1600)
    for j in range(-1, 5):
        for o in (0, np.pi): x = H / 2 * j + H * .235 * np.cos(t / H * np.pi + o); R.line(np.stack([x, t], 1), 9, 0, 1.); [R.leaf(x[i], t[i], np.pi / 2 + (.8 if i // 40 % 2 else -.8), 74, 26, .5) for i in range(20, 1580, 40)]
    z = R.z[W // 2:W // 2 + W]; a = np.clip(z / 9, 0, 1); h = np.clip(z / 60, 0, 1); d = O + "T_H_Fine_"; tile = lambda im: np.tile(np.asarray(im.resize((W // 4, W // 4), Image.LANCZOS), np.float32) / 255, (4, 4, 1)); D = lin(tile(Image.open(d + "D.png").convert("RGB"))); N = tile(Image.open(d + "N.png").convert("RGB")) * 2 - 1; M = tile(Image.open(d + "M.png").convert("RGB")); X = np.arange(W)[None]; Y = np.arange(W)[:, None]; th = .5 + .5 * np.sin((X + Y * .35) * 2 * np.pi / 8)
    c = D * (.60 + a[..., None] * (.22 + .22 * th[..., None] + .75 * np.minimum(h[..., None], .8))); c *= .5 / c.mean(); save(srgb(c), "T_H_Damask_D"); b = blur(np.pad(h, 8, mode="wrap"), 1.4)[8:-8, 8:-8] * 9; n = np.stack([(np.roll(b, 1, 1) - np.roll(b, -1, 1)) + N[..., 0] * (1 - .5 * a), (np.roll(b, 1, 0) - np.roll(b, -1, 0)) + N[..., 1] * (1 - .5 * a), np.ones_like(b)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); save(n * .5 + .5, "T_H_Damask_N"); save(np.stack([.35 * M[..., 0] + .6 * h, np.clip(M[..., 1] * (1 - .42 * a), 0, 1), np.clip(M[..., 2] * .5 + .25 + .25 * a, 0, 1)], -1), "T_H_Damask_M")
# --- Fur and feathers: cards with an opacity mask. ---
def strands():
    rng = np.random.default_rng(2); W = 1024; h = np.zeros((W, W), np.float32); a = np.zeros((W, W), np.float32); c = np.zeros((W, W), np.float32)
    for i in range(2600):  # Eight locks side by side; root at the bottom, tips at the top.
        k = rng.integers(0, 8); x0 = (k + .5) * 128 + rng.normal() * 20; L = W * rng.uniform(.55, .97) * (1 - (abs(x0 - (k + .5) * 128) / 64) ** 2 * .45); n = int(L); t = np.linspace(0, 1, n); tip = (k + .5) * 128 + rng.normal() * 14 + 12 * np.sin(k * 2.1)
        x = x0 + (tip - x0) * t ** 1.6 + 5 * np.sin(t * rng.uniform(3, 9) + rng.uniform(0, 6)) * t; y = W - 1 - np.arange(n); w = 2.1 * (1 - t) ** .6 + .5; v = rng.uniform(.35, 1); d = rng.uniform(.3, 1)
        for o in (-2, -1, 0, 1, 2):
            xi = np.clip((x + o).astype(int), 0, W - 1); cov = np.clip(w - np.abs(xi - x), 0, 1); up = cov * d > h[y, xi]; h[y, xi] = np.where(up, cov * d, h[y, xi]); c[y, xi] = np.where(up, v * (.45 + .75 * t), c[y, xi]); a[y, xi] = np.maximum(a[y, xi], cov)
    c /= max(c[a > .5].mean(), 1e-3) * 2; save(srgb(np.repeat(np.clip(c, 0, 1)[..., None], 3, 2)), "T_H_Fur_D"); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 1.2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5; n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); save(n * .5 + .5, "T_H_Fur_N"); save(np.stack([h, np.full_like(h, .62), .4 + .6 * h, a], -1), "T_H_Fur_M", "RGBA")
def feathers():
    """Four feathers side by side, root at the bottom: two quills with one narrow vane, a body feather and a downy one.
    The opacity is a ramp across the edge, not a step, so that the cut stays smooth when the texture is enlarged."""
    rng = np.random.default_rng(3); W = 2048; q = W // 4; Y, X = np.mgrid[0:W, 0:q].astype(np.float32); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); D, HH, AA = (np.zeros((W, W), np.float32) for _ in range(3))
    for k in range(4):
        t = 1 - (Y + .5) / W; x = (X + .5 - q / 2) / (q / 2); x = x - (.07 * np.sin(t * 2.6 + k * 1.3) - .05 * np.sin(k * 1.3)) * t; e = np.sign(x); ax = np.abs(x); lean = (.30, .24, .20, .16)[k]; s = t - ax * lean; noise = np.interp(np.arange(4096) / 4096, np.linspace(0, 1, 520), rng.normal(size=520)); N1 = lambda f: noise[(np.clip(s, -.4, 1) * f * 4096 + 2000).astype(int) % 4096]
        tip = (.70, .76, .62, .58)[k]; body = sm(-.02, (.10, .08, .22, .30)[k], t) ** .8 * np.sqrt(np.clip(1 - np.clip((t - tip) / (.985 - tip), 0, 1) ** (2.0, 1.7, 2.2, 2.4)[k], 0, 1)); side = np.where(e > 0, (.90, .62, .88, .86)[k], (.60, .90, .86, .88)[k]); lim = side * body * (1 + .022 * N1(1.) + .012 * N1(3.1)); cut = np.zeros_like(t)
        for sd in (-1, 1):  # A few splits: the barbs part, narrow near the shaft, open at the edge.
            for _ in range((3, 3, 2, 3)[k]): s0 = rng.uniform(.18, .80); x0 = rng.uniform(.10, .45); op = rng.uniform(.006, .016); cut = np.maximum(cut, (e == sd) * np.clip(1.5 - np.abs(s - s0 - .010 * np.sin(ax * 5)) / np.maximum(op * np.clip((ax - x0) / .6, 0, 1), 1e-5), 0, 1) * (ax > x0))
        barb = .5 + .5 * np.cos((s * 118 + .55 * N1(.6)) * 2 * np.pi); fine = .5 + .5 * np.cos((s * 392 + .8 * N1(1.7)) * 2 * np.pi); edge = (lim - ax) * q / 2 - cut * 90
        down = sm((.12, .10, .24, .42)[k], (.02, .02, .06, .14)[k], t) * (ax > .05); edge = edge - down * (1 - barb) * 60 - down * 10 * (1 + N1(2.3)); sh = .052 * (1.12 - t) * (1 + .6 * sm(.10, .0, t)); shaft = np.clip((sh - ax) * q / 2, -8, 8)
        a = np.clip(.4 + np.maximum(edge, np.where(t < .975, shaft, -9)) / 9., 0, 1); on = sm(-.6, .6, shaft); prof = np.sqrt(np.clip(1 - (ax / np.maximum(sh, 1e-4)) ** 2, 0, 1)); vane = .34 + .12 * barb + .035 * fine + .16 * np.clip(1 - ax / np.maximum(lim, .02), 0, 1) ** 1.6 - .25 * cut; AA[:, k * q:(k + 1) * q] = a; HH[:, k * q:(k + 1) * q] = vane * (1 - on) + on * (.62 + .38 * prof)
        D[:, k * q:(k + 1) * q] = np.where(on > .5, .50 + .28 * (1 - t), (.36 + .10 * barb + .05 * fine + .05 * N1(.4)) * (.72 + .46 * t) * (1 - .22 * ax) + .10 * sm(6, 0, edge))
    D = np.clip(D * .5 / D[AA > .5].mean(), 0, 1); save(srgb(np.repeat(D[..., None], 3, 2)), "T_H_Feather_D"); h = blur(HH, 1.2); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 3.6; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 3.6; n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); save(n * .5 + .5, "T_H_Feather_N"); save(np.stack([HH, .50 - .10 * HH, .5 + .5 * HH, AA], -1), "T_H_Feather_M", "RGBA")
def leaves():
    """Four leaves side by side, stalk at the bottom: oak, hornbeam, ivy, chestnut. Same layout as the feathers: opacity as a ramp, veins in relief."""
    rng = np.random.default_rng(12); W = 2048; q = W // 4; Y, X = np.mgrid[0:W, 0:q].astype(np.float32); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); D, HH, AA = (np.zeros((W, W), np.float32) for _ in range(3))
    big = blur(rng.normal(size=(W, W)).astype(np.float32), 26); big /= big.std(); mid = blur(rng.normal(size=(W, W)).astype(np.float32), 7); mid /= mid.std(); grain_ = blur(rng.normal(size=(W, W)).astype(np.float32), 1.6); grain_ /= grain_.std()
    for k in range(4):
        t = 1 - (Y + .5) / W; x = (X + .5 - q / 2) / (q / 2); x = x - (.10 * np.sin(t * 2.2 + k * 1.7) - .06) * t; ax = np.abs(x); e = np.sign(x); s0 = .14; b = np.clip((t - s0) / (.985 - s0), 0, 1)
        lean = (.34, .26, .40, .24)[k]; n = (5, 11, 4, 8)[k]; s = b - ax * lean; ph = s * n + .16 * (e > 0); nearest = np.abs(ph - np.round(ph))
        env = (np.sin(np.clip(b, 0, 1) ** .82 * np.pi) ** .62 * (.55 + .45 * b) * 1.12, np.sin(b ** .74 * np.pi) ** .72, np.sin(np.clip(b * .92 + .08, 0, 1) ** .52 * np.pi) ** .80 * 1.02 * sm(-.015, .07, b), np.sin(b ** 1.12 * np.pi) ** .66)[k]
        lobe = (.46 + .54 * np.cos(np.clip(nearest * 2, 0, 1) * np.pi / 2) ** .60, .93 + .07 * (1 - 2 * nearest) ** 2 + .025 * np.abs(((ph * 5) % 1) - .5), .60 + .40 * np.cos(np.clip(nearest * 2, 0, 1) * np.pi / 2) ** 1.1, .90 + .10 * (1 - np.abs(((ph) % 1) - .15)))[k]
        lim = np.clip(env * lobe * (.90 + .025 * big[:, :q]), 0, .97); edge = (lim - ax) * q / 2
        for _ in range((1, 2, 1, 2)[k]):  # Bitten holes and torn borders.
            cx, cy, r = rng.uniform(-.7, .7), rng.uniform(.25, .92), rng.uniform(.012, .032); d = np.sqrt(((x - cx) * .25) ** 2 + (t - cy) ** 2) * (1 + .22 * mid[:, k * q:(k + 1) * q] * .5); edge = np.minimum(edge, (d - r) * W * .9)
        stalk = (.030 * (1.15 - t) - ax) * q / 2; stalk = np.where((t < .97) & (t > .004), stalk, -9.); a = np.clip(.4 + np.maximum(edge, stalk) / 9., 0, 1); rib = np.exp(-(ax / (.026 * (1.25 - t))) ** 2); vein = np.exp(-(nearest / (.045 * (n / 7))) ** 2) * sm(1.02, .5, ax / np.maximum(lim, .02)) * (b > .01); net = np.exp(-(np.abs(((s * n * 4.3 + .30 * mid[:, k * q:(k + 1) * q]) % 1) - .5) / .10) ** 2) * .5 + np.exp(-(np.abs(((ax * 13 + .30 * mid[:, k * q:(k + 1) * q]) % 1) - .5) / .10) ** 2) * .5
        pillow = .30 * np.sqrt(np.clip(1 - (nearest * 2) ** 2, 0, 1)); curl_ = sm(60, 0, edge) * .10; h = .36 + pillow * .6 + .42 * rib + .20 * vein + .05 * net + .035 * grain_[:, :q] - curl_; HH[:, k * q:(k + 1) * q] = np.clip(h, 0, 1); AA[:, k * q:(k + 1) * q] = a
        dry = sm(.2, 1.6, big[:, k * q:(k + 1) * q] + 1.4 * sm(90, 0, edge)); D[:, k * q:(k + 1) * q] = (.42 + .10 * pillow + .05 * mid[:, k * q:(k + 1) * q] * .5 + .03 * grain_[:, :q]) * (1 + .30 * vein + .40 * rib) * (1 - .42 * dry)
    D = np.clip(D * .5 / D[AA > .5].mean(), 0, 1); save(srgb(np.repeat(D[..., None], 3, 2)), "T_H_Leaf_D"); h = blur(HH, 1.4); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 5.; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 5.; n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); save(n * .5 + .5, "T_H_Leaf_N"); save(np.stack([HH, .58 - .14 * HH, .4 + .6 * HH, AA], -1), "T_H_Leaf_M", "RGBA")
def crease():
    """Memory of the cloth: broken folds and crumples from hand size down to a finger, tileable. The weave comes from the scans, the large folds from the model; this is what lies between them."""
    W = 1024; rng = np.random.default_rng(11); fy, fx = np.meshgrid(np.fft.fftfreq(W) * W, np.fft.fftfreq(W) * W, indexing="ij"); Y, X = np.mgrid[0:W, 0:W].astype(np.float32)
    def field(f, an=1., th=0., wd=.35):  # Periodic noise: f waves over the tile, stretched along the direction th.
        a, b = fx * np.cos(th) + fy * np.sin(th), -fx * np.sin(th) + fy * np.cos(th); r = np.sqrt(a ** 2 + (b * an) ** 2) / f; z = np.fft.ifft2(np.fft.fft2(rng.normal(size=(W, W))) * np.exp(-((r - 1) / wd) ** 2)).real; return (z / z.std()).astype(np.float32)
    warp = [field(3, wd=.6) * 13, field(3, wd=.6) * 13]; look = lambda z: z[(Y + warp[0]).astype(int) % W, (X + warp[1]).astype(int) % W]; h = np.zeros((W, W), np.float32)
    for f, an, th, amp, p in ((3.2, 2.6, .25, 1., 1.3), (4.5, 2.4, -.75, .75, 1.4), (8, 2.2, .9, .42, 1.5), (10, 2.0, -.25, .34, 1.5), (17, 1.9, .5, .10, 1.3), (27, 1.6, -1.1, .035, 1.2)):
        z = look(blur(field(f, an, th), 1.5)); rd = np.clip(1 - np.abs(z) / 1.15, 0, 1) ** p; gate = np.clip(.5 + .55 * look(field(2.5, wd=.7)), 0, 1.3); h += amp * rd * gate - amp * .30 * np.clip(-z, 0, 2) * .4
    pad = lambda a, r: blur(np.pad(a, 24, mode="wrap"), r)[24:-24, 24:-24]; h = .65 * pad(h, 2.2) + .35 * pad(h, 6.); h = (h - h.mean()) / h.std(); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 5.5; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 5.5; n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); save(n * .5 + .5, "T_H_Crease_N"); m = np.clip(.5 + h * .20, 0, 1); save(np.stack([m, np.clip(.5 + (h - pad(h, 7.5)) * .55, 0, 1), m], -1), "T_H_Crease_M")
def grime():
    """Shared breakup: large stains (R), fine speckles (G), scratches (B). The scratches are straight and thin, in groups, as steel gets them."""
    from PIL import ImageDraw
    a = load(A + "SurfaceImperfections014/Roughness.jpg", "L"); b = load(A + "SurfaceImperfections013/Opacity.jpg", "L"); st = lambda x: np.clip((x - np.percentile(x, 1)) / max(np.percentile(x, 99.5) - np.percentile(x, 1), 1e-3), 0, 1); W = a.shape[0]; K = 2; rng = np.random.default_rng(7); s = np.zeros((W, W), np.float32)
    for layer in range(6):
        im = Image.new("L", (W * K, W * K)); d = ImageDraw.Draw(im); wide = (1, 1, 1, 2, 2, 4)[layer]
        for g in range((260, 220, 150, 60, 40, 9)[layer]):
            x, y, t0 = rng.uniform(0, W * K), rng.uniform(0, W * K), rng.uniform(0, np.pi); long = rng.lognormal(4.6, .6) * (.8 if layer < 3 else 1.3)
            for _ in range(rng.integers(1, 6) if layer < 3 else 1):
                q = t0 + rng.normal() * .05; ox, oy = x + rng.normal() * 34, y + rng.normal() * 34; n = 9; r = np.linspace(-1, 1, n); bend = rng.normal() * .02; L = long * rng.uniform(.4, 1); px = ox + r * L * np.cos(q) - r ** 2 * L * bend * np.sin(q); py = oy + r * L * np.sin(q) + r ** 2 * L * bend * np.cos(q)
                for i in range(n - 1):
                    v = int(255 * rng.uniform(.65, 1) * (1 - abs(r[i] + r[i + 1]) / 2) ** .5)
                    for sx in (-1, 0, 1):
                        for sy in (-1, 0, 1): d.line([px[i] + sx * W * K, py[i] + sy * W * K, px[i + 1] + sx * W * K, py[i + 1] + sy * W * K], v, wide)
        s = np.maximum(s, np.asarray(im.resize((W, W), Image.BOX), np.float32) / 255 * (.55, .7, .8, .9, 1, 1)[layer])
    save(np.stack([st(a), st(b), s], -1), "T_H_Grime"); q = np.stack([np.roll(s, 1, i) - np.roll(s, -1, i) for i in (1, 0)], -1) * -1.6; n = np.dstack([q, np.ones((W, W), np.float32)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save(n * .5 + .5, "T_H_Scratch_N")
if __name__ == "__main__":
    want = sys.argv[1:]; jobs = [(pack, (s, n, .85 if n in ("Velvet", "OldVelvet", "Twill", "Knit") else .35 if n.startswith("Leather") else .3 if n in ("Gold", "Steel", "SteelWorn") else 0, 1., n.startswith("Mail"))) for n, s in SETS.items()] + [(emblems, ()), (strands, ()), (feathers, ()), (leaves, ()), (crease, ()), (damask, ()), (grime, ()), (lambda: relief_maps(trims(), "T_H_Trims", 7.), ())]
    if want: jobs = [j for j in jobs if (j[1] and j[1][1] in want) or getattr(j[0], "__name__", "") in want or ("trims" in want and j[0].__name__ == "<lambda>")]
    with cf.ThreadPoolExecutor(4) as ex:
        for r in [ex.submit(f, *a) for f, a in jobs]: print(r.result() or "ok")
