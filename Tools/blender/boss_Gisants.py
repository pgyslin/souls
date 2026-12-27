"""Les Gisants: a king and a queen of limestone, risen from their tomb. Heads, breeches and gown are taken from the scan of a real tomb, the rest is carved in the same worn style; the breaks are sewn with gold.
Usage: boss_Gisants.py roi|reine|epee|candelabre|tombe|stele ... [--draft] [--export] [--no-look] [--head] [--close] [--hand] [--feet] [--belt]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heroes import *
import arsenal, wardrobe
WORK = ROOT + "/Saved/Agents/Gisants/w/"
HARD = ("Rivet", "Glow", "Black", "Trim")  # Slots that do not wear like stone.

# --- What the scan gives. ---
def wrap(name, zs, x0, y0, back=.8, cap=None, na=181, lim=78):
    """Turns a half relief into a closed ring: rays leave a vertical axis and stop on the carving; the back is the front seen in a mirror. Returns the grid (angle, height)."""
    V, F = scan(name); t = BVHTree.FromPolygons([Vector(v) for v in V], F.tolist()); th = np.linspace(-lim, lim, na) * DEG; R = np.full((na, len(zs)), np.nan)
    for j, z in enumerate(zs):
        for i, a in enumerate(th):
            h = t.ray_cast(Vector((x0(z), y0, z)), Vector((math.sin(a), -math.cos(a), 0)), .6)
            if h[0] is not None: R[i, j] = h[3]
        if cap: R[:, j] = np.minimum(R[:, j], cap(th, z))
    for j in range(len(zs)): ok = ~np.isnan(R[:, j]); R[:, j] = np.interp(th, th[ok], R[ok, j]) if ok.sum() > 9 else np.nan
    ok = ~np.isnan(R[0]); R = np.stack([np.interp(zs, np.asarray(zs)[ok] if zs[1] > zs[0] else np.asarray(zs)[ok][::-1], r[ok] if zs[1] > zs[0] else r[ok][::-1]) for r in R]); R = calm(R)
    n = 360; A_ = (np.arange(n + 1) / n * 2 - 1) * PI; e = 76 * DEG; m = np.where(np.abs(A_) > e, np.sign(A_) * (e - (np.abs(A_) - e) * e / (PI - e)), A_); Q = np.stack([np.interp(m, th, R[:, j]) for j in range(len(zs))], 1); k = np.where(np.abs(A_) > PI / 2, lerp(1, back, smooth(0, .5, np.abs(A_) - PI / 2)), 1)[:, None]
    return np.stack([np.sin(A_)[:, None] * Q, -np.cos(A_)[:, None] * Q * k, np.broadcast_to(np.asarray(zs, float), Q.shape)], -1)
def calm(R, k=5, tol=.018):
    """Drops the spikes left by holes of the scan."""
    P = np.pad(R, k, mode="edge"); M = np.median(np.stack([np.roll(np.roll(P, a, 0), b, 1) for a in range(-k, k + 1, 2) for b in (-3, 0, 3)]), 0)[k:-k, k:-k]; return np.where(np.abs(R - M) > tol, M, R)
def kinghead(c, s, n=230, m=150):
    """Head of the king, worn by five centuries: rays from its centre, the back is the mirror of the front."""
    V, F = scan("gisant_roi"); t = BVHTree.FromPolygons([Vector(v) for v in V], F.tolist()); o = A(.052, -.155, 1.655); az, el = np.linspace(-92, 92, 121) * DEG, np.linspace(-72, 89, m) * DEG; R = np.full((121, m), np.nan)
    for i, a in enumerate(az):
        for j, e in enumerate(el):
            h = t.ray_cast(Vector(o), Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))), .3)
            if h[0] is not None: R[i, j] = h[3]
    R = np.minimum(np.where(np.isnan(R), .125, R), lerp(.170, .108, smooth(-25 * DEG, -58 * DEG, el))[None]); R = np.minimum(R, .118 + .06 * smooth(1.3, .7, np.abs(az))[:, None] + .02); R = calm(R, tol=.012); A_ = np.linspace(-PI, PI, n + 1); mr = np.where(np.abs(A_) > PI / 2, np.sign(A_) * (PI - np.abs(A_)), A_); Q = np.stack([np.interp(mr, az, R[:, j]) for j in range(m)], 1)
    bk = smooth(PI / 2, PI / 2 + .6, np.abs(A_))[:, None]; Q = Q * (1 - bk) + bk * np.minimum(Q, .128); top = Q[:, -1:].mean(); Q = lerp(Q, top, smooth(70 * DEG, 89 * DEG, el)[None])
    return A(*c) + s * np.stack([np.sin(A_)[:, None] * np.cos(el) * Q, -np.cos(A_)[:, None] * np.cos(el) * Q, np.sin(el) * Q], -1)

# --- Stone. ---
class Carved(Kit):
    """Kit whose straps, buckles and nails are carved in the block: only the seams are metal."""
    def suture(s, P, step=.026, size=.014, mat="Rivet", w=None, wire=.0021):
        g = s.last; V, N = g["V"].reshape(-1, 3), g["N"].reshape(-1, 3); P = curve(P, max(3, int(np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1).sum() / step))); T = unit(np.gradient(P, axis=0)); i = [np.linalg.norm(V - p, axis=1).argmin() for p in P]; n = N[i]; staples(s, V[i] + n * .001, unit(np.cross(n, T) + T * np.random.default_rng(3).uniform(-.3, .3, (len(P), 1))), n, w, size, wire)
    def undersuit(s, *a, **k):  # Half the points of the usual suit: stone has no fine folds.
        old = wardrobe.subdiv; wardrobe.subdiv = lambda ob, n=1: ob
        try: super().undersuit(*a, **k)
        finally: wardrobe.subdiv = old
    def carve(s):
        """Leather and nails become stone."""
        to = {s.mats.index(f"{s.name}_{m}"): s.slot("Stone2") for m in ("Leather", "Leather2", "Thread", "Sole") if f"{s.name}_{m}" in s.mats}; nail = s.slot("Rivet")
        for p in s.P:
            M = np.full(len(p["T"]), p["M"]) if np.ndim(p["M"]) == 0 else np.asarray(p["M"]).copy(); [M.__setitem__(M == a, b) for a, b in to.items()]
            if p["by"] not in ("staples", "suture"): M[M == nail] = s.slot("Stone2")
            p["M"] = M
def normals(p):
    V, L, T = p["V"], p["L"], p["T"]; st = np.concatenate([[0], np.cumsum(T)[:-1]]); n = np.cross(V[L[st + 1]] - V[L[st]], V[L[st + 2]] - V[L[st]]); N = np.zeros_like(V); np.add.at(N, L, np.repeat(n, T, 0)); return unit(N + 1e-12)
def weather(k, amp=.0016, chip=.0050, skip=()):
    """Rain and blows: soft waves everywhere, flakes gone by patches where the bare stone shows. The noise depends on the place only, so that touching pieces stay together."""
    hard = [i for i, m in enumerate(k.mats) if m.split("_")[-1] in HARD]; bare = k.slot("Bare")
    for p in k.P:
        if p["small"] or np.isin(np.asarray(p["M"]), hard).all() or p["tag"] in skip: continue
        V, N = p["V"], normals(p); lim = .35 if p["tag"] in ("glove", "face") else 1.; d = amp * lim * (fbm(V, .045, 3) + .7 * fbm(V, .012, 8)); f = noise3(V, .042, 21) + .45 * noise3(V, .013, 22); c = smooth(.62, .74, f) * lim; c = c * (p["tag"] != "glove")
        ns = N if p["by"] in ("undersuit",) else k.spread(p, N, 3); p["V"] = V + unit(ns) * (d - chip * c * (.75 + .5 * noise3(V, .008, 23)))[:, None]; p["a"][0] = np.clip(p["a"][0] + .5 * np.exp(-((f - .66) / .05) ** 2) * lim, 0, 1)
        if isinstance(p["M"], np.ndarray) and lim == 1.: st = np.concatenate([[0], np.cumsum(p["T"])[:-1]]).astype(int); q = np.add.reduceat(c[p["L"]], st) / p["T"]; q = q * (np.maximum(np.linalg.norm(V[p["L"][st + 1]] - V[p["L"][st]], axis=1), np.linalg.norm(V[p["L"][st + 2]] - V[p["L"][st + 1]], axis=1)) < .011); p["M"] = np.where((q > .55) & ~np.isin(p["M"], hard), bare, p["M"])
def triangles(k):
    """Everything in triangles before the last cleaning: Unreal refuses a mesh whose polygon leaves one edge without a triangle."""
    for p in k.P:
        T = np.asarray(p["T"]); st = np.concatenate([[0], np.cumsum(T)[:-1]]).astype(int); f = np.repeat(np.arange(len(T)), T - 2); i = np.arange(len(f)) - np.repeat(np.concatenate([[0], np.cumsum(T - 2)[:-1]]).astype(int), T - 2); ix = np.stack([st[f], st[f] + i + 1, st[f] + i + 2], 1); V, L = p["V"], np.asarray(p["L"])
        tri = V[L[ix]]; e = np.stack([np.linalg.norm(tri[:, a] - tri[:, (a + 1) % 3], axis=1) for a in range(3)], 1); ar = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1); ok = (ar > 3e-9) & (e.min(1) > 2e-5) & (ar / np.maximum(e.max(1) ** 2, 1e-12) > 1e-3); f, ix = f[ok], ix[ok].ravel()
        for q in ("L", "U", "U1", "U2"): p[q] = np.asarray(p[q])[ix]
        p["T"] = np.full(len(f), 3); p["M"] = np.asarray(p["M"])[f] if np.ndim(p["M"]) else np.full(len(f), p["M"])
def staples(k, C, D, N, w, ln=.017, r=.0021):
    """Gold staples at points C, along D, standing on N."""
    for c, d, n in zip(C, D, N):
        a = np.linspace(-1, 1, 9); q = np.array([c + d * ln * e + n * (.0042 * (1 - e ** 6) - .0020 * (abs(e) > .98)) for e in a]); k.tube(q, r, "Rivet", w, 7); k.P[-1]["small"] = True
def ragged_ring(k, L, v, w0, w1, off, gap=.020, seed=1, n=6, mat="Stone", glow=.8):
    """Broken limb: a torn gap around a loft, light inside, gold staples across it. L runs along the limb, v is the place of the break."""
    ln = np.linalg.norm(L.C[-1] - L.C[0]); g = gap / ln / 2; j = lambda u, s_: .35 * g * noise3(np.stack([np.cos(np.asarray(u) * 2 * PI) * .05, np.sin(np.asarray(u) * 2 * PI) * .05, 0 * np.asarray(u) + s_], -1), .03, seed) * 2.2
    k.sheet(L.patch(-PI, PI, v - g * 3.2, lambda u: v - g + j(u, 1), off), mat, w0, closed=True, edges="V", roll=.003, size=.0040, back="lip", thick=.004); k.sheet(L.patch(-PI, PI, lambda u: v + g + j(u, 2), v + g * 3.2, off), mat, w1, closed=True, edges="v", roll=.003, size=.0040, back="lip", thick=.004)
    k.sheet(L.patch(-PI, PI, v - g * 1.5, v + g * 1.5, off - .0055), "Glow", {a: .5 for a in {**w0, **w1}} if isinstance(w0, dict) else w0, closed=True, edges="", roll=0, back=None, size=.006, dents=0, glow=glow)
    th = (np.arange(n) + .3) / n * 2 * PI - PI; P = L(th, [v], off + .0015)[:, 0]; Q = L(th, [v], off + .03)[:, 0]; d = unit(L.C[-1] - L.C[0]); staples(k, P, np.repeat(d[None], n, 0) + np.random.default_rng(seed).normal(0, .12, (n, 3)), unit(Q - P), {a: .5 for a in {**w0, **w1}}, ln=gap * .95)
def ruff(k, c, r0, r1, h, w, folds=24, tilt=.10, seed=1, mat="Stone2"):
    """Pleated collar: a band that goes in and out, as the carver cut it, with its lower edge chipped."""
    def S(u, v):
        u = np.asarray(u, float); a = u * 2 * PI; m = .5 + .5 * np.cos(a * folds); m = m * m * (3 - 2 * m); br = 1 - .30 * smooth(.35, .7, noise3(np.stack([np.cos(a) * .1, np.sin(a) * .1, a * 0], -1), .06, seed)); r = lerp(r0, r1 * br, m); a = a + .055 * np.sin(a * folds * 2) * m; v = np.asarray(v, float)[None]
        return A(*c) + np.stack(np.broadcast_arrays((np.sin(a) * r)[:, None], (-np.cos(a) * r * 1.04)[:, None], (v - .5) * h * (.55 + .45 * m[:, None]) + (np.cos(a) * r * tilt)[:, None] * -1 - .10 * (r - r0)[:, None]), -1)
    k.sheet(S, mat, w, closed=True, edges="vV", roll=.0024, size=.0032, thick=.0045, back="full", dents=.0003, out=(c[0], c[1], c[2] + .6), respace=False)
def crown(k, P, h, points=8, tall=.060, broken=(), w="head", mat="Trim", seed=3, flare=.10):
    """Crown on a ring of points P: a band and its fleurons; the broken ones stop short."""
    n = len(P); a0 = np.arange(n) / (n - 1.); c = P[:-1].mean(0); D = unit((P - c) * [1, 1, 0]); rng = np.random.default_rng(seed)
    def H(u):
        x = np.asarray(u) * points; i = np.round(x).astype(int) % points; d = np.abs(x - np.round(x)); s_ = np.clip(1 - (d / .30) ** 1.5, 0, 1) ** .8 + .30 * np.exp(-((d - .24) / .07) ** 2); cut = np.array([.18 + .3 * rng.random() if q in broken else 1.2 for q in range(points)])[i]; return h + tall * np.minimum(s_, cut + .10 * noise3(np.stack([x, x * 0, x * 0], -1) * .1, .012, seed) * (cut < 1))
    cutH = H(np.linspace(0, 1, 721)); f = surf(np.stack([P, P + UP * .001], 1), True) if False else None
    def S(u, v): u = np.asarray(u, float); p = np.stack([np.interp(u, a0, P[:, q]) for q in range(3)], -1); d = unit(np.stack([np.interp(u, a0, D[:, q]) for q in range(3)], -1)); z = np.asarray(v, float)[None] * np.interp(u, np.linspace(0, 1, 721), cutH)[:, None]; return p[:, None] + d[:, None] * (.006 + flare * z)[..., None] + UP * z[..., None]
    k.sheet(S, mat, w, closed=True, edges="vV", roll=.0022, size=.0030, thick=.0055, back="full", out=c, relief=lambda u, v, e, G: .0022 * (np.exp(-(((G[..., 2] - G[:, :1, 2]) - .006) / .003) ** 2) + np.exp(-(((G[..., 2] - G[:, :1, 2]) - h + .006) / .003) ** 2)))
def cushion(k, c, r, w, mat="Stone2", corner=None):
    """Stone pillow, still leaning against the head that slept on it."""
    def S(u, v):
        a = np.asarray(u, float)[:, None] * 2 * PI; b = (np.asarray(v, float)[None] - .5) * PI; pw = lambda x, e: np.sign(x) * np.abs(x) ** e; q = pw(np.cos(b), .55); x, z = pw(np.cos(a), .38) * q, pw(np.sin(a), .38) * q; y = pw(np.sin(b), .8) * (1 - .30 * np.abs(x * z)); pin = 1 + .10 * (np.abs(x) * np.abs(z)) ** 2 - .06 * np.exp(-((np.abs(x) - 1) / .5) ** 2 - (z / .6) ** 2)
        y = np.where(y < 0, y * (1 - .85 * np.exp(-((x * r[0]) ** 2 + (z * r[2] + .01) ** 2) / .105 ** 2)), y); return A(*c) + np.stack(np.broadcast_arrays(x * r[0] * pin, y * r[1], z * r[2] * pin), -1)
    def rel(u, v, e, G): d = np.hypot(np.abs((G[..., 0] - c[0]) / r[0]) - 1, np.abs((G[..., 2] - c[2]) / r[2]) - 1); q = np.arctan2(G[..., 2] - c[2], G[..., 0] - c[0]); return -.0035 * np.exp(-(d / .55) ** 2) * (.5 + .5 * np.sin(d * 34)) + .0012 * np.sin(G[..., 0] * 190) * np.sin(G[..., 2] * 190) * smooth(.4, .8, d)
    k.sheet(S, mat, w, closed=True, edges="", roll=0, back=None, size=.0062, out=c, relief=rel, respace=False); a = np.linspace(0, 2 * PI, 121); pw = lambda x: np.sign(x) * np.abs(x) ** .38
    pin = lambda x, z: 1 + .10 * (np.abs(x) * np.abs(z)) ** 2 - .06 * np.exp(-((np.abs(x) - 1) / .5) ** 2 - (z / .6) ** 2); X, Z = pw(np.cos(a)), pw(np.sin(a)); f = pin(X, Z); k.roll(np.stack([c[0] + X * r[0] * f, c[1] + 0 * a, c[2] + Z * r[2] * f], 1)[:-1], .0080, mat, w, 80) if False else k.tube(np.stack([c[0] + X * r[0] * f, c[1] + 0 * a, c[2] + Z * r[2] * f], 1)[:-1], .0078, "Trim", w, 8, closed=True)
    for sx in (-1, 1):
        for sz in (-1, 1):
            if corner == (sx, sz): continue
            p = A(c[0] + sx * r[0] * .985, c[1], c[2] + sz * r[2] * .985); d = unit(A(sx, 0, sz * .9)); k.turned([(.004, -.006), (.012, .004), (.015, .014), (.010, .022), (.012, .026), (.019, .062), (.017, .068), (.0002, .068)], "Trim", p, d, w, .004)

def note(n, folder, collision):
    f = f"{ROOT}/ArtSource/Export/boss_Gisants.json"; import json; m = json.load(open(f)) if os.path.exists(f) else {}; m[n] = dict(folder=folder, nanite=True, collision=collision); json.dump(m, open(f, "w"), indent=1)

# --- Bodies. ---
def Roi():
    k = Carved("GisantRoi"); k.q = 2.6; T = k.torso_loft(chest=1.06, waist=1.06); w = k.CW; j = k.b.j
    k.undersuit((["Stone"], lambda V: np.where((np.linalg.norm(V * np.where(V[:, :1] < 0, -1, 1) ** A(1, 0, 0) - j["hand_l"], axis=1) < .070) | (np.abs(V[:, 0]) > j["hand_l"][0]) | (V[:, 2] > 1.530), -1, 0)), .004, wrinkle=.0016); k.gloves("Stone", .085, voxel=.0036, seam=False)
    crack = [(-.142, -.15, 1.215), (-.105, -.19, 1.245), (-.082, -.20, 1.300), (-.030, -.21, 1.312), (-.004, -.21, 1.356), (.052, -.20, 1.372), (.080, -.19, 1.420)]
    k.q = 4.9; k.cuirass(T, flutes=False, scar_at=crack, keel=.020, mat="Stone", trim="Stone2", band=.016, shoulder=True, plackart=True)
    # Breeches of the scan, closed below by the shadow between the legs.
    zs = np.linspace(1.030, .548, 110); G = wrap("gisant_roi", zs, lambda z: .025, .015, back=.92, cap=lambda th, z: .262 / np.maximum(np.abs(np.sin(th)), .05)); lo = G[:, -1:]; c = A(0, 0, .60); inner = [lo + (c - lo) * [q, q, 0] + UP * h for q, h in ((.06, -.006), (.16, -.004), (.30, .010), (.48, .034))]; hi = G[:, :1]; G = np.concatenate([hi + (A(0, 0, 1.03) - hi) * [q, q, 0] + UP * h for q, h in ((.42, .040), (.26, .034), (.10, .014))] + [G] + inner, 1); G[..., 1] = G[..., 1] * .82 - .006
    k.sheet(surf(G[:-1], True), "Stone", k.skirtw(.80, .98, .58), closed=True, edges="", roll=0, back=None, size=.0065, out=(0, 0, .85), tag="hose", dents=0)
    k.belt(k.bvh([p for p in k.P if p["tag"] == "hose"]), .996, width=.044, mat="Stone2", w="pelvis", off=.006, thick=.007, stitch=None, buckle=False)
    k.q = 4.6; k.legs(mat="Stone", trim="Stone2", cuisse=False, flutes=False, straps=False); k.sabatons(mat="Stone", trim="Stone2"); k.pauldron(1.20, "Stone", "Stone2", n=4, flutes=False, side="l", crack=[(.30, .12), (.42, .34), (.40, .55), (.56, .80)]); k.pauldron(1.04, "Stone", "Stone2", n=3, flutes=False, side="r"); k.arms("Stone", "Stone2", flutes=False); k.q = 2.6
    F = k.fore; q0 = len(k.P); ragged_ring(k, F, .93, {"lowerarm_l": 1}, {"lowerarm_l": .3, "hand_l": .7}, .0075, .016, 4, 5); k.mirror(q0)
    # Head, crown and collar.
    H = kinghead((0, -.012, 1.712), .80); k.sheet(surf(H[:-1], True), "Stone", "head", closed=True, edges="", roll=0, back=None, size=.0016, out=(0, 0, 1.71), dents=0, tag="face"); face_ = k.P[-1]
    for e in (-1, 1):  # Something still looks out of the sockets.
        h = k.bvh([face_]).ray_cast(Vector((e * .031, -.5, 1.722)), Vector((0, 1, 0)), 1.); c = A(*h[0]) + A(0, .0035, 0); k.stamp(PROP("bead"), c, (0, -1, 0), "Glow", "head", scale=.0054); q = k.P[-1]; q["a"][1][:] = 1.; f = face_; d = np.hypot(f["V"][:, 0] - c[0], (f["V"][:, 2] - c[2]) * 1.5); f["V"] = f["V"] + A(0, 1, 0) * ((f["V"][:, 1] < 0) * .013 * np.exp(-(d / .013) ** 2))[:, None]
    N_ = Loft(np.stack([np.zeros(5), np.linspace(.016, .008, 5), np.linspace(1.47, 1.655, 5)], 1), F_, np.array([[.066, .064, .064, .064]] * 5) * np.linspace(1.15, 1, 5)[:, None], side=(1, 0, 0)); k.sheet(N_.patch(-PI, PI, 0, 1, 0), "Stone", lambda V: (lambda t: k.wt({"neck_01": 1 - t, "head": t}, V))(smooth(1.50, 1.64, V[:, 2])), closed=True, edges="", roll=0, back=None, size=.004, relief=lambda u, v, e, G: .003 * noise3(G, .02, 4))
    ruff(k, (0, .002, 1.560), .078, .150, .042, {"neck_01": .6, "spine_05": .4}, 24, .10, 2)
    t = k.bvh([face_]); a = np.linspace(-PI, PI, 97); R = []
    for x in a: h = t.ray_cast(Vector((0, .0, 1.775 + .012 * math.cos(x))), Vector((math.sin(x), -math.cos(x), 0)), .3); R.append(h[3] if h[0] is not None else .11)
    R = np.array(R); R = np.convolve(np.pad(R[:-1], 9, mode="wrap"), np.ones(19) / 19, "valid"); R = np.append(R, R[0]); P = np.stack([np.sin(a) * (R + .004), -np.cos(a) * (R + .004), 1.775 + .012 * np.cos(a)], 1); crown(k, P, .034, 8, .062, (1, 2, 6))
    # Broken canopy of the tomb, still stuck to his back: a pointed arch cut in a slab.
    def slab(u, v):
        u, v = np.asarray(u, float)[:, None], np.asarray(v, float)[None]; z = lerp(1.17 + .16 * np.abs(u - .4) + .05 * noise3(np.stack(np.broadcast_arrays(u * .4, u * 0, u * 0), -1), .05, 3), 1.960, v); g = lambda q, a, b: a * noise3(np.stack(np.broadcast_arrays(z * 0 + q, z * 0, z), -1), b, 5); arc = np.sqrt(np.clip(.40 ** 2 - (np.clip(z - 1.62, 0, 1)) ** 2, 0, 1)) - .195; hw = np.maximum(np.where(z < 1.62, .160 + .045 * smooth(1.54, 1.64, z), arc), .012)
        R_ = np.minimum(hw, .205 - .62 * np.clip(z - 1.70, 0, 1) + g(3., .05, .05) * smooth(1.68, 1.74, z)); return np.stack(np.broadcast_arrays(lerp(-np.maximum(R_, .012), hw + g(0., .006, .04), u), .214 - .03 * smooth(1.45, 1.2, z) + 0 * u, z), -1)
    def arch(u, v, e, G):
        x, z = G[..., 0] - .0, G[..., 2]; o = np.minimum.reduce([np.hypot(x - q, z - h) - r for q, h, r in ((0, 1.795, .062), (-.068, 1.705, .070), (.068, 1.705, .070))]); o = np.where(z < 1.70, np.minimum(o, np.abs(x) - .138), o); return -.018 * smooth(.004, -.006, o) + .007 * np.exp(-((o - .012) / .007) ** 2) + .003 * noise3(G, .03, 7)
    k.sheet(slab, "Stone", {"spine_05": .7, "spine_04": .3}, edges="uUvV", roll=.004, size=.0060, thick=.040, back="full", out=(0, .5, 1.5), relief=arch, respace=False, tag="slab")
    k.gash([(.17, .205, 1.60), (.12, .205, 1.52), (.13, .205, 1.42), (.06, .20, 1.33)], .005, "Stone", {"spine_05": .7, "spine_04": .3}, core="Black", jag=.3)
    return k

def Reine():
    k = Carved("GisantReine"); k.q = 2.4; w = k.CW; j = k.b.j
    k.undersuit((["Stone"], lambda V: np.where((np.linalg.norm(V * np.where(V[:, :1] < 0, -1, 1) ** A(1, 0, 0) - j["hand_l"], axis=1) < .070) | (np.abs(V[:, 0]) > j["hand_l"][0]) | (V[:, 2] > 1.530) | ((V[:, 2] < .9) & (np.abs(V[:, 0]) < .36)), -1, 0)), .005, wrinkle=.0042); k.gloves("Stone", .085, voxel=.0036, seam=False)
    # Gown of the scan, from the shoulders to the ground.
    zs = np.concatenate([np.linspace(1.400, 1.0, 90), np.linspace(.995, -.235, 190)]); G = wrap("gisant_reine", zs, lambda z: -.035, .0, back=.80, cap=lambda th, z: np.where(np.abs(np.sin(th)) > .05, lerp(9., np.interp(z, [1.0, 1.08, 1.17, 1.28, 1.40], [.235, .175, .152, .172, .178]), smooth(.98, 1.04, z)) / np.maximum(np.abs(np.sin(th)), .05), 9.)); z = G[..., 2]; G[..., 2] = np.interp(z, [-.235, 1.06, 1.400], [.018, 1.045, 1.490]); G[..., 1] += .030 * smooth(.9, 1.3, G[..., 2]); G[..., :2] *= lerp(1.06, 1., smooth(.4, 1.0, z))[..., None]; G[..., 1] *= np.where(G[..., 1] > 0, lerp(1., .66, smooth(1.0, 1.15, z)), lerp(1., .80, smooth(1.0, 1.15, z)))
    sk = k.skirtw(.62, 1.0, .55); so = k.soft(["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]); W = lambda V: (lambda t: k.wt(so, V) * (1 - t) + k.wt(sk, V) * t)(smooth(1.10, .99, V[:, 2])[:, None])
    top = G[:, :1]; c = A(0, .0, 1.53); G = np.concatenate([top + (c - top) * [q, q, 0] + UP * h for q, h in ((.50, .040), (.28, .030), (.10, .012))] + [G], 1); k.sheet(surf(G[:-1], True), "Stone", W, closed=True, edges="V", roll=.004, thick=.008, back="lip", size=.0068, out=(0, 0, .9), tag="gown", dents=0); g = k.last
    front = lambda x, z: (lambda V: V[np.where(V[:, 1] < 0, np.hypot(V[:, 0] - x, V[:, 2] - z), 9).argmin()])(g["V"].reshape(-1, 3)); q = [front(x, z) for x, z in ((.120, 1.425), (.075, 1.380), (.080, 1.335), (.020, 1.290), (.030, 1.250), (-.030, 1.205), (-.022, 1.150), (-.070, 1.110))]; k.gash(q, .0060, "Stone", W, lip=.0008, deep=.006, jag=.3, taper=.35, core="Black"); k.last = g; k.suture(q, w=W)
    # Puffed shoulders, slashed; the arms are broken and sewn.
    q0 = len(k.P); L = k.arm
    def puff(v0, v1, off, bulge, n, w_, seed):
        def S(u, v): u, v = np.asarray(u, float), np.asarray(v, float); a = u * 2 * PI - PI; g = L(a, lerp(v0, v1, v), off); q = L(a, lerp(v0, v1, v), off + .03); d = unit(q - g); s_ = np.sin(np.clip(v, 0, 1) * PI)[None] ** .6; return g + d * (s_ * (bulge + .30 * bulge * (np.abs(np.cos(a * n / 2))[:, None] ** .6 - .6)))[..., None]
        k.sheet(S, "Stone", w_, closed=True, edges="vV", roll=.003, size=.0055, thick=.004, back="lip", out=lerp(L.C[0], L.C[-1], (v0 + v1) / 2), respace=False)
    puff(-.16, .34, .012, .042, 14, {"clavicle_l": .35, "upperarm_l": .65}, 1); puff(.33, .60, .008, .020, 12, "upperarm_l", 2); k.sheet(L.patch(-PI, PI, .315, .345, .017), "Trim", "upperarm_l", closed=True, edges="vV", roll=.003, thick=.004)
    ragged_ring(k, L, .74, {"upperarm_l": 1}, {"upperarm_l": 1}, .010, .020, 3, 6); F = k.fore; ragged_ring(k, F, .93, {"lowerarm_l": 1}, {"lowerarm_l": .3, "hand_l": .7}, .0070, .016, 5, 5)
    k.sheet(F.patch(-PI, PI, .55, .84, .007), "Stone2", "lowerarm_l", closed=True, edges="vV", roll=.003, size=.0050, thick=.004, relief=lambda u, v, e, G: .0065 * np.abs(np.sin(u * PI * 13)) ** .7 * smooth(.0, .6, v)); [q.update(tag="soft") for q in k.P[q0:] if q["by"] != "staples"]; k.mirror(q0)
    k.q = 3.6; k.sabatons(mat="Stone", trim="Stone2"); k.q = 2.4
    # Head: a calm face, half of it lost, light where the stone is missing.
    H = A(0, -.014, 1.694); k.relic("visage", H + UP * .112, 1., "Stone", "head", keep=lambda V: V[:, 2] > 1.535, tag="face"); p = k.P[-1]; V = p["V"]; f = (V[:, 0] - .012) * .75 + (V[:, 2] - 1.735) * .55 + .016 * noise3(V, .035, 4) + .006 * noise3(V, .012, 5); f = np.minimum(f, V[:, 0] + .055 + .4 * (V[:, 2] - 1.70)); d = smooth(-.001, .004, f); inn = unit(V - A(0, .01, 1.70)); p["V"] = V - inn * (d * (.017 + .006 * np.abs(noise3(V, .022, 9)) + .003 * noise3(V, .008, 10)))[:, None]
    st = np.concatenate([[0], np.cumsum(p["T"])[:-1]]).astype(int); q = np.add.reduceat(f[p["L"]], st) / p["T"]; g = np.exp(-(f / .0035) ** 2) * (V[:, 1] < .05); p["M"] = np.where(q > .001, k.slot("Bare"), p["M"]); p["M"] = np.where((lambda fl: (np.minimum.reduceat(fl, st) < 0) & (np.maximum.reduceat(fl, st) > 0))(f[p["L"]]), k.slot("Glow"), p["M"]); gl = np.repeat(p["M"] == k.slot("Glow"), p["T"]); p["a"][1][p["L"][gl]] = 1.; k.broken = f
    ruff(k, (0, .004, 1.560), .070, .165, .044, {"neck_01": .6, "spine_05": .4}, 28, .10, 5)
    # Hood that holds the hair, a crown, and the cushion of her long sleep.
    tr = k.bvh([p]); az, el = np.linspace(-PI, PI, 121), np.linspace(-50, 88, 60) * DEG; o = A(0, .006, 1.712); R = np.full((121, 60), np.nan)
    for i, a in enumerate(az):
        for l, e in enumerate(el): h = tr.ray_cast(Vector(o), Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))), .3); R[i, l] = h[3] if h[0] is not None else .10
    R = np.clip(np.maximum(R, .092) if False else R, .080, .135); R = np.stack([np.convolve(np.pad(R[:-1, l], 5, mode="wrap"), np.ones(11) / 11, "valid") for l in range(60)], 1); R = np.concatenate([R, R[:1]]); R[:, -8:] = R[:, -8:].mean(); hs = surf(np.stack([np.sin(az)[:, None] * np.cos(el) * (R + .011), -np.cos(az)[:, None] * np.cos(el) * (R + .011), np.sin(el) * (R + .011)], -1)[:-1] + o, True)
    edge = lambda u: np.interp(np.abs(np.asarray(u) - .5) * 360, [0, 25, 50, 68, 80, 95, 180], [.78, .765, .68, .50, .20, .02, .0])  # Low limit of the hood: high on the brow, down to the jaw.
    def hood(u, v): u = np.asarray(u, float); e = edge(u)[:, None]; q = e + (1 - e) * np.asarray(v, float)[None]; return np.stack([hs([a], q[i])[0] for i, a in enumerate(u)])
    k.sheet(hood, "Stone2", "head", closed=True, edges="v", roll=.0036, size=.0036, thick=.005, back="lip", out=o, respace=False, relief=lambda u, v, e, G: .0030 * np.exp(-((v - .10) / .035) ** 2) + .0010 * np.sin(np.arctan2(G[..., 0], -(G[..., 1] - .01)) * 44) * smooth(.16, .26, v), tag="hood")
    a = np.linspace(-PI, PI, 97); hb = k.bvh([k.P[-1]]); R = []
    for x in a: h = hb.ray_cast(Vector((0, .010, 1.775 + .020 * math.cos(x))), Vector((math.sin(x), -math.cos(x), 0)), .3); R.append(h[3] if h[0] is not None else .10)
    R = np.array(R); P = np.stack([np.sin(a) * (R + .001), .010 - np.cos(a) * (R + .001), 1.775 + .020 * np.cos(a)], 1); crown(k, P, .024, 10, .046, (1, 2, 3, 8), seed=5, flare=.22); cushion(k, (0, .195, 1.735), (.225, .062, .165), {"spine_05": .6, "neck_01": .4}, corner=(-1, 1))
    y = p["V"][:, 1][p["L"]]; st = np.concatenate([[0], np.cumsum(p["T"])[:-1]]).astype(int); z = p["V"][:, 2][p["L"]]; keep = (np.minimum.reduceat(y, st) < .030) | (np.maximum.reduceat(z, st) < 1.60); lk = np.repeat(keep, p["T"])  # What the hood hides.
    p["L"], p["T"], p["M"] = p["L"][lk], p["T"][keep], np.asarray(p["M"])[keep]; [p.__setitem__(q, np.asarray(p[q])[lk]) for q in ("U", "U1", "U2")]
    return k

# --- Weapons: z runs up the weapon, the hand is at 0. ---
def Epee():
    """Two handed sword torn from the lid of the tomb: a slab of stone that still has the shape of a sword."""
    k = arsenal.Gear("GisantRoi"); g = lambda t, a, b, q=0.: a * float(noise3(np.array([[t * 1.2, q, 0]]), b, 4)[0])
    k.blade(.075, 1.27, lambda t: (.066 - .012 * t + g(t, .007, .06)) * min(1, max(.02, (1 - t) / .16)) ** .7, lambda t: .0190 * (1 - .30 * t), "Stone", n=150, fuller=.34, fl=(.03, .62), nick=.16, seed=6, edge=.30)
    crack = [(-.05, -.0165, .62), (-.02, -.0150, .66), (.006, -.0120, .655), (.024, -.0140, .71), (.050, -.0165, .73)]; f = [A(*p) for p in crack]
    for e in (-1, 1):
        k.tube(np.array([p * [1, e, 1] + [0, -.0008 * e, 0] for p in curve(f, 40)]), .0042, "Glow", "root", 7); k.P[-1]["a"][1][:] = 1.; P = curve(f, 6)[1:-1] * [1, e, 1]; T = unit(np.gradient(P, axis=0)); staples(k, P + A(0, -.0020 * e, 0), unit(np.cross(A(0, -e, 0), T)), np.repeat(A(0, -e, 0)[None], 4, 0), "root", .024, .0028)
    k.bar([(x, 0, .052 + .035 * (abs(x) / .20) ** 2) for x in np.linspace(-.205, .165, 13)], .030, .036, "Stone2", lambda t: 1.10 - .30 * abs(t) + .75 * max(0, abs(t) - .84) / .16, 70); k.turned([(.0002, .102), (.022, .098), (.034, .080), (.036, .052), (.034, .026), (.022, .010)], "Stone2", 8, sharp=20.)
    k.turned([(.020, .012), (.0185, -.02), (.0165, -.10), (.0195, -.145), (.0165, -.19), (.0155, -.28), (.019, -.312)], "Stone", 14); [k.turned([(.0165, z - .010), (.0215, z - .006), (.0225, z), (.0215, z + .006), (.0165, z + .010)], "Trim", 20) for z in (-.030, -.145, -.262)]
    k.turned([(.016, -.306), (.026, -.314), (.045, -.338), (.048, -.358), (.040, -.384), (.018, -.398), (.0002, -.400)], "Stone2", 8, sharp=20.); weather(k, .0012, .0040); return k
def Candelabre():
    """Candelabrum of the funeral chapel: five branches, cold flames. Its foot broke off when she tore it from the floor."""
    k = arsenal.Gear("GisantReine"); prof = [(.0002, -.800), (.013, -.792), (.024, -.770), (.017, -.735), (.016, -.62), (.0165, -.50), (.027, -.480), (.031, -.462), (.027, -.444), (.0165, -.424), (.0165, -.06), (.0165, .12), (.028, .140), (.033, .160), (.028, .180), (.0165, .200), (.0155, .40), (.026, .425), (.040, .455), (.044, .478), (.032, .505), (.018, .525), (.016, .60), (.024, .625)]
    k.turned(prof, "Stone", 28, sharp=40.); [k.turned([(.018, z - .009), (.024, z - .005), (.0255, z), (.024, z + .005), (.018, z + .009)], "Trim", 24) for z in (-.10, .10)]
    tips = [(A(0, 0, .628), 1.)]
    for i, a in enumerate(np.arange(4) * PI / 2 + .4):
        d = A(math.cos(a), math.sin(a), 0); br = i == 2; P = curve([d * .020 + UP * .470, d * .085 + UP * .430, d * .150 + UP * .455, d * .172 + UP * .520, d * .168 + UP * .560], 40)[:22 if br else 40]; k.tube(P, .0098, "Stone", "root", 12); k.tube(curve([d * .150 + UP * .455, d * .115 + UP * .492, d * .080 + UP * .486, d * .084 + UP * .462], 18)[:4 if br else 18], .0062, "Stone2", "root", 9)
        if not br: tips.append((d * .168 + UP * .560, .85))
    for c, q in tips:
        k.turned([(.008, -.006), (.018, .004), (.032, .014), (.036, .020), (.030, .022), (.012, .016)], "Trim", 26, c, UP); k.turned([(.0130 * q, .012), (.0135 * q, .07 * q), (.0125 * q, .110 * q), (.0090 * q, .113 * q), (.0002, .108 * q)], "Wax", 18, c, UP); n = len(k.P); k.turned([(.0002, .108 * q), (.0085, .122 * q), (.0115, .138 * q), (.0085, .162 * q), (.0040, .190 * q), (.0002, .212 * q)], "Glow", 14, c, UP); [p["a"][1].__setitem__(slice(None), 1.) for p in k.P[n:]]
    weather(k, .0010, .0030, skip=()); return k

# --- Stones of the fight. ---
def plaque(k, W, H, mat, thick, face, z0=0., n=.012, seed=1, y=0.):
    """Pointed gravestone, W half width, H high, face(x, z) its carving. Broken corners."""
    r = W * 1.55; sp = H - math.sqrt(r * r - (r - W) ** 2)
    def S(u, v):
        u, v = np.asarray(u, float)[:, None], np.asarray(v, float)[None]; z = lerp(z0, H - .004, v); hw = np.where(z < sp, W, np.sqrt(np.clip(r * r - np.clip(z - sp, 0, r) ** 2, 0, None)) - (r - W)); j = lambda q: n * noise3(np.stack(np.broadcast_arrays(z * 0 + q, z * 0, z), -1), .16, seed) + n * .4 * noise3(np.stack(np.broadcast_arrays(z * 0 + q, z * 0, z), -1), .04, seed)
        return np.stack(np.broadcast_arrays(lerp(-np.maximum(hw + j(0.), .004), np.maximum(hw + j(5.), .004), u), y + 0 * u, z), -1)
    k.sheet(S, mat, "root", edges="uUvV", roll=.018, size=.016, thick=thick, back="full", out=(0, 5, H / 2), relief=lambda u, v, e, G: face(G[..., 0], G[..., 2]) + n * .5 * noise3(G, .11, seed + 3), respace=False)
def Stele():
    """Tombstone that the queen calls out of the ground: a quatrefoil, a cross, lines nobody can read."""
    k = arsenal.Gear("GisantReine")
    def face(x, z):
        q = np.minimum.reduce([np.hypot(x - a, z - 1.86 - b) for a, b in ((.115, 0), (-.115, 0), (0, .115), (0, -.115))]) - .125; o = np.hypot(x, z - 1.86) - .300; c = np.minimum(np.maximum(np.abs(x) - .030, np.abs(z - 1.86) - .19), np.maximum(np.abs(z - 1.86) - .030, np.abs(x) - .19)); r = -.045 * smooth(.006, -.010, q) + .035 * smooth(.006, -.010, c) + .018 * np.exp(-(o / .020) ** 2)
        for i in range(7): zi = 1.36 - i * .115; r += -.011 * smooth(.020, .008, np.abs(z - zi + .006 * np.sin(x * 60 + i))) * smooth(.36, .33, np.abs(x)) * smooth(-.2, .25, np.sin(x * (34 + 5 * i) + 9 * i * i)); 
        return r + .022 * smooth(.40, .43, np.abs(x)) * (z < 2.0)
    plaque(k, .50, 2.65, "Stone", .24, face, -.45, seed=3); weather(k, .004, .016); return k
def Tombe():
    """The tomb of the scan, open: the lid with the two sleepers is gone, a slab of it leans on the side."""
    k = arsenal.Gear("GisantRoi"); V, F = scan("gisant_tombe"); lo, hi = V.min(0), V.max(0); q = 1.5; V = (V - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * q; F = F[V[F][..., 2].min(1) < (hi[2] - lo[2]) * q - .07][:, ::-1]; h = (hi[2] - lo[2]) * q - .06; X, Y = (hi[:2] - lo[:2]) * q / 2
    ob = mesh_ob(V, F.tolist(), "t"); m = ob.modifiers.new("d", "DECIMATE"); m.ratio = min(1., 170000 / len(F)); k.take(ob, "Stone", "root", sharp=60.)
    x, y = X - .20, Y - .20; ring = lambda a, b, z: np.array([(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)])
    def pit(u, v):  # Rim, inner walls and bottom, all in one skin.
        c = ring(1, 1, 0); t = np.asarray(u, float) * 4; i = np.minimum(t.astype(int), 3); f = (t - i)[:, None]; p = c[i] * (1 - f) + c[(i + 1) % 4] * f; w = np.array([0, .10, .16, .60, .64, 1.]); a = np.interp(v, w, [X - .07, x, x, x, x, .0]); b = np.interp(v, w, [Y - .07, y, y, y, y, .0]); z = np.interp(v, w, [h - .05, h + .004, h - .03, .16, .12, .12]); return np.stack([p[:, :1] * a, p[:, 1:2] * b, np.broadcast_to(z, (len(p), len(z)))], -1)
    k.sheet(pit, "Bare", "root", closed=True, edges="", roll=0, back=None, size=.030, out=(0, 0, -3), relief=lambda u, v, e, G: .016 * noise3(G, .10, 4) + .008 * noise3(G, .03, 5), respace=False, probe=97, sharp=30.); n0 = len(k.P)
    for W_, H_, c, tilt, yaw, sd in ((.56, 1.75, (X + .74, -.25, .0), 27, 90, 2), (.40, .85, (-X - .62, .85, .02), 74, -110, 7)):
        n1 = len(k.P); plaque(k, W_, H_, "Stone", .13, lambda x_, z_: .012 * smooth(.05, .03, np.abs(np.abs(x_) - W_ * .78)), 0., .03, sd); M = np.array(Matrix.Rotation(yaw * DEG, 3, "Z") @ Matrix.Rotation(-tilt * DEG, 3, "X"))
        for p in k.P[n1:]: p["V"] = p["V"] @ M.T + A(*c)
    weather(k, .003, .010); return k

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; draft = "--draft" in a
    for n in [x for x in a if not x.startswith("--")]:
        if n in ("roi", "reine"):
            k = (Roi if n == "roi" else Reine)(); col = tints(k.name); k.carve(); k.cull(); weather(k); triangles(k); ob = k.finish(ao=not draft)
            if "--no-look" not in a:
                for f, v in [(f, v) for f, v in (("head", HEAD), ("hand", HAND), ("belt", BELT), ("feet", FEET), ("close", CLOSE)) if "--" + f in a] or [("", FULL)]: look([ob], f"{WORK}{n}{'_' + f if f else ''}.jpg", v, colors=col); print("@@ look", f)
            if "--export" in a: k.export()
        elif n in ("epee", "candelabre"):
            clear(); k = (Epee if n == "epee" else Candelabre)(); ob = k.finish_arm(not draft); nm = f"SM_{k.name}_Weapon"; V = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3); c = (V.max(0) + V.min(0)) / 2
            if "--no-look" not in a: look([ob], f"{WORK}{n}.jpg", ((0, 4, tuple(c), 1.8), (35, 4, (c[0], 0, V[:, 2].max() - .25), .60)), colors=tints(k.name), size=(700, 900))
            if "--export" in a:
                ob.data.vertices.foreach_set("co", (V * [-1, -1, 1] + [-.098, -.016, 0]).astype(np.float32).ravel()); ob.data.update(); ob.name = nm; export_static(ob, f"{ROOT}/ArtSource/Export/{nm}.fbx"); note(nm, "/Game/Meshes/Weapons", "none"); print("@@ exported", nm)
        elif n in ("tombe", "stele"):
            clear(); k = (Tombe if n == "tombe" else Stele)(); ob = k.finish_arm(not draft); nm = "SM_GisantTombeau" if n == "tombe" else "SM_GisantStele"; ob.name = nm; h = 1.7 if n == "tombe" else 2.7
            if "--no-look" not in a: look([ob], f"{WORK}{n}.jpg", ((35, 28, (0, 0, h * .35), h * 2.4), (-20, 8, (0, 0, h * .45), h * 1.6)), colors=tints(k.name), size=(900, 700))
            if "--export" in a: export_static(ob, f"{ROOT}/ArtSource/Export/{nm}.fbx"); note(nm, "/Game/Meshes/World", "complex" if n == "tombe" else "none"); print("@@ exported", nm)
