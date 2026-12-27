"""La Matriarche des Câbles: a mother of machines. Model, loose pieces and clips.
Usage: boss_Matriarche.py [--view] [--close] [--noanim] [--nomodel] [--anim=Slam] [--poses] [--fast] [--final]
Without --final everything is written to Saved/Agents/Matriarche/work/export and the game is not touched.
The bones of the first version keep their names and places: the menu, the opening film and the small spinners use their clips."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import creatures as CR
from creatures import *
import json, shutil
from mathutils import Quaternion
OUT = f"{ROOT}/Saved/Agents/Matriarche/work/"; TMP = OUT + "export/"
H = 1.95; N = "Matriarche_"
PORC, BRON, DARK, STEEL, GOLD, COPP, CABLE, CLOTH, EYE, GLOW, BLACK, THREAD, IRON = [N + k for k in ("Porcelain", "Bronze", "Lacquer", "Needle", "Gold", "Copper", "Cable", "Linen", "Eye", "Glow", "Black", "Thread", "Iron")]
SIDE = {"l": 1, "r": -1}
rng = np.random.default_rng(11)

# --- Bones -------------------------------------------------------------------------------------------
def old_bones():
    B = {"root": (None, (0, 0, 0), (0, 0, .5)), "body": ("root", (0, .1, H), (0, .1, H + .5)), "abdomen": ("body", (0, .75, H + .05), (0, 2.1, H + .55)), "torso": ("body", (0, -.55, H + .15), (0, -.75, H + .85)), "chest": ("torso", (0, -.75, H + .85), (0, -.85, H + 1.35)), "head": ("chest", (0, -.90, H + 1.42), (0, -1.05, H + 1.85))}
    for n, s in SIDE.items(): B[f"arm_{n}"] = ("chest", (s * .28, -.82, H + 1.30), (s * .62, -1.05, H + .80)); B[f"fore_{n}"] = (f"arm_{n}", (s * .62, -1.05, H + .80), (s * .42, -1.62, H + .62)); B[f"needle_{n}"] = (f"fore_{n}", (s * .42, -1.62, H + .62), (s * .30, -2.2, H + .40))
    L = []
    for i, (s, a) in enumerate(LEGS):
        r = math.radians(a); d = A3(s * S(r), -C(r), 0); hip = A3(0, .1, H) + d * A3(.55, .75, 0); foot = A3(0, .1, 0) + d * (2.75 + .15 * (i // 2 in (0, 3))); foot[2] = 0; j2 = foot + A3(0, 0, .95) - d * .28; k, _ = bend(hip, j2, 1.30, 1.55, (0, 0, 1)); L.append((hip, k, j2, foot, d)); B[f"a{i}"] = ("body", tuple(hip), tuple(k)); B[f"b{i}"] = (f"a{i}", tuple(k), tuple(j2)); B[f"c{i}"] = (f"b{i}", tuple(j2), tuple(foot))
    return B, L
SP = [((0, 1.18, H + .24), .54, .40), ((0, 1.92, H + .50), .74, .50), ((0, 2.60, H + .72), .48, .34)]  # Spools: centre, radius, half length.
CHAINS = {}
def bones():
    B, L = old_bones()
    for i, l in enumerate(L): B[f"toe{i}"] = (f"c{i}", tuple(l[3]), tuple(l[3] + A3(0, 0, .12)))
    B["abd2"] = ("abdomen", (0, 2.25, H + .60), (0, 3.0, H + .82))
    for i, (c, r, w) in enumerate(SP): B[f"spool{i}"] = ("abd2" if i == 2 else "abdomen", c, (.3, c[1], c[2]))
    for n, s in SIDE.items():
        B[f"tip_{n}"] = (f"needle_{n}", (s * .30, -2.2, H + .40), (s * .30, -2.2, H + .50)); B[f"mask_{n}"] = ("head", (s * .165, -.985, H + 1.72), (s * .165, -.985, H + 1.90))
        P = [A3(s * .17, -.62, H + 1.14), A3(s * .82, -.34, H + 1.78), A3(s * .98, -1.08, H + 1.58), A3(s * .46, -1.52, H + 1.06)]
        for k, b in enumerate(("arm2", "fore2", "needle2")): B[f"{b}_{n}"] = ("chest" if k == 0 else f"{('arm2', 'fore2')[k - 1]}_{n}", tuple(P[k]), tuple(P[k + 1]))
    def chain(name, parent, P):
        CHAINS[name] = [f"{name}{j}" for j in range(len(P) - 1)]
        for j in range(len(P) - 1): B[f"{name}{j}"] = (parent if j == 0 else f"{name}{j - 1}", tuple(P[j]), tuple(P[j + 1]))
    for i, (x, y, z, l) in enumerate(((.36, 1.25, -.22, .34), (-.40, 1.50, -.18, .42), (.42, 1.95, -.14, .46), (-.34, 2.25, .04, .40), (.02, 1.00, -.30, .26))): chain(f"k{i}_", "abdomen", [A3(x, y, H + z - l * j) for j in range(4)])
    for i, a in enumerate((-1.15, -.55, 0., .55, 1.15)): p = A3(S(a) * .15, -.93 + C(a) * .15, H + 1.80); d = A3(S(a), C(a), 0); chain(f"h{i}_", "head", [p, p + d * .16 + A3(0, 0, -.22), p + d * .22 + A3(0, 0, -.56), p + d * .22 + A3(0, .02, -.96)])
    chain("tail_", "abd2", [A3(0, 3.08, H + .72), A3(0, 3.34, H + .40), A3(0, 3.42, H + .02), A3(0, 3.36, H - .34)])
    return B, L

# --- Tools -------------------------------------------------------------------------------------------
def frames(P, side):
    P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); X = np.asarray(side, float) - T * (T @ np.asarray(side, float))[:, None]; X = unit(X); return P, T, X, np.cross(T, X)
def curve(pts, n): pts = np.asarray(pts, float); q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); return CubicSpline(q / q[-1], pts)(np.linspace(0, 1, n))
def prof(keys, n): t = np.linspace(0, 1, n); return np.array([env(x, *keys) for x in t])
def loft(m, P, rx, rz, side, mat, w, n=20, a0=0., a1=2 * PI, thick=0., lift=0., sq=1., **k):
    """Body of varying oval section along a line. Angle 0 is on the side vector, a quarter turn is the back of the limb. Returns a function that gives a point and a normal."""
    P, T, X, Z = frames(P, side); K = len(P); rx = np.broadcast_to(np.asarray(rx, float), (K,)); rz = np.broadcast_to(np.asarray(rz, float), (K,)); closed = abs(a1 - a0 - 2 * PI) < 1e-6; A = np.linspace(a0, a1, n + 1); f = lambda x: np.sign(x) * np.abs(x) ** sq
    lf = np.broadcast_to(np.asarray(lift, float), (K,)); G = np.stack([P + X * (f(C(a)) * (rx + lf))[:, None] + Z * (f(S(a)) * (rz + lf))[:, None] for a in A]); k.setdefault("wear", .5); m.grid(G, mat, w if isinstance(w, str) or callable(w) else m.near(w), thick=thick, closed=closed, **k)
    def surf(t, a, out=0.):
        q = np.clip(t, 0, 1) * (K - 1); i = min(int(q), K - 2); u = q - i; g = lambda V: V[i] * (1 - u) + V[i + 1] * u; p, x, z, a_, b_ = g(P), unit(g(X)), unit(g(Z)), g(rx) + g(lf), g(rz) + g(lf); nn = unit(x * C(a) / max(a_, .01) + z * S(a) / max(b_, .01)); return p + x * f(C(a)) * a_ + z * f(S(a)) * b_ + nn * out, nn
    return surf
def seam(m, pts, nor, w, r=.007, stitch=.05, mat=GOLD, wide=.026):
    """A crack filled with gold, held by stitches."""
    pts = np.asarray(pts, float); m.t(pts, r, mat, w, 6, wear=.5); q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    for s in np.arange(stitch * .6, q[-1], stitch):
        i = min(np.searchsorted(q, s), len(pts) - 1); p, d, n = pts[i], unit(pts[i] - pts[i - 1]), np.asarray(nor[i]); x = unit(np.cross(d, n)) + d * rng.uniform(-.3, .3); g = wide * rng.uniform(.8, 1.2); m.t([p - x * g - n * r * .6, p - x * g * .6 + n * r * .9, p + x * g * .6 + n * r * .9, p + x * g - n * r * .6], r * .6, mat, w, 4, wear=.5)
def crack(m, surf, path, w, out=.004, jag=.05, k=4, **a):
    """The same along a path (t, angle) on a surface."""
    P = [np.array(path[0], float)]
    for p, q in zip(path[:-1], path[1:]):
        for j in range(1, k + 1): u = j / k; e = 0 if j == k else rng.uniform(-jag, jag); P.append(np.array(p) * (1 - u) + np.array(q) * u + np.array([e * .5, e * 3]))
    R = [surf(t, a_, out) for t, a_ in P]; seam(m, [r[0] for r in R], [r[1] for r in R], w, **a)
def rivets(m, surf, pts, w, r=.012, mat=BRON):
    for t, a in pts: p, n = surf(t, a, r * .1); m.e(p, (r, r, r), mat, w, 6, wear=.8)
def bead(m, p, n, r, w, big=False):
    """A black glass eye with a small light in it."""
    F = basis(unit(n) + rng.normal(size=3) * .10); k = 12 if big else 7; a = np.linspace(0, 1.75, 6 if big else 4); m.lathe([(r * S(x), r * C(x)) for x in a[::-1]], BLACK, w, k, p, F, wear=0.); a = np.linspace(0, .42 if big else .50, 3); m.lathe([(r * 1.05 * S(x), r * 1.05 * C(x)) for x in a[::-1]], EYE, w, k, p, F, wear=0., glow=1.)
def cord(m, pts, r, w, mat=CABLE, n=8, k=20, ends=True):
    P = curve(pts, k); m.t(P, r * (1 + .07 * np.sin(np.arange(k) * 2.6)), mat, w, n, wear=.3)
    if ends:
        for i, j in ((0, 1), (-1, -2)): d = unit(P[j] - P[i]); m.t([P[i] - d * r, P[i] + d * r * 2.2], r * 1.45, BRON, w, n, wear=.7)
def basis(z, x=(1, 0, 0)): z = unit(z); x = np.asarray(x, float); x = unit(x - z * z.dot(x)); return np.stack([x, np.cross(z, x), z])
def disc(m, prf, c, z, mat, w, n=28, **k): m.lathe(prf, mat, w, n, c, basis(z, (0, 0, 1) if abs(unit(z)[2]) < .9 else (1, 0, 0)), **k)

COUNT = {}
class Mother(Creature):
    """A list of bones as weight means the nearest of them, for every kind of part."""
    def wt(s, w, v): return super().wt(s.near(list(w)) if isinstance(w, (list, tuple)) else w, v)
    def grid(s, *a, **k):
        n = len(s.f); super().grid(*a, **k); f = sys._getframe(1)
        while f and os.path.basename(f.f_code.co_filename) != "boss_Matriarche.py": f = f.f_back
        while f.f_back and f.f_code.co_name in ("loft", "seam", "crack", "rivets", "cord", "disc", "bead", "<lambda>", "<listcomp>"): COUNT[f.f_code.co_name] = COUNT.get(f.f_code.co_name, 0) + 2 * (len(s.f) - n); f = f.f_back
        COUNT[f.f_lineno] = COUNT.get(f.f_lineno, 0) + 2 * (len(s.f) - n)

# --- Body --------------------------------------------------------------------------------------------
def model():
    B, L = bones(); m = Mother(B)
    def part(f, *a): k = len(m.f); f(m, *a); T[f.__name__] = T.get(f.__name__, 0) + 2 * (len(m.f) - k)
    T = {}; part(body, B, L); part(belly, B); part(lady, B); part(face, B); part(arms, B)
    for i, l in enumerate(L): part(leg, i, *l)
    print("@@", T, sorted(COUNT.items(), key=lambda q: -q[1])[:34], flush=True); return m, B, L

def body(m, B, L):
    """The chassis of a sewing machine under porcelain plates, and the hoops of a crinoline."""
    yk = curve([(0, .92, H + .06), (0, .55, H + .10), (0, .05, H + .08), (0, -.45, H + .06), (0, -.86, H - .02)], 26); rx = prof(((0, .16), (.18, .40), (.5, .60), (.8, .46), (1, .10)), 26); rz = prof(((0, .14), (.2, .28), (.5, .36), (.8, .30), (1, .09)), 26)
    s0 = loft(m, yk, rx, rz, (1, 0, 0), DARK, "body", 40, sq=.86, wear=.8)
    # Angle: the line runs towards the front, so the back of the section is up.
    up = S(PI / 2) * s0(.5, PI / 2)[1][2]; U = PI / 2 if up > 0 else -PI / 2
    for j in range(6):  # Overlapping plates from the waist of the abdomen to the neck.
        a, b = .06 + .145 * j, .06 + .145 * j + .19; i0, i1 = int(a * 25), min(25, int(b * 25) + 1); q = curve(yk[i0:i1 + 1], 9); e = np.linspace(a, b, 9); g = np.interp(e, np.linspace(0, 1, 26), rx), np.interp(e, np.linspace(0, 1, 26), rz); lift = .030 + .030 * np.linspace(1, 0, 9) + .018 * np.sin(np.linspace(0, PI, 9)); w_ = 1.18 - .05 * j
        s = loft(m, q, g[0], g[1], (1, 0, 0), PORC if j % 2 == 0 else BRON, "body", 34, U - w_, U + w_, .022, lift, wear=.9)
        if j % 2 == 0: crack(m, s, [(.05, U + (-.55 if j else .3)), (.55, U + (-.25 if j else .55)), (.97, U + (-.62 if j else .25))], "body", stitch=.055); rivets(m, s, [(.14, U + w_ * v) for v in (-.93, -.62, .62, .93)], "body", .016)
        else: rivets(m, s, [(.12, U + w_ * v) for v in np.linspace(-.93, .93, 9)], "body", .012, GOLD)
    for s in (-1, 1):  # A rail along each flank carries the sockets of the legs.
        m.t(curve([(s * .16, .92, H - .02), (s * .50, .60, H - .06), (s * .66, .10, H - .06), (s * .50, -.42, H - .06), (s * .16, -.84, H - .08)], 30), .052, BRON, "body", 12, wear=.9); m.t(curve([(s * .16, .90, H - .14), (s * .44, .58, H - .20), (s * .58, .10, H - .22), (s * .44, -.40, H - .20), (s * .14, -.80, H - .16)], 30), .030, IRON, "body", 10, wear=.7)
        for j in range(3): cord(m, [(s * .14, -.70 + .1 * j, H - .22), (s * (.34 + .06 * j), -.30, H - .36 - .03 * j), (s * (.32 + .05 * j), .35, H - .36 - .04 * j), (s * .18, .85, H - .14 + .04 * j)], .022, ["body"], k=18)
    for i, l in enumerate(L): h, d = l[0], l[4]; disc(m, [(.10, -.10), (.19, -.10), (.215, -.05), (.205, .03), (.16, .045), (.10, .05)], h - d * .02, d, IRON if i % 2 else BRON, "body", 28, wear=.9)
    # The mouth of the machine: a feed plate with teeth, two fangs that hold the cloth and a needle that beats.
    m.box((0, -.80, H - .20), (.44, .42, .07), IRON, "body", bevel=.25, wear=.9); m.t([(0, -.86, H - .14), (0, -.90, H - .34)], .040, BRON, "body", 14, wear=.8); m.t([(0, -.90, H - .30), (0, -.92, H - .52), (0, -.93, H - .62)], [.020, .014, .001], STEEL, "body", 10, wear=.9)
    for i in range(7): m.t([(-.18 + .06 * i, -.98, H - .20), (-.18 + .06 * i, -1.04, H - .24)], [.018, .004], STEEL, "body", 6, wear=.9)
    for s in (-1, 1): P = curve([(s * .20, -.74, H - .12), (s * .40, -1.02, H - .10), (s * .36, -1.30, H - .26), (s * .10, -1.42, H - .48)], 20); loft(m, P, np.linspace(1, .03, 20) ** .75 * .050, np.linspace(1, .03, 20) ** .75 * .085, (1, 0, 0), STEEL, "body", 12, wear=.9); m.ring(P[4], .085, .014, GOLD, "body", "y", 18)
    # Crinoline: hoops around the root of the torso, tied by ribbons of bronze, with linen torn between them.
    ax = lambda t: A3(0, -.50 - .17 * t, H + .16 + .52 * t); rr = lambda t: .50 * (1 - t) ** 1.35 + .185
    for j in range(5): t = j / 4.6; c = ax(t); m.t([c + A3(C(a) * rr(t) * .98, S(a) * rr(t) * .86, .02 * S(3 * a)) for a in np.linspace(0, W2, 60)], .015 if j else .024, BRON, ["body", "torso"], 8, wear=.9)
    for i in range(14):
        a = W2 * (i + .5) / 14; P = [ax(t) + A3(C(a) * rr(t) * .98, S(a) * rr(t) * .86, 0) for t in np.linspace(0, .93, 14)]; m.t(P, .009, GOLD if i % 2 else BRON, ["body", "torso"], 6)
        if i % 2 == 0: b = a + W2 / 14; G = [[ax(t) + A3(C(q) * rr(t) * .95, S(q) * rr(t) * .83, -.02 * S(PI * (q - a) / (b - a))) for t in np.linspace(.02 + .1 * rng.random(), .90, 12)] for q in np.linspace(a, b, 7)]; m.grid(G, CLOTH, m.near(["body", "torso"]), thick=.005, wear=.4, dark=.25)

def belly(m, B):
    """A cage of ribs around three great spools. It is what she gives birth from."""
    top = curve([(0, .62, H + .34), (0, 1.05, H + .92), (0, 1.80, H + 1.42), (0, 2.55, H + 1.36), (0, 3.02, H + 1.00), (0, 3.16, H + .76)], 44); low = curve([(0, .66, H - .06), (0, 1.15, H - .36), (0, 1.85, H - .32), (0, 2.55, H + .10), (0, 3.02, H + .52), (0, 3.16, H + .70)], 44); AB = ["abdomen", "abd2"]
    s = loft(m, top, prof(((0, .10), (.5, .105), (1, .05)), 44), prof(((0, .07), (.5, .085), (1, .05)), 44), (1, 0, 0), DARK, AB, 14, sq=.8, wear=.8); loft(m, low, .060, .045, (1, 0, 0), IRON, AB, 12, sq=.8, wear=.8)
    for i, t in enumerate(np.linspace(.07, .93, 11)):  # Ribs.
        a, b = top[int(t * 43)], low[int(t * 43)]; r = .20 + .62 * S(PI * (.10 + .80 * t)) ** .6; c = (a + b) / 2
        for q in (-1, 1): P = curve([a, a * .90 + b * .10 + A3(q * r * .62, 0, .05), a * .72 + b * .28 + A3(q * r * .95, 0, .04), c + A3(q * r * 1.04, 0, 0), a * .28 + b * .72 + A3(q * r * .93, 0, -.02), a * .08 + b * .92 + A3(q * r * .55, 0, -.03), b], 26); loft(m, P, .016 + .010 * (i % 2), prof(((0, .05), (.5, .034), (1, .045)), 26), (0, 1, 0), BRON if i % 2 else IRON, AB, 10, wear=.9); m.e(P[0], (.045, .055, .035), GOLD, AB, 10); m.e(P[-1], (.035, .045, .03), BRON, AB, 10)
    for i, (c, r, w) in enumerate(SP):  # Spools: flanges with windows, turns of copper, one turn that glows.
        c = np.array(c); b = f"spool{i}"; n = [26, 32, 22][i]; k = 5 * n + 1; z = np.linspace(-w * .93, w * .93, k); hump = 1 - .10 * (z / w) ** 2; q = r * .80 * hump + r * .022 * np.abs(np.sin(PI * n * (z / w * .5 + .5))) ; heat = np.clip((np.abs(np.abs(z / w) - .38) < .055) * 1., 0, 1)
        F = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)
        for a_, b_, mat in ((0, .26, COPP), (.26, .36, GLOW), (.36, .64, CABLE if i % 2 else COPP), (.64, .74, GLOW), (.74, 1, COPP)): j0, j1 = int(a_ * (k - 1)), int(b_ * (k - 1)) + 1; m.lathe(np.stack([q[j0:j1], z[j0:j1]], 1), mat, b, 36, c, F, wear=.8 if mat != GLOW else .1, glow=.55 if mat == GLOW else 0.)
        for s_ in (-1, 1):
            pr = [(r * .10, w * 1.10), (r * .30, w * 1.10), (r * .34, w * 1.02), (r * .80, w * 1.02), (r * .86, w * 1.08), (r * 1.0, w * 1.08), (r * 1.03, w * 1.03), (r * 1.0, w * .96), (r * .60, w * .955)]; m.lathe([(a_, s_ * b_) for a_, b_ in pr][::s_], BRON, b, 48, c, F, wear=1.)
            for j in range(7): a_ = W2 * j / 7; o = c + A3(s_ * w * 1.03, C(a_) * r * .57, S(a_) * r * .57); m.lathe([(0, s_ * .004), (r * .135, s_ * .004), (r * .17, s_ * .016), (r * .185, 0)][::s_], BLACK if j % 7 else GLOW, b, 16, o, F, wear=.6, glow=.8); m.t([c + A3(s_ * w * 1.075, C(a_ + .45) * r * .33, S(a_ + .45) * r * .33), c + A3(s_ * w * 1.06, C(a_ + .45) * r * .84, S(a_ + .45) * r * .84)], [.022, .012], GOLD, b, 7, wear=.8)
            m.t([c + A3(s_ * w * 1.0, 0, 0), c + A3(s_ * (w * 1.10 + .10), 0, 0)], r * .10, IRON, b, 14, wear=.8); m.e(c + A3(s_ * (w * 1.10 + .10), 0, 0), (.035, r * .105, r * .105), GOLD, b, 14)
    # Plates of porcelain on the back, each over the next, broken and sewn again.
    for j in range(7):
        a, b = .03 + .13 * j, .03 + .13 * j + .165; e = np.linspace(a, b, 9); q = np.stack([np.interp(e, np.linspace(0, 1, 44), top[:, k]) for k in range(3)], 1); wd = .60 * S(PI * (.16 + .74 * (a + b) / 2)) ; Z = unit(np.gradient(q, axis=0)); q = q - np.cross(Z, [1, 0, 0]) * 0
        f = loft(m, q - np.cross((1, 0, 0), Z) * wd * .55, wd, wd * .55 + .05 + .05 * np.linspace(0, 1, 9), (1, 0, 0), PORC if j % 3 != 1 else DARK, AB, 30, *((PI / 2 - 1.05, PI / 2 + 1.05) if np.cross(Z[4], (1, 0, 0))[2] > 0 else (-PI / 2 - 1.05, -PI / 2 + 1.05)), .024, wear=.9); U = PI / 2 if np.cross(Z[4], (1, 0, 0))[2] > 0 else -PI / 2
        crack(m, f, [(.05, U + .5 - .2 * j % 1), (.5, U + .15 * (-1) ** j), (.96, U - .45 + .12 * j)], AB, stitch=.06, r=.008); rivets(m, f, [(.9, U + v) for v in (-.95, -.5, .5, .95)], AB, .017, GOLD); p, n = f(.93, U, .0); m.t([p, p + n * .10 + A3(0, .03, 0), p + n * (.30 + .10 * (j in (2, 3, 4))) + A3(0, .14, 0)], [.030, .018, .001], STEEL, AB, 9, wear=.9)
    # Threads leave the spools, pass through eyes on the back and run to her hands.
    for i, (c, r, w) in enumerate(SP):
        for s_ in (-1, 1): c = np.array(c); cord(m, [c + A3(s_ * w * .55, -r * .5, r * .62), c + A3(s_ * .30, -r * .8, r * 1.02), A3(s_ * .15, .55 - .05 * i, H + .52 + .10 * i), A3(s_ * .10, -.30, H + .62 + .16 * i), A3(s_ * .12, -.60, H + .95 + .10 * i)], .011, ["abdomen", "body", "torso", "chest"], THREAD if i % 2 else CABLE, 6, 26, False)
    for i in range(16):  # Veins of cable between the ribs.
        s_ = (-1) ** i; t0 = .06 + .05 * i; P = []
        for j in range(5): t = min(.95, t0 + .07 * j); a, b = top[int(t * 43)], low[int(t * 43)]; g = np.clip(.35 + .5 * S(i * 1.7 + j * .9), .12, .92); r = (.20 + .62 * S(PI * (.10 + .80 * t)) ** .6) * S(PI * np.clip(g, .1, .9)) ** .4 + .05; P.append(a * (1 - g) + b * g + A3(s_ * r, 0, 0))
        cord(m, P, rng.uniform(.013, .026), AB, k=22)
    # The spinneret: five nozzles and the needle that follows them.
    e = A3(0, 3.10, H + .74); d = unit((0, 1, -.35)); disc(m, [(.0, .0), (.17, .0), (.20, .05), (.16, .14), (.10, .17), (.0, .17)], e - d * .06, d, BRON, "abd2", 26, wear=.9); F = basis(d)
    for i in range(5): a = W2 * i / 5 + .3; o = e + F[0] * C(a) * .095 + F[1] * S(a) * .095 + d * .08; m.t([o, o + d * .10 + (F[0] * C(a) + F[1] * S(a)) * .03, o + d * .20], [.036, .030, .012], COPP, "abd2", 10, wear=.8)
    T = [np.array(B[b][1]) for b in CHAINS["tail_"]] + [np.array(B["tail_2"][2])]; cord(m, T, .040, CHAINS["tail_"], DARK, 12, 26); d = unit(T[3] - T[2]); m.t([T[3] - d * .05, T[3] + d * .10, T[3] + d * .42], [.045, .034, .001], STEEL, "tail_2", 12, wear=.9); m.ring(T[3] + d * .06, .060, .012, GOLD, "tail_2", "y", 18)
    for j, x in ((0, -.035), (1, .035)): cord(m, [t + A3(x, .02 * j, 0) for t in T], .012, CHAINS["tail_"], THREAD, 6, 22, False)
    # What she repairs hangs under her: small machines wrapped in linen, the eye still lit.
    for i in range(5):
        c = CHAINS[f"k{i}_"]; P = [np.array(B[b][1]) for b in c] + [np.array(B[c[-1]][2])]; l = np.linalg.norm(P[3] - P[2]); m.t(curve([P[0] + A3(0, 0, .14), P[1], P[2], P[2] - A3(0, 0, .05)], 16), .017, CABLE, ["abdomen"] + c, 7)
        if i == 4: m.t([P[2], P[3]], .015, CABLE, c, 7); disc(m, [(0, 0), (.05, 0), (.06, .05), (.03, .10), (0, .10)], P[3], (0, 0, -1), BRON, c[2], 16); m.e(P[3] - A3(0, 0, .11), (.035,) * 3, GLOW, c[2], 10, glow=.8); continue
        q = P[2]; R_ = .17 + .03 * (i % 2); G = curve([q, q - A3(0, 0, l * .9)], 16); loft(m, G, R_ * prof(((0, .15), (.18, .8), (.5, 1), (.8, .72), (1, .12)), 16), R_ * .9 * prof(((0, .15), (.2, .8), (.5, 1), (.8, .7), (1, .12)), 16), (1, 0, 0), CLOTH, c[2], 18, wear=.6)
        for j in range(8): g = .10 + .10 * j; rr = R_ * env(g, (0, .15), (.18, .84), (.5, 1.04), (.8, .76), (1, .15)); m.ring(q - A3(0, 0, l * .9 * g), rr, .010, THREAD if j % 3 else CABLE, c[2], "z", 24, .22 * (-1) ** j)
        o = q - A3(0, R_ * .82, l * .42); disc(m, [(0, .03), (.045, .03), (.055, .05), (.075, .045), (.08, .0)], o, (0, -1, 0), BRON, c[2], 18, wear=.9); m.e(o + A3(0, -.032, 0), (.044, .014, .044), GLOW, c[2], 12, glow=.6)
    for s_ in (-1, 1):  # Loose cables that drag their ends.
        for j in range(4): c = CHAINS[f"k{(j + (s_ > 0)) % 4}_"]; o = np.array(B[c[0]][1]) + A3(s_ * .12, .1 * j - .1, .05); cord(m, [o + A3(0, 0, .16), o + A3(s_ * .05, .03, -.35), o + A3(s_ * .10, .02, -.80), o + A3(s_ * .06, .05, -1.02 - .1 * j)], .014, ["abdomen"] + c, k=18); m.t([o + A3(s_ * .06, .05, -1.0 - .1 * j), o + A3(s_ * .06, .05, -1.12 - .1 * j)], [.016, .002], COPP, c[2], 6)

def lady(m, B):
    """The form of a dressmaker, in linen and bronze: a long waist, a high neck and a fan of needles behind it."""
    TC = ["body", "torso", "chest"]; Y = curve([(0, -.52, H + .16), (0, -.64, H + .48), (0, -.71, H + .74), (0, -.79, H + 1.02), (0, -.84, H + 1.26), (0, -.865, H + 1.39)], 40); rx = prof(((0, .27), (.30, .165), (.45, .140), (.70, .222), (.88, .262), (1, .120)), 40); rz = prof(((0, .21), (.30, .125), (.45, .112), (.70, .160), (.88, .145), (1, .085)), 40)
    s = loft(m, Y, rx, rz, (1, 0, 0), CLOTH, TC, 44, sq=.95, wear=.7); F = PI / 2 if s(.6, PI / 2)[1][1] < 0 else -PI / 2; f = 1 if F > 0 else -1
    for a in (0, -.72, .72, -1.5, 1.5, PI - .5, PI + .5): R_ = [s(t, F + a, .003) for t in np.linspace(.30, .93, 26)]; seam(m, [r[0] for r in R_], [r[1] for r in R_], TC, .004, .036, THREAD if a else GOLD, .014 if a else .026)
    for j in range(7):  # Corset: bronze ribs which leave the spine open.
        t = .30 + .072 * j; P = [s(t + .035 * C(a), F + a, .012)[0] for a in np.linspace(-2.45, 2.45, 34)]; m.t(P, .013 - .0006 * j, BRON, TC, 8, wear=.9)
        for a in (-2.45, 2.45, -.16, .16): m.e(s(t + .035 * C(a), F + a, .016)[0], (.018,) * 3, GOLD, TC, 8)
        if j < 6: m.t([s(t + .035, F - .15, .02)[0], s(t + .072 + .035, F + .15, .02)[0]], .005, THREAD, TC, 5); m.t([s(t + .035, F + .15, .02)[0], s(t + .072 + .035, F - .15, .02)[0]], .005, THREAD, TC, 5)
    c, n = s(.80, F, .0); disc(m, [(0, .02), (.050, .02), (.058, .045), (.082, .040), (.090, .0)], c, n, BRON, "chest", 28, wear=.9); m.e(c + n * .022, (.048,) * 3, GLOW, "chest", 16, glow=1.); [m.t([c + n * .03 + basis(n)[0] * C(a) * .085 + basis(n)[1] * S(a) * .085, c + n * .02 + basis(n)[0] * C(a) * .16 + basis(n)[1] * S(a) * .16], [.010, .002], GOLD, "chest", 6) for a in np.linspace(0, W2, 13)[:-1]]
    for i in range(18): t, a = rng.uniform(.72, .90), F + rng.uniform(.5, 1.4) * (-1) ** i; p, n = s(t, a); d = unit(n + rng.normal(size=3) * .35); m.t([p - d * .02, p + d * rng.uniform(.05, .11)], .0035, STEEL, "chest", 5); m.e(p + d * .10, (.010,) * 3, (PORC, GOLD, BLACK)[i % 3], "chest", 7)  # A pincushion.
    # Neck: a stack of rings, longer than it should be.
    nk = curve([(0, -.865, H + 1.36), (0, -.885, H + 1.48), (0, -.93, H + 1.62)], 22); loft(m, nk, .062, .058, (1, 0, 0), DARK, ["chest", "head"], 18)
    for i in range(7): m.ring(nk[1 + 3 * i] if 1 + 3 * i < 22 else nk[-1], .080 - .003 * i, .011, GOLD if i % 3 == 0 else BRON, ["chest", "head"], "z", 26, -.25)
    for x in (-1, 1):  # Shoulders.
        o = A3(x * .265, -.835, H + 1.27); m.e(o, (.105, .095, .095), PORC, "chest", 22, wear=.8); m.ring(o + A3(x * .03, 0, 0), .100, .012, GOLD, "chest", "x", 26)
        for j in range(3): P = curve([o + A3(-x * .10, -.02, .10 - .02 * j), o + A3(x * .03, -.02, .125 - .015 * j), o + A3(x * (.15 + .035 * j), -.01, .03 - .06 * j)], 12); loft(m, P, prof(((0, .06), (.5, .115), (1, .06)), 12), .014, (0, 1, 0), BRON if j % 2 else DARK, "chest", 14, wear=.9)
    # The ruff, then a fan of long needles threaded together: her halo.
    nc = A3(0, -.80, H + 1.40); G = np.zeros((121, 6, 3))
    for i, a in enumerate(np.linspace(-.35, PI + .35, 121)): z = .045 * S(i * PI / 3.); G[i] = [nc + A3(C(a), 0, S(a)) * (.10 + .24 * v) + A3(0, .05 + .10 * v + z * v * 1.3, z * v * .5) for v in np.linspace(0, 1, 6)]
    m.grid(G, CLOTH, "chest", thick=.006, wear=.9, dark=.1); m.t(G[:, 5], .005, GOLD, "chest", 5)
    hc = A3(0, -.72, H + 1.36); tips = []
    for i in range(17):
        a = -.12 + (PI + .24) * i / 16; big = i % 2 == 0; d = unit(A3(C(a), .16, S(a))); l = (1.18 if big else .92) * (1 + .10 * S(a)); p0, p1 = hc + d * .16, hc + d * l; m.t([p0, p0 + d * .10, hc + d * l * .55, hc + d * (l - .16), p1], [.013, .017, .0135, .010, .001], STEEL if big else BRON, "chest", 9, wear=.9)
        q = hc + d * (.44 if big else .40); x = unit(np.cross(d, (0, 1, 0))); m.t([q + d * .055 * C(b) + x * .024 * S(b) for b in np.linspace(0, W2, 17)], .0085, GOLD if big else BRON, "chest", 7, wear=.8); tips.append(hc + d * l * (.74 if big else .80)); m.e(tips[-1], (.020,) * 3, GOLD, "chest", 9)
        if big and 0 < i < 16: bead(m, hc + d * (l - .20), (0, -1, 0), .034, "chest", True); bead(m, hc + d * (l - .20), (0, 1, 0), .034, "chest", True); m.ring(hc + d * (l - .20), .038, .008, BRON, "chest", "y", 16)
    for a, b in zip(tips[:-1], tips[1:]): m.t(curve([a, (a + b) / 2 - unit((a + b) / 2 - hc) * .055, b], 9), .0055, GLOW, "chest", 5, glow=.8)
    m.t([hc + unit(A3(C(a), .16, S(a))) * .22 for a in np.linspace(-.2, PI + .2, 40)], .020, BRON, "chest", 10, wear=.9); cord(m, [(0, -.60, H + .5), (0, -.52, H + .95), (0, -.66, H + 1.34)], .030, TC, DARK, 12, 20)
    for i in range(6): z = .55 + .13 * i; m.box((0, -.55 - .02 * i, H + z), (.09, .06, .055), BRON if i % 2 else IRON, TC, bevel=.3, wear=.9)

def face(m, B):
    """A calm porcelain face in two halves. Hundreds of eyes grow around it, and more wait behind it."""
    hc = A3(0, -1.00, H + 1.72); R_ = A3(.150, .175, .225); m.e(hc + A3(0, .03, 0), (.140, .165, .205), DARK, "head", 30, wear=.4)
    def mask(U, V):
        g = lambda a, b, su, sv: np.exp(-((U - a) / su) ** 2 - ((V - b) / sv) ** 2); r = 1. + 0 * U
        for s in (-1, 1): r = r - .085 * g(s * .46, .17, .24, .15) + .055 * g(s * .46, .13, .17, .085) + .035 * g(s * .52, .40, .25, .07) + .045 * g(s * .62, -.22, .28, .22)
        r = r + .15 * g(0, -.10, .10, .17) + .07 * g(0, .12, .09, .22) + .055 * g(0, -.50, .20, .055) + .045 * g(0, -.62, .16, .05) - .040 * g(0, -.555, .24, .020) + .07 * g(0, -.95, .22, .16) - .03 * g(0, -.36, .09, .10)
        jaw = 1 - .20 * np.clip(-V, 0, 2) ** 1.5 * .8; return hc + np.stack([np.sin(U) * np.cos(V) * R_[0] * r * jaw * 1.06, -np.cos(U) * np.cos(V) * R_[1] * r, np.sin(V) * R_[2] * (1 + .10 * (V < 0))], -1)
    def nrm(u, v): e = .01; p = mask(np.array(u), np.array(v)); return p, unit(np.cross(mask(np.array(u + e), np.array(v)) - p, mask(np.array(u), np.array(v + e)) - p))
    jag = lambda v: .035 * np.sin(v * 9.) + .020 * np.sin(v * 23. + 1)
    for s, b in ((1, "mask_l"), (-1, "mask_r")):
        q = np.linspace(0, 1, 46); v = np.linspace(-1.22, 1.30, 72); Q, V = np.meshgrid(q, v, indexing="ij"); U = (jag(V) + s * .008) * (1 - Q) + s * 1.38 * Q; G = mask(U, V); m.grid(G, PORC, b, thick=.011, flip=s < 0, wear=.55, dark=.35 * np.exp(-((np.abs(U) - .46) / .22) ** 2 - ((V - .06) / .05) ** 2))
        m.t([nrm(s * u, .085 - .055 * S(PI * (u - .24) / .46))[0] - A3(0, .002, 0) for u in np.linspace(.24, .70, 14)], .0045, BLACK, b, 6)  # Closed lids.
        for u in np.linspace(.28, .68, 9): p, n = nrm(s * u, .085 - .055 * S(PI * (u - .24) / .46)); m.t([p, p + n * .012 + A3(0, 0, -.012), p + n * .020 + A3(s * .004, 0, -.020)], [.0022, .0018, .0006], BLACK, b, 4)
        m.t([nrm(s * u, -.553 + .012 * C(u * 9))[0] for u in np.linspace(.012, .21, 9)], .0032, BLACK, b, 5)
        R = [nrm(s * u, vv) for u, vv in zip(np.array([.46, .47, .43, .50, .46, .52]) * 1., np.linspace(-.02, -.62, 6))]; m.t([r[0] + r[1] * .001 for r in R], .0032, GOLD, b, 5)  # Tears of gold.
        P = [nrm(s * u, vv) for u, vv in (((1.10, .75), (.92, .62), (.80, .70), (.62, .52), (.55, .60)) if s > 0 else ((.75, -.95), (.66, -.70), (.80, -.52), (.72, -.34)))]; seam(m, [p[0] + p[1] * .001 for p in P], [p[1] for p in P], b, .0038, .034, GOLD, .012)
        k = 0
        while k < 62:  # Eyes break through the forehead, the temple and the cheekbone.
            u, vv = rng.uniform(.10, 1.36), rng.uniform(-.75, 1.28); w_ = np.exp(-((vv - 1.02) / .24) ** 2) + .9 * np.exp(-((u - 1.24) / .17) ** 2) * (vv > -.5)
            if rng.random() > w_ or (u < .85 and vv < .52): continue
            p, n = nrm(s * u, vv); r = .0055 + .015 * rng.random() ** 2.2 * (1.2 if vv > .8 else .8); bead(m, p, n, r, b, r > .013); k += 1
        m.t([mask(np.array(s * 1.39), np.array(x)) for x in np.linspace(-1.2, 1.28, 24)], .008, BRON, b, 7, wear=.9)
        for z in (-.07, .08): m.t([hc + A3(s * .150, .02, z - .03), hc + A3(s * .150, .02, z + .03)], .017, GOLD, b, 10)
    for v in np.linspace(-1.0, 1.1, 9): p, n = nrm(jag(v), v); x = A3(.022, 0, .004 * S(v * 30)); m.t([p - x - n * .003, p - x * .7 + n * .006, p + x * .7 + n * .006, p + x - n * .003], .0035, GOLD, "mask_l", 5)
    for i in range(170):  # Behind the mask: nothing but eyes, and the mouth of the machine.
        a = i * 2.39996; q = math.sqrt((i + .5) / 170) * 1.32; d = A3(S(q) * C(a), -C(q), S(q) * S(a)); r = .0085 + .014 * rng.random() ** 2
        if abs(d[0]) < .30 and -.75 < d[2] < -.30: continue
        bead(m, hc + A3(0, .03, 0) + d * A3(.140, .165, .205), d, r, "head", r > .017)
    for s in (-1, 1): m.t([hc + A3(s * .045, -.085, -.09), hc + A3(s * .055, -.115, -.12), hc + A3(s * .012, -.112, -.165)], [.012, .009, .001], STEEL, "head", 8, wear=.9)
    for i in range(3): m.t([hc + A3(-.03 + .03 * i, -.09, -.075), hc + A3(-.02 + .02 * i, -.115, -.13)], [.008, .001], STEEL, "head", 7, wear=.9)
    # Diadem: a comb of needles with pearls that look, and the cables of her hair.
    for i in range(11): a = PI * (.09 + .82 * i / 10); d = A3(C(a), 0, S(a)); p = hc + d * A3(.158, 0, .212) + A3(0, .015, 0); l = .10 + .10 * S(a) ** 2 + .05 * (i % 2 == 0); m.t([p - d * .02, p + d * l * .5 + A3(0, .02, 0), p + d * l + A3(0, .06, 0)], [.011, .008, .001], GOLD if i % 2 == 0 else BRON, "head", 7, wear=.9); bead(m, p + A3(0, -.010, 0), (0, -1, .2), .014, "head", True)
    m.t([hc + A3(C(a) * .160, .012, S(a) * .214) for a in np.linspace(.2, PI - .2, 40)], .015, GOLD, "head", 9, wear=.9)
    for i in range(5):
        c = CHAINS[f"h{i}_"]; P = np.array([B[b][1] for b in c] + [B[c[-1]][2]]); out = unit((P[1] - P[0]) * (1, 1, 0)); x = np.cross(out, (0, 0, 1))
        for j in range(12):
            o = x * rng.uniform(-.085, .085) + out * rng.uniform(-.04, .05); l = rng.uniform(.75, 1.12); q = np.array([P[0] - out * .06 + o * .5 + A3(0, 0, rng.uniform(-.05, .06)), P[0] + out * .05 + o + A3(0, 0, .02), P[1] + o * 1.1, P[2] + o * 1.25, P[2] + (P[3] - P[2]) * l + o * 1.1]); r = rng.uniform(.006, .0135); mt = (CABLE, CABLE, DARK, COPP)[j % 4]; m.t(curve(q, 20), np.linspace(1, .6, 20) * r, mt, ["head"] + c, 6, wear=.3)
            e = q[-1]; m.t([e + A3(0, 0, .02), e - A3(0, 0, .035)], [r * 1.5, r * .5], GOLD if j % 3 else GLOW, c[2], 6, glow=.7)
        for t in (.42, .74): q = P[1] * (1 - t) + P[2] * t + out * .005; m.box(q, (.19, .11, .030), BRON, c[1], frame=np.stack([x, out, A3(0, 0, 1)]), bevel=.5, wear=.9)

def arms(m, B):
    """Two porcelain arms of a doll with needles for fingers, and two arms of a sewing machine."""
    for n, s in SIDE.items():
        a, b, c, d = [np.array(B[k][q]) for k, q in ((f"arm_{n}", 1), (f"fore_{n}", 1), (f"needle_{n}", 1), (f"needle_{n}", 2))]; x = A3(0, 0, 1)
        f = loft(m, curve([a + (b - a) * .06, a * .55 + b * .45 + A3(s * .01, 0, .012), b - (b - a) * .05], 18), prof(((0, .058), (.35, .062), (1, .036)), 18), prof(((0, .058), (.35, .066), (1, .036)), 18), x, PORC, f"arm_{n}", 20, wear=.6); crack(m, f, [(.12, .4), (.5, 1.3), (.8, .7)], f"arm_{n}", .002, r=.004, stitch=.035, wide=.013)
        m.e(b, (.050,) * 3, BRON, f"fore_{n}", 18, wear=.9); m.ring(b, .052, .008, GOLD, f"fore_{n}", "x", 20)
        f = loft(m, curve([b + (c - b) * .07, b * .62 + c * .38 + A3(0, 0, .008), c - (c - b) * .05], 18), prof(((0, .036), (.32, .049), (1, .024)), 18), prof(((0, .036), (.32, .052), (1, .024)), 18), x, PORC, f"fore_{n}", 20, wear=.6); crack(m, f, [(.2, 2.4), (.55, 3.3), (.9, 2.7)], f"fore_{n}", .002, r=.004, stitch=.035, wide=.013)
        for t in (.06, .93): p, _ = f(t, 0); q = b * (1 - t) + c * t; m.ring(q, .042 if t < .5 else .030, .007, GOLD, f"fore_{n}", "y", 20)
        m.e(c, (.036,) * 3, BRON, f"needle_{n}", 14, wear=.9); u = unit(d - c); F = basis(u, (1, 0, 0)); m.box(c + u * .075, (.085, .045, .12), PORC, f"needle_{n}", frame=F, bevel=.6, wear=.6)
        for j in range(5):
            o = c + u * (.12 if j < 4 else .06) + F[0] * (-.036 + .024 * j if j < 4 else -s * .052) ; l = (.46, .53, .50, .42, .30)[j]; e = o + u * l + F[0] * ((j - 1.5) * .020 if j < 4 else -s * .10) - F[1] * .05; k1, k2 = o + (e - o) * .28 + F[1] * .022, o + (e - o) * .60 + F[1] * .026
            m.t([o, k1], [.0125, .010], PORC, f"needle_{n}", 9); m.e(k1, (.0135,) * 3, GOLD, f"needle_{n}", 9); m.t([k1, k2], [.010, .008], PORC, f"needle_{n}", 9); m.e(k2, (.011,) * 3, GOLD, f"needle_{n}", 9); m.t([k2, k2 * .6 + e * .4, e], [.008, .006, .0008], STEEL, f"needle_{n}", 8, wear=.9)
        cord(m, [a + A3(0, .08, .04), a * .5 + b * .5 + A3(s * .10, .07, -.03), b + A3(s * .05, .04, .02), b * .5 + c * .5 + A3(s * .05, .02, .05)], .009, [f"arm_{n}", f"fore_{n}"], k=16)
        # The arms above: rods, a cam, and one great needle each.
        a, b, c, d = [np.array(B[k][q]) for k, q in ((f"arm2_{n}", 1), (f"fore2_{n}", 1), (f"needle2_{n}", 1), (f"needle2_{n}", 2))]; g = [f"arm2_{n}", f"fore2_{n}", f"needle2_{n}"]
        loft(m, curve([a, a * .5 + b * .5 + A3(0, .03, .03), b], 16), prof(((0, .050), (.4, .036), (1, .030)), 16), prof(((0, .070), (.4, .050), (1, .034)), 16), (0, 1, 0), DARK, g[0], 14, sq=.7, wear=.9); u = unit(b - a)
        for q in (-1, 1): m.t([a + u * .12 + A3(0, .048 * q, .05), b - u * .10 + A3(0, .042 * q, .035)], .010, STEEL, g[0], 8, wear=.9)
        for t in (.15, .5, .85): m.ring(a * (1 - t) + b * t + A3(0, .03, .03) * S(PI * t), .058, .008, GOLD, g[0], "x", 18)
        for p, w, r in ((a, "chest", .075), (b, g[1], .062), (c, g[2], .050)): disc(m, [(0, -.045), (r * .7, -.045), (r, -.025), (r, .025), (r * .7, .045), (0, .045)], p, (0, 1, .15), BRON, w, 24, wear=.9); m.e(p - A3(0, .045, 0), (r * .38, .02, r * .38), GOLD, w, 12)
        loft(m, curve([b, b * .5 + c * .5 + A3(s * .015, 0, .02), c], 14), prof(((0, .028), (.5, .024), (1, .020)), 14), prof(((0, .046), (.5, .038), (1, .024)), 14), (s, 0, 0), DARK, g[1], 12, sq=.7, wear=.9); m.t([b + A3(0, 0, .055), c + A3(0, 0, .040)], .008, STEEL, g[1], 7, wear=.9); u = unit(d - c)
        m.t([c, c + u * .10, c + u * .13], [.030, .030, .022], BRON, g[2], 12, wear=.9); m.t([c + u * .11, c + u * .45, c + u * .72, d + u * .02], [.016, .0125, .009, .0008], STEEL, g[2], 9, wear=.9); x = basis(u)[0]; q = c + u * .70; m.t([q + u * .034 * C(k) + x * .013 * S(k) for k in np.linspace(0, W2, 15)], .005, GOLD, g[2], 6)

def leg(m, i, hip, k, j2, foot, d):
    a, b, c = f"a{i}", f"b{i}", f"c{i}"; side = A3(-d[1], d[0], 0); u, v, w = unit(k - hip), unit(j2 - k), unit(foot - j2); up = unit(np.cross(u, side)); up = up if up[2] > 0 else -up; out = unit(np.cross(v, side)); out = out if out.dot(d) > 0 else -out; big = i < 2
    ang = lambda P, X, D: (lambda T, x: math.atan2(np.cross(T, x).dot(D), x.dot(D)))(unit(P[-1] - P[0]), unit(X - unit(P[-1] - P[0]) * unit(P[-1] - P[0]).dot(X)))  # Angle of a direction in the section of a loft.
    # Hip and thigh: an arched beam, porcelain over it, a piston below.
    m.e(hip, (.150, .150, .150), IRON, a, 20, wear=.8); m.ring(hip + d * .02, .155, .016, GOLD, a, "z", 30)
    P = curve([hip + u * .05, hip + u * .45 + up * .055, hip + u * .95 + up * .035, k - u * .03], 26); loft(m, P, prof(((0, .060), (.3, .070), (1, .046)), 26), prof(((0, .085), (.35, .100), (1, .060)), 26), side, DARK, a, 16, sq=.8, wear=.9); U = ang(P, side, up)
    s = loft(m, P[3:23], prof(((0, .062), (.3, .082), (1, .052)), 20), prof(((0, .080), (.35, .118), (1, .062)), 20), side, PORC if i % 2 == (i // 2) % 2 else BRON, a, 20, U - 1.25, U + 1.25, .016, .012 * np.sin(np.linspace(0, PI, 20)) + .006, wear=.9)
    crack(m, s, [(.06, U - .5), (.40, U + .25), (.70, U - .2), (.96, U + .4)], a, stitch=.06); rivets(m, s, [(t, U + q) for t in (.05, .95) for q in (-1.05, 1.05)], a, .014, GOLD)
    m.t([hip + u * .16 - up * .115, hip + u * .62 - up * .105], .034, BRON, a, 12, wear=.9); m.t([hip + u * .60 - up * .105, k - u * .06 - up * .070], .017, STEEL, a, 10, wear=.9)
    for q in range(4 if not big else 5): t = .20 + .17 * q; p, n = s(t, U, 0); l = .16 + .07 * S(PI * t) + .06 * big; m.t([p - n * .01, p + n * l * .5 + u * .03, p + n * l + u * .10], [.019, .012, .0008], STEEL, a, 7, wear=.9)
    # Knee: a wheel with teeth between two plates, and a spur.
    F = basis(side, up)
    disc(m, [(0, -.055), (.105, -.055), (.118, -.030), (.118, .030), (.105, .055), (0, .055)], k, side, BRON, b, 30, wear=1.); [m.box(k + (F[0] * C(q) + F[1] * S(q)) * .122, (.030, .030, .050), BRON, b, frame=np.stack([F[0] * C(q) + F[1] * S(q), -F[0] * S(q) + F[1] * C(q), side]), bevel=.25, wear=1.) for q in np.linspace(0, W2, 13)[:-1]]
    for q in (-1, 1): disc(m, [(0, .0), (.050, .0), (.060, -.012), (.082, -.014), (.090, -.030)], k + side * q * .088, side * q, IRON, a, 22, wear=.9); bead(m, k + side * q * .088, side * q, .034, a, True)
    sp = unit(up * .9 + u * .45); m.t([k + sp * .08, k + sp * .22, k + sp * (.42 + .10 * big)], [.040, .022, .001], STEEL, b, 10, wear=.9); m.ring(k + sp * .13, .036, .008, GOLD, b, "z", 16)
    # Shin: two rails with the light between them, and a greave.
    for q in (-1, 1): Q = curve([k + side * q * .040 + v * .05, k + side * q * .062 + v * .40 + out * .020, k + side * q * .046 + v * 1.05 + out * .012, j2 + side * q * .024], 20); loft(m, Q, prof(((0, .020), (.3, .022), (1, .014)), 20), prof(((0, .050), (.3, .058), (1, .030)), 20), side, DARK, b, 10, sq=.75, wear=.9)
    m.t([k + v * .16 + out * .01, k + v * .75 + out * .018], .024, GLOW, b, 10, glow=.75); [m.t([k + v * t - side * .055 + out * .015, k + v * t + side * .055 + out * .015], .016, BRON, b, 8, wear=.9) for t in (.22, .36, .50, .64, .78, 1.02, 1.26)]
    P = curve([k + v * .12 + out * .045, k + v * .45 + out * .072, k + v * .90 + out * .052, k + v * 1.30 + out * .030], 22); G = ang(P, side, out); s = loft(m, P, prof(((0, .058), (.3, .088), (1, .034)), 22), prof(((0, .030), (.3, .050), (1, .024)), 22), side, BRON if i % 2 == (i // 2) % 2 else PORC, b, 18, G - 1.45, G + 1.45, .014, 0., wear=.9); crack(m, s, [(.05, G + .5), (.35, G - .3), (.62, G + .35), (.93, G - .2)], b, stitch=.055)
    q0, n0 = s(.02, G); m.t([q0 - v * .02, q0 + n0 * .06 - v * .10, q0 + n0 * .08 - v * .22], [.030, .018, .001], STEEL, b, 8, wear=.9)
    for q in (-1, 1): cord(m, [hip + side * .10 * q + up * .10, hip * .5 + k * .5 + side * .15 * q + up * .02, k + side * .15 * q + up * .02 - u * .05, k + v * .22 + side * .12 * q - out * .05, k + v * .55 + side * .05 * q - out * .05], .017, [a, b], k=22)
    # The needle: polished steel, with its eye and a thread left through it.
    m.e(j2, (.052,) * 3, BRON, c, 16, wear=.9); m.t([j2 + side * -.075, j2 + side * .075], .026, GOLD, c, 12); e = .11
    for q in (-1, 1): m.t(curve([j2 + w * .03, j2 + w * .10 + side * q * .034, j2 + w * .24 + side * q * .034, j2 + w * .31], 12), .024, STEEL, c, 10, wear=.9)
    m.t([j2 + w * .28, j2 + w * .42, j2 + w * .72, foot - w * .10, foot], [.036, .044, .034, .016, .0015], STEEL, c, 14, wear=1.); m.ring(j2 + w * .33, .046, .009, GOLD, c, "z", 18); m.ring(j2 + w * .62, .040, .006, GOLD, c, "z", 18)
    z = j2 + w * .17; cord(m, [z - out * .02 - side * .01, z + out * .10 + A3(0, 0, .02), z + out * .13 + A3(0, 0, -.18), z + out * .09 + side * .05 + A3(0, 0, -.36 - .05 * (i % 3))], .009, c, THREAD if i % 2 else CABLE, 6, 14, False)

# --- Loose pieces ------------------------------------------------------------------------------------
META = {}
def finish(m, ob):
    """The UV sets read by the hero materials: trims, emblem, then grime of the ground and tone of the plate."""
    me = ob.data; L = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", L); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); z = V.reshape(-1, 3)[:, 2]; tone = (m.W.argmax(1) * .377 + .2) % 1
    for n in ("Trim", "Emblem"): me.uv_layers.new(name=n)
    me.uv_layers.new(name="Info").data.foreach_set("uv", np.stack([np.clip(.7 * smooth(.9, .0, z), 0, 1), tone], 1)[L].astype(np.float32).ravel()); me.uv_layers[0].active = True; me.uv_layers[0].active_render = True
def small(name, build, view=False):
    m = Creature({"root": (None, (0, 0, 0), (0, 0, .2))}); build(m); m.occlude(6, .2) if name != "Sector" else None; o = m.build("SM_Matriarche_" + name); finish(m, o); export_static(o, f"{CR.EXP}SM_Matriarche_{name}.fbx"); META["SM_Matriarche_" + name] = dict(folder="/Game/Meshes/World", nanite=False, collision="none"); print(f"@@ {name} tris {o['tris']}", flush=True)
    if view: shot([o], name, (900, 450), ((-25, 25),), (.3 if name != "Peg" else 0, 0, .1 if name != "Peg" else .5), 1.4)
    bpy.data.objects.remove(o)
def cable(m):
    """One metre of twisted cable, along X."""
    for i in range(3): m.t([(x, C(x * W2 * 2 + i * W2 / 3) * .018, S(x * W2 * 2 + i * W2 / 3) * .018) for x in np.linspace(0, 1, 29)], .0175, CABLE, "root", 7)
    m.t([(x, C(x * W2 * 2 + 1) * .031, S(x * W2 * 2 + 1) * .031) for x in np.linspace(0, 1, 29)], .006, GOLD, "root", 5)
def peg(m):
    """A needle of a hand's width, planted in the ground."""
    m.t([(0, 0, -.45), (0, 0, .0), (0, 0, .55), (0, 0, .78)], [.002, .030, .040, .034], STEEL, "root", 14, wear=.9); [m.t(curve([(0, 0, .76), (0, q * .045, .84), (0, q * .045, 1.06), (0, 0, 1.15)], 12), .026, STEEL, "root", 10, wear=.9) for q in (-1, 1)]; m.ring((0, 0, .70), .046, .010, GOLD, "root", "z", 20); m.t([(C(a) * .042, S(a) * .042, .50 + .012 * a / W2) for a in np.linspace(0, W2 * 6, 80)], .008, CABLE, "root", 6); m.e((0, 0, 1.16), (.026,) * 3, GLOW, "root", 10, glow=.8)
def harpoon(m):
    """Point forward along X; the origin is where the cable is tied."""
    m.t([(-.10, 0, 0), (.25, 0, 0), (.42, 0, 0), (.62, 0, 0)], [.022, .026, .040, .001], STEEL, "root", 12, wear=.9); m.ring((-.10, 0, 0), .040, .010, GOLD, "root", "y", 18)
    for i in range(3): a = W2 * i / 3; q = A3(0, C(a), S(a)); m.t([A3(.40, 0, 0) + q * .03, A3(.30, 0, 0) + q * .09, A3(.14, 0, 0) + q * .15], [.018, .014, .001], STEEL, "root", 8, wear=.9)
    m.t([(x, C(x * 60) * .030, S(x * 60) * .030) for x in np.linspace(-.05, .22, 60)], .007, THREAD, "root", 5)
def sector(m):
    """A sixth of a disc for the light on the ground. The game mirrors Y, so it turns the other way here. V is bright along the seams."""
    R, A = np.linspace(.03, 1, 26), np.linspace(0, math.radians(60), 25); G = np.array([[(C(a) * r, -S(a) * r, 0) for r in R] for a in A]); v = G.reshape(-1, 3); e = np.minimum(A, A[-1] - A)[:, None] * R[None]; V = np.clip(.52 + .48 * np.exp(-e / .035), 0, .99); U = np.broadcast_to(R[None], V.shape); idx = np.arange(26 * 25).reshape(25, 26); F = np.stack([idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()], 1); m.raw(v, F, np.stack([U.ravel(), V.ravel()], 1), GLOW, "root", np.tile([1., 1, 1, 1], (len(v), 1)))

COLM = {}
def shot(ob, name, size, views, c, span):
    """A picture with fresh lights."""
    [bpy.data.objects.remove(o) for o in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA")]]; preview(ob, f"{OUT}{name}.png", size, views, c, span, COLM)
def colours():
    COLM.update({PORC: (.62, .57, .48, 0, .22), BRON: (.26, .155, .07, 1, .42), DARK: (.016, .017, .021, 0, .22), STEEL: (.42, .43, .46, 1, .25), GOLD: (.80, .50, .17, 1, .28), COPP: (.50, .20, .09, 1, .35), CABLE: (.022, .022, .026, 0, .5), CLOTH: (.34, .29, .21, 0, .95), EYE: (.75, .9, 1., 0, .1), GLOW: (.12, .4, 1., 0, .4), BLACK: (.004, .004, .005, 0, .6), THREAD: (.45, .36, .20, 0, .8), IRON: (.075, .072, .070, .8, .5)})
    for k in (EYE, GLOW):
        mt = bpy.data.materials.get(k) or bpy.data.materials.new(k); mt.use_nodes = True; b = next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); c = COLM[k]; b.inputs["Emission Color"].default_value = (*c[:3], 1); b.inputs["Emission Strength"].default_value = 3.; b.inputs["Base Color"].default_value = (*c[:3], 1)

if __name__ == "__main__":
    import time; a = sys.argv[sys.argv.index("--") + 1:]; t0 = time.time(); clear(); colours(); os.makedirs(TMP, exist_ok=True)
    if "--final" not in a: CR.EXP = TMP
    m, B, L = model(); print(f"@@ parts {time.time() - t0:.0f}s", flush=True)
    if "--fast" not in a: m.occlude(7, .4)
    ob = m.build("SK_Matriarche", 62); arm = make_armature(B); finish(m, ob); m.skin(ob, arm); V = np.concatenate(m.v); print(f"@@ body tris {ob['tris']} bones {len(B)} box {np.round(V.min(0), 2)} {np.round(V.max(0), 2)} {time.time() - t0:.0f}s", flush=True)
    if "--nomodel" not in a:
        export_skeletal(ob, arm, f"{CR.EXP}SK_Matriarche.fbx"); ob.hide_render = True
        for n, f in (("Cable", cable), ("Peg", peg), ("Harpoon", harpoon), ("Sector", sector)): small(n, f, "--view" in a and n != "Sector")
        ob.hide_render = False; json.dump(META, open(f"{CR.EXP}boss_Matriarche.json", "w"), indent=1)
    if "--view" in a: shot([ob], "body", (2000, 1100), ((-32, 8), (150, 14)), (0, .5, 1.9), 6.6)
    if "--close" in a:
        for i, (yaw, pit, c, sp) in enumerate(((-18, 4, (0, -1, H + 1.72), .75), (-28, 8, (0, -.8, H + 1.1), 2.2), (-90, 8, (0, 1.9, H + .4), 3.2), (35, 12, (1.4, -1.6, 1.5), 3.2))): shot([ob], f"close{i}", (1100, 900), ((yaw, pit),), c, sp)
    if "--noanim" in a: sys.exit()
    import boss_Matriarche_clips as CL; CL.run(ob, arm, B, L, a); print(f"@@ animated {time.time() - t0:.0f}s", flush=True)
