"""Aion, keeper of the hours: a lion headed god of basalt and old gold. Body on the skeleton of the mannequin; one wing and the snake have their own bones and are moved by the game.
Usage: boss_Aion.py body|wing|snake|weapon|key ... [--draft] [--export] [--no-look] [--head] [--close] [--hand] [--feet] [--belt] [--pose]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heroes import *
from heroes import crest
import arsenal
WORK = ROOT + "/Saved/Agents/Aion/work/"

# --- Signs of the zodiac, drawn in a square from -1 to 1. ---
def arc(cx, cz, r, a0, a1, n=14): t = np.linspace(a0, a1, n) * DEG; return [(cx + r * math.cos(x), cz + r * math.sin(x)) for x in t]
SIGNS = [
    [arc(-.42, .42, .42, 200, 0) + [(0, -.9)], arc(.42, .42, .42, -20, 180) + [(0, -.9)]],                                      # Ram
    [arc(0, -.35, .52, 0, 360, 26), arc(0, .72, .58, 195, 345)],                                                               # Bull
    [arc(0, 1.55, 1.0, 230, 310), arc(0, -1.55, 1.0, 50, 130), [(-.32, .60), (-.32, -.60)], [(.32, .60), (.32, -.60)]],          # Twins
    [arc(-.42, .22, .24, 0, 360, 18), arc(0, -.05, .72, 145, 25), arc(.42, -.22, .24, 0, 360, 18), arc(0, .05, .72, -35, -155)],  # Crab
    [arc(-.45, -.25, .26, 0, 360, 18), [(-.25, -.05), (-.45, .45)] + arc(-.02, .42, .42, 180, 0) + [(.36, -.10), (.22, -.55), (.42, -.80), (.70, -.62)]],  # Lion
    [[(-.8, .6), (-.62, .7), (-.55, -.6)], arc(-.32, .45, .22, 170, 0) + [(-.10, -.6)], arc(.12, .45, .22, 170, 0) + [(.34, -.55), (.62, -.85)], arc(.50, .10, .28, 130, -90) + [(.18, -.75)]],  # Virgin
    [[(-.8, -.62), (.8, -.62)], [(-.8, -.22), (-.32, -.22)] + arc(0, .20, .46, 232, -52) + [(.32, -.22), (.8, -.22)]],           # Scales
    [[(-.8, .6), (-.62, .7), (-.55, -.6)], arc(-.32, .45, .22, 170, 0) + [(-.10, -.6)], arc(.12, .45, .22, 170, 0) + [(.34, -.6), (.80, -.62)], [(.60, -.40), (.84, -.62), (.60, -.84)]],  # Scorpion
    [[(-.75, -.75), (.70, .70)], [(.10, .74), (.74, .74), (.74, .10)], [(-.55, .02), (.02, -.55)]],                             # Archer
    [[(-.75, .60), (-.45, .30), (-.40, -.45)], [(-.42, .20), (-.10, .62), (.12, .30), (.12, -.40), (-.10, -.80)], arc(.42, -.25, .28, 180, -180, 22)],  # Goat
    [[(-.8, .10), (-.42, .42), (-.10, .10), (.26, .42), (.52, .10), (.80, .36)], [(-.8, -.42), (-.42, -.10), (-.10, -.42), (.26, -.10), (.52, -.42), (.80, -.16)]],  # Water
    [arc(-1.25, 0, .85, -55, 55), arc(1.25, 0, .85, 125, 235), [(-.62, 0), (.62, 0)]]]                                          # Fishes
def strokes2(X, Z, lines):
    """Distance from points of a plane to broken lines."""
    d = np.full(X.shape, 9.)
    for ln in lines:
        for (ax, az), (bx, bz) in zip(ln, ln[1:]): ux, uz = bx - ax, bz - az; t = np.clip(((X - ax) * ux + (Z - az) * uz) / max(ux * ux + uz * uz, 1e-9), 0, 1); d = np.minimum(d, np.hypot(X - ax - t * ux, Z - az - t * uz))
    return d
def bump(x, w, p=2): return np.exp(-np.abs(x / w) ** p)

def lock(k, P, r, w, mat="Mane", N=(0, 0, 1), flat=.55, seed=0, tip="Trim", grooves=3):
    """Carved lock of the mane along a curve: flattened, grooved along its length, with a keen tip."""
    m = 24; P = curve(P, m); t = np.linspace(0, 1, m); T = unit(np.gradient(P, axis=0)); n = A(*N); B = unit(np.cross(T, n)); U = np.cross(B, T); rr = r * np.minimum(1, .55 + 2.2 * t) * np.clip((1 - t) / .62, 0, 1) ** .78 + .0004
    def S(u, v):
        a = np.asarray(u)[:, None] * 2 * PI; q = np.asarray(v); f = lambda K: np.stack([np.interp(q, t, K[:, c]) for c in range(3)], -1)[None]; R = np.interp(q, t, rr)[None]; c, s_ = np.cos(a), np.sin(a); g = 1 - .62 * np.abs(np.sin(c * PI * grooves * .5 + .5 * np.sin(q[None] * 5 + seed))) ** 3; return f(P) + f(B) * (c * R)[..., None] + f(U) * (s_ * R * flat * g)[..., None]
    k.sheet(S, mat, w, closed=True, edges="", roll=0, back=None, size=.0050, dents=0, sharp=70., grain=(.62, 1.8), relief=lambda u, v, e, G: (0 * v, np.clip(smooth(.40, 1., v) * .9, 0, 1)))

def lionmask(k, p, n, h, w, mat="Gold", X=None, tris=5200):
    at = deathmask(k, "aion_head", p, n, h, mat, w, front=.62, tris=tris, X=X); return at

def Body_():
    k = Kit("Aion"); T = k.torso_loft(chest=1.05, waist=.97); w = k.CW; j = k.b.j
    k.undersuit((["Stone"], lambda V: np.where((np.abs(V[:, 0]) > .440) | ((np.abs(V[:, 0]) > .36) & (V[:, 2] < 1.035)) | (V[:, 2] > 1.505), -1, 0)), .004, wrinkle=.0014); k.gloves("Stone", .085, voxel=.0036, seam=False); nk = Loft(np.stack([A(0, 0, 0, 0, 0), A(.004, .008, .012, .016, .018), A(1.462, 1.515, 1.565, 1.620, 1.680)], 1), F_, np.stack([A(.112, .084, .073, .074, .085), A(.112, .088, .076, .076, .085), *[A(.128, .092, .079, .080, .092)] * 2], 1), sq=.97, side=(1, 0, 0)); k.sheet(nk.patch(-PI, PI, 0, 1), "Stone", lambda V: (lambda a: {"spine_05": 1 - a, "neck_01": a})(smooth(1.50, 1.60, V[:, 2])), closed=True, edges="", roll=0, back=None, size=.008, tag="soft", relief=lambda u, v, e, G: (.0045 * bump(np.abs(u - .5) - .16 * (1 - .5 * v), .035), .2))
    # Cuirass in the shape of a hero's chest, as the statues of emperors wear it, split and sewn with gold.
    v = lambda z: k.zv(T, z); ang = lambda z: np.interp(z, [1.0, 1.24, 1.30, 1.36, 1.41, 1.45, 1.50], [94, 93, 82, 66, 55, 50, 46]) * DEG; bd = lambda s_, z0, z1: (lambda t: s_ * ang(z0 + (z1 - z0) * np.asarray(t)))
    def chest(u, vv, e, G):
        x, z = np.abs(G[..., 0]), G[..., 2]; q = ((x - .088) / .076) ** 2 + ((z - 1.372 + .10 * (x - .09)) / .058) ** 2; r = .021 * smooth(-.25, .95, 1.10 - q) * (1 - .45 * smooth(1.35, 1.43, z)); r += -.0040 * bump(x, .006) * smooth(1.09, 1.14, z) * smooth(1.42, 1.36, z)
        for zi, a, h in ((1.283, .95, .024), (1.228, 1., .025), (1.172, .9, .025)): r += .0088 * a * smooth(-.15, 1., 1.05 - np.abs((x - .036) / .037) ** 3 - np.abs((z - zi) / (h * 1.10)) ** 3)
        for i in range(4): zi = 1.302 - i * .034 - (x - .13) * .55; r += .0062 * bump(x - .137 - .006 * i, .030, 4) * bump(z - zi, .0125, 2.4)
        r += -.0062 * bump(z - 1.108 - .9 * np.clip(x - .05, 0, 1) ** 1.35, .010) * smooth(.025, .05, x) + .0070 * bump(z - 1.094 - .9 * np.clip(x - .05, 0, 1) ** 1.35, .012) * smooth(.02, .06, x); r += -.0070 * np.exp(-(x / .007) ** 2 - ((z - 1.135) / .010) ** 2); r += .0012 * fbm(G, .05, 4); return r, np.clip(r * 34 - .15, 0, .55)
    crack = [(.150, -.17, 1.392), (.118, -.21, 1.352), (.104, -.21, 1.318), (.070, -.20, 1.300), (.052, -.20, 1.262), (.012, -.19, 1.246), (-.012, -.19, 1.208)]; top = lambda u: v(1.468) - .050 * np.exp(-(np.abs(np.asarray(u) - .5) / .27) ** 2.4)
    crack = [T([math.atan2(x, 1.)], [v(z)], .02)[0, 0] * [0, 1, 0] + A(x, 0, z) for x, y, z in crack]; crack = [A(c[0], [p for p in T(np.linspace(-1.4, 1.4, 241), [v(c[2])], .018)[:, 0] if True][int(np.abs(T(np.linspace(-1.4, 1.4, 241), [v(c[2])], .018)[:, 0, 0] - c[0]).argmin())][1], c[2]) for c in crack]
    k.sheet(T.patch(bd(-1, 1.045, 1.468), bd(1, 1.045, 1.468), v(1.045), top, .010), "Gold", w, band=.013, trim="Trim", roll=.0034, size=.0030, relief=groove([crack], .0030, .0062, chest), dents=.0004, thick=.003, tag="cuirass"); k.gash(crack, .0046, "Gold", w, lip=.0008, deep=.0052, jag=.30, taper=.35, seed=4, core="Black"); k.suture(crack, .024, .0135, w=w, wire=.0016)
    def backr(u, vv, e, G): x, z = np.abs(G[..., 0]), G[..., 2]; r = -.0075 * bump(x, .010) + .0090 * np.clip(1.1 - ((x - .085) / .055) ** 2 - ((z - 1.37) / .085) ** 2, 0, 1) ** .6 + .0060 * bump(x - .034, .020) * smooth(1.34, 1.24, z) + .0050 * np.clip(1.1 - ((x - .115) / .05) ** 2 - ((z - 1.215) / .075) ** 2, 0, 1) ** .6 + .0012 * fbm(G, .05, 5); return r, np.clip(r * 34 - .1, 0, .5)
    k.sheet(T.patch(lambda t: PI - bd(1, 1.045, 1.485)(t) * 1.02, lambda t: PI + bd(1, 1.045, 1.485)(t) * 1.02, v(1.045), v(1.485), .009), "Gold", w, band=.013, trim="Trim", roll=.0030, size=.0052, thick=.003, relief=backr, dents=.0004)
    for e in (-1, 1):
        P = curve([(e * .132, .128, 1.468), (e * .126, .060, 1.518), (e * .122, -.010, 1.526), (e * .118, -.080, 1.488), (e * .110, -.138, 1.440)], 40); q = unit(P - [e * .10, 0, 1.36]); k.band(P, q, .044, .005, "Trim", w); k.stamp(PROP("stud"), P[[4, 12, 20, 28, 36]] + q[[4, 12, 20, 28, 36]] * .005, q[[4, 12, 20, 28, 36]], "Rivet", w, scale=.0068)
        for z in (1.12, 1.20): k.strap(T, v(z), (90 - 16) * DEG * e if e > 0 else -106 * DEG, 106 * DEG if e > 0 else -74 * DEG, .024, .0165, w=w, buckle=None)
    g = T(np.linspace(0, 2 * PI, 33)[:-1], np.linspace(0, .97, 14), .016); k.col.append((g.reshape(-1, 3), net_faces(32, 14, True).tolist(), .006))
    # Sockets of the four wings between the shoulders.
    for e in (-1, 1):
        for x, z, r in ((.074, 1.408, .040), (.070, 1.268, .034)): c = A(e * x, .158 if z > 1.35 else .134, z); k.turned([(r * 1.15, -.022), (r * 1.2, .000), (r * 1.05, .006), (r * .80, .008), (r * .74, .016), (r * .46, .020), (.0004, .022)], "Trim", c, (e * .25, 1, .1), w, .003)
    # Arms: rings cut like coils of the snake, long vambraces with feathers in relief.
    n0 = len(k.P); fe = lambda n, a, rows: (lambda u, vv, e, G: (lambda s_, q: (a * np.sqrt(np.clip(1 - ((s_ % 1) * 2 - 1) ** 2, 0, 1)) * smooth(0, .85, q) - a * .5 * bump((s_ % 1) - .5, .07), np.clip(q - .55, 0, .45)))(u * n + .5 * (np.floor(vv * rows) % 2), (vv * rows) % 1))
    for v0, v1 in ((.44, .55), (.60, .66)): k.plate(k.arm.patch(-PI, PI, v0, v1, .0075), ["upperarm_l"], "Gold", "Trim", .008, closed=True, size=.0045)
    k.plate(k.fore.patch(-PI, PI, .20, .84, .0095), ["lowerarm_l"], "Gold", "Trim", .011, closed=True, size=.0044, relief=fe(7, .0040, 5)); k.mirror(n0)
    # Shoulders: masks of the lion over two rows of lames.
    k.pauldron(1.02, mat="Gold", side="both", n=3, flutes=False)
    for e in (-1, 1): c = j["upperarm_l"] * [e, 1, 1]; lionmask(k, c + A(e * .108, -.012, .052), (e * .80, -.42, .42), .175, {"clavicle_" + "rl"[int(e > 0)]: .55, "upperarm_" + "rl"[int(e > 0)]: .45})
    # Greaves with a lion at the knee, laminated shoes ending in claws.
    n0 = len(k.P); ca = k.calf; gr = lambda u, vv, e, G: (.0090 * bump(u - .5, .055) * smooth(.02, .16, vv) + .0065 * bump(np.abs(u - .5) - .24, .10) * np.sin(np.clip(vv * 1.5, 0, 1) * PI) ** 2, .5 * bump(u - .5, .03)); k.sheet(ca.patch(-128 * DEG, 128 * DEG, .045, .955, .011), "Gold", k.rigid(["calf_l"]), band=.012, trim="Trim", roll=.0032, size=.0070, thick=.003, relief=gr, dents=.0005); [k.strap(ca, x, 122 * DEG, 238 * DEG, .020, .009, w=k.rigid(["calf_l"]), mat="Leather2") for x in (.24, .66)]
    kn = j["calf_l"]; lionmask(k, kn + A(.004, -.080, .012), (.06, -1, .10), .150, {"calf_l": .62, "thigh_l": .38}, tris=4200); k.plate(k.thigh.patch(-PI, PI, .80, .90, .006), ["thigh_l"], "Gold", "Trim", .008, closed=True, size=.005); k.mirror(n0); k.sabatons(mat="Gold", tall=.0); n0 = len(k.P)
    for i, x in enumerate((-.034, -.012, .012, .034)): b = j["ball_l"]; p = A(b[0] + x + .016, b[1] - .072 + abs(x) * .55, .030); k.tube(curve([p + A(0, .020, .006), p + A(x * .1, -.006, .010), p + A(x * .2, -.030, .000), p + A(x * .25, -.044, -.022)], 16), .0125 * np.linspace(1, .08, 16) ** .6, "Bone", "ball_l", 10)
    k.mirror(n0)
    # Skirt: dark pleated wool, a row of gilded strips, then the twelve carved plates of the year.
    hips = k.bvh([p for p in k.P if p["by"] in ("Body_", "cuirass", "legs", "undersuit")]); E = k.envelope(.000); G = k.drapery(E, 1.030, .45, off=.006, spread=.050, folds=30, amp=(.003, .024), nu=340, nv=40, seed=5, start=.2, vary=.25, tree=hips, gap=.010); k.cloth(G, "ClothA", k.skirtw(.97, .985, .74), closed=True, edges="V", hem=.008, band=.020, trim="Hem", wr=.0016, size=.0082)
    G = k.drapery(E, 1.025, .98, 128, 232, (9, 9), off=.004, spread=.115, folds=9, amp=(.002, .058), nu=260, nv=120, seed=9, start=.75, vary=.5, fine=.15); k.cloth(G, "ClothA", k.skirtw(.34, .97, .50), edges="uUV", hem=.008, band=.022, trim="Hem", wr=.0026, size=.0110, torn=rags(9, .16, 6))
    E2 = k.envelope(.010); at = lambda a, z, o: E2([a], [k.zv(E2, z)], o)[0, 0]
    for i in range(24):
        a = (i + .5) * 15 * DEG; H = .36; Wd = .040
        def S(u, q, a=a): u, q = np.asarray(u), np.asarray(q); C = np.array([at(a, max(1.010 - H * t, .63), .010 + .055 * t ** 1.3) for t in q]); C[:, 2] = 1.010 - H * q; n = unit(np.array([at(a, .9, .1) - at(a, .9, 0)]) * [1, 1, 0])[0]; t_ = np.cross(UP, n); end = np.clip(1 - np.clip(q - .90, 0, 1) / .102, 0, 1) ** .5; return C[None] + t_ * ((u[:, None] - .5) * Wd * end[None])[..., None] + n * (.004 * (1 - (2 * u[:, None] - 1) ** 2))[..., None]
        k.sheet(S, "Leather2", mean_w(k.skirtw(.80, .98, .60)), edges="uUV", band=.006, trim="Trim", roll=.0016, size=.0110, thick=.003, back="lip", probe=14, dents=0)
    for i in range(12): plate(k, i, at)
    th = np.linspace(0, 2 * PI, 121); P = np.array([at(x, 1.030, .024) for x in th]); P[:, 2] = 1.022; k.sheet(lambda u, v: (lambda I, O, q: I * (1 - q) + O * q + UP * (.012 * np.sin(q * PI))[..., :1])(T(np.asarray(u) * 2 * PI, [k.zv(T, 1.064)], .008), np.stack([np.interp(np.asarray(u) * 2 * PI, th, P[:, c]) for c in range(3)], -1)[:, None] + UP * .026, np.asarray(v)[None, :, None]), "Leather2", k.CW, closed=True, edges="", roll=0, back=None, size=.012, relief=lambda u, v, e, G: (.003 * np.abs(np.sin(u * 60 * PI)), .2)); N = np.array([at(x, 1.030, .1) - at(x, 1.030, 0) for x in th]) * [1, 1, 0]; k.band(P, unit(N), .056, .0070, "Trim", "pelvis", closed=True); N = unit(N); k.stamp(PROP("stud"), P[::5] + N[::5] * .0068, N[::5], "Rivet", "pelvis", scale=.0072); f = P[P[:, 1].argmin()]; lionmask(k, f + A(0, -.012, .034), (0, -1, 0), .150, "pelvis", tris=5200)
    head(k); return k

def mean_w(f): return lambda V: np.repeat(np.asarray(f(V), float).mean(0)[None], len(V), 0)
def plate(k, i, at):
    """One plate of the year: a sign in a ring, a rayed field and its stars. The plates hang from the belt and overlap like tiles."""
    a = (i * 30 + 15) * DEG; H, Wd = .335, .130; rng = np.random.default_rng(i + 3); lift = .008 + .007 * (i % 2); n = unit((at(a, .9, .1) - at(a, .9, 0)) * [1, 1, 0]); t_ = np.cross(UP, n)
    def S(u, q):
        u, q = np.asarray(u)[:, None], np.asarray(q)[None]; x = (u - .5) * Wd * (1 + .16 * q) * np.clip(1 - np.clip(q - .84, 0, 1) / .164, 0, 1) ** .42; z = 1.034 - H * q; c = np.array([at(a, 1.034 - H * t, lift + .052 * t ** 1.3) for t in q[0]])[None]; c = c + 0 * x[..., None]; c[..., 2] = z; return c + t_ * x[..., None] + n * (.0075 - .011 * (np.abs(2 * u - 1)) ** 2 + 0 * q)[..., None]
    def carve(u, q, e, G):
        x = (u - .5) * Wd * 1.08; z = .5 * H - q * H; R = np.hypot(x, z - .030); g = strokes2(x / .031, (z - .030) / .031, SIGNS[i]) * .031; r = .0042 * smooth(.0062, .0030, g) + .0034 * bump(R - .050, .0035, 4) + .0016 * bump(R - .0425, .0014, 2); th = np.arctan2(x, z - .030); r += .0024 * smooth(.056, .062, R) * smooth(.118, .10, R) * (np.abs(np.sin(th * 12)) ** .6 - .4) * smooth(-.075, -.045, z)
        for s_ in range(5): sx, sz = rng0[s_]; r += .0040 * np.exp(-(np.hypot(x - sx, z - sz) / .0042) ** 2)
        r += .0022 * bump(z - .100, .0022, 4) + .0022 * bump(z + .070, .0022, 4); return r + .0010 * fbm(G, .03, i), np.clip(r * 190 - .10, 0, .8)
    rng0 = np.stack([np.linspace(-.040, .040, 5) + rng.uniform(-.006, .006, 5), np.array([-.090, -.108, -.092, -.116, -.094]) + rng.uniform(-.006, .006, 5)], 1)
    k.sheet(S, "Carved", mean_w(k.skirtw(.66, .98, .56)), edges="uUV", band=.0095, trim="Trim", roll=.0030, size=.0026, thick=.006, back="lip", probe=14, relief=carve, dents=.0004, sharp=50.)
    P, N = k.pick([.14, .86], [.17, .17]); k.stamp(PROP("stud"), P, N, "Rivet", mean_w(k.skirtw(.66, .98, .56)), scale=.0062)

def inside(V, F, c, fn, box):
    """Faces of the box that look at another part of the head close by: palate, tongue and cheeks. The edge is then smoothed."""
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromPolygons(V.tolist(), F.tolist()); m = box.copy()
    for i in np.nonzero(box)[0]: h = t.ray_cast((c[i] + fn[i] * .002).tolist(), fn[i].tolist(), .125); m[i] = h[0] is not None
    for _ in range(14): q = np.zeros(len(V)); n = np.zeros(len(V)); np.add.at(q, F.ravel(), np.repeat(m, 3).astype(float)); np.add.at(n, F.ravel(), 1.); m = ((q / np.maximum(n, 1))[F].mean(1) > .5) & box
    return m
def head(k):
    """Scanned head of the lion, brows lowered over burning eyes, inside a carved mane that spreads like the rays of a sun."""
    top = 1.892; V, F = scan("aion_head"); V = V.copy(); V[:, 1] += .010
    for e in (-1, 1): c = A(e * .058, -.118, -.040); g = np.exp(-(((V - c) / [.036, .040, .017]) ** 2).sum(1)); V += g[:, None] * A(-e * .004, -.010, -.0125)
    V[:, 2] += top; ctr = V.mean(0); F = F[:, ::-1] if (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * (V[F].mean(1) - ctr)).sum() < 0 else F; fn = unit(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])); c = V[F].mean(1); ax = np.abs(fn).argmax(1); la = np.repeat(ax, 3); L = F.ravel(); U = np.stack([np.where(la == 0, V[L, 1], V[L, 0]), np.where(la == 2, V[L, 1], V[L, 2])], 1)
    z = c[:, 2] - top; box = (z < -.150) & (z > -.285) & (np.abs(c[:, 0]) < .066) & (c[:, 1] > -.185) & (c[:, 1] < .01); mouth = inside(V, F, c, fn, box); m = np.array([k.slot("Gold"), k.slot("Maw")])[mouth.astype(int)]
    k.add(V, L, np.full(len(F), 3), U, m, "head", weark=1.5, sharp=70., tag="face"); part = k.P[-1]
    for e, x, zz in ((-1, -.0586, -.0656), (1, .0618, -.0671)):  # Eyes: coals under the brows.
        y = -.108 - (.0045 if e > 0 else 0); q = A(x, y + .006, top + zz - .001); f = frame((e * .28, -1, -.05)); G = lambda u, v, q=q, f=f: (lambda a, b: q + (np.cos(a) * np.sin(b) * .0150)[..., None] * f[0] + (np.sin(a) * np.sin(b) * .0095)[..., None] * f[1] + (np.cos(b) * .0072 + 0 * a)[..., None] * f[2])(np.asarray(u)[:, None] * 2 * PI, np.asarray(v)[None] * PI * .5 + 1e-3); k.sheet(G, "Glow", "head", closed=True, edges="", roll=0, back=None, size=.0024, dents=0, glow=1., out=q - f[2] * .05)
    k.sheet(lambda u, v: A(0, -.040, top - .205) + (np.asarray(v)[None] * .034 * np.cos(np.asarray(u)[:, None] * 2 * PI))[..., None] * A(1, 0, 0) + (np.asarray(v)[None] * .030 * np.sin(np.asarray(u)[:, None] * 2 * PI))[..., None] * A(0, .25, 1), "Glow", "head", closed=True, edges="", roll=0, back=None, size=.006, dents=0, glow=.55, out=(0, .2, top - .2))
    k.fires.append((A(0, -.10, top - .200), .05, .55))
    sew(k, part, [(-.030, top - .012), (-.040, top - .034), (-.034, top - .058), (-.046, top - .086), (-.040, top - .112), (-.052, top - .138)], "head", .0034, .024, .0115)
    # Mane: five crowns of locks. The angle goes around the face, 0 on top; beard locks hang lower and shorter.
    rng = np.random.default_rng(12); c0 = A(0, .030, top - .140)
    for tier, (n, rx, rz, y, out, back, ln, r) in enumerate(((26, .118, .126, -.020, .85, .45, .105, .0165), (28, .134, .142, .012, 1.0, .42, .150, .0200), (28, .136, .146, .046, 1.0, .70, .185, .0220), (24, .122, .134, .080, .85, 1.0, .200, .0235), (18, .086, .100, .108, .50, 1.2, .205, .0240), (11, .050, .060, .124, .40, 1.2, .190, .0260), (4, .018, .022, .130, .30, 1.2, .170, .0270))):
        for i in range(n):
            a = (i + .5 * (tier % 2) + rng.uniform(-.18, .18)) / n * 2 * PI; low = smooth(.2, -.8, math.cos(a)); d = A(math.sin(a), 0, math.cos(a)); p = c0 + A(d[0] * rx, y - c0[1] + .010, d[2] * rz)
            if tier == 0 and abs(a - PI) < .62: continue
            if tier < 2 and .95 < min(a, 2 * PI - a) < 1.30: ln_ = ln * .80
            else: ln_ = ln
            ln_ = ln_ * rng.uniform(.86, 1.16) * (1 - .10 * low); o = unit(d * out + A(0, 1, 0) * back * (1 - .5 * low) - UP * (.10 + .55 * low * abs(d[0]))); side = np.cross(A(0, -1, 0), d) * rng.choice([-1, 1]) * rng.uniform(.25, .60); droop = -UP * .28 * abs(d[0]) - A(0, 1, 0) * .10
            lock(k, [p - o * .014, p + o * ln_ * .30 + side * ln_ * .18, p + o * ln_ * .66 - side * ln_ * .14 + droop * ln_ * .30, p + o * ln_ + side * ln_ * .20 + droop * ln_ * .85], r * rng.uniform(.88, 1.12), "head", N=unit(-A(0, 1, 0) * 1.0 + d * .55), seed=i + tier * 40)
    k.sheet(lambda u, v: c0 + A(0, .040, .0) + (lambda a, b: np.stack(np.broadcast_arrays(np.cos(a) * np.sin(b) * .132, np.cos(b) * .098 + 0 * a, np.sin(a) * np.sin(b) * .142), -1))(np.asarray(u)[:, None] * 2 * PI, np.asarray(v)[None] * PI * .72 + 1e-3), "Mane", "head", closed=True, edges="", roll=0, back=None, size=.010)

def big(k):
    """Where the triangles go, by material and maker."""
    d = {}
    for p in k.P: n = (k.mats[np.asarray(p["M"])[0]].split("_")[-1], p["by"]); d[n] = d.get(n, 0) + int((p["T"] - 2).sum())
    print("@@ big", ", ".join(f"{a}/{b} {n // 1000}k" for (a, b), n in sorted(d.items(), key=lambda x: -x[1])[:24])); print("@@ parts", " ".join(f"{i}:{p['by']}:{int((p['T'] - 2).sum()) // 100 / 10}" for i, p in enumerate(k.P) if (p["T"] - 2).sum() > 4000))
def thin(k, rates):
    """Collapses the edges that carry no detail; small pieces and the carved plates keep more."""
    for p in k.P:
        n = int((np.asarray(p["T"]) - 2).sum()); rate = rates.get(p["by"], 1.); goal = n if n < 1600 and p["by"] == "Body_" else n * .44 if any(k.mats[m].endswith("Carved") for m in np.unique(p["M"])) else n * .85 if 3500 < n < 4500 and p["by"] == "Body_" else n * rate
        if n < 400 or goal > n * .95: continue
        V, inv = np.unique(np.round(p["V"], 6), axis=0, return_inverse=True); inv = inv.ravel(); me = bpy.data.meshes.new("t"); fill(me, V, inv[p["L"]], p["T"])
        for q in ("U", "U1", "U2"): me.uv_layers.new(name=q).data.foreach_set("uv", np.asarray(p[q], np.float32).ravel())
        [me.materials.append(None) for _ in k.mats]; me.polygons.foreach_set("material_index", np.asarray(p["M"], np.int32)); ob = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(ob); d = ob.modifiers.new("d", "DECIMATE"); d.ratio = goal / n; m = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); W, L, T, U, M = arrays(m)
        for q in ("U", "U1", "U2"): u = np.empty(len(L) * 2, np.float32); m.uv_layers[q].data.foreach_get("uv", u); p[q] = u.reshape(-1, 2).astype(float)
        kd = KDTree(len(p["V"])); [kd.insert(v, i) for i, v in enumerate(p["V"])]; kd.balance(); i = np.array([kd.find(v)[1] for v in W]); p.update(V=W, L=L, T=T, M=M, W=p["W"][i], a=[x[i] for x in p["a"]], nv=None, occ=None); bpy.data.objects.remove(ob); [bpy.data.meshes.remove(x) for x in (me, m)]
# --- Pieces with their own bones ---
class Bones:
    """Stands in for the mannequin: names, joints and an armature."""
    def __init__(s, bones): s.gn = list(bones); s.arm = make_armature(bones); s.j = {n: A(*h) for n, (_, h, _) in bones.items()}
class Part(Kit):
    def __init__(s, name, bones): clear(); Hero.__init__(s, Bones(bones), name); s.q = 1.; s.mud = 0.
    def slot(s, m): return Hero.slot(s, m if "_" in m else "Aion_" + m)

W_JOINT = dict(root=(0, 0, 0), arm=(0, 0, 0), fore=(.30, 0, .13), hand=(.66, 0, .16)); W_END = (.90, 0, .09)
def wing_feathers():
    """Base, direction in degrees (0 outwards, -90 down), length, width and owner bone of every long feather."""
    o = []
    for i in range(9): t = i / 8; b = lerp(A(.90, 0, .085), A(.665, 0, .125), t); o.append((f"p{i}", "hand", b, lerp(4, -66, t ** .92), lerp(.86, .78, abs(t - .25) * 1.3), .105))
    for i in range(10): t = i / 9; b = lerp(A(.640, 0, .120), A(.300, 0, .090), t); o.append((f"s{i}", "fore", b, lerp(-72, -96, t), lerp(.74, .54, t), .098))
    for i in range(4): t = i / 3; b = lerp(A(.270, 0, .080), A(.075, 0, .010), t); o.append((f"t{i}", "arm", b, lerp(-97, -108, t), lerp(.50, .34, t), .088))
    return o
def feather(k, b, ang, L, wd, w, y, mat="Vane", seed=1, bend=.10, tip="Trim", size=.0215, shaft=True, lift=0., curl=.0, face_=-1, cheap=False):
    """Carved feather: curved vane with barbs, a few splits, a gilded rim and a strong shaft. Front towards -Y."""
    rng = np.random.default_rng(seed); d = A(math.cos(ang * DEG), 0, math.sin(ang * DEG)); s_ = A(-d[2], 0, d[0]); sp = rng.uniform(.35, .92, 3); sd = rng.choice([-1, 1], 3)
    ax = lambda q: b + d * (q * L)[..., None] - s_ * (bend * L * q ** 2)[..., None] + A(0, 1, 0) * (y + lift * q + curl * q ** 2)[..., None]
    def S(u, q): u, q = np.asarray(u)[:, None] * 2 - 1, np.asarray(q)[None]; h = wd / 2 * np.clip(.42 + 1.4 * q, 0, 1) * np.clip((1.004 - q) / .20, 0, 1) ** .50; x = u * h * (1 + .16 * np.sign(u)); P = ax(q + 0 * u); return P + s_ * x[..., None] + A(0, 1, 0) * (face_ * .010 * wd / .1 * (1 - np.abs(u) ** 1.6))[..., None]
    def barb(u, q, e, G):
        x = np.abs(2 * u - 1); f = np.sin((q * L / .0125 + x * 1.9) * PI); r = .0011 * np.abs(f) * smooth(.05, .16, x) - .0008
        for a, c in zip(sp, sd): r = r - .0030 * bump(q + x * .035 - a, .0052) * (np.sign(2 * u - 1) == c) * smooth(.25, .5, x)
        return r, np.clip(.10 + .8 * smooth(.72, 1., q) + .25 * (x > .88), 0, 1)
    k.sheet(S, mat, w, edges="uUV", band=min(.0065, wd * .09) if not cheap else .0045, trim=tip, roll=.0016 if not cheap else 0, size=size, thick=.0040, back=None if cheap else "full", relief=None if cheap else barb, wearb=.35 if cheap else 0., dents=0, probe=16, grain=(1., 2.6), out=b - A(0, face_, 0))
    if shaft: t = np.linspace(-.02, .95, 14 if not cheap else 7); P = ax(t) + A(0, 1, 0) * (face_ * .0105 * wd / .1); k.tube(P, .0050 * wd / .1 * np.linspace(1, .25, len(t)), tip, w, 5 if not cheap else 4, caps=False)
def Wing():
    long_ = wing_feathers(); up = A(0, 0, 1); bones = dict(root=(None, (0, 0, 0), (0, .05, 0)), arm=("root", W_JOINT["arm"], W_JOINT["fore"]), fore=("arm", W_JOINT["fore"], W_JOINT["hand"]), hand=("fore", W_JOINT["hand"], W_END))
    for n, o, b, a, L, wd in long_: bones[n] = (o, tuple(b), tuple(b + A(math.cos(a * DEG), 0, math.sin(a * DEG)) * .12))
    k = Part("Aion_Wing", bones)
    for i, (n, o, b, a, L, wd) in enumerate(long_): feather(k, b, a, L, wd, n, .0045 * (i % 3) + .0016 * i * .3, seed=i + 1, bend=.13 if n[0] == "p" else .07, curl=.05)
    # Shorter rows over them, on both faces of the wing; they follow half of the turn of the long feather below.
    B = np.array([b for _, _, b, *_ in long_]); D = np.array([a for _, _, _, a, *_ in long_]); LN = np.array([l for *_, l, _ in long_]); idx = np.arange(len(long_)); at = lambda K, x: np.interp(x, idx, K) if K.ndim == 1 else np.stack([np.interp(x, idx, K[:, c]) for c in range(3)], -1)
    for face_ in (-1, 1):
        for row, (cnt, ln, wd, keep, y, up_) in enumerate(((23, .40, .082, .55, .016, .012), (25, .25, .070, .30, .027, .030), (27, .155, .058, .12, .038, .050))):
            for i in range(cnt):
                x = i / (cnt - 1) * (len(long_) - 1); q = min(int(round(x)), len(long_) - 1); n, o = long_[q][0], long_[q][1]; b = at(B, x) + up * up_ * (1 - .4 * x / 22); feather(k, b, float(at(D, x)) + 2 * (row % 2), ln * at(LN, x) / .74, wd, {n: keep, o: 1 - keep}, face_ * (y + .0025 * (i % 2)), mat="Vane" if row < 2 else "Gold", seed=100 * row + i, bend=.06, size=.0170, shaft=row < 2, lift=-face_ * .006, face_=face_, cheap=True)
    # Limb: a muscled arm of gilded bronze under scale feathers, with a ringed wrist.
    C = curve([(-.01, 0, -.03), (.08, 0, .030), (.20, 0, .100), W_JOINT["fore"], (.42, 0, .160), (.55, 0, .180), W_JOINT["hand"], (.78, 0, .140), W_END], 60); t = np.linspace(0, 1, 60); R = np.interp(t, [0, .12, .33, .42, .72, .80, 1], [.046, .062, .054, .040, .040, .034, .012]); L = Loft(C, A(0, -1, 0), np.stack([R * .80, R * .80, R, R], 1), side=np.tile(A(0, 0, 1), (60, 1)))
    lw = lambda V: (lambda a, h: {"arm": 1 - a, "fore": a * (1 - h), "hand": a * h})(smooth(.24, .36, V[:, 0]), smooth(.60, .72, V[:, 0]))
    def scale_(u, v, e, G): rr = v * 46; c = u * 13 + .5 * (np.floor(rr) % 2); q = rr % 1; x = (c % 1) * 2 - 1; h = np.clip(q * 1.15 - .45 * np.abs(x) ** 2, 0, 1); return .0058 * h * smooth(1.0, .93, q), np.clip(h * 1.1 - .25, 0, .85)
    k.sheet(L.patch(-PI, PI, 0, 1), "Gold", lw, closed=True, edges="", roll=0, size=.0078, back=None, relief=scale_, dents=0, sharp=45.)
    for x, r in ((.055, .068), (.300, .056), (.655, .046)): i = int(np.abs(C[:, 0] - x).argmin()); T = unit(C[i + 1] - C[i - 1]); k.turned([(r * .7, -.020), (r * 1.05, -.016), (r * 1.18, -.008), (r * 1.08, 0), (r * 1.18, .008), (r * 1.05, .016), (r * .7, .020)], "Trim", C[i], T, lw, .003, sq=.84, X=(0, 0, 1))
    return k

SN = 48; SL = 4.40  # Bones and length of the snake, without its head.
def Snake():
    z = np.linspace(0, SL, SN); bones = dict(root=(None, (0, 0, -.1), (0, 0, -.05)), **{f"b{i:02d}": ("root", (0, 0, z[i]), (0, 0, z[i] + .06)) for i in range(SN)}, head=("root", (0, 0, SL), (0, 0, SL + .1)), jaw=("root", (0, -.012, SL + .020), (0, -.012, SL + .12))); k = Part("Aion_Snake", bones); g = k.gn.index
    def w(V):
        x = np.clip(V[:, 2] / SL * (SN - 1), 0, SN - 1); i = np.minimum(x.astype(int), SN - 2); f = x - i; W = np.zeros((len(V), len(k.gn))); r = np.arange(len(V)); W[r, i + g("b00")] = 1 - f; W[r, i + 1 + g("b00")] += f; h = smooth(SL - .02, SL + .02, V[:, 2]); W *= (1 - h)[:, None]; W[:, g("head")] = h; return W
    rad = lambda t: np.interp(t, [0, .02, .10, .30, .60, .82, .93, 1.], [.003, .008, .022, .043, .052, .046, .036, .034]); C = lambda t: np.stack([0 * t, 0 * t, t * SL], -1); per = 8; rows = 92
    def dorsal(u, v): a = (np.asarray(u)[:, None] * 2 - 1) * 132 * DEG; q = np.asarray(v)[None]; r = rad(q); keel = 1 + .10 * bump(a, .35); return C(q + 0 * a) + np.stack(np.broadcast_arrays(np.sin(a) * r * 1.06, np.cos(a) * r * keel, 0 * a * q), -1)
    def scales_(u, v, e, G):
        c = u * per; q = v * rows; a_, b_ = c * .5 + q * .5, c * .5 - q * .5; x, y = a_ % 1 - .5, b_ % 1 - .5; h = 1 - np.clip(np.maximum(np.abs(x), np.abs(y)) * 2, 0, 1) ** 3; r = rad(v); saddle = np.cos(v * 2 * PI * 26) * .5 + .5; pat = smooth(.16, .10, np.abs(np.abs(u - .5) - .26 * saddle)) + smooth(.12, .06, np.abs(u - .5) + .10 * (1 - saddle)); return h * r * .12, np.clip(pat * (.55 + .45 * h), 0, 1)
    k.sheet(dorsal, "Scale", w, edges="", roll=0, back=None, size=.0052, relief=scales_, dents=0, sharp=60., grain=(1., 1.45), probe=60, out=None, respace=False)
    def belly(u, v): a = PI + (np.asarray(u)[:, None] * 2 - 1) * 54 * DEG; q = np.asarray(v)[None]; r = rad(q) * .97; return C(q + 0 * a) + np.stack(np.broadcast_arrays(np.sin(a) * r * 1.04, np.cos(a) * r * .92, 0 * a * q), -1)
    k.sheet(belly, "Gold", w, edges="", roll=0, back=None, size=.0090, relief=lambda u, v, e, G: rad(v) * .10 * ((v * 175) % 1) ** 1.6, dents=0, sharp=45., grain=(1.3, .62), probe=60, respace=False)
    # Head: broad viper skull, brow ridges, open jaw with fangs, a crest of three gold leaves.
    zz = lambda *x: SL + A(*x); H = Loft(np.stack([A(0, 0, 0, 0, 0, 0, 0, 0), A(0, .002, .006, .008, .007, .003, -.003, -.007), zz(-.03, .015, .050, .085, .125, .165, .198, .214)], 1), (0, 1, 0), np.stack([A(.033, .038, .046, .047, .040, .029, .019, .005), A(.031, .026, .018, .015, .013, .011, .008, .003), *[A(.036, .050, .069, .072, .058, .043, .029, .008)] * 2], 1), sq=.90, side=(1, 0, 0))
    def skull(u, v, e, G): x = np.abs(G[..., 0]); s_ = u * 24 + .5 * (np.floor(v * 24) % 2); h = 1 - np.abs((s_ % 1) - .5) * 2; r = .0013 * np.clip(h * 2, 0, 1) * (((v * 24) % 1) ** .7) + .0070 * bump(x - .040, .010) * bump(G[..., 2] - SL - .105, .040, 4) * (G[..., 1] > .02) - .0050 * np.exp(-((x - .016) / .005) ** 2 - ((G[..., 2] - SL - .190) / .007) ** 2) * (G[..., 1] > 0); return r, np.clip(bump(x - .040, .008) * .9 + bump(x, .006) * .8, 0, 1) * (G[..., 1] > .012)
    k.sheet(H.patch(-PI, PI, 0, 1), "Scale", "head", closed=True, edges="", roll=0, back=None, size=.0032, relief=skull, dents=0, sharp=50.)
    J = Loft(np.stack([A(0, 0, 0, 0, 0), A(-.014, -.020, -.026, -.030, -.032), zz(.005, .050, .100, .150, .188)], 1), (0, -1, 0), np.stack([A(.022, .021, .017, .013, .004), A(.010, .006, .004, .004, .002), *[A(.046, .060, .049, .034, .008)] * 2], 1), sq=.9, side=(-1, 0, 0)); k.sheet(J.patch(-PI, PI, 0, 1), "Scale", "jaw", closed=True, edges="", roll=0, back=None, size=.0045, relief=lambda u, v, e, G: (.0012 * np.abs(np.sin(u * 60)) * np.abs(np.sin(v * 50)), .5 * bump(np.abs(u - .5) - .24, .03)), dents=0)
    k.sheet(lambda u, v: np.stack(np.broadcast_arrays((np.asarray(u)[:, None] - .5) * .078 * (1 - .55 * np.asarray(v)[None]), -.0115 + 0 * np.asarray(u)[:, None], SL + .012 + .150 * np.asarray(v)[None]), -1), "Maw", "head", edges="", roll=0, back="full", size=.012, dents=0)
    for e in (-1, 1):
        k.tube(curve([(e * .026, -.004, SL + .172), (e * .027, -.022, SL + .176), (e * .026, -.040, SL + .168), (e * .025, -.052, SL + .154)], 14), .0062 * np.linspace(1, .06, 14) ** .7, "Bone", "head", 8); k.tube(curve([(e * .020, -.028, SL + .165), (e * .021, -.014, SL + .170), (e * .021, -.004, SL + .168)], 8), .0036 * np.linspace(1, .1, 8), "Bone", "jaw", 7)
        c = A(e * .054, .020, SL + .120); f = frame((e, .28, .18)); k.sheet(lambda u, v, c=c, f=f: (lambda a, b: c + (np.cos(a) * np.sin(b) * .0145)[..., None] * f[0] + (np.sin(a) * np.sin(b) * .0125)[..., None] * f[1] + (np.cos(b) * .0100 + 0 * a)[..., None] * f[2])(np.asarray(u)[:, None] * 2 * PI, np.asarray(v)[None] * PI * .6 + 1e-3), "Glow", "head", closed=True, edges="", roll=0, back=None, size=.0024, dents=0, glow=1., out=c - f[2] * .05)
        k.tube(curve([(e * .052, .030, SL + .075), (e * .054, .038, SL + .105), (e * .048, .036, SL + .140), (e * .034, .026, SL + .168)], 16), .0060 * np.sin(np.linspace(.12, 1, 16) * PI) ** .5 + .0008, "Trim", "head", 8)
    for x, L_ in ((-.020, .070), (0, .100), (.020, .070)): leaf(k, A(x, .046, SL + .060), A(x * 6, .16, -1), A(0, 1, .16), L_, .024, "Trim", "head")
    k.turned([(.034, -.020), (.043, -.014), (.046, -.004), (.041, .002), (.046, .008), (.043, .018), (.034, .024)], "Trim", A(0, .002, SL - .012), A(0, 0, 1), "head", .003); k.tube(curve([(0, -.016, SL + .06), (0, -.020, SL + .15), (0, -.030, SL + .21), (0, -.026, SL + .25)], 16), .0042 * np.linspace(1, .5, 16), "Maw", "jaw", 7)
    for e in (-1, 1): k.tube(curve([(0, -.026, SL + .247), (e * .008, -.028, SL + .270), (e * .020, -.036, SL + .292)], 8), .0024 * np.linspace(1, .1, 8), "Maw", "jaw", 6)
    return k

# --- Arms ---
def Weapon():
    """Sceptre: shaft of basalt wound by a gold band, crowned with a pine cone whose scales open on amber."""
    k = arsenal.Gear("Aion"); z0, z1 = -.66, .72; t = np.linspace(0, 1, 90); k.sheet(lambda u, v: (lambda a, q: np.stack(np.broadcast_arrays(np.cos(a) * (.0165 + .0012 * np.cos(a * 8)), np.sin(a) * (.0165 + .0012 * np.cos(a * 8)), z0 + (z1 - z0) * q), -1))(np.asarray(u)[:, None] * 2 * PI, np.asarray(v)[None]), "Stone", "root", closed=True, edges="", roll=0, back=None, size=.0055, dents=.0004, grain=(.7, 8))
    a = np.linspace(0, 7 * 2 * PI, 260); h = np.linspace(.16, z1 - .02, 260); k.tube(np.stack([np.cos(a) * .0195, np.sin(a) * .0195, h], 1), .0046, "Trim", "root", 8, flat=.7); k.grip(-.10, .10, .0182, mat="Leather2", turns=11)
    for z, r in ((.150, .025), (-.150, .025), (-.60, .023)): k.turned([(r * .7, z - .016), (r, z - .013), (r * 1.16, z - .005), (r * .98, z), (r * 1.16, z + .005), (r, z + .013), (r * .7, z + .016)], "Trim", 36)
    k.turned([(.0002, z0 - .075), (.008, z0 - .060), (.019, z0 - .020), (.026, z0), (.024, z0 + .012), (.017, z0 + .020)], "Metal2", 30, smooth_it=True)
    k.turned([(.016, z1 - .040), (.026, z1 - .034), (.030, z1 - .022), (.022, z1 - .010), (.024, z1 + .004), (.046, z1 + .030), (.058, z1 + .040), (.050, z1 + .046), (.010, z1 + .050)], "Trim", 48); c = z1 + .046; H = .215; prof = lambda q: .064 * np.sin(np.clip(q * .93 + .07, 0, 1) * PI) ** .62 * (1 - .38 * q) + .002
    k.sheet(lambda u, v: (lambda a_, q: np.stack(np.broadcast_arrays(np.cos(a_) * prof(q) * .80, np.sin(a_) * prof(q) * .80, c + H * q), -1))(np.asarray(u)[:, None] * 2 * PI, np.asarray(v)[None]), "Glow", "root", closed=True, edges="", roll=0, back=None, size=.010, dents=0, glow=.75)
    n = 118
    for i in range(n):
        q = ((i + .5) / n) ** .94; a_ = i * 2.39996; r = prof(q); o = A(math.cos(a_), math.sin(a_), 0); s_ = A(-math.sin(a_), math.cos(a_), 0); p = o * r * .74 + A(0, 0, c + H * q); wd = .0150 * (1 - .45 * q); d = unit(o * (.95 - .75 * q) + UP * (.75 + .5 * q)); nn = unit(np.cross(s_, d)); nn = nn if nn @ o > 0 else -nn
        def S(u, v, p=p, d=d, s_=s_, nn=nn, wd=wd): u, v = np.asarray(u)[:, None] * 2 - 1, np.asarray(v)[None]; h = wd * np.sin(np.clip(v * .80 + .20, 0, 1) * PI) ** .6; return p + d * (v * wd * 2.5 + 0 * u)[..., None] + s_ * (u * h)[..., None] + nn * ((1 - u * u) * .0055 + .0100 * v ** 2.4)[..., None]
        k.sheet(S, "Gold", "root", edges="uUV", roll=.0011, size=.0068, thick=.0026, back="lip", dents=0, probe=8, relief=lambda u, v, e, G: (.0014 * bump(u - .5, .10), .5 * v), out=p - nn * .02)
    for i in range(6): a_ = i * PI / 3; o = A(math.cos(a_), math.sin(a_), 0); leaf(k, o * .046 + A(0, 0, z1 + .036), unit(o * .55 + UP), o, .125, .040, "Trim", "root", curl=.5)
    k.turned([(.010, c + H - .012), (.017, c + H - .002), (.010, c + H + .012), (.0135, c + H + .022), (.0070, c + H + .060), (.0002, c + H + .110)], "Trim", 28); return k
def Cle():
    """Key of the gates of heaven: ring held by two snakes, twisted shaft, and a bit cut like a labyrinth."""
    k = arsenal.Gear("Aion", "Cle"); k.grip(-.085, .085, .0165, mat="Leather2", turns=9); R = .086; c = A(0, 0, -.196); a = np.linspace(0, 2 * PI, 200)
    k.tube(np.stack([np.cos(a) * R, 0 * a, c[2] + np.sin(a) * R], 1), .0125, "Gold", "root", 14, closed=True, flat=.8); k.tube(np.stack([np.cos(a * 1) * (R - .0) + np.cos(a * 14) * .0125, np.sin(a * 14) * .0125, c[2] + np.sin(a) * R], 1), .0040, "Trim", "root", 6, closed=True)
    for e in (-1, 1): deathmask(k, "aion_head", c + A(0, e * .030, 0), (0, e, 0), .134, "Gold", "root", front=.62, tris=3600)
    for z, r in ((.105, .028), (-.105, .026), (.62, .026)): k.turned([(r * .6, z - .018), (r, z - .014), (r * 1.2, z - .006), (r * .95, z), (r * 1.2, z + .006), (r, z + .014), (r * .6, z + .018)], "Trim", 36)
    tw = lambda u, v: (lambda a_, q: (lambda r, b: np.stack(np.broadcast_arrays(np.cos(b) * r, np.sin(b) * r, .10 + .86 * q), -1))(.0150 + .0042 * np.cos(a_ * 4), a_ + q * 9))(np.asarray(u)[:, None] * 2 * PI, np.asarray(v)[None]); k.sheet(tw, "Gold", "root", closed=True, edges="", roll=0, back=None, size=.0040, dents=.0003, grain=(.8, 1.6))
    k.turned([(.012, .945), (.022, .955), (.024, .975), (.015, .990), (.019, 1.000), (.010, 1.045), (.0002, 1.115)], "Trim", 32)
    # Bit: a thick plate with steps and slots cut through, towards the cutting side.
    slots = [(.045, .075, .700, .716), (.045, .060, .716, .770), (.085, .150, .735, .749), (.110, .124, .749, .800), (.040, .095, .800, .814), (.080, .094, .814, .862), (.120, .150, .845, .859), (.040, .062, .880, .894), (.100, .150, .895, .909)]
    x = np.unique(np.concatenate([np.linspace(.008, .150, 48), [q for s_ in slots for q in s_[:2]]])); z = np.unique(np.concatenate([np.linspace(.670, .940, 80), [q for s_ in slots for q in s_[2:]]])); xm, zm = np.meshgrid((x[1:] + x[:-1]) / 2, (z[1:] + z[:-1]) / 2, indexing="ij"); on = np.ones(xm.shape, bool)
    for a0, a1, b0, b1 in slots: on &= ~((xm > a0) & (xm < a1) & (zm > b0) & (zm < b1))
    on &= ~((xm > .118) & ((zm < .690) | (zm > .922))); V, F = [], []; idx = {}
    def vid(i, j, s_):
        q = (i, j, s_)
        if q not in idx: idx[q] = len(V); V.append((x[i], s_ * (.0115 + .0030 * smooth(.10, .15, x[i])), z[j]))
        return idx[q]
    for i, l in zip(*np.nonzero(on)):
        F += [(vid(i, l, -1), vid(i + 1, l, -1), vid(i + 1, l + 1, -1), vid(i, l + 1, -1)), (vid(i, l, 1), vid(i, l + 1, 1), vid(i + 1, l + 1, 1), vid(i + 1, l, 1))]
        for di, dl, p, q in ((-1, 0, (i, l), (i, l + 1)), (1, 0, (i + 1, l + 1), (i + 1, l)), (0, -1, (i + 1, l), (i, l)), (0, 1, (i, l + 1), (i + 1, l + 1))):
            o = (i + di, l + dl)
            if not (0 <= o[0] < on.shape[0] and 0 <= o[1] < on.shape[1] and on[o]): F.append((vid(*p, -1), vid(*q, -1), vid(*q, 1), vid(*p, 1))[::-1])
    ob = mesh_ob(np.array(V), F); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(ob.data); bm.free(); bevel(ob, .0016, 2, 40); k.take(ob, "Gold", "root")
    for e in (-1, 1): k.stamp(PROP("stud"), [(.030, e * .0115, q) for q in (.690, .740, .840, .920)], [(0, e, 0)] * 4, "Rivet", "root", scale=.0075)
    return k

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; draft = "--draft" in a; meta_f = f"{ROOT}/ArtSource/Export/boss_Aion.json"
    for n in [x for x in a if not x.startswith("--")]:
        col = tints("Aion")
        if n == "body":
            k = Body_(); k.cull(); thin(k, dict(undersuit=.13, gloves=.40, head=.50, lock=.45, Body_=.25, pauldron=.40, sabatons=.35, suture=.40, sole=.3, deathmask=.8, plate=.4)); big(k); ob = k.finish(ao=not draft)
            if "--no-look" not in a:
                for f, v in [(f, v) for f, v in (("head", ((0, 0, (0, -.02, 1.76), .62), (-50, 4, (0, -.02, 1.76), .62), (90, 0, (0, -.02, 1.76), .62), (180, 0, (0, -.02, 1.76), .62))), ("hand", HAND), ("belt", BELT), ("feet", FEET), ("close", CLOSE)) if "--" + f in a] or [("", FULL)]: look([ob], f"{WORK}body{'_' + f if f else ''}.jpg", v, colors=col); print("@@ look", f)
            if "--export" in a: k.export()
        elif n in ("wing", "snake"):
            k = (Wing if n == "wing" else Snake)(); thin(k, dict(feather=.24, turned=.3, Wing=.8, Snake=.8)); ob = k.finish(ao=not draft)
            if "--no-look" not in a: look([ob], f"{WORK}{n}.jpg", ((0, 0, (.85, 0, -.20), 1.75), (180, 0, (.85, 0, -.20), 1.75), (-30, 10, (.45, 0, .0), .70)) if n == "wing" else ((180, 20, (0, 0, SL + .08), .42), (90, 0, (0, 0, SL + .10), .42), (0, 0, (0, 0, SL + .08), .42), (140, 0, (0, 0, 2.6), .40)), colors=col, size=(900, 900))
            if "--export" in a: k.export("SK_" + k.name)
        else:
            clear(); left = n == "key"; k = (Cle if left else Weapon)(); thin(k, dict(Cle=.6, deathmask=.8, grip=.6, turned=.7, Weapon=.8)); ob = k.finish_arm(not draft); nm = "SM_Aion_" + ("Cle" if left else "Weapon"); V = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
            if "--no-look" not in a: c = (V.max(0) + V.min(0)) / 2; look([ob], f"{WORK}{n}.jpg", ((0, 4, tuple(c), 1.75), (35, 4, (c[0], 0, V[:, 2].max() - .22), .55), (0, 0, (c[0], 0, V[:, 2].min() + .15), .45)), colors=col, size=(700, 900))
            if "--export" in a:
                Q = V * ([1, -1, -1] if left else [-1, -1, 1]) + ([.098, .016, 0] if left else [-.098, -.016, 0]); ob.data.vertices.foreach_set("co", Q.astype(np.float32).ravel()); ob.data.update(); ob.name = nm; export_static(ob, f"{ROOT}/ArtSource/Export/{nm}.fbx"); m = json.load(open(meta_f)) if os.path.exists(meta_f) else {}; m[nm] = dict(folder="/Game/Meshes/Weapons", nanite=True, collision="none"); json.dump(m, open(meta_f, "w"), indent=1); print("@@ exported", nm)
