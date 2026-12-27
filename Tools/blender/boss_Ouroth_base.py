"""Ouroth: the shape of the giant (joints, bones) and the tools that carry the anatomy of the scan into it. Used by boss_Ouroth.py.
The anatomy comes from the CC0 base meshes of blender.org (ArtSource/Scans/ouroth_body.npz and ouroth_bones.npz)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creatures import *
import json
OUT = f"{ROOT}/Saved/Agents/Ouroth/work/"; SCAN = f"{ROOT}/ArtSource/Scans/"
SIDE = (("l", 1), ("r", -1)); IP = np.interp; Z3 = A3(0, 0, 1)
SKIN, CHAR, BONE, GOLD, FLESH, TENT, STONE, STEEL, CLOTH, CLOTH2, BLACK = ["Ouroth_" + x for x in ("Skin", "Horn", "Bone", "Gold", "Flesh", "Tent", "Stone", "Steel", "Cloth", "Cloth2", "Black")]
G = {k: "Ouroth_Glow" + k for k in ("Core", "White", "Ember", "Arc", "Time", "Void", "Blood", "Leaf")}

# ---------------------------------------------------------------- The body of the scan (metres) and the giant
CUT = .925  # The scan is cut at the hips: tentacles grow from there.
CZ = [CUT, 1.05, 1.18, 1.30, 1.42, 1.475, 1.53]  # Heights of the scan along the trunk, and where the giant has them.
CP = A3([0, .16, 1.62], [0, .13, 2.32], [0, .12, 3.10], [0, .02, 3.88], [0, -.30, 4.62], [0, -.72, 5.02], [0, -1.18, 5.30])
YC = [.012, .0, .0, .004, .012, -.004, -.02]; SX = [4.9, 4.7, 5.9, 7.0, 7.1, 6.8, 6.6]; SY = [5.4, 5.2, 6.3, 7.0, 6.6, 6.6, 6.6]
_c = CubicSpline(CZ, CP)
def trunk(V):
    """Bends and widens the trunk of the scan along the back of the giant."""
    z = V[:, 2]; q = np.clip(z, CZ[0] - .03, CZ[-1] + .02); T = unit(_c(q, 1)); X = np.tile([1., 0, 0], (len(V), 1)); N = np.cross(T, X); return _c(q) + X * (V[:, 0] * IP(z, CZ, SX))[:, None] + N * ((V[:, 1] - IP(z, CZ, YC)) * IP(z, CZ, SY))[:, None] + T * ((z - q) * 6.)[:, None]
HS = A3(0, -.02, 1.533); HP = A3(0, -1.20, 5.36); HK = A3(7.3, 7.9, 7.9); TILT = math.radians(9)  # Head: hinge of the jaw in the scan, its place, its size; the giant looks down on people.
RH = np.array(Matrix.Rotation(TILT, 3, "X"))
def headmap(V): return ((V - HS) * HK) @ RH.T + HP
def fr(u, up): u = unit(u); v = unit(np.cross(up, u)); return np.stack([u, v, np.cross(u, v)], -2)
class Chain:
    """A limb of the scan carried to a limb of the giant. Joints with a direction that turns with the limb, and a thickness."""
    def __init__(s, src, su, dst, du, k, soft): s.p, s.su, s.q, s.du, s.k, s.soft = [np.asarray(x, float) for x in (src, su, dst, du, k, soft)]
    def seg(s, i, V):
        p, q, P, Q = s.p[i], s.p[i + 1], s.q[i], s.q[i + 1]; L = np.linalg.norm(q - p); d = (q - p) / L; t = np.clip((V - p) @ d / L, 0, 1)[:, None]; A = fr(np.tile(d, (len(V), 1)), s.su[i] * (1 - t) + s.su[i + 1] * t); D = np.tile(unit(Q - P), (len(V), 1)); B = fr(D, s.du[i] * (1 - t) + s.du[i + 1] * t)
        l = np.einsum("nij,nj->ni", A, V - p); K = s.k[i] * (1 - t[:, 0]) + s.k[i + 1] * t[:, 0]; l *= np.stack([np.where((l[:, 0] >= 0) & (l[:, 0] <= L), np.linalg.norm(Q - P) / L, K), K, K], 1); l[:, 0] += np.where(l[:, 0] > 0, 0, 0); over = (V - p) @ d - L; l[:, 0] = np.where(over > 0, np.linalg.norm(Q - P) + over * K, l[:, 0]); return np.einsum("nij,ni->nj", B, l) + P
    def weights(s, V):
        n = len(s.p) - 1; c = [np.ones(len(V))]
        for i in range(1, n): b = unit(unit(s.p[i] - s.p[i - 1]) + unit(s.p[i + 1] - s.p[i])); c.append(smooth(-s.soft[i], s.soft[i], (V - s.p[i]) @ b))
        c.append(np.zeros(len(V))); W = []; r = np.ones(len(V))
        for i in range(n): W.append(r * (1 - c[i + 1])); r = r * c[i + 1]
        return np.stack(W, 1)
    def __call__(s, V): W = s.weights(V); return sum(W[:, i, None] * s.seg(i, V) for i in range(len(s.p) - 1)), W
# Left arm of the scan. Right side of the giant: mirror.
SH, EL, WR = A3(.187, .002, 1.372), A3(.302, .006, 1.072), A3(.373, -.060, .885); HN = unit(A3(.887, -.09, .454)); MC = A3(.413, -.108, .795)  # Shoulder, elbow, wrist, back of the hand, middle of the knuckles.
P_SH = trunk(SH[None])[0]; P_EL = A3(2.62, .42, 3.02); P_WR = A3(2.40, -1.72, .64); P_MC = A3(2.32, -2.46, .30)
ARM = Chain([SH, EL, WR, MC], [(.5, 1, 0), (.3, 1, .1), HN, HN], [P_SH, P_EL, P_WR, P_MC], [(.8, 1, .2), (1, .6, .3), (.10, -.55, .9), (0, .2, 1)], [7.6, 8.0, 8.2, 8.6], [0, .035, .022, 0])
U_EL = A3(2.30, 1.35, 5.75); U_WR = A3(1.62, .85, 7.42); U_MC = A3(1.40, .72, 7.98)  # The second pair of arms holds the wheel of worlds.
ARM2 = Chain([SH, EL, WR, MC], [(.5, 1, 0), (.3, 1, .1), HN, HN], [A3(.95, .42, 4.42), U_EL, U_WR, U_MC], [(.5, 1, -.5), (.9, .5, .2), (.6, -.8, .1), (.35, -1, .1)], [6.0, 5.4, 5.6, 6.4], [0, .035, .022, 0])
# Fingers, thumb first: joints in the scan, on the ground, and closed on the wheel.
FS = [A3([.368, -.100, .862], [.369, -.135, .835], [.369, -.1775, .8065]), *[np.stack([a, a + (b - a) * .45, a + (b - a) * .74, b]) for a, b in ((A3(.418, -.138, .803), A3(.4187, -.1690, .7405)), (A3(.423, -.109, .799), A3(.4326, -.1465, .7170)), (A3(.423, -.086, .794), A3(.4263, -.1155, .7110)), (A3(.4165, -.065, .785), A3(.4257, -.0626, .7205)))]]
def _f(x, y, ax, L): d = unit(A3(ax, -1, 0)); return np.stack([A3(x, y, .30), A3(x, y, .40) + d * L * .42, A3(x, y, .25) + d * L * .73, A3(x, y, .085) + d * L])
FD = [A3([1.98, -1.90, .46], [1.70, -2.16, .34], [1.40, -2.60, .10]), _f(1.98, -2.50, -.24, .82), _f(2.23, -2.56, -.03, 1.02), _f(2.48, -2.50, .18, .98), _f(2.71, -2.36, .48, .76)]
def _g(j): b = U_MC + A3(-.20 + .13 * j, -.02, .02 - .05 * j); L = (.8, 1, .95, .75)[j]; return np.stack([b, b + A3(-.06, .10, .30) * L, b + A3(-.09, .40, .36) * L, b + A3(-.10, .62, .10) * L])
FG = [A3([1.34, .80, 7.52], [1.12, .95, 7.68], [1.00, 1.30, 7.72]), *[_g(j) for j in range(4)]]
FING = list(zip(FS, FD)); FING2 = list(zip(FS, FG))
HALO = A3(0, 1.30, 5.55); HR = 2.42; TN = 10
def bones_():
    B = {"root": (None, (0, 0, 0), (0, 0, .8)), "body": ("root", (0, 0, 1.4), (0, 0, 2.2)), "spine": ("body", (0, .12, 2.25), (0, .05, 3.35)), "chest": ("spine", (0, .05, 3.40), (0, -.25, 4.7)), "neck": ("chest", (0, -.48, 4.80), (0, -1.10, 5.25)), "head": ("neck", (0, -1.12, 5.28), (0, -2.0, 5.75)), "jaw": ("head", tuple(headmap(A3(0, -.045, 1.530)[None])[0]), tuple(headmap(A3(0, -.14, 1.475)[None])[0])), "halo": ("chest", tuple(HALO), tuple(HALO + A3(0, .5, 0)))}
    for i in range(9): a = W2 * i / 9 + W2 / 4; o = HALO + A3(C(a), 0, S(a)) * HR; B[f"w{i}"] = ("halo", tuple(o), tuple(o + A3(0, .3, 0)))
    B["core"] = ("chest", (0, -.42, 3.72), (0, -.72, 3.72)); B["sew"] = ("chest", (0, -.75, 3.5), (0, -1.1, 3.5)); B["st_n"] = ("neck", (0, -.6, 5.2), (0, -.6, 5.4)); B["st_h"] = ("head", (0, -1.9, 5.8), (0, -2.1, 5.8))
    for n, s in SIDE:
        m = A3(s, 1, 1); f = lambda p: tuple(np.asarray(p) * m)
        B[f"clav_{n}"] = ("chest", f((.35, -.25, 4.55)), f(P_SH)); B[f"upper_{n}"] = (f"clav_{n}", f(P_SH), f(P_EL)); B[f"fore_{n}"] = (f"upper_{n}", f(P_EL), f(P_WR)); B[f"hand_{n}"] = (f"fore_{n}", f(P_WR), f(P_MC)); B[f"claw_{n}"] = (f"hand_{n}", f(P_MC), f(P_MC + A3(0, -.5, -.1))); B[f"st_{n}"] = (f"upper_{n}", f((P_SH + P_EL) / 2), f((P_SH + P_EL) / 2 + A3(0, 0, .3)))
        for j, F_ in enumerate(FING): 
            for k in range(len(F_[1]) - 1): B[f"f{j}{k}_{n}"] = (f"hand_{n}" if k == 0 else f"f{j}{k - 1}_{n}", f(F_[1][k]), f(F_[1][k + 1]))
        B[f"up2_{n}"] = ("chest", f(ARM2.q[0]), f(U_EL)); B[f"fo2_{n}"] = (f"up2_{n}", f(U_EL), f(U_WR)); B[f"ha2_{n}"] = (f"fo2_{n}", f(U_WR), f(U_MC))
        for j, F_ in enumerate(FING2):
            for k in range(len(F_[1]) - 1): B[f"g{j}{k}_{n}"] = (f"ha2_{n}" if k == 0 else f"g{j}{k - 1}_{n}", f(F_[1][k]), f(F_[1][k + 1]))
        h = headmap(A3(.052, -.050, 1.520)[None])[0]; B[f"mand_{n}"] = ("head", f(h), f(h + A3(-.02, -1.05, -.42)))
    for i in range(TN):
        for k in range(5): B[f"t{i}{k}"] = ("body" if k == 0 else f"t{i}{k - 1}", tuple(TJ[i][k]), tuple(TJ[i][k + 1]))
    return B
# Tentacles: they carry the weight, spread wide on the sides and behind, short in front so that people can stand there.
TJ = []
for i in range(TN):
    a = W2 * (i + .5) / TN; back = .5 - .5 * C(a); d = A3(S(a), -C(a), 0); tw = A3(-d[1], d[0], 0) * (1 if i % 2 else -1); R = 2.75 + 1.75 * back + .35 * (i % 3 == 0)
    TJ.append([d * .50 * (1, 1, 0) + A3(0, .12, 1.62), d * (1.02 + .15 * back) + A3(0, 0, .98), d * (.52 * R) + tw * .10 + A3(0, 0, .40), d * (.72 * R) + tw * .34 + A3(0, 0, .22), d * (.90 * R) + tw * .30 + A3(0, 0, .15), d * R - tw * .08 + A3(0, 0, .10)])

# ---------------------------------------------------------------- Mesh tools
def edges(F): E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); return np.unique(E, axis=0)
def relax(V, E, n, k=.5):
    c = np.bincount(E.ravel(), minlength=len(V)).astype(float)[:, None]; V = V.copy()
    for _ in range(n): s = np.stack([np.bincount(E[:, 0], V[E[:, 1], a], len(V)) + np.bincount(E[:, 1], V[E[:, 0], a], len(V)) for a in range(V.shape[1])], 1); V += (s / np.maximum(c, 1) - V) * k
    return V
def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], n)
    return unit(N)
def curve(V, F, n=1):
    """Bumps above zero, hollows below, in units of the edge length."""
    E = edges(F); N = normals(V, F); d = V[E[:, 1]] - V[E[:, 0]]; L = np.linalg.norm(d, axis=1) + 1e-9; h = np.bincount(E[:, 0], (d * N[E[:, 0]]).sum(1) / L, len(V)) + np.bincount(E[:, 1], (-d * N[E[:, 1]]).sum(1) / L, len(V)); h = -h / np.maximum(np.bincount(E.ravel(), minlength=len(V)), 1); return relax(h[:, None], E, n)[:, 0], N
def take(V, F, m, *more):
    """Keeps the faces whose three points are kept."""
    F = F[m[F].all(1)]; u, inv = np.unique(F, return_inverse=True); return (V[u], inv.reshape(-1, 3), *[x[u] for x in more])
def pieces(V, F):
    p = np.arange(len(V)); a = np.concatenate([F[:, :2], F[:, 1:]])
    while True:
        q = p.copy(); m = np.minimum(p[a[:, 0]], p[a[:, 1]]); np.minimum.at(q, a[:, 0], m); np.minimum.at(q, a[:, 1], m); q = q[q]
        if (q == p).all(): return p
        p = q
def big(V, F, *more): p = pieces(V, F); c = np.bincount(p[F[:, 0]], minlength=len(V)); return take(V, F, p == c.argmax(), *more)
def hem(V, F, n=24):
    """Smooths the line of a cut."""
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); e, c = np.unique(E, axis=0, return_counts=True); e = e[c == 1]; V = V.copy(); k = np.bincount(e.ravel(), minlength=len(V)); on = (k > 0)[:, None]
    for _ in range(n): s = np.stack([np.bincount(e[:, 0], V[e[:, 1], a], len(V)) + np.bincount(e[:, 1], V[e[:, 0], a], len(V)) for a in range(3)], 1); V = np.where(on, V * .5 + s / np.maximum(k, 1)[:, None] * .5, V)
    return V
def thin(V, F, W, tris):
    """Fewer triangles; the weights and masks W are read again on the old surface."""
    if len(F) <= tris: return V, F, W
    me = bpy.data.meshes.new("t"); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(o); d = o.modifiers.new("d", "DECIMATE"); d.ratio = tris / len(F); m2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); m2.calc_loop_triangles()
    v = np.empty(len(m2.vertices) * 3, np.float32); m2.vertices.foreach_get("co", v); v = v.reshape(-1, 3).astype(float); f = np.empty(len(m2.loop_triangles) * 3, np.int32); m2.loop_triangles.foreach_get("vertices", f); f = f.reshape(-1, 3); bpy.data.objects.remove(o)
    kd = KDTree(len(V)); [kd.insert(c, i) for i, c in enumerate(V)]; kd.balance(); w = np.zeros((len(v), W.shape[1]))
    for i, c in enumerate(v): r = kd.find_n(c, 3); k = np.array([1 / (q[2] + 1e-4) for q in r]); w[i] = (W[[q[1] for q in r]] * k[:, None]).sum(0) / k.sum()
    return v, f, w
def noise(P, f, seed=0):
    """Smooth value noise between -1 and 1."""
    P = np.asarray(P) * f + seed * 17.3; i = np.floor(P).astype(np.int64); u = P - i; u = u * u * (3 - 2 * u); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): h = (i[:, 0] + a) * 374761393 + (i[:, 1] + b) * 668265263 + (i[:, 2] + c) * 2147483647 + seed * 1274126177; h = (h ^ (h >> 13)) * 1274126177 & 0xffffffff; h = (h ^ (h >> 16)) & 0xffff; o = o + (h / 32767.5 - 1) * np.where(a, u[:, 0], 1 - u[:, 0]) * np.where(b, u[:, 1], 1 - u[:, 1]) * np.where(c, u[:, 2], 1 - u[:, 2])
    return o
def fbm(P, f, seed=0, o=4): return sum(noise(P, f * 2 ** i, seed + i) / 2 ** i for i in range(o)) / 1.6
def put(m, V, F, mat, W, uvk=.45, wear=1., glow=None, dark=None, k=3.):
    """Adds a surface with its curvature in the vertex colours; box projection for the textures. W: bone name, or matrix over the bones."""
    h, N = curve(V, F); a = len(m.f); c = np.stack([np.clip(h * k, 0, 1) * wear, 1 - np.clip(-h * k * 1.1, 0, .85), np.zeros(len(V)) if glow is None else glow, np.zeros(len(V))], 1)
    if dark is not None: c[:, 1] *= 1 - dark
    m.raw(V, [tuple(x) for x in F.tolist()], V[:, :2], mat, W, np.clip(c, 0, 1)); m.boxed.append((a, len(m.f), uvk)); return N
def bw(m, d):
    W = np.zeros((len(next(iter(d.values()))), len(m.gn)))
    for n, x in d.items(): W[:, m.gn.index(n)] += x
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)
def tree(V, F): return BVHTree.FromPolygons([Vector(p) for p in V], [tuple(t) for t in F.tolist()])
def snap(b, P, lift=0.):
    o, N = [], []
    for p in P:
        l, q, *_ = b.find_nearest(Vector(p)); l, q = np.array(l), np.array(q); o.append(l + q * lift); N.append(q)
    return np.array(o), np.array(N)
def spike(m, p, d, L, r, w, mat=BONE, bow=.25, n=9, up=None):
    p = np.asarray(p, float); d = unit(d); up = (Z3 - d * d[2]) if up is None else np.asarray(up, float); T = np.linspace(0, 1, 9); m.t([p - d * r * .6 + d * L * t + up * bow * L * t * t for t in T], r * (1 - T) ** .75 * (1 + .06 * np.sin(T * 30)) + .002, mat, w, n, wear=.7)
def staples(m, P, N, w, step=.20, size=.17, r=.022, bvh=None, seed=7, strain=None):
    """Gold thread across a wound. strain: height of the thread over the skin, it is stretched."""
    P, N = np.asarray(P), np.asarray(N); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); rng = np.random.default_rng(seed); last = None
    for q in np.arange(step * .5, s[-1], step):
        i = int(np.clip(np.searchsorted(s, q) - 1, 0, len(P) - 2)); a = unit(P[min(i + 2, len(P) - 1)] - P[max(i - 2, 0)]); c = P[i] + (P[i + 1] - P[i]) * ((q - s[i]) / max(s[i + 1] - s[i], 1e-6)); n = N[i]; x = unit(np.cross(n, a) + a * rng.uniform(-.45, .45)); L = size * rng.uniform(.8, 1.25); h = .045 if strain is None else strain; ends = [c - x * L, c + x * L]
        if bvh: ends = [e + (np.array(bvh.find_nearest(Vector(e))[0]) - e) for e in ends]
        if np.linalg.norm(ends[0] - ends[1]) > L * 2.6: continue
        T = np.linspace(-1, 1, 8); A = [(ends[0] * (1 - t) + ends[1] * (1 + t)) / 2 + n * (h * (1 - t ** 4) + r * .4) for t in T]; A[0] -= n * r * 2.4; A[-1] -= n * r * 2.4; m.t(A, r, GOLD, w, 6, wear=.9)
        for e in ends: m.e(e - n * r * .5, (r * 1.75,) * 3, FLESH, w, 6)  # The skin swells where the thread goes in.
        if last is not None and np.linalg.norm(last - ends[0]) < step * 3: m.t([last - n * r, (last + ends[0]) / 2 + n * h * .5, ends[0] - n * r], r * .7, GOLD, w, 6, wear=.9)
        last = ends[1]

class Beast(Creature):
    """Glowing pieces are lit by the blue channel of the vertices: it is one by default on them."""
    def grid(s, G_, mat, w, **k):
        if "Glow" in mat: k.setdefault("glow", 1.)
        super().grid(G_, mat, w, **k)
    def ring(s, c, r, w_, mat, w, axis="y", n=48, tilt=0., sq=1., **k):
        a = np.linspace(0, W2, n); x, y = np.cos(a) * r, np.sin(a) * r * sq
        P = np.stack({"y": (x, y * S(tilt), y * C(tilt)), "z": (x, y * C(tilt), y * S(tilt)), "x": (x * S(tilt), x * C(tilt), y)}[axis], -1); s.t(P + np.asarray(c), w_, mat, w, 10, **k)
    def box(s, c, sz, mat, w, frame=None, bevel=.12, **k):
        """Box with cut edges: few triangles, there are two hundred of them."""
        h = np.asarray(sz, float) / 2; b = min(h) * min(.5, bevel * 1.2 + .06); L = []
        for z, q in ((-h[2], None), (-h[2], b), (-h[2] + b, 0), (h[2] - b, 0), (h[2], b), (h[2], None)): L.append([(0, 0, z)] * 9 if q is None else [(x * (h[0] - (q if q else 0) - (b if i else 0)), y * (h[1] - (q if q else 0) - (0 if i else b)), z) for x, y, i in ((1, -1, 0), (1, 1, 0), (1, 1, 1), (-1, 1, 1), (-1, 1, 0), (-1, -1, 0), (-1, -1, 1), (1, -1, 1), (1, -1, 0))])
        P = np.array(L).transpose(1, 0, 2); P = P if frame is None else P @ np.asarray(frame); k.setdefault("thick", 0); s.grid(P + np.asarray(c), mat, w, closed=True, **k)
