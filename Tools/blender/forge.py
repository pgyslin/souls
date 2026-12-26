"""Workshop for the playable characters: forged plates with rolled rims and chased bands, simulated cloth, straps, buckles, scans.
Every piece ends as plain arrays in a Hero, which computes wear and occlusion and exports one skeletal mesh.
UV0 is in metres, UV1 follows the ornament strips, UV2 holds an emblem square, UV3 is (dirt, tone of the piece)."""
import sys, os, hashlib, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
import bmesh
from mathutils import Matrix
from mathutils.kdtree import KDTree
import json
CACHE = ROOT + "/Saved/cloth_cache/"; SCANS = ROOT + "/ArtSource/Scans/"
A = lambda *x: np.array(x, float)
UP_ = A(0, 0, 1)
def lerp(a, b, t): return a + (b - a) * t
def frame(z, x=None):
    """Rows X, Y, Z of a frame whose Z is given and whose X is as close as possible to x."""
    z = unit(A(*z)); x = A(*x) if x is not None else (A(1, 0, 0) if abs(z[0]) < .8 else A(0, 1, 0)); x = unit(x - z * x.dot(z)); return np.stack([x, np.cross(z, x), z])
def noise3(P, scale, seed=0):
    """Smooth value noise between -1 and 1."""
    q = np.asarray(P, float) / scale + seed * 17.31 + 1000; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f); out = 0.
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = (i[..., 0] + a) * 374761393 + (i[..., 1] + b) * 668265263 + (i[..., 2] + c) * 2147483647 + seed * 1274126177; h = (h ^ (h >> 13)) * 1274126177; h = (h ^ (h >> 16)) & 0xffff
                out = out + h / 32767.5 * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return out - 1
def fbm(P, scale, seed=0, n=3): return sum(noise3(P, scale / 2 ** k, seed + k) / 2 ** k for k in range(n)) / (2 - 2. ** (1 - n))

# --- Surfaces: functions of two lists of parameters. ---
def surf(P, closed=False):
    """Smooth surface through a net of points; closed joins the first and last rows."""
    P = np.asarray(P, float); m, n = P.shape[:2]
    if closed: k = min(4, m - 1); Q = np.concatenate([P[-1 - k:-1], P, P[1:1 + k]]); tu = (np.arange(len(Q)) - k) / (m - 1)
    else: Q = P; tu = np.linspace(0, 1, m)
    tv = np.linspace(0, 1, n); a = CubicSpline(tu, Q.reshape(len(Q), -1)) if len(Q) > 2 else None
    def f(u, v):
        G = (a(np.asarray(u, float)) if a else Q.reshape(2, -1)[0] + (Q.reshape(2, -1)[1] - Q.reshape(2, -1)[0]) * np.asarray(u, float)[:, None]).reshape(len(u), n, 3)
        if n == 2: return G[:, :1] + (G[:, 1:] - G[:, :1]) * np.asarray(v, float)[None, :, None]
        return CubicSpline(tv, G.transpose(1, 0, 2).reshape(n, -1))(np.asarray(v, float)).reshape(len(v), len(u), 3).transpose(1, 0, 2)
    return f
def curve(P, n, closed=False):
    """n points evenly spaced along a smooth curve."""
    P = np.asarray(P, float)
    if closed: P = np.concatenate([P[-3:], P, P[:4]])
    d = np.concatenate([[0], np.cumsum(np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-6))]); f = CubicSpline(d, P) if len(P) > 2 else (lambda x: P[0] + (P[1] - P[0]) * (np.asarray(x) / d[-1])[:, None])
    a, b = (d[3], d[-4]) if closed else (0, d[-1]); x = np.linspace(a, b, 400); Q = f(x); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); return f(np.interp(np.linspace(0, L[-1], n), L, x))
class Loft:
    """Tube around a curved axis. At each station: front, back, left and right radii, squareness and a keel on the front.
    The angle is 0 in front, a quarter turn on the left of the wearer, a half turn behind."""
    def __init__(s, C, front, R, sq=1., keel=0., kw=.18, side=None):
        s.C = np.asarray(C, float); n = len(s.C); T = unit(np.gradient(s.C, axis=0)); f = np.broadcast_to(np.asarray(front, float), (n, 3)); s.F = unit(f - T * (f * T).sum(1, keepdims=True)); q = np.cross(T, s.F); s.S = q if side is None else q * np.sign((q * np.asarray(side, float)).sum(1, keepdims=True))
        s.R = np.broadcast_to(np.asarray(R, float), (n, 4)).copy(); s.sq = np.broadcast_to(np.asarray(sq, float), (n,)); s.k = np.broadcast_to(np.asarray(keel, float), (n,)); s.kw = kw; s.t = np.linspace(0, 1, n)
    def at(s, v):
        z = np.concatenate([s.C, s.F, s.S, s.R, s.sq[:, None], s.k[:, None]], 1); q = CubicSpline(s.t, z)(np.asarray(v, float)); return q[:, :3], unit(q[:, 3:6]), unit(q[:, 6:9]), q[:, 9:13], q[:, 13], q[:, 14]
    def __call__(s, th, v, off=0.):
        """th: angles in radians, v: positions along the axis, both lists. Returns a net of points."""
        C, F, S, R, p, k = s.at(v); th = np.asarray(th, float)[:, None]; c, n = np.cos(th), np.sin(th); pw = lambda x: np.sign(x) * np.abs(x) ** p[None]; a = np.where(c >= 0, R[None, :, 0], R[None, :, 1]) + off; b = np.where(n >= 0, R[None, :, 2], R[None, :, 3]) + off
        w = (th + PI) % (2 * PI) - PI; f = pw(c) * a + k[None] * np.exp(-(np.sqrt(w * w + .0016) - .04) / s.kw); return C[None] + F[None] * f[..., None] + S[None] * (pw(n) * b)[..., None]
    def patch(s, a0, a1, v0=0., v1=1., off=0., corner=0.):
        """Part of the tube as a surface. The bounds may be functions of the other parameter; corner rounds the four corners."""
        A0, A1, V0, V1 = (x if callable(x) else (lambda t, x=x: np.full_like(np.asarray(t, float), x)) for x in (a0, a1, v0, v1))
        def f(u, v):
            u, v = np.asarray(u, float), np.asarray(v, float); m, n = len(u), len(v); lo, hi = [np.broadcast_to(np.asarray(q(u), float), (m,)) for q in (V0, V1)]
            # Dense lookup, so that the bounds can bend freely.
            gv = np.linspace(-.02, 1.02, 90); ga = np.linspace(-2 * PI, 2 * PI, 481); N = s(ga, gv, off if not callable(off) else 0.)
            VV = lo[:, None] + (hi - lo)[:, None] * v[None]; a, b = [np.broadcast_to(np.asarray(q(v), float), (n,)) for q in (A0, A1)]
            if corner: sh = corner * (1 - np.sqrt(1 - np.clip((np.abs(2 * v - 1) - .5) / .5, 0, 1) ** 2)); mid = (a + b) / 2; a, b = mid + (a - mid) * (1 - sh), mid + (b - mid) * (1 - sh)
            AA = a[None] + (b - a)[None] * u[:, None]
            x = np.clip((AA + 2 * PI) / (4 * PI) * 480, 0, 479.999); y = np.clip((VV + .02) / 1.04 * 89, 0, 88.999); i, j = x.astype(int), y.astype(int); fx, fy = (x - i)[..., None], (y - j)[..., None]
            def cr(p0, p1, p2, p3, t): return .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)
            I = lambda k: np.clip(i + k, 0, 480); J = lambda k: np.clip(j + k, 0, 89); return cr(*[cr(*[N[I(k), J(l)] for l in (-1, 0, 1, 2)], fy) for k in (-1, 0, 1, 2)], fx)
        return f
def limb(b, a, c, front, n=9, pad=.0, ext=(0., 0.), side=None, rays=5):
    """Loft fitted on the body between two joints."""
    p, q = np.asarray(a, float), np.asarray(c, float); d = q - p; p, q = p - d * ext[0], q + d * ext[1]; T = unit(q - p); C = p + (q - p) * np.linspace(0, 1, n)[:, None]; F = unit(A(*front) - T * A(*front).dot(T)); S = np.cross(T, F); S = S if side is None else S * np.sign(S.dot(A(*side))); R = np.zeros((n, 4))
    for i, o in enumerate(C):
        for k, e in enumerate((F, -F, S, -S)):
            r = [b.radius(o, unit(e + (F if k > 1 else S) * w), .25, np.nan) for w in np.linspace(-.35, .35, rays)]; R[i, k] = np.nanmean(r) if np.isfinite(r).any() else np.nan
    for k in range(4): g = np.isfinite(R[:, k]); R[:, k] = np.interp(np.arange(n), np.arange(n)[g], R[g, k]) if g.any() else .06
    return Loft(C, F, R + pad, side=S)

def seg_dist(G, P):
    """Distance from a net of points to a broken line."""
    G, P = np.asarray(G, float), np.asarray(P, float); d = np.full(G.shape[:-1], 9.)
    for a, b in zip(P, P[1:]): ab = b - a; t = np.clip(((G - a) @ ab) / max(ab @ ab, 1e-12), 0, 1); d = np.minimum(d, np.linalg.norm(G - a - t[..., None] * ab, axis=-1))
    return d
def scar(P, depth=.0024, width=.0028, base=None, jag=.0035, seed=1, wear=.9):
    """Relief of a crack along a broken line, on top of another relief; the metal is bare around it."""
    P = curve(P, 26); P = P + np.random.default_rng(seed).normal(size=P.shape) * jag * np.array([1, .2, 1]) * np.sin(np.linspace(0, PI, 26))[:, None] ** .3
    def f(u, v, e, G): d = seg_dist(G, P); r = -depth * np.exp(-(d / width) ** 2) + depth * .35 * np.exp(-((d - width * 2.1) / width) ** 2); X = wear * np.exp(-(d / (width * 2.2)) ** 2); b = base(u, v, e, G) if base else 0.; b, X0 = b if isinstance(b, tuple) else (b, 0.); return b * (1 - np.exp(-(d / (width * 2.5)) ** 2)) + r, np.clip(X + X0, 0, 1)
    return f
def cuts(lines, depth=.0035, width=.0030, base=None):
    """Blows of a blade: straight V shaped grooves that take the paint away."""
    def f(u, v, e, G):
        b = base(u, v, e, G) if base else 0.; b, X = b if isinstance(b, tuple) else (b, 0.)
        for a, c in lines: a, c = np.asarray(a, float), np.asarray(c, float); ab = c - a; t = np.clip(((G - a) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(G - a - t[..., None] * ab, axis=-1); k = np.sin(np.clip(t, .02, .98) * PI) ** .5; b = b - depth * k * np.maximum(0, 1 - d / (width * k)) + depth * .3 * np.exp(-((d - width * 1.3) / (width * .5)) ** 2) * k; X = np.maximum(X, 1.0 * smooth(width * 1.9, width * .8, d))
        return b, X
    return f
def groove(lines, depth=.0035, width=.0055, base=None):
    """Soft hollows along broken lines, to be dressed with Hero.gash."""
    def f(u, v, e, G):
        b = base(u, v, e, G) if base else 0.; b, X = b if isinstance(b, tuple) else (b, None)
        for P in lines: d = seg_dist(G, P); b = b * (1 - .92 * np.exp(-(d / (width * 2.4)) ** 4)) - depth * np.exp(-(d / width) ** 2)
        return b if X is None else (b, X)
    return f
# --- Collector ---
class Hero:
    def __init__(s, body, name="Hero"): s.b, s.name = body, name; s.gn = body.gn if body else ["root"]; s.P = []; s.mats = []; s.t0 = time.time(); s.q = 1.7; s.mud = .5 if body else 0.; s.fires, s.soots = [], []
    def slot(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def wt(s, w, V):
        n = len(V)
        if isinstance(w, str): a = np.zeros((n, len(s.gn)), np.float32); a[:, s.gn.index(w)] = 1; return a
        if isinstance(w, dict):
            a = np.zeros((n, len(s.gn)), np.float32)
            for g, x in w.items(): a[:, s.gn.index(g)] = np.asarray(x).reshape(-1)
            return a / np.maximum(a.sum(1, keepdims=True), 1e-6)
        if callable(w): return s.wt(w(V), V)
        if isinstance(w, (list, tuple)): return s.b.weights(V, list(w)).astype(np.float32)
        if w is None: return s.b.weights(V).astype(np.float32)
        return np.asarray(w, np.float32)
    def add(s, V, L, T, U, mat, w, U1=None, U2=None, wear=None, glow=None, sway=None, dirt=0., tone=None, weark=1., sharp=35., hide=False, tag=None, nv=None, occ=None, mark=None):
        """V vertices, L vertex of every loop, T loops per face, U UV per loop, mat a slot name or one index per face. nv imposes the normals (hair shaded as a mass), occ the occlusion."""
        V = np.asarray(V, float); L = np.asarray(L, np.int64); T = np.asarray(T, np.int64)
        if U1 is None and isinstance(mat, str) and mat.endswith("Trim") and len(L): q = np.asarray(U, float).reshape(-1, 2); h = max(np.ptp(q[:, 1]), 1e-4); U1 = np.stack([q[:, 0] / (h * 8), (q[:, 1] - q[:, 1].min()) / h], 1) if h < .07 else None
        used = np.zeros(len(V), bool); used[L] = True; W = s.wt(w, V)
        ar = lambda x, d=0.: np.broadcast_to(np.asarray(d if x is None else x, float), (len(V),)).copy(); at = [ar(wear), ar(glow), ar(sway), ar(dirt)]
        if not used.all(): m = np.cumsum(used) - 1; V, W, L = V[used], W[used], m[L]; at = [x[used] for x in at]; nv, occ = (x if x is None else np.asarray(x)[used] for x in (nv, occ))
        M = np.full(len(T), s.slot(mat)) if isinstance(mat, str) else np.asarray(mat); Z = np.zeros((len(L), 2)); s.P.append(dict(V=V, L=L, T=T, U=np.asarray(U, float).reshape(-1, 2), U1=Z if U1 is None else U1, U2=Z - 1 if U2 is None else U2, M=M, W=W, a=at, tone=len(s.P) * .381966 % 1 if tone is None else tone, wk=weark, sharp=sharp, hide=hide, tag=tag, by=s.caller(), nv=nv, occ=occ, small=occ is not None, mark=mark)); return s.P[-1]
    def caller(s):
        f = sys._getframe(2)
        while f and f.f_code.co_name in ("sheet", "stamp", "band", "tube", "take", "rivets", "plate", "add", "strap", "<listcomp>", "lames", "cloth", "roundel"): f = f.f_back
        return f.f_code.co_name if f else "?"
    def mirror(s, start=0, parts=None):
        """Right side copies of the pieces added since `start`."""
        sw = [s.gn.index(g[:-2] + ("_r" if g.endswith("_l") else "_l")) if g.endswith(("_l", "_r")) else i for i, g in enumerate(s.gn)]
        for p in list(parts if parts is not None else s.P[start:]):
            q = dict(p); q["V"] = p["V"] * [-1, 1, 1]; st = np.concatenate([[0], np.cumsum(p["T"])]); L = len(p["L"]); r = np.repeat(st[:-1] + st[1:] - 1, p["T"]) - np.arange(L); q["L"] = p["L"][r]; q["U"] = p["U"][r] + .37; q["U1"] = p["U1"][r]; q["U2"] = np.where(p["U2"][r] >= 0, p["U2"][r] * [-1, 1] + [1, 0], -1); q["W"] = p["W"][:, sw]; q["tone"] = (p["tone"] * 1.7 + .31) % 1; q["nv"] = None if p.get("nv") is None else p["nv"] * [-1, 1, 1]; g = p.get("net"); q["net"] = g and dict(g, G=g["G"] * [-1, 1, 1], N=g["N"] * [-1, 1, 1], V=g["V"] * [-1, 1, 1]); s.P.append(q)
    # --- Forged sheet ---
    def sheet(s, S, mat, w, closed=False, size=.0065, edges="uUvV", roll=.0021, band=0., trim=None, groove=0., thick=.0018, back="lip", relief=None, dents=.00035, out=None, tear=None, hem=0., uvs=1., U2=None, sharp=35., bandh=.0007, sway=None, dirt=0., glow=None, wearb=0., uvrot=False, probe=48, holes=(), respace=True, lining=None, uvw=None, warp=None, tuck=0., cuts=(), grain=(1., 1.), **k):
        """S(u, v) gives the surface. Edges named in `edges` get a rolled rim and, up to `band` metres, a raised strip of material `trim`. `tuck` pushes in the edge v=0, hidden under the piece above."""
        size = size * s.q; G = S(np.linspace(0, 1, probe), np.linspace(0, 1, probe)); Lu = np.linalg.norm(np.diff(G, axis=0), axis=2).sum(0).mean(); Lv = np.linalg.norm(np.diff(G, axis=1), axis=2).sum(1).mean(); r = roll; ed = [0.]
        if closed: edges = edges.replace("u", "").replace("U", "")
        if r: ed += [r * x for x in ((.15, .5, 1., 1.5, 1.85, 2.2, 2.7) if r > .0021 else (.3, 1., 1.7, 2.2))]
        if hem: ed += [hem * x for x in (.25, .6, .85, 1., 1.15)]
        if band: b0 = max(r * 2.7, 0); ed += list(np.linspace(b0, band - .0012, max(2, int((band - b0) / size) + 2))[1:]) + [band - .0005, band, band + .0008]
        if groove: ed += [groove + x for x in (-.0018, -.0009, 0, .0009, .0018)]
        ed = np.unique(np.round(ed, 6))
        def ticks(L, lo, hi, g=1.):
            a = ed if lo else A(0.); b = ed if hi else A(0.); lim = L * .48; a, b = a[a < lim], b[b < lim]; n = max(2, int((L - a[-1] - b[-1]) / (size * g)) + 1); return np.unique(np.concatenate([a, np.linspace(a[-1], L - b[-1], n), L - b[::-1]])) / L, a[-1], b[-1]
        (u, ua, ub), (v, va, vb) = ticks(Lu, "u" in edges, "U" in edges, grain[0]), ticks(Lv, "v" in edges, "V" in edges, grain[1])
        if holes: cutin = lambda t, L, c: np.unique(np.concatenate([t[np.abs(t[:, None] - c[None]).min(1) > .0009 / L], c, c - .0007 / L, c + .0007 / L])); u, v = cutin(u, Lu, np.unique([x for q in holes for x in q[:2]])), cutin(v, Lv, np.unique([x for q in holes for x in q[2:]]))
        if len(cuts): cuts = np.asarray(cuts, float); v = np.unique(np.concatenate([v[np.abs(v[:, None] - cuts[None]).min(1) > .0004 / Lv], cuts]))  # Rows that must exist, for turned profiles.
        G = S(u, v); nu, nv = G.shape[:2]; uu, vv = np.repeat(u[:, None], nv, 1), np.repeat(v[None], nu, 0)
        def even(G, x, t, L, a, b):
            # Row by row: x[i] is the parameter of column i; the borders a and b keep their real width.
            l = np.concatenate([np.zeros((1, G.shape[1])), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)]); d = t * L; H, y = G.copy(), x.copy()
            for j in range(G.shape[1]):
                n = l[-1, j]
                if n < 1e-4: continue
                k = min(1, .96 * n / max(a + b, 1e-9)); q = np.where(d <= a, d * k, np.where(d >= L - b, n - (L - d) * k, a * k + (d - a) / max(L - a - b, 1e-9) * (n - (a + b) * k))); [H.__setitem__((slice(None), j, c), np.interp(q, l[:, j], G[:, j, c])) for c in range(3)]; y[:, j] = np.interp(q, l[:, j], x[:, j])
            return H, y
        if respace and not len(holes) and (r or hem or band):
            if not closed and (ua or ub): G, uu = even(G, uu, u, Lu, ua, ub)
            if va or vb: H_, y_ = even(G.transpose(1, 0, 2), vv.T, v, Lv, va, vb); G, vv = H_.transpose(1, 0, 2), y_.T
            if closed: G[-1] = G[0]
        if warp is not None: G, uu = warp(G, uu)
        du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1)
        if closed: du[0] = du[-1] = (G[1] - G[-2]) / 2
        N = np.cross(du, dv); bad = np.linalg.norm(N, axis=2) < 1e-14; N = unit(N); c = G.reshape(-1, 3).mean(0) if out is None else np.asarray(out, float); q = G - c; f = 1.
        if (N * q).sum() < 0: N, f = -N, -1.
        if bad.any():
            for i, j in zip(*np.nonzero(bad)): jj = j + 1 if j < nv // 2 else j - 1; N[i, j] = N[:, jj].mean(0) if closed else N[i, jj]
            N = unit(N)
        su = np.concatenate([np.zeros((1, nv)), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)]); sv = np.concatenate([np.zeros((nu, 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1); big = np.full((nu, nv), 9.)
        E = np.stack([su if "u" in edges else big, su[-1:] - su if "U" in edges else big, sv if "v" in edges else big, sv[:, -1:] - sv if "V" in edges else big]); e = E.min(0); near = E.argmin(0); H = np.zeros((nu, nv))
        if r: H += np.sqrt(np.maximum(r * r - (e - r) ** 2, 0)) * (e < 2 * r) - r * .16 * np.exp(-((e - 2.45 * r) / (r * .3)) ** 2)
        if hem: H += hem * .10 * np.sin(np.clip(e / hem, 0, 1) * PI) ** .5 * (e < hem) - hem * .05 * np.exp(-((e - hem) / (hem * .12)) ** 2)
        if band: H += bandh * smooth(band + .0002, band - .0006, e) * (e > 2 * r)
        if groove: H -= .0009 * np.exp(-((e - groove) / .0009) ** 2)
        if tuck: H -= tuck * smooth(.36, .0, vv)
        X = np.zeros((nu, nv)); R = 0.
        if relief is not None:
            R = relief(uu, vv, e, G); R, X = R if isinstance(R, tuple) else (R, X); H = H + R * smooth(0, .004, e - (band or 2.4 * r)) if edges else H + R
        if dents: H = H + dents * (noise3(G, .055, 3) + .5 * noise3(G, .024, 5))
        V = G + N * H[..., None]; I = np.arange(nu * nv).reshape(nu, nv); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); fe = (e[:-1, :-1] + e[1:, 1:] + e[1:, :-1] + e[:-1, 1:]).ravel() / 4; keep = np.ones(len(Q), bool)
        if tear is not None: t = tear(uu, vv, G); keep = ~(t.ravel()[Q].mean(1) > .5)
        for a, b, c, d in holes: um, vm = (u[:-1] + u[1:]) / 2, (v[:-1] + v[1:]) / 2; keep &= ~((um[:, None] > a) & (um[:, None] < b) & (vm[None] > c) & (vm[None] < d)).ravel()
        gu, gv = np.broadcast_to(su.mean(1, keepdims=True), (nu, nv)), np.broadcast_to(sv.mean(0, keepdims=True), (nu, nv)); UV = np.stack([gv, gu] if uvrot else [gu, gv], -1).reshape(-1, 2) * uvs + len(s.P) * .173 % 1
        if uvw is not None: UV = np.asarray(uvw(G), float).reshape(-1, 2)
        M = np.full(len(Q), s.slot(mat)); T1 = np.zeros((nu * nv, 2))
        if band:
            m = fe < band - .0002
            if trim: M[m] = s.slot(trim)
            T1 = True
        Fq = Q[keep] if f > 0 else Q[keep][:, ::-1]; Mq = M[keep]; Vb = (G - N * thick).reshape(-1, 3); V = V.reshape(-1, 3); F, Mm = [Fq], [Mq]; off = nu * nv; col = np.zeros(2 * off)
        if back and thick:
            eg = np.concatenate([Fq[:, [0, 1]], Fq[:, [1, 2]], Fq[:, [2, 3]], Fq[:, [3, 0]]]); em = np.tile(Mq, 4); key = eg.min(1) * off + eg.max(1); wl = lambda a: I[0, a % nv] if closed else a
            if closed: g = np.where(eg >= I[-1, 0], eg - I[-1, 0], eg); key = g.min(1) * off + g.max(1)
            _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); bd = cnt[inv] == 1; ge = eg[:, 0] != eg[:, 1]; bd &= ge; B = eg[bd]; F.append(np.stack([B[:, 1], B[:, 0], B[:, 0] + off, B[:, 1] + off], 1)); Mm.append(em[bd])
            if back == "lip":
                dist = np.zeros(off, bool); dist[B.ravel()] = True
                for _ in range(5): h = dist[Fq].any(1); dist[Fq[h].ravel()] = True
                m = dist[Fq].all(1)
            else: m = np.ones(len(Fq), bool)
            F.append(Fq[m][:, ::-1] + off); Mm.append(np.full(m.sum(), s.slot(lining or mat)))
        F = np.concatenate(F); Mm = np.concatenate(Mm); L = F.ravel(); VV = np.concatenate([V, Vb]); UU = np.concatenate([UV, UV + [0, thick]])[L]; ts = np.zeros((len(L), 2))
        if T1 is True:
            lv = L % off; ef = E.reshape(4, -1)[:, F % off].mean(2); nf = np.repeat(ef.argmin(0), 4); iu, iv = lv // nv, lv % nv; ts = np.stack([np.select([nf == 0, nf == 1, nf == 2], [sv[0][iv], sv[-1][iv], su[:, 0][iu]], su[:, -1][iu]) / (band * 8), np.clip((E.reshape(4, -1)[nf, lv] - r * 2.2) / (band - r * 2.2), 0, 1)], -1)
        dup = lambda x: None if x is None else np.concatenate([np.broadcast_to(np.asarray(x(uu, vv) if callable(x) else x, float), (nu, nv)).ravel()] * 2)
        if U2 is not None: a = np.broadcast_to(U2(uu, vv, G), (nu, nv, 2)).reshape(-1, 2); U2 = np.concatenate([a, np.full_like(a, -1)])[L]
        W = s.wt(w, G.reshape(-1, 3)); s.last = dict(G=G, N=N, u=u, v=v, V=V.reshape(nu, nv, 3), e=e); wr = np.concatenate([(X + wearb).ravel() if np.ndim(X + wearb) else np.full(off, wearb), np.zeros(off)])
        p = s.add(VV, L, np.full(len(F), 4), UU, Mm, np.concatenate([W, W]), U1=ts, U2=U2, wear=wr, sway=dup(sway), glow=dup(glow), dirt=dup(dirt) if dirt is not None and (callable(dirt) or np.ndim(dirt)) else dirt, sharp=sharp, **k); p["grid"] = len(Fq); p["net"] = None if len(holes) else s.last; return p
    def pick(s, uu, vv, lift=0.):
        """Points and normals of the last sheet at the given parameters."""
        g = s.last; fi = lambda t, x: np.interp(x, t, np.arange(len(t))); x, y = fi(g["u"], np.asarray(uu, float)), fi(g["v"], np.asarray(vv, float)); i, j = np.minimum(x.astype(int), len(g["u"]) - 2), np.minimum(y.astype(int), len(g["v"]) - 2); a, b = (x - i)[:, None], (y - j)[:, None]
        q = lambda K: (K[i, j] * (1 - a) + K[i + 1, j] * a) * (1 - b) + (K[i, j + 1] * (1 - a) + K[i + 1, j + 1] * a) * b; N = unit(q(g["N"])); return q(g["V"]) + N * lift, N
    def rim(s, side, d, step, lo=0., hi=1.):
        """Even points at distance d from one edge of the last sheet, with their normals: rows of rivets."""
        g = s.last; k = {"u": 0, "U": -1, "v": 0, "V": -1}[side]; ax = 0 if side in "uU" else 1; G = g["G"]; ln = G[k] if ax == 0 else G[:, k]; t = g["v"] if ax == 0 else g["u"]; al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ln, axis=0), axis=1))]); n = max(2, int(al[-1] * (hi - lo) / step) + 1); x = np.interp(np.linspace(lo, hi, n) * al[-1], al, t)
        sp = np.linalg.norm(np.diff(G, axis=ax), axis=2).sum(ax).mean(); q = d / sp; q = q if k == 0 else 1 - q; return s.pick(np.full(n, q), x) if ax == 0 else s.pick(x, np.full(n, q))
    def suture(s, P, step=.017, size=.011, mat="Rivet", w=None, wire=.0013):
        """Gold staples across a crack drawn on the last sheet by scar(P)."""
        g = s.last; V, N = g["V"].reshape(-1, 3), g["N"].reshape(-1, 3); P = curve(P, max(3, int(np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1).sum() / step))); T = unit(np.gradient(P, axis=0)); rng = np.random.default_rng(3)
        for p, t in zip(P, T):
            i = np.linalg.norm(V - p, axis=1).argmin(); n = N[i]; c = V[i] + n * .0008; x = unit(np.cross(n, t) + t * rng.uniform(-.25, .25)); h = size * rng.uniform(.85, 1.15); a = np.linspace(-1, 1, 9); q = np.array([c + x * h * e + n * (.0030 * (1 - e ** 6) - .0012 * (abs(e) > .98)) for e in a]); s.tube(q, wire, mat, w, 6); s.stamp(PROP("ring"), [c + x * h - n * .0004, c - x * h - n * .0004], [n, n], mat, w, scale=wire * 1.85); s.stamp(PROP("stud"), [c + x * h - n * (wire * 1.35), c - x * h - n * (wire * 1.35)], [n, n], "Black", w, scale=wire * 1.35)
    def gash(s, P, width=.0045, mat="Wood", w=None, lip=.0011, deep=.0022, seed=1, jag=.0, taper=.55, step=.0022, core=None, shine=1.):
        """Crisp split laid in a groove of the last sheet: raised lips, bare material inside."""
        g = s.last; V, N = g["V"].reshape(-1, 3), g["N"].reshape(-1, 3); rng = np.random.default_rng(seed); P = curve(P, max(8, int(np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1).sum() / step))) if len(P) > 2 else np.linspace(A(*P[0]), A(*P[1]), max(8, int(np.linalg.norm(A(*P[1]) - A(*P[0])) / step))); n = len(P)
        T = unit(np.gradient(P, axis=0)); q, M = P.copy(), P * 0
        for i, p in enumerate(P): p = V[np.linalg.norm(V - p, axis=1).argmin()] * .5 + p * .5; d = np.linalg.norm(V - p, axis=1); j = np.argpartition(d, 12)[:12]; k = 1 / (d[j] + 1e-4); k /= k.sum(); m = unit((N[j] * k[:, None]).sum(0)); M[i] = m; q[i] = p + m * (((V[j] - p) @ m) * k).sum()
        # The soft hollow is filled back so that the lips stand on the untouched surface.
        sm = lambda a: np.stack([np.convolve(np.pad(a[:, c], 4, mode="edge"), np.ones(9) / 9, "valid") for c in range(3)], 1); q, M = sm(q), unit(sm(M)); X = unit(np.cross(M, T)); t = np.linspace(0, 1, n); wd = width * np.maximum(np.sin(np.clip(t, .004, .996) * PI), 0) ** taper; side = [1 + jag * np.interp(np.arange(n), np.arange(0, n + 3, 3), rng.normal(size=len(np.arange(0, n + 3, 3)))) for _ in (0, 1)]
        pr = [(-2.3, -.25), (-1.7, .35), (-1.15, 1.), (-.85, .7), (-.45, -.45), (0, -1.), (.45, -.45), (.85, .7), (1.15, 1.), (1.7, .35), (2.3, -.25)]; G = np.stack([q + X * (x * wd * side[int(x > 0)])[:, None] + M * ((y * (lip if y > 0 else deep) + .0009) * (wd / width) ** .5)[:, None] for x, y in pr], 1); m_ = len(pr); I = np.arange(n * m_).reshape(n, m_); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); W3 = G.reshape(-1, 3); z = W3[Q]
        if (np.cross(z[:, 2] - z[:, 0], z[:, 3] - z[:, 1]) * np.repeat(M[:-1], m_ - 1, 0)).sum() < 0: Q = Q[:, ::-1]
        al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); UV = np.stack(np.broadcast_arrays(np.array([x for x, _ in pr])[None] * width, al[:, None]), -1).reshape(-1, 2); wr = np.repeat(np.array([0, .25, 1, 1, .8, .5, .8, 1, 1, .25, 0.])[None], n, 0) * np.clip(.75 + .35 * noise3(G, .012, seed), 0, 1); last = s.last; mt = mat if core is None else np.where(np.isin(np.arange(len(Q)) % (m_ - 1), (3, 4, 5, 6)), s.slot(core), s.slot(mat)); s.add(W3, Q.ravel(), np.full(len(Q), 4), UV[Q.ravel()], mt, w, wear=wr.ravel() * shine, sharp=60., weark=.3); s.last = last
    def battle(s, by, blows=8, dents=5, seed=1, ln=(.018, .060), wd=(.0007, .0015), size=(.012, .026), deep=(.0012, .0030), slots=("Metal", "Metal2"), gate=None, lean=None, left=.65):
        """Marks of combat on pieces already built: cuts with bright lips and shallow dents, anywhere away from the rims."""
        rng = np.random.default_rng(seed); C = [p for p in s.P if p["by"] in by and p.get("net") and len(p["M"]) and s.mats[p["M"][len(p["M"]) // 2 if p["grid"] < 2 else p["grid"] // 2]].split("_")[-1] in slots]; ar = np.array([np.linalg.norm(p["net"]["G"][-1, -1] - p["net"]["G"][0, 0]) * .2 + np.ptp(p["net"]["G"].reshape(-1, 3), 0).max() ** 2 for p in C]); keep = s.last
        def spot():
            for _ in range(60):
                p = C[rng.choice(len(C), p=ar / ar.sum())]; g = p["net"]; i, j = rng.integers(0, g["G"].shape[0]), rng.integers(0, g["G"].shape[1]); c, n = g["V"][i, j], g["N"][i, j]
                if c[0] < 0 and rng.random() < left: continue
                if g["e"][i, j] > .016 and g["v"][j] > .30 * (len(g["v"]) < 26) and (gate is None or gate(c, n)): return p, g, c, n
            return None
        for _ in range(dents):
            q = spot()
            if q is None: continue
            p, g, c, n = q; r = rng.uniform(*size); d = np.linalg.norm(p["V"] - c, axis=1); p["V"] = p["V"] - n * (rng.uniform(*deep) * np.exp(-(d / r) ** 2))[:, None]
        for i in range(blows):
            q = spot()
            if q is None: continue
            p, g, c, n = q; f = frame(n, UP_); a = rng.uniform(.3, 1.2) * rng.choice([-1, 1]) if lean is None else rng.normal(lean, .25); d = f[0] * math.cos(a) + f[1] * math.sin(a); l = rng.uniform(*ln) / 2; s.last = g; w = p["W"].mean(0); s.gash([c - d * l, c + d * l], rng.uniform(*wd) * .72, s.mats[p["M"][p["grid"] // 2]], np.repeat((w / w.sum())[None], 1, 0) if False else (lambda V, w=w: np.repeat((w / w.sum())[None], len(V), 0)), lip=.0002, deep=.0011, seed=seed + i, jag=.30, taper=.8, shine=.5)
            for _ in range(rng.integers(0, 4)): o_ = (f[1] * math.cos(a) - f[0] * math.sin(a)) * rng.normal() * .012 + d * rng.normal() * .012; l2 = l * rng.uniform(.25, .7); s.gash([c + o_ - d * l2, c + o_ + d * l2], rng.uniform(.0004, .0008), s.mats[p["M"][p["grid"] // 2]], (lambda V, w=w: np.repeat((w / w.sum())[None], len(V), 0)), lip=.0001, deep=.0005, seed=seed + i * 7, jag=.2, taper=.8, shine=.4)
        s.last = keep
    # --- Objects ---
    def take(s, ob, mat, w, uvk=1., box=True, keep=False, **k):
        """Adds an evaluated Blender object. mat is a slot name or a list matching its material indices."""
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = ob.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg); me.transform(ob.matrix_world); V, L, T, U, M = arrays(me, box, uvk); bpy.data.meshes.remove(me)
        if not keep: bpy.data.objects.remove(ob)
        if not isinstance(mat, str): mat = np.array([s.slot(m) for m in mat])[np.minimum(M, len(mat) - 1)]
        return s.add(V, L, T, U, mat, w, **k)
    def stamp(s, m, P, N, mat, w, scale=1., X=None, spin=0., seed=0, **k):
        """Copies of a small mesh m=(V, L, T, U) at points P, Z along N."""
        V, L, T, U = m; P, N = np.asarray(P, float).reshape(-1, 3), unit(np.asarray(N, float).reshape(-1, 3)); n = len(P)
        if not n: return
        x = np.broadcast_to(np.asarray(X, float), (n, 3)).copy() if X is not None else np.where(np.abs(N[:, :1]) < .8, A(1, 0, 0), A(0, 1, 0)); x = unit(x - N * (x * N).sum(1, keepdims=True)); y = np.cross(N, x)
        if spin: a = np.random.default_rng(seed).uniform(0, 2 * PI, n)[:, None] * spin; x, y = x * np.cos(a) + y * np.sin(a), y * np.cos(a) - x * np.sin(a)
        sc = np.broadcast_to(np.asarray(scale, float), (n,))[:, None, None]; Q = P[:, None] + sc * (V[None, :, :1] * x[:, None] + V[None, :, 1:2] * y[:, None] + V[None, :, 2:] * N[:, None]); W = s.wt(w, P); W = np.repeat(W, len(V), 0)
        r = s.add(Q.reshape(-1, 3), (L[None] + np.arange(n)[:, None] * len(V)).ravel(), np.tile(T, n), np.tile(U, (n, 1)), mat, W, **k); r["small"] = np.max(scale) < .02 or m is PROP("buckle"); return r
    def rivets(s, side, d=.008, step=.03, r=.0032, mat="Trim", w=None, lo=0.02, hi=.98, m="rivet"): P, N = s.rim(side, d, step, lo, hi); s.stamp(PROP(m), P, N, mat, w, scale=r)
    def tube(s, P, r, mat, w, n=10, caps=True, closed=False, flat=1., up=None, twist=0., uvk=1., **k):
        """Round or flattened cord along a path."""
        P = np.asarray(P, float); m = len(P); T = np.gradient(P, axis=0)
        if closed: T[0] = T[-1] = P[1] - P[-2]
        T = unit(T); r = np.broadcast_to(np.asarray(r, float), (m,)); a = unit(np.cross(T[0], [0, 0, 1] if abs(T[0][2]) < .9 else [1, 0, 0])); th = np.linspace(0, 2 * PI, n + 1); G = np.zeros((m, n + 1, 3)); up = None if up is None else np.broadcast_to(np.asarray(up, float), (m, 3))
        for i in range(m):
            a = a if up is None else np.cross(up[i], T[i]); a = unit(a - T[i] * a.dot(T[i])); b = np.cross(T[i], a); q = th + twist * i; G[i] = P[i] + r[i] * (np.cos(q)[:, None] * a + flat * np.sin(q)[:, None] * b)
        al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); UV = np.stack(np.broadcast_arrays(al[:, None], th[None] / (2 * PI) * (2 * PI * r.mean())), -1).reshape(-1, 2) * uvk; I = np.arange(m * (n + 1)).reshape(m, n + 1); Q = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); L, F = Q.ravel(), np.full(len(Q), 4); V = G.reshape(-1, 3)
        if caps and not closed: L = np.concatenate([L, I[0, :n][::-1], I[-1, :n]]); F = np.concatenate([F, [n, n]])
        return s.add(V, L, F, UV[L], mat, w, **k)
    def band(s, P, N, width, thick, mat, w, stitch=None, holes=0, bevel=.0008, uvk=1., closed=False, crown=0., **k):
        """Strap along a path with normals N: rounded edges, optional stitches."""
        P = np.asarray(P, float); N = unit(P - P.mean(0)) if N is None else unit(np.asarray(N, float)); T = np.gradient(P, axis=0)
        if closed: T[0] = T[-1] = P[1] - P[-2]
        T = unit(T); N = unit(N - T * (N * T).sum(1, keepdims=True)); S = np.cross(N, T); wd = np.broadcast_to(np.asarray(width, float), (len(P),)) / 2; b = bevel
        def prof(i):
            h = wd[i]; return [(-h, 0), (-h, thick - b), (-h + b * .4, thick - b * .3), (-h + b * 1.4, thick), (-h * .45, thick + crown * .75), (0, thick + crown), (h * .45, thick + crown * .75), (h - b * 1.4, thick), (h - b * .4, thick - b * .3), (h, thick - b), (h, 0), (-h, 0)]
        G = np.stack([[P[i] + S[i] * x + N[i] * y for x, y in prof(i)] for i in range(len(P))]); m, n = G.shape[:2]; al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); ac = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1)
        I = np.arange(m * n).reshape(m, n); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)[:, ::-1]; UV = np.stack([np.repeat(al[:, None], n, 1), ac], -1).reshape(-1, 2) * uvk; q_ = G.reshape(-1, 3)[Q]; mid = np.repeat(P[:-1] + N[:-1] * thick / 2, n - 1, 0); turn = (np.cross(q_[:, 2] - q_[:, 0], q_[:, 3] - q_[:, 1]) * (q_.mean(1) - mid)).sum() < 0; Q = Q[:, ::-1] if turn else Q; L, F = Q.ravel(), np.full(len(Q), 4)
        if not closed: ends = [I[0, :-1], I[-1, :-1][::-1]]; L = np.concatenate([L] + ([e[::-1] for e in ends] if turn else ends)); F = np.concatenate([F, [n - 1, n - 1]])
        p = s.add(G.reshape(-1, 3), L, F, UV[L], mat, w, U1=np.stack([np.repeat(al[:, None], n, 1) / (wd.mean() * 16), np.clip((ac - ac[:, 1:2]) / np.maximum(ac[:, 9:10] - ac[:, 1:2], 1e-6), 0, 1)], -1).reshape(-1, 2)[L], **k)
        if stitch:
            for e in (-1, 1):
                q = P + S * (e * (wd - .0032))[:, None] + N * (thick + crown * .15); c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); x = np.arange(.003, c[-1] - .002, .0072); z = lambda K: np.stack([np.interp(x, c, K[:, i]) for i in range(3)], 1); s.stamp(PROP("stitch"), z(q), z(N), stitch, w if isinstance(w, str) else w, X=z(T), sharp=80.)
        return p
    def bvh(s, parts=None, tags=None):
        o = 0; V, F = [], []
        for p in (parts if parts is not None else [q for q in s.P if tags is None or q["tag"] in tags]):
            st = np.concatenate([[0], np.cumsum(p["T"])]); F += [tuple(p["L"][a:b] + o) for a, b in zip(st[:-1], st[1:])]; V.append(p["V"]); o += len(p["V"])
        return BVHTree.FromPolygons([Vector(c) for c in np.concatenate(V)], F)
    def cull(s, tag="under", far=.05, back=.03, skip=("under", "glove", "soft")):
        """Removes the clothing hidden under rigid pieces, and pushes back what would show through them."""
        tr = s.bvh([p for p in s.P if p["tag"] not in skip and not p["hide"]])
        for p in [p for p in s.P if p["tag"] == tag]:
            dip = np.zeros(len(p["V"]))
            V, L, T = p["V"], p["L"], p["T"]; st = np.concatenate([[0], np.cumsum(T)[:-1]]); n = np.cross(V[L[st + 1]] - V[L[st]], V[L[st + 2]] - V[L[st]]); N = np.zeros_like(V); [np.add.at(N, L[st + k], n) for k in range(3)]; N = unit(N); hid = np.zeros(len(V), bool)
            for i in range(len(V)):
                o, d = Vector(V[i]), Vector(N[i]); h = tr.ray_cast(o, -d, back)
                if h[0] is not None: dip[i] = h[3] + .009; hid[i] = True
                elif tr.ray_cast(o, d, far)[0] is not None: hid[i] = True
            V = V - N * s.spread(p, dip, 10, .93)[:, None]; fh = np.minimum.reduceat(hid[L].astype(int), st).astype(bool); show = np.zeros(len(V), bool)
            for _ in range(6): show[L[np.repeat(~fh, T)]] = True; fh &= ~np.maximum.reduceat(show[L].astype(int), st).astype(bool)
            k = ~fh; lk = np.repeat(k, T); used = np.zeros(len(V), bool); used[L[lk]] = True; m = np.cumsum(used) - 1; p.update(V=V[used], L=m[L[lk]], T=T[k], U=p["U"][lk], U1=p["U1"][lk], U2=p["U2"][lk], M=p["M"][k], W=p["W"][used], a=[x[used] for x in p["a"]])
    # --- End ---
    def merged(s):
        P = s.P; o = np.cumsum([0] + [len(p["V"]) for p in P]); V = np.concatenate([p["V"] for p in P]); L = np.concatenate([p["L"] + a for p, a in zip(P, o)]); c = lambda k: np.concatenate([p[k] for p in P]); at = [np.concatenate([p["a"][i] for p in P]) for i in range(4)]
        return V, L, c("T"), c("U"), c("U1"), c("U2"), c("M"), c("W"), at, np.concatenate([np.full(len(p["V"]), p["tone"]) for p in P]), np.concatenate([np.full(len(p["V"]), p["wk"]) for p in P]), np.concatenate([np.full(len(p["T"]), p["sharp"]) for p in P])
    def spread(s, p, x, n=12, keep=1.):
        """Diffuses a value over the vertices of a piece; with keep below 1 the peaks stay and lose that share at every step around them."""
        # The two borders of a closed sheet lie on each other without being joined: they count as one, otherwise the seam would open.
        _, first, tie = np.unique(np.round(np.asarray(p["V"], float) * 1e5).astype(np.int64), axis=0, return_index=True, return_inverse=True); tie = tie.ravel(); n_ = len(first); x = np.asarray(x, float); one = x.ndim == 1; x = x[:, None] if one else x; own = x; x = np.stack([np.bincount(tie, x[:, c], n_) for c in range(x.shape[1])], 1) / np.bincount(tie, minlength=n_)[:, None]
        if keep < 1: top = np.full((n_, own.shape[1]), -np.inf); np.maximum.at(top, tie, own); x = top
        L, T = tie[p["L"]], p["T"]; st = np.concatenate([[0], np.cumsum(T)[:-1]]); nx = np.arange(len(L)) + 1; nx[st + T - 1] = st; a, b = L, L[nx]; m = np.maximum(np.bincount(a, minlength=n_) + np.bincount(b, minlength=n_), 1)
        for _ in range(n):
            q = np.stack([(np.bincount(a, x[b, c], len(m)) + np.bincount(b, x[a, c], len(m))) / m for c in range(x.shape[1])], 1); x = np.maximum(x, q * keep) if keep < 1 else (x + q) / 2
        x = x[tie]; return x[:, 0] if one else x
    def settle(s, tags=("sleeve", "arm"), skip=("under", "glove", "sleeve", "arm", "soft"), far=.06):
        """Sleeves follow the plates and capelets that cover them, so that neither cuts through the other once the arms move."""
        for e in ("_l", "_r"):
            a, b = s.b.j["upperarm" + e], s.b.j["lowerarm" + e]; ax = b - a; ln = np.linalg.norm(ax); ax = ax / ln; near = lambda V: (np.linalg.norm(V - (a + ax * np.clip((V - a) @ ax, -.04, ln)[:, None]), axis=1) < .20)
            cov = [p for p in s.P if p["tag"] not in skip and not p["hide"] and not p["small"] and near(p["V"]).any()]
            if not cov: continue
            CV = np.concatenate([p["V"] for p in cov]); CW = np.concatenate([p["W"] for p in cov]); k = near(CV); CV, CW = CV[k], CW[k]; kd = KDTree(len(CV)); [kd.insert(c, i) for i, c in enumerate(CV)]; kd.balance(); tr = s.bvh(cov)
            for p in [p for p in s.P if p["tag"] in tags and np.sign(p["V"][:, 0].mean()) == np.sign(a[0])]:
                V = p["V"]; t = (V - a) @ ax; D = unit(V - (a + ax * t[:, None])); m = np.zeros(len(V)); C = np.zeros((len(V), CW.shape[1]))
                for i in np.nonzero(t < ln * .92)[0]:
                    h = tr.ray_cast(Vector(V[i] - D[i] * .012), Vector(D[i]), far)
                    if h[0] is not None: m[i] = 1.; C[i] = CW[kd.find(h[0])[1]]
                if m.sum() < 8: continue
                g = np.nonzero((C.sum(0) > 0) | (p["W"].sum(0) > 0))[0]; X = s.spread(p, np.concatenate([C[:, g] * m[:, None], m[:, None]], 1), 44); q = X[:, -1]; Y = X[:, :-1] / np.maximum(q, 1e-6)[:, None]; f = np.clip(np.maximum(smooth(.02, .55, q), m * smooth(.0, .35, q)), 0, 1)[:, None]; W = p["W"].copy(); W[:, g] = W[:, g] * (1 - f) + Y * f; p["W"] = (W / np.maximum(W.sum(1, keepdims=True), 1e-6)).astype(np.float32)
    def tuck_in(s, clip, t=0., gap=.0045, over=.008):
        """Corrects, in the pose the game shows most, what passes through its neighbour: sleeves go back under the plates, capelets rise above the sleeves. The correction is carried back to the bind pose."""
        try: M = s.bones(clip, t)
        except KeyError: print("@@ no clip", clip); return
        def posed(p): W = np.asarray(p["W"], float); W = W / np.maximum(W.sum(1, keepdims=True), 1e-9); A_ = (W @ M.reshape(len(M), 16)).reshape(-1, 4, 4); return np.einsum("nij,nj->ni", A_[:, :3, :3], p["V"]) + A_[:, :3, 3], A_[:, :3, :3]
        def shape(ps): return s.bvh([dict(p, V=posed(p)[0]) for p in ps])
        def normals(V, L, T): st = np.concatenate([[0], np.cumsum(T)[:-1]]); N = np.zeros_like(V); n = np.cross(V[L[st + 1]] - V[L[st]], V[L[st + 2]] - V[L[st]]); np.add.at(N, L, np.repeat(n, T, 0)); return unit(N)
        jp = lambda b: (M[s.gn.index(b)] @ np.append(s.b.j[b], 1))[:3]
        for e in ("_l", "_r"):
            sg = 1 if e == "_l" else -1; cov = [p for p in s.P if p["by"] == "pauldron" and not p["small"] and np.sign(p["V"][:, 0].mean()) == sg]; soft = [p for p in s.P if p["tag"] in ("sleeve", "arm") and np.sign(p["V"][:, 0].mean()) == sg]
            if not cov or not soft: continue
            tr = shape(cov); a, b = jp("upperarm" + e), jp("lowerarm" + e); ax = b - a; ln = np.linalg.norm(ax); ax = ax / ln
            for p in soft:
                V, A3 = posed(p); x = (V - a) @ ax; C = a + ax * np.clip(x, -.05, ln)[:, None]; D = V - C; r = np.linalg.norm(D, axis=1); D = D / np.maximum(r, 1e-6)[:, None]; d = np.zeros(len(V))
                for i in np.nonzero(x < ln * .95)[0]:
                    h = tr.ray_cast(Vector(C[i]), Vector(D[i]), r[i] + gap)
                    if h[0] is not None and r[i] - h[3] < .06: d[i] = r[i] - h[3] + gap
                if d.any(): d = np.minimum(s.spread(p, s.spread(p, d, 44, .965), 4), r * .7); p["V"] = p["V"] - np.linalg.solve(A3, (D * d[:, None])[..., None])[..., 0]; print(f"@@ tucked {p['tag']}{e} {int((d > 0).sum())} max {d.max() * 1000:.0f} mm")
        ov = [p for p in s.P if p["tag"] == "over"]; marks = sorted({p["mark"] or 0 for p in ov}); nk = jp("neck_01") * A(0, 1, 1) - A(0, 0, .05)
        for mk in marks:
            grp = [p for p in ov if (p["mark"] or 0) == mk]; tr = shape([q for q in s.P if q["tag"] == "sleeve" or (q["by"] == "pauldron" and not q["small"])] + [q for q in ov if (q["mark"] or 0) < mk]); Q = [posed(p) for p in grp]; VV = np.concatenate([q[0] for q in Q]); NN = np.concatenate([normals(q[0], p["L"], p["T"]) for q, p in zip(Q, grp)]); best = np.full(len(VV), 9.); C = np.zeros_like(VV)
            for e in ("_l", "_r"):  # Every point is moved away from the line neck, shoulder, elbow: a smooth direction, the same through the whole thickness.
                for a, b in ((nk, jp("upperarm" + e)), (jp("upperarm" + e), jp("lowerarm" + e))): ax = b - a; q_ = a + ax * np.clip((VV - a) @ ax / (ax @ ax), 0, 1)[:, None]; r = np.linalg.norm(VV - q_, axis=1); C = np.where((r < best)[:, None], q_, C); best = np.minimum(best, r)
            D = unit(VV - C); out_ = np.nonzero((NN * D).sum(1) > .2)[0]; _, f_ = np.unique(np.round(VV[out_] / .0085).astype(int), axis=0, return_index=True); S = out_[f_]; P, d_, r_ = VV[S], D[S], best[S]; need = np.zeros(len(S))
            for k in range(len(S)):
                o, z = C[S[k]], 0.
                for _ in range(12):
                    h = tr.ray_cast(Vector(o + d_[k] * z), Vector(d_[k]), r_[k] + .055 - z)
                    if h[0] is None: break
                    z += h[3] + 1e-4; need[k] = max(0., z + over - r_[k])
            if not (need > 0).any(): continue
            kd = KDTree(len(S)); [kd.insert(c, i) for i, c in enumerate(P)]; kd.balance(); nb = np.array([[q[1] for q in kd.find_n(c, 9)] for c in P]); d = need.copy()
            for _ in range(26): d = np.maximum(d, d[nb].mean(1) * .985)
            for _ in range(5): d = np.maximum(d[nb].mean(1), need * .9)
            mv = d_ * d[:, None]; o = 0
            for p, (V, A3) in zip(grp, Q):
                m = np.empty_like(V)
                for k, c in enumerate(V): q = kd.find_n(c, 4); w = np.array([1 / (x[2] + 1e-3) for x in q]); m[k] = (mv[[x[1] for x in q]] * w[:, None]).sum(0) / w.sum()
                p["V"] = p["V"] + np.linalg.solve(A3, m[..., None])[..., 0]
            print(f"@@ raised over {mk} {int((need > 0).sum())} of {len(S)} max {d.max() * 1000:.0f} mm")
    def pose(s, clip, t=0.):
        """Vertices as the game shows them in a clip: same skinning, computed here for the previews."""
        M = s.bones(clip, t); W = np.asarray(s.W, float); W = W / np.maximum(W.sum(1, keepdims=True), 1e-9); V = np.empty(len(s.ob.data.vertices) * 3, np.float32); s.ob.data.vertices.foreach_get("co", V); V = np.concatenate([V.reshape(-1, 3), np.ones((len(V) // 3, 1))], 1); A_ = (W @ M.reshape(len(M), 16)).reshape(-1, 4, 4); return np.einsum("nij,nj->ni", A_, V)[:, :3]
    def bones(s, clip, t=0.):
        """Skinning matrices of a clip, one per bone of the body."""
        for f in ("human", "attacks"):
            K = json.load(open(f"{ROOT}/ArtSource/Anims/{f}.json"))
            if clip in K: break
        else: raise KeyError(clip)
        B, R = K[clip]["bones"], json.load(open(f"{ROOT}/ArtSource/Reference/poses.json"))["ref"]; i = int(t * (K[clip]["frames"] - 1)); par = {b.name: b.parent.name if b.parent else None for b in s.b.arm.data.bones}; S = np.diag([1., -1, 1, 1]); done = {}
        def mat(p, q): x, y, z, w = q; M = np.eye(4); M[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]; M[:3, 3] = np.asarray(p) / 100; return M
        def world(b):
            if b not in done:
                l = R.get(b); m = np.eye(4) if l is None else mat(B[b]["p"][i], B[b]["q"][i]) if b in B else mat(l["l"][:3], l["l"][3:]); up = par.get(b); done[b] = m if up is None or up not in R else world(up) @ m
            return done[b]
        return np.stack([S @ world(b) @ np.linalg.inv(mat(R[b]["w"][:3], R[b]["w"][3:])) @ S if b in R else np.eye(4) for b in s.gn])
    def finish(s, ao=True, wear=1.):
        for p in s.P:  # Unreal refuses a whole mesh for one edge without length or one face without area.
            L, T, V = np.asarray(p["L"]), np.asarray(p["T"]), p["V"]; st = np.concatenate([[0], np.cumsum(T)[:-1]]).astype(int); nx = np.arange(len(L)) + 1; nx[st + T - 1] = st; z = np.linalg.norm(V[L] - V[L[nx]], axis=1) < 2e-6
            if z.any():
                to = np.arange(len(V)); a, b = np.minimum(L[z], L[nx][z]), np.maximum(L[z], L[nx][z])
                for _ in range(64):
                    old = to.copy(); m = np.minimum(to[a], to[b]); np.minimum.at(to, a, m); np.minimum.at(to, b, m); to = to[to]
                    if (to == old).all(): break
                L = to[L]; keep = L != L[nx]; n = np.add.reduceat(keep.astype(int), st); keep &= np.repeat(n > 2, T); p["L"] = L[keep]; p["T"] = n[n > 2]; p["M"] = np.asarray(p["M"])[n > 2]
                for q in ("U", "U1", "U2"): p[q] = np.asarray(p[q])[keep]
            L, T, V = p["L"], p["T"], p["V"]; big = np.nonzero(np.asarray(T) > 4)[0]
            if len(big):  # Corners that lie on a line or fold back leave an edge no triangle uses.
                st = np.concatenate([[0], np.cumsum(T)[:-1]]).astype(int); keep = np.ones(len(L), bool); T = np.array(T)
                for f in big:
                    q = list(range(st[f], st[f] + T[f]))
                    while len(q) > 3:
                        P = V[np.asarray(L)[q]]; a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P; sn = np.linalg.norm(np.cross(a, b), axis=1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-14); i = int(sn.argmin())
                        if sn[i] > 2e-3: break
                        keep[q.pop(i)] = False
                    T[f] = len(q)
                p["T"] = T
                for q in ("L", "U", "U1", "U2"): p[q] = np.asarray(p[q])[keep]
            if not len(p["T"]): continue
            L, T, V = p["L"], p["T"], p["V"]; st = np.concatenate([[0], np.cumsum(T)[:-1]]).astype(int); x = V[L] - np.repeat(V[L[st]], T, 0); nx = np.arange(len(L)) + 1; nx[st + T - 1] = st; ok = np.linalg.norm(np.add.reduceat(np.cross(x, x[nx]), st, axis=0), axis=1) > 2e-11
            if not ok.all():
                lk = np.repeat(ok, T); p["T"] = T[ok]
                for q in ("L", "U", "U1", "U2"): p[q] = np.asarray(p[q])[lk]
                p["M"] = np.asarray(p["M"])[ok]
        s.P = [p for p in s.P if len(p["T"])]
        by = {}
        for q in s.P: by[q["by"]] = by.get(q["by"], 0) + int((q["T"] - 2).sum())
        print("@@ triangles", ", ".join(f"{k} {v // 1000}k" for k, v in sorted(by.items(), key=lambda x: -x[1])))
        V, L, T, U, U1, U2, M, W, at, tone, wk, sh = s.merged(); me = bpy.data.meshes.new(s.name); fill(me, V, L, T); ob = bpy.data.objects.new(s.name, me); bpy.context.collection.objects.link(ob)
        for n, u in (("UV", U), ("Trim", U1), ("Emblem", U2)): me.uv_layers.new(name=n).data.foreach_set("uv", np.asarray(u, np.float32).ravel())
        me.polygons.foreach_set("material_index", M.astype(np.int32)); [me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m)) for m in s.mats]; me.update()
        N = np.empty(len(V) * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); ed = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ed); a, b = ed.reshape(-1, 2).T; d = V[b] - V[a]; ln = np.maximum(np.linalg.norm(d, axis=1), 1e-6); n = np.bincount(a, minlength=len(V)) + np.bincount(b, minlength=len(V))
        lap = (np.bincount(a, (d * N[a]).sum(1) / ln, len(V)) - np.bincount(b, (d * N[b]).sum(1) / ln, len(V))) / np.maximum(n, 1)  # Negative on ridges.
        nb = lambda x: (np.bincount(a, x[b], len(V)) + np.bincount(b, x[a], len(V))) / np.maximum(n, 1); rg = np.clip(-lap * 3.2 - .12, 0, 1); rg = np.maximum(rg, nb(rg) * .8); wr = np.clip(rg * wk * wear + at[0], 0, 1); hol = np.clip(lap * 2.6 - .06, 0, 1); hol = np.maximum(hol, nb(hol) * .7)
        oc = 1 - hol * .55
        if ao:
            # Rivets and stitches are left out, then take the value of the sheet beside them.
            sm = np.concatenate([np.full(len(p["V"]), bool(p.get("small"))) for p in s.P]); fs = np.concatenate([np.full(len(p["T"]), bool(p.get("small"))) for p in s.P]); lk = np.repeat(~fs, T); mp = np.cumsum(~sm) - 1; m2 = bpy.data.meshes.new("ao"); fill(m2, V[~sm], mp[L[lk]], T[~fs]); o2 = bpy.data.objects.new("ao", m2); bpy.context.collection.objects.link(o2); ob.hide_render = True; val = bake_ao(o2); ob.hide_render = False; bpy.data.objects.remove(o2); full = np.ones(len(V)); full[~sm] = val
            if sm.any():
                kd = KDTree(int((~sm).sum())); [kd.insert(c, i) for i, c in enumerate(V[~sm])]; kd.balance(); full[sm] = [val[kd.find(c)[1]] for c in V[sm]]; full[sm] = np.clip(full[sm] * .9 + .08, 0, 1)
            o_ = 0
            for p in s.P:
                if p.get("occ") is not None: full[o_:o_ + len(p["V"])] = p["occ"]
                o_ += len(p["V"])
            oc *= full
        for p_, r_, k_ in s.fires:  # Light of a fire on what faces it, soot around it.
            d = A(*p_) - V; l = np.linalg.norm(d, axis=1); g_ = k_ * np.clip((N * d).sum(1) / np.maximum(l, 1e-5) + .15, 0, 1) / (1 + (l / r_) ** 2) ** 2; at[1] = np.where(at[1] > 0, at[1], np.where(g_ > .012, g_, 0))
        for p_, r_, k_ in s.soots: at[3] = at[3] + k_ * np.exp(-(((V - A(*p_)) ** 2).sum(1)) / r_ ** 2)
        s.C = np.stack([wr, np.clip(oc, 0, 1), np.clip(at[1], 0, 1), np.clip(at[2], 0, 1)], 1).astype(np.float32); s.W = W; ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); ca.data.foreach_set("color", s.C[L].ravel()); me.color_attributes.active_color = ca
        at[3] = np.clip(at[3] + s.mud * smooth(.46, .03, V[:, 2]) * (.55 + .45 * noise3(V, .05, 11)), 0, 1.2); me.uv_layers.new(name="Info").data.foreach_set("uv", np.stack([at[3], tone], 1)[L].astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth", np.ones(len(T), bool)); s.sharpen(me, sh, L, T); me.update()
        if any(p.get("nv") is not None for p in s.P): me.normals_split_custom_set(np.concatenate([np.zeros_like(p["V"]) if p.get("nv") is None else p["nv"] for p in s.P])[L].astype(np.float32))
        me.update(); s.ob = ob; tr = int((T - 2).sum()); print(f"@@ {s.name} parts={len(s.P)} verts={len(V)} tris={tr} slots={s.mats} {time.time() - s.t0:.0f}s"); return ob
    def sharpen(s, me, sh, L, T):
        """Hard edges where neighbouring faces of the same piece meet at more than its angle."""
        fn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", fn); fn = fn.reshape(-1, 3); le = np.empty(len(L), np.int32); me.loops.foreach_get("edge_index", le); lf = np.repeat(np.arange(len(T)), T); o = np.argsort(le, kind="stable"); e, f = le[o], lf[o]; first = np.concatenate([[True], e[1:] != e[:-1]]); i0 = np.nonzero(first)[0]; cnt = np.diff(np.concatenate([i0, [len(e)]])); two = cnt == 2; i0 = i0[two]; c = (fn[f[i0]] * fn[f[i0 + 1]]).sum(1); hard = np.zeros(len(me.edges), bool); hard[e[i0]] = c < np.cos(np.radians(np.minimum(sh[f[i0]], sh[f[i0 + 1]])))
        at = me.attributes.new("sharp_edge", "BOOLEAN", "EDGE") if "sharp_edge" not in me.attributes else me.attributes["sharp_edge"]; at.data.foreach_set("value", hard)
    def skin(s):
        """Four strongest bones of every vertex, written as vertex groups."""
        W = s.W; o = np.argsort(-W, 1)[:, :5]; w = np.take_along_axis(W, o, 1); w[w < .01] = 0; w /= w.sum(1, keepdims=True); groups = [s.ob.vertex_groups.new(name=g) for g in s.gn]; bm = bmesh.new(); bm.from_mesh(s.ob.data); dl = bm.verts.layers.deform.verify(); O, X = o.tolist(), w.tolist()
        for v, i, x in zip(bm.verts, O, X):
            q = v[dl]
            for a, b in zip(i, x):
                if b > 0: q[a] = b
        bm.to_mesh(s.ob.data); bm.free(); arm = s.b.arm; s.ob.parent = arm; s.ob.matrix_parent_inverse = arm.matrix_world.inverted(); s.ob.modifiers.new("Armature", "ARMATURE").object = arm
    def export(s, name=None): n = name or "SK_" + s.name; s.skin(); export_skeletal(s.ob, s.b.arm, f"{ROOT}/ArtSource/Export/{n}.fbx"); print(f"@@ exported {n} {os.path.getsize(f'{ROOT}/ArtSource/Export/{n}.fbx') >> 20} MB {time.time() - s.t0:.0f}s")

def fill(me, V, L, T):
    me.vertices.add(len(V)); me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", np.asarray(L, np.int32)); me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(T)[:-1]]).astype(np.int32)); me.update(calc_edges=True)
def arrays(me, box=False, uvk=1.):
    n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", L); T = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", T); M = np.empty(len(T), np.int32); me.polygons.foreach_get("material_index", M)
    if not box and me.uv_layers: U = np.empty(len(L) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", U); U = U.reshape(-1, 2) * uvk
    else:  # Box projection: every face looks along its main axis.
        fn = np.empty(len(T) * 3, np.float32); me.polygons.foreach_get("normal", fn); ax = np.abs(fn.reshape(-1, 3)).argmax(1); la = np.repeat(ax, T); U = np.stack([np.where(la == 0, V[L, 1], V[L, 0]), np.where(la == 2, V[L, 1], V[L, 2])], 1) * uvk
    return V, L.astype(np.int64), T.astype(np.int64), U.astype(float), M
def bake_ao(ob, dist=.10, samples=24):
    """Occlusion by Cycles on the graphics card, one value per vertex."""
    sc = bpy.context.scene; me = ob.data; t = time.time()
    try:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "HIP"; p.get_devices(); [setattr(d, "use", d.type == "HIP") for d in p.devices]; gpu = any(d.type == "HIP" for d in p.devices)
    except Exception: gpu = False
    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU" if gpu else "CPU"; sc.cycles.samples = samples; sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.light_settings.distance = dist; ca = me.color_attributes.new("AO", "FLOAT_COLOR", "POINT"); me.color_attributes.active_color = ca; bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); n = len(me.vertices); a = np.empty(n * 4, np.float32); me.color_attributes["AO"].data.foreach_get("color", a); me.color_attributes.remove(me.color_attributes["AO"]); a = a.reshape(-1, 4)[:, 0]; print(f"@@ occlusion {time.time() - t:.1f}s gpu={gpu} mean={a.mean():.2f}"); return np.clip(a, .02, 1)

# --- Small props, made once with Blender's own bevel and subdivision ---
_props = {}
def mesh_ob(V, F, name="t"): me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in np.asarray(V, float)], [], F); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); return ob
def bevel(ob, w, seg=2, ang=35): m = ob.modifiers.new("b", "BEVEL"); m.width = w; m.segments = seg; m.limit_method = "ANGLE"; m.angle_limit = math.radians(ang); return ob
def subdiv(ob, n=1): m = ob.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = n; return ob
def solidify(ob, t, off=-1): m = ob.modifiers.new("t", "SOLIDIFY"); m.thickness = t; m.offset = off; return ob
def extrude(poly, z0, z1): n = len(poly); V = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]; return V, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
def boxm(sx, sy, sz, c=(0, 0, 0)): V, F = extrude([(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)], -sz / 2, sz / 2); return np.array(V) + c, F
def join(*ms):
    V, F, o = [], [], 0
    for v, f in ms: V.append(np.asarray(v, float)); F += [tuple(i + o for i in q) for q in f]; o += len(v)
    return np.concatenate(V), F
def lathe(prof, n=16, sq=0.):
    """Closed solid of revolution around Z from (radius, height) pairs."""
    V, F = [], []; m = len(prof)
    for r, z in prof: V += [(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * PI, n + 1)[:-1]]
    for i in range(m - 1): F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    F += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]; return np.array(V), F
def ringm(R, r, n=24, m=8, sx=1., flat=1.):
    V, F = [], []
    for a in np.linspace(0, 2 * PI, n + 1)[:-1]: V += [((R + r * math.cos(b)) * math.cos(a) * sx, (R + r * math.cos(b)) * math.sin(a), r * flat * math.sin(b)) for b in np.linspace(0, 2 * PI, m + 1)[:-1]]
    for i in range(n): F += [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m) for j in range(m)]
    return np.array(V), F
def bake(ob): dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); r = arrays(me, True)[:4]; bpy.data.meshes.remove(me); bpy.data.objects.remove(ob); return r
def PROP(n):
    if n in _props: return _props[n]
    if n == "rivet": r = bake(mesh_ob(*lathe([(1.08, -.4), (1.1, 0), (1.0, .28), (.72, .56), (.34, .70), (.05, .74)], 10)))
    elif n == "stud": r = bake(mesh_ob(*lathe([(1.25, -.3), (1.25, .08), (1.0, .16), (.95, .30), (.55, .85), (.08, 1.15)], 12)))
    elif n == "spike": r = bake(mesh_ob(*lathe([(1.2, -.3), (1.2, .15), (.85, .3), (.72, .8), (.42, 2.0), (.03, 3.6)], 10)))
    elif n == "stitch": t = A(-1, 0, 1) * .98; V, F = [], []; m = 4; [V.extend([(x * .0025, math.cos(a) * .00055 * (1 - x ** 4 * .7), .0001 + .00055 * (1 - x * x) + math.sin(a) * .0005) for a in np.linspace(0, 2 * PI, m + 1)[:-1]]) for x in t]; [F.extend([(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j)[::-1] for j in range(m)]) for i in range(len(t) - 1)]; r = bake(mesh_ob(V, F))
    elif n == "link": P = [(math.copysign(.62, math.cos(a)) * (abs(math.cos(a)) > .3) + math.cos(a), math.sin(a) * .72, 0) for a in np.linspace(0, 2 * PI, 17)[:-1]]; V, F = [], []; Q = np.array(P); T = unit(np.roll(Q, -1, 0) - np.roll(Q, 1, 0)); B = np.cross(T, [0, 0, 1]); m = 8; [V.extend([Q[i] + .26 * (math.cos(a) * B[i] + math.sin(a) * A(0, 0, 1)) for a in np.linspace(0, 2 * PI, m + 1)[:-1]]) for i in range(16)]; [F.extend([(i * m + j, i * m + (j + 1) % m, (i + 1) % 16 * m + (j + 1) % m, (i + 1) % 16 * m + j) for j in range(m)]) for i in range(16)]; r = bake(mesh_ob(V, F))
    elif n == "eyelet": r = bake(mesh_ob(*lathe([(1.0, -.2), (1.0, .10), (.05, .12)], 10)))
    elif n == "ring": r = bake(mesh_ob(*ringm(1., .17, 28, 8)))
    elif n == "buckle":  # Unit: strap width 1 along Y, strap running along X.
        fr = [(-.42, -.72), (.42, -.72), (.52, -.60), (.52, .60), (.42, .72), (-.42, .72), (-.52, .60), (-.52, -.60)]; inn = [(x * .66, y * .74) for x, y in fr]; k = 8; V = [(x, y, z) for z in (0, .20) for x, y in fr] + [(x, y, z) for z in (0, .20) for x, y in inn]; F = []
        for i in range(k): j = (i + 1) % k; F += [(i, j, k + j, k + i), (2 * k + j, 2 * k + i, 3 * k + i, 3 * k + j), (k + i, k + j, 3 * k + j, 3 * k + i), (j, i, 2 * k + i, 2 * k + j)]
        a = mesh_ob(V, F); bevel(a, .055, 2, 30); r1 = bake(a); t = np.linspace(-.40, .56, 9); V, F = [], []; m = 8; [V.extend([(x, math.cos(q) * .062, .20 + .10 * math.sin((x + .4) / .96 * PI) + math.sin(q) * .06) for q in np.linspace(0, 2 * PI, m + 1)[:-1]]) for x in t]; [F.extend([(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j)[::-1] for j in range(m)]) for i in range(8)]; F += [tuple(range(m)), tuple(range(8 * m, 9 * m))[::-1]]; r2 = bake(mesh_ob(V, F)); o = len(r1[0]); r = (np.concatenate([r1[0], r2[0]]), np.concatenate([r1[1], r2[1] + o]), np.concatenate([r1[2], r2[2]]), np.concatenate([r1[3], r2[3]]))
    elif n == "hinge": V, F = join(boxm(.9, 2., .22, (-.55, 0, .1)), boxm(.9, 2., .22, (.55, 0, .1))); r1 = bake(bevel(mesh_ob(V, F), .06, 2)); r2 = bake(bevel(mesh_ob(np.array(lathe([(.28, -1.), (.28, 1.)], 12)[0])[:, [0, 2, 1]] + [0, 0, .2], [q[::-1] for q in lathe([(.28, -1.), (.28, 1.)], 12)[1]]), .05, 1)); o = len(r1[0]); r = (np.concatenate([r1[0], r2[0]]), np.concatenate([r1[1], r2[1] + o]), np.concatenate([r1[2], r2[2]]), np.concatenate([r1[3], r2[3]]))
    elif n == "bead": r = bake(mesh_ob(*lathe([(math.sin(a) + .02, -math.cos(a)) for a in np.linspace(0, PI, 9)], 12)))
    else: raise KeyError(n)
    _props[n] = r; return r

# --- Cloth simulation, kept on disk ---
def drape(V, F, pin, colliders=(), frames=55, mass=.25, bend=.6, tension=12., gravity=1., wind=(0, 0, 0), shrink=0., gap=.004, selfc=True, air=1.5, sew=(), quality=6, key="", pressure=None, turbulence=0., pinned_move=None):
    """Lets a cloth fall on colliders [(V, F, thickness)]. pin: weight per vertex. Returns the settled vertices."""
    V = np.asarray(V, float); h = hashlib.md5()
    for x in [V.astype(np.float32).tobytes(), np.asarray(pin, np.float32).tobytes(), repr((len(F), F[0], F[-1], "v2", frames, mass, bend, tension, gravity, wind, shrink, gap, selfc, air, len(sew), quality, key, pressure, turbulence)).encode()] + [np.asarray(c[0], np.float32).tobytes() for c in colliders] + ([np.asarray(pinned_move, np.float32).tobytes()] if pinned_move is not None else []): h.update(x)
    os.makedirs(CACHE, exist_ok=True); fn = CACHE + h.hexdigest() + ".npy"
    if os.path.exists(fn): return np.load(fn)
    t0 = time.time(); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; sc.frame_set(1); sc.gravity = (0, 0, -9.81 * gravity); obs = []
    for cv, cf, th in colliders:
        cv = np.asarray(cv, float); q = np.array([f[:4] for f in cf]) if len(cf[0]) == 4 else None  # Colliders push along their normals, which must point outwards.
        if q is not None: n = np.cross(cv[q[:, 2]] - cv[q[:, 0]], cv[q[:, 3]] - cv[q[:, 1]]); cf = [f[::-1] for f in cf] if ((cv[q].mean(1) - cv.mean(0)) * n * [1, 1, .2]).sum() < 0 else cf
        o = mesh_ob(cv, cf, "col"); o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = th; o.collision.thickness_inner = .02; o.collision.cloth_friction = 6; o.collision.damping = .6; obs.append(o)
    me = bpy.data.meshes.new("cloth"); me.from_pydata([tuple(v) for v in V], [tuple(map(int, e)) for e in sew], [tuple(map(int, f)) for f in F]); me.update(); ob = bpy.data.objects.new("cloth", me); bpy.context.collection.objects.link(ob); obs.append(ob); g = ob.vertex_groups.new(name="pin"); pin = np.asarray(pin, float); [g.add([int(i)], float(pin[i]), "REPLACE") for i in np.nonzero(pin > .001)[0]]
    if pinned_move is not None:
        ob.shape_key_add(name="a"); k = ob.shape_key_add(name="b"); k.data.foreach_set("co", np.asarray(pinned_move, np.float32).ravel()); k.value = 0; k.keyframe_insert("value", frame=1); k.value = 1; k.keyframe_insert("value", frame=max(2, int(frames * .5)))
    m = ob.modifiers.new("cl", "CLOTH"); c = m.settings; c.quality = quality; c.mass = mass; c.air_damping = air; c.tension_stiffness = c.compression_stiffness = tension; c.shear_stiffness = tension * .4; c.bending_model = "ANGULAR"; c.bending_stiffness = bend; c.bending_damping = .5; c.tension_damping = c.compression_damping = 5; c.shrink_min = shrink; c.vertex_group_mass = "pin"; c.pin_stiffness = 1
    if pressure: c.use_pressure = True; c.uniform_pressure_force = pressure
    if len(sew): c.use_sewing_springs = True; c.sewing_force_max = 12
    q = m.collision_settings; q.use_collision = True; q.distance_min = gap; q.collision_quality = 3; q.use_self_collision = selfc; q.self_distance_min = gap * .8; q.friction = 8; m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    if any(wind) or turbulence:
        e = bpy.data.objects.new("wind", None); bpy.context.collection.objects.link(e); obs.append(e); bpy.context.view_layer.objects.active = e; d = Vector(wind) if any(wind) else Vector((0, 1, 0)); e.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); bpy.ops.object.select_all(action="DESELECT"); e.select_set(True); bpy.ops.object.forcefield_toggle(); e.field.type = "WIND"; e.field.strength = d.length if any(wind) else 0; e.field.noise = turbulence; e.field.seed = 3
    for f in range(1, frames + 1): sc.frame_set(f)
    me2 = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); out = np.empty(len(V) * 3, np.float32); me2.vertices.foreach_get("co", out); out = out.reshape(-1, 3).astype(float)
    for o in obs: bpy.data.objects.remove(o)
    sc.frame_set(1); np.save(fn, out); print(f"@@ cloth {key} {len(V)} verts {frames} frames {time.time() - t0:.0f}s move={np.linalg.norm(out - V, axis=1).mean():.3f}"); return out
def net_faces(nu, nv, closed=False):
    I = np.arange(nu * nv).reshape(nu, nv); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    if closed: Q = np.concatenate([Q, np.stack([I[-1, :-1], I[0, :-1], I[0, 1:], I[-1, 1:]], -1)])
    return Q
def drape_net(G, pin, closed=False, **k):
    """Same for a net of points; returns a net (a closed one gets its first row repeated at the end)."""
    G = np.asarray(G, float); nu, nv = G.shape[:2]; R = drape(G.reshape(-1, 3), net_faces(nu, nv, closed), np.asarray(pin, float).reshape(-1), **k).reshape(nu, nv, 3); return np.concatenate([R, R[:1]]) if closed else R

# --- Scans ---
def scan_mark(name): d = np.load(f"{SCANS}{name}.npz"); return d["M"].astype(np.int64)
def ragged(S, lim, m=3):
    """Surface whose end follows lim(u), between 0 and 1: a torn hem with clean edges."""
    def f(u, v):
        u, v = np.asarray(u, float), np.asarray(v, float); g = np.linspace(0, 1, max(24, len(v) * 2)); Q = S(u, g); x = np.clip(v[None] * lim(u)[:, None], 0, 1) * (len(g) - 1); j = np.minimum(x.astype(int), len(g) - 2); t = (x - j)[..., None]; i = np.arange(len(u))[:, None]; return Q[i, j] * (1 - t) + Q[i, j + 1] * t
    return f
def tatters(seed, low=.12, fine=.05, rips=6, deep=.30, wide=.012, closed=False):
    """Limit of a torn hem: slow waves, a fine edge and a few deep rips."""
    rng = np.random.default_rng(seed); c = np.linspace(0, 1, rips + 2)[1:-1] + rng.uniform(-.4, .4, rips) / (rips + 1); d = rng.uniform(.35, 1, rips) * deep; w = wide * rng.uniform(.6, 1.6, rips); k = rng.uniform(0, 6.28, 6)
    def f(u):
        u = np.asarray(u, float); a = 2 * PI * u; y = 1 - low * (.5 + .22 * np.sin(2 * a + k[0]) + .16 * np.sin(5 * a + k[1]) + .12 * np.sin(9 * a + k[2])) - fine * (.5 + .22 * np.sin(23 * a + k[3]) + .28 * np.sin(41 * a + k[4]) * np.sin(7 * a + k[5]))
        for p, q, r in zip(c, d, w): x = np.abs(u - p); x = np.minimum(x, 1 - x) if closed else x; y = y - q * np.maximum(0, 1 - x / r) ** .7
        return np.clip(y, .05, 1)
    return f
def scan(name): d = np.load(f"{SCANS}{name}.npz"); return d["V"].astype(float), d["F"].astype(np.int64)

# --- Look preview ---
KIND = dict(Metal=(.50, .51, .53, 1, .33), Trim=(.80, .55, .22, 1, .30), Metal2=(.16, .165, .18, 1, .38), ClothA=(.05, .10, .25, 0, .8), ClothB=(.45, .42, .36, 0, .8), ClothC=(.05, .05, .055, 0, .85), Leather=(.13, .07, .035, 0, .5), Leather2=(.05, .035, .025, 0, .5), Mail=(.25, .25, .26, 1, .45), Fur=(.22, .17, .12, 0, .8), Plume=(.10, .20, .5, 0, .8), Paint=(.05, .10, .25, 0, .5), Wood=(.18, .11, .06, 0, .6), Bone=(.55, .48, .36, 0, .5), Thread=(.55, .42, .22, 0, .7), Black=(.004, .004, .004, 0, .9), Hoof=(.05, .05, .05, 0, .6), Paper=(.5, .42, .28, 0, .8), Gem=(.1, .3, .7, 0, .1), Skin=(.45, .28, .20, 0, .5))
def tints(cls):
    """Colours of a class for the previews."""
    sys.path.insert(0, ROOT + "/Tools"); import hero_looks
    return {k: (*(v.get("Tint") or v.get("glow")), v.get("Metal", 0), .34 if v.get("Metal") else .75) for k, v in hero_looks.look(cls).items()}
def look(obs, path, views=((-28, 6), (152, 6)), center=(0, 0, .93), span=2.0, size=(700, 1000), colors=None, samples=24):
    """Studio preview in EEVEE with the hero palette: several views side by side."""
    sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = size; sc.eevee.taa_render_samples = samples; sc.eevee.use_raytracing = True; sc.view_settings.view_transform = "AgX"; colors = colors or {}
    for m in bpy.data.materials:
        if m.get("done"): continue
        m["done"] = 1; m.use_nodes = True; m.use_backface_culling = not m.name.endswith(("Fur", "Plume", "Feather", "Mail"));  # Shows holes and inverted pieces as the game would.
        t = m.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputMaterial"); b = t.nodes.new("ShaderNodeBsdfPrincipled"); t.links.new(b.outputs[0], o.inputs[0]); k = m.name.split("_")[-1]; c = colors.get(k) or KIND.get(k) or (.3, .3, .3, 0, .7)
        if k.startswith("Glow"): b.inputs["Emission Color"].default_value = (*c[:3], 1); b.inputs["Emission Strength"].default_value = 5; continue
        a = t.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"; s = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(a.outputs[0], s.inputs[0]); x = t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = (*c[:3], 1); x.inputs[7].default_value = (*[min(1, v * 1.5 + .06) for v in c[:3]], 1); t.links.new(s.outputs[0], x.inputs[0]); y = t.nodes.new("ShaderNodeMix"); y.data_type = "RGBA"; y.blend_type = "MULTIPLY"; y.inputs[0].default_value = .85; t.links.new(x.outputs[2], y.inputs[6]); t.links.new(s.outputs[1], y.inputs[7]); t.links.new(y.outputs[2], b.inputs["Base Color"]); b.inputs["Metallic"].default_value = c[3]; b.inputs["Roughness"].default_value = c[4]
    w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; t = w.node_tree
    if not t.nodes.get("env"):
        e = t.nodes.new("ShaderNodeTexEnvironment"); e.name = "env"; e.image = bpy.data.images.load(ROOT + "/ArtSource/PolyHaven/HDRI/studio_small_08_2k.hdr"); bg = t.nodes.get("Background") or t.nodes.new("ShaderNodeBackground"); mx = t.nodes.new("ShaderNodeMixShader"); lp = t.nodes.new("ShaderNodeLightPath"); b2 = t.nodes.new("ShaderNodeBackground"); b2.inputs[0].default_value = (.045, .047, .052, 1); out = next(n for n in t.nodes if n.type == "OUTPUT_WORLD"); t.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .9; t.links.new(lp.outputs[0], mx.inputs[0]); t.links.new(bg.outputs[0], mx.inputs[1]); t.links.new(b2.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs[0])
        for a, el, col, p in ((-50, 45, (1, .93, .85), 3.2), (150, 35, (.8, .9, 1), 3.5)): l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); l.data.energy = p; l.data.color = col; l.data.angle = .15; l.rotation_euler = (math.radians(90 - el), 0, math.radians(a)); bpy.context.collection.objects.link(l)
    cam = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if not cam.users_collection: bpy.context.collection.objects.link(cam)
    sc.camera = cam; cam.data.type = "PERSP"; cam.data.lens = 85; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24; ims = []
    for i, q in enumerate(views):
        yaw, pitch = q[:2]; c = Vector(q[2] if len(q) > 2 else center); sp = q[3] if len(q) > 3 else span; y, p = math.radians(yaw), math.radians(pitch); d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))); cam.location = c + d * (sp * 85 / 24); cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); f = f"{path}.{i}.png"; sc.render.filepath = f; bpy.ops.render.render(write_still=True); ims.append(f)
    T = []
    for f in ims: a = bpy.data.images.load(f); T.append(np.array(a.pixels[:], np.float32).reshape(a.size[1], a.size[0], 4)); bpy.data.images.remove(a); os.remove(f)
    T = np.concatenate(T, 1); o = bpy.data.images.new("t", T.shape[1], T.shape[0]); o.pixels.foreach_set(T.ravel()); o.filepath_raw = path; o.file_format = "PNG" if path.endswith("png") else "JPEG"; o.save(); bpy.data.images.remove(o)
HAND = ((-60, 0, (.50, -.17, .99), .34), (30, 0, (.50, -.17, .99), .34), (100, 0, (.50, -.17, .99), .34), (-120, -10, (.50, -.17, .99), .34))
FEET = ((-50, 12, (.05, -.05, .10), .46), (90, 4, (.05, -.05, .10), .46), (180, 10, (.05, -.05, .10), .46))
HEAD = ((0, 0, (0, -.02, 1.70), .50), (-50, 0, (0, -.02, 1.70), .50), (180, 0, (0, -.02, 1.70), .50), (90, 0, (0, -.02, 1.70), .50))
BELT = ((0, 4, (0, 0, .98), .52), (-60, 4, (0, 0, .98), .52), (180, 4, (0, 0, .98), .52), (70, 4, (0, 0, .98), .52))
CLOSE = ((-22, 4, (0, -.02, 1.62), .62), (18, 4, (0, 0, 1.22), .74), (-30, 10, (0, 0, .42), .92))
FULL = ((-28, 6), (152, 8), (80, 4))
