"""Draws the masks of the combat effects. Output: ArtSource/Textures/T_FxSprites.png (4x4 small shapes) and T_FxSigils.png (4x3 ground circles).
Red is the shape. Green is a softer or inner version, used for a second tone. Blue is a noise used to dissolve the shape."""
import numpy as np, os
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, zoom
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "Textures"); rng = np.random.default_rng(3); PI = np.pi
def fbm(n, b, lo=2, hi=128):
    f = np.fft.fftfreq(n) * n; k = np.hypot(*np.meshgrid(f, f)); x = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** b, 0)).real; return np.argsort(np.argsort(x.ravel())).reshape(n, n) / x.size
S = 512; v = np.linspace(-1, 1, S); X, Y = np.meshgrid(v, -v); R = np.hypot(X, Y); T = np.arctan2(Y, X); sat = lambda a: np.clip(a, 0, 1); smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(sat((x - a) / (b - a)))
edge = 1 - smooth(.86, .98, np.maximum(abs(X), abs(Y)))
def draw(f, n=S, k=3):
    im = Image.new("L", (n * k, n * k)); d = ImageDraw.Draw(im); f(d, lambda x, y: ((x + 1) / 2 * n * k, (1 - y) / 2 * n * k), n * k / 2); return np.asarray(im.resize((n, n), Image.LANCZOS)) / 255.
def glow(a, s=6, g=1.4): b = gaussian_filter(a, s); return sat(a + b * g), sat(gaussian_filter(a, s * 3) * 2.2)
def smoke(seed):
    N = fbm(S, 1.7, 2, 90); d = 1 - smooth(.25, .92, R + (N - .5) * .75); return sat(d * (.35 + .9 * fbm(S, 1.4, 3, 120))), d
def flame():
    n = fbm(S, 1.6, 2, 40); w = .50 * (1 - smooth(-.7, .95, Y)) ** .7 * smooth(-1, -.55, Y) + .02; x = X + (n - .5) * .55 * smooth(-.9, .6, Y); a = 1 - smooth(.35, 1, abs(x) / w); return sat(a * (.5 + n)), sat(1 - smooth(.0, .55, abs(x) / w)) * (1 - smooth(-.4, .5, Y))
def star(p=4, sharp=.012):
    a = sum(sharp / (abs(-X * np.sin(q) + Y * np.cos(q)) + sharp) * (1 - smooth(0, l, R)) for q, l in [(i * PI / (p / 2), .95) for i in range(p // 2)] + [(PI / 4 + i * PI / 2, .45) for i in range(2)]); return sat(a + np.exp(-R * R * 60)), np.exp(-R * R * 8) * .8
def gear():
    r = .62 + .13 * smooth(-.2, .2, np.cos(T * 10)); a = (1 - smooth(-.012, .012, R - r)) * smooth(-.012, .012, R - .44); spokes = (abs(np.sin(T * 2)) * R < .06) & (R < .5); hub = (R < .16) & (R > .07); return glow(np.maximum(a, np.maximum(spokes, hub).astype(float)), 3, .7)
def leaf(): a = 1 - smooth(-.02, .02, abs(X) - .30 * np.cos(sat(abs(Y) / .9) * PI / 2) ** 1.2); return a * (1 - .6 * np.exp(-(X / .025) ** 2)), a * .5
def rock(): 
    r = .55 + .14 * np.interp(T, np.linspace(-PI, PI, 10), np.append(q := rng.random(9), q[0])); a = 1 - smooth(-.01, .01, R - r); return a * (.45 + .55 * fbm(S, 1.8, 2, 30)), a * .3
def skull():
    a = draw(lambda d, p, k: (d.ellipse([*p(-.52, .80), *p(.52, -.25)], fill=255), d.rounded_rectangle([*p(-.32, .0), *p(.32, -.62)], .12 * k, fill=255), [d.ellipse([*p(x - .16, .28), *p(x + .16, -.08)], fill=0) for x in (-.22, .22)], d.polygon([p(0, -.04), p(-.07, -.24), p(.07, -.24)], fill=0), [d.line([p(x, -.36), p(x, -.66)], fill=0, width=int(.03 * k)) for x in (-.2, -.1, 0, .1, .2)]))
    y = sat((Y + .35) / 1.2); a = gaussian_filter(a, 5); return sat(a * (.35 + y)), gaussian_filter(a, 24)
def shard(): a = draw(lambda d, p, k: (d.polygon([p(0, .95), p(.20, .15), p(.04, -.95), p(-.17, -.1)], fill=170), d.polygon([p(0, .95), p(.20, .15), p(.04, -.95)], fill=255))); return glow(a, 4, .6)
def splat():
    c = [(0, 0, .30)] + [(np.cos(q) * r, np.sin(q) * r, .16 * (1 - r) + .02) for q, r in zip(rng.random(26) * 2 * PI, rng.random(26) * .55 + .3)]; f = sum(np.exp(-(((X - x) ** 2 + (Y - y) ** 2) / (s * s)) * 1.6) for x, y, s in c); return smooth(.42, .55, f), smooth(.1, .6, f) * .6
def arc_bolt():
    def one(d, p, k):
        def br(x, y, a, l, w):
            q = [(x, y)]
            for _ in range(int(l * 14)): x += np.cos(a) * .07 + rng.normal() * .045; y += np.sin(a) * .07 + rng.normal() * .025; q.append((x, y)); (rng.random() < .16 and w > 2) and br(x, y, a + rng.normal() * .8, l * .35, w * .5)
            d.line([p(*i) for i in q], fill=255, width=max(1, int(w)), joint="curve")
        br(0, .92, -PI / 2, 1.9, .03 * k)
    return glow(draw(one), 5, 1.6)
def streak(): a = np.exp(-(X / .07) ** 2) * (1 - smooth(.1, .95, abs(Y))); return a, np.exp(-(X / .22) ** 2) * (1 - smooth(0, .95, abs(Y))) * .5
def hand(): a = draw(lambda d, p, k: (d.polygon([p(0, .92), p(.07, .55), p(.035, .50), p(.05, -.55), p(-.05, -.55), p(-.035, .50), p(-.07, .55)], fill=255), d.ellipse([*p(-.13, -.5), *p(.13, -.76)], outline=255, width=int(.05 * k)))); return glow(a, 4, .8)
def feather(): a = 1 - smooth(-.02, .04, abs(X + .12 * Y * Y) - .20 * np.sqrt(sat(1 - ((Y + .05) / .85) ** 2))); return a * (.55 + .45 * np.sin((Y - abs(X) * 1.2) * 70)) * (1 - .3 * fbm(S, 1, 4, 60)), a * .5
soft = lambda: (np.exp(-R * R * 5.5) * (1 - smooth(.75, 1, R)), np.exp(-R * R * 26)); ring = lambda: (np.exp(-((R - .78) / .045) ** 2), np.exp(-((R - .78) / .16) ** 2) * .6)
cells = [soft(), smoke(0), smoke(1), flame(), streak(), star(), leaf(), rock(), skull(), gear(), shard(), splat(), hand(), ring(), arc_bolt(), feather()]; N = fbm(S, 1.3, 3, 100)
A = np.zeros((4 * S, 4 * S, 3)); 
for i, (a, b) in enumerate(cells): y, x = divmod(i, 4); A[y * S:(y + 1) * S, x * S:(x + 1) * S] = np.stack([a * edge, b * edge, N], -1)
Image.fromarray((sat(A) * 255).astype(np.uint8)).save(f"{O}/T_FxSprites.png")
# --- Ground circles
P = lambda q, r: (np.cos(q) * r, np.sin(q) * r)
class Pen:
    def __init__(s, d, p, k): s.d, s.p, s.k = d, p, k
    def c(s, r, w=.010, x=0, y=0): s.d.ellipse([*s.p(x - r, y + r), *s.p(x + r, y - r)], outline=255, width=max(1, int(w * s.k)))
    def dot(s, x, y, r): s.d.ellipse([*s.p(x - r, y + r), *s.p(x + r, y - r)], fill=255)
    def l(s, pts, w=.010, close=False): pts = [s.p(*q) for q in pts]; s.d.line(pts + pts[:1] if close else pts, fill=255, width=max(1, int(w * s.k)), joint="curve")
    def poly(s, pts): s.d.polygon([s.p(*q) for q in pts], fill=255)
    def ngon(s, n, r, w=.010, a=0, k=1): s.l([P(a + PI / 2 + i * k * 2 * PI / n, r) for i in range(n)], w, True)
    def runes(s, r, n, size=.05, w=.008):
        for i in range(n):
            a = i * 2 * PI / n; o = np.array(P(a, r)); u = np.array(P(a, 1)); t = np.array(P(a + PI / 2, 1)); g = lambda x, y: tuple(o + (t * x + u * y) * size); q = [(-.5, -1), (-.5, 1), (.5, .4), (.5, -.4), (-.5, 0), (.5, 1), (0, 1), (0, -1)]
            for _ in range(3): i1, i2 = rng.choice(8, 2, replace=False); s.l([g(*q[i1]), g(*q[i2])], w)
    def ticks(s, r0, r1, n, w=.008): [s.l([P(i * 2 * PI / n, r0), P(i * 2 * PI / n, r1)], w) for i in range(n)]
def anchor_(g):
    g.c(.95, .018); g.c(.90, .006); g.c(.70, .008); g.runes(.80, 28); g.ngon(4, .70, .008); g.ngon(4, .70, .008, PI / 4); g.l([(0, .46), (0, -.50)], .035); g.c(.09, .028, 0, .53); g.l([(-.22, .30), (.22, .30)], .032); g.l([P(q, .44) for q in np.linspace(PI * 1.10, PI * 1.90, 30)], .038); [g.poly([P(q, .44 + .12), P(q + s * .20, .42), P(q, .34)]) for q, s in ((PI * 1.10, -1), (PI * 1.90, 1))]
def cracks(g):
    def br(x, y, a, l, w):
        q = [(x, y)]
        while l > 0 and x * x + y * y < .85: h = rng.random() * .07 + .03; a += rng.normal() * .35; x += np.cos(a) * h; y += np.sin(a) * h; l -= h; q.append((x, y)); w > .008 and rng.random() < .35 and br(x, y, a + rng.choice([-1, 1]) * (.5 + rng.random() * .6), l * .55, w * .55)
        for i in range(len(q) - 1): g.l(q[i:i + 2], max(.004, w * (1 - i / len(q))))
    for i in range(11): br(0, 0, i * 2 * PI / 11 + rng.normal() * .15, .95, .034)
    g.dot(0, 0, .08)
def stars(g):
    g.c(.95, .012); g.c(.62, .008); g.c(.90, .004); g.ngon(7, .90, .007, 0, 3); g.ngon(7, .62, .006, 0, 2); g.runes(.76, 21, .055); g.c(.22, .01); g.ngon(6, .22, .008, 0, 2) if False else g.ngon(5, .22, .008, 0, 2)
    for i in range(7): a = PI / 2 + i * 2 * PI / 7; x, y = P(a, .90); g.dot(x, y, .035); g.c(.055, .006, x, y); g.dot(*P(a + PI / 7, .42), .016)
def sun(g):
    g.c(.95, .02); g.c(.52, .012); g.c(.47, .005); [g.poly([P(a - w, .55), P(a, r), P(a + w, .55)]) for a, r, w in [(i * PI / 8, .90 if i % 2 == 0 else .72, .085) for i in range(16)]]; g.l([(0, .42), (0, -.42)], .045); g.l([(-.27, .12), (.27, .12)], .045); g.c(.19, .015, 0, .12); [g.dot(*P(PI / 16 + i * PI / 8, .84), .015) for i in range(16)]
def clock(g):
    g.c(.95, .02); g.c(.88, .006); g.c(.60, .006); g.ticks(.80, .87, 60, .006); g.ticks(.74, .87, 12, .02); g.c(.30, .006)
    num = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    for i, n in enumerate(num):
        a = PI / 2 - i * PI / 6; o = np.array(P(a, .67)); u, t = np.array(P(a, 1)), np.array(P(a - PI / 2, 1)); wd = [.045 if c != "I" else .024 for c in n]; x = -sum(wd) / 2
        for c, w in zip(n, wd): f = lambda s_, h: tuple(o + t * (x + s_ * w) + u * h * .048); (g.l([f(.5, -1), f(.5, 1)], .009) if c == "I" else (g.l([f(.1, 1), f(.5, -1), f(.9, 1)], .009) if c == "V" else (g.l([f(.1, 1), f(.9, -1)], .009), g.l([f(.9, 1), f(.1, -1)], .006)))); x += w
    for i in range(24): a = i * PI / 12; g.poly([P(a - .05, .30), P(a, .35), P(a + .05, .30)])
    g.dot(0, 0, .05)
def rift(g):
    for k in range(5):
        a0 = k * 2 * PI / 5; q = [(r * np.cos(a0 + r * 3.4 + rng.normal() * .03), r * np.sin(a0 + r * 3.4 + rng.normal() * .03)) for r in np.linspace(.06, .93, 30)]; [g.l(q[i:i + 2], .034 * np.sin(PI * (i + 2) / 32) + .004) for i in range(29)]
        for i in range(4, 28, 4): x, y = q[i]; a = np.arctan2(y, x) + rng.normal() * .5; g.l([(x, y), (x + np.cos(a) * .13, y + np.sin(a) * .13)], .008)
    g.c(.95, .006); g.runes(.86, 15, .04)
def wheel(g):
    n = 24; g.l([P(i * PI / (2 * n) * 1.0, .93 if (i // 2) % 2 else .84) for i in range(4 * n)], .016, True); g.c(.74, .02); g.c(.36, .02); g.c(.30, .006); [g.l([P(i * PI / 4, .37), P(i * PI / 4, .73)], .04) for i in range(8)]; [g.c(.05, .012, *P(i * PI / 4 + PI / 8, .55)) for i in range(8)]; g.ticks(.18, .29, 16, .014); g.c(.14, .014)
def thorns(g):
    g.c(.95, .006)
    for k in range(3):
        b = [(.80 + .09 * np.sin(6 * q + k * 2 * PI / 3), q) for q in np.linspace(0, 2 * PI, 200)]; g.l([P(q, r) for r, q in b], .014); [g.poly([P(q - .02, r), P(q + .05, r + .08 * (-1) ** i), P(q + .03, r)]) for i, (r, q) in enumerate(b[::11])]
    [g.poly([P(q, .62 - .02) for q in np.linspace(a, a + 1.5, 20)] + [P(q, .62 - .02 - .15 * np.sin((q - a) / 1.5 * PI)) for q in np.linspace(a + 1.5, a, 20)]) for a in (.3, .3 + 2 * PI / 3, .3 + 4 * PI / 3)]; g.runes(.30, 11, .06); g.c(.40, .008); g.c(.20, .008)
def wind(g):
    for k in range(9): a = k * 2 * PI / 9; q = [P(a + t * 1.7, .30 + .60 * t) for t in np.linspace(0, 1, 26)]; [g.l(q[i:i + 2], .022 * np.sin(PI * (i + 1) / 27) + .002) for i in range(25)]
    g.c(.95, .005); g.c(.24, .008); [g.poly([P(a, .95), P(a - .05, .84), P(a + .05, .84)]) for a in np.linspace(0, 2 * PI, 9)[:-1]]
def shadow(g):
    g.c(.93, .006); [g.poly([P(a, .92), P(a + .16, .40), P(a + PI / 4, .30), P(a + .06, .44)]) for a in np.linspace(0, 2 * PI, 9)[:-1]]; g.c(.26, .012); g.runes(.70, 16, .045)
K = 1024; row = [anchor_, cracks, stars, sun, clock, rift, wheel, thorns, wind, shadow]; G = np.zeros((3 * K, 4 * K, 3)); N2 = zoom(fbm(S, 1.4, 3, 100), 2, order=1); vv = np.linspace(-1, 1, K); RR = np.hypot(*np.meshgrid(vv, vv))
for i, f in enumerate(row): a = draw(lambda d, p, k: f(Pen(d, p, k)), K, 2); b = gaussian_filter(a, 9) * 1.5 + gaussian_filter(a, 28) * 1.2; y, x = divmod(i, 4); G[y * K:(y + 1) * K, x * K:(x + 1) * K] = np.stack([a, sat(b) * (RR < 1), N2], -1)
Image.fromarray((sat(G) * 255).astype(np.uint8)).save(f"{O}/T_FxSigils.png"); print("ok")
