"""Karkinos, the giant crab that hunts under the sand: scan, model, skeleton, clips and loose pieces.
Usage: boss_Karkinos.py --scan | [--view] [--nomodel] [--noanim] [--anim=Part] [--poses]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creatures import *
import bmesh
SCAN = f"{ROOT}/ArtSource/Scans/elbowcrab.npz"; OUT = f"{ROOT}/Saved/Agents/Karkinos/work/"
def scan(tris=145000):
    """Reads the scan of threedscans.com (untrusted text: only numbers are taken), thins it and writes it in its own units."""
    src = f"{ROOT}/Saved/tmp/web/dl_elbow/Elbow_Crab.obj"; bpy.ops.wm.obj_import(filepath=src, up_axis="Z", forward_axis="Y"); o = bpy.context.selected_objects[0]; o.matrix_world.identity(); n = len(o.data.polygons)
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = tris / n; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); F = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", F); V = V.reshape(-1, 3); F = F.reshape(-1, 3)
    os.makedirs(os.path.dirname(SCAN), exist_ok=True); np.savez_compressed(SCAN, V=V, F=F); print("@@ scan", n, "to", len(F), "box", np.round(V.min(0)), np.round(V.max(0)), flush=True)

# ---------------------------------------------------------------- Places of the joints, in the scan (metres after a scale of .029) and in the monster
SJ = {}  # part -> (joint, next joint, radius)
for n, s, sh, el, wr, fb, tip, ft in (("r", -1, (-.70, .05, -.20), (-2.24, -.50, -.21), (-2.05, -.98, -.25), (-.44, -1.50, -.27), (.24, -1.68, -.26), (-.04, -1.19, -.53)), ("l", 1, (.80, .05, -.24), (2.36, -.59, -.24), (2.08, -1.03, -.27), (.30, -1.48, -.22), (-.19, -1.20, -.42), (.06, -1.02, -.47))):
    SJ[f"upper_{n}"] = (sh, el, .22); SJ[f"fore_{n}"] = (el, wr, .22); SJ[f"hand_{n}"] = (wr, fb, .21); SJ[f"finger_{n}"] = (fb, tip, .085); SJ[f"fix_{n}"] = (fb, ft, .10)
LEGS_S = {("r", 0): ((-.67, .40, -.02), (-1.23, .35, .05), (-2.00, .17, -.20), (-2.22, .0, -.42)), ("r", 1): ((-.55, .62, -.06), (-1.31, .55, -.04), (-2.18, .52, -.20), (-2.49, .50, -.40)), ("r", 2): ((-.46, .81, -.14), (-1.06, .93, .07), (-1.73, 1.25, -.12), (-1.90, 1.46, -.32)), ("r", 3): ((-.35, .92, -.12), (-.92, 1.10, .09), (-1.31, 1.66, -.17), (-.98, 1.79, -.34)),
          ("l", 0): ((.78, .40, -.05), (1.35, .32, .01), (2.05, .03, -.26), (2.24, -.19, -.46)), ("l", 1): ((.68, .63, -.08), (1.35, .59, .0), (2.20, .44, -.24), (2.47, .30, -.45)), ("l", 2): ((.57, .80, -.16), (1.24, .96, .05), (1.93, 1.15, -.17), (2.10, 1.36, -.39)), ("l", 3): ((.43, .92, -.11), (1.12, 1.14, .07), (1.45, 1.77, -.12), (1.04, 1.86, -.30))}
for (n, i), J in LEGS_S.items():
    for k, c in enumerate("abc"): SJ[f"{c}{i}_{n}"] = (J[k], J[k + 1], (.075, .06, .045)[k])
BODY_S = [((.055, .85, -.05), (.055, -.20, .10), .46), ((.055, -.20, .20), (.06, -.67, .27), .20), ((-.42, .38, -.05), (.52, .38, -.05), .42), ((-.42, .10, -.12), (.52, .10, -.12), .26)]
KB = 1.65; H = 1.45; CS = A3(.055, .30, .05); BO = A3(0, .15, H)
def bmap(p): return (np.asarray(p, float) - CS) * KB + BO
SIDE = {"l": 1, "r": -1}
B = {"root": (None, (0, 0, 0), (0, 0, .5)), "body": ("root", tuple(BO), (0, .15, H + .5)), "head": ("body", (0, -1.0, H + .30), (0, -1.45, H + .35)), "lid": ("body", (0, .95, H + .35), (0, 1.3, H + .5)), "jaw": ("head", (0, -.95, H + .02), (0, -1.15, H - .15))}
ARM0 = A3(2.45, -1.15, 1.50, 2.40, -1.88, 1.42, 1.62, -2.86, 1.36); LEN = {}; FEET = []; HIP = {}
for n, s in SIDE.items():
    S0 = bmap(SJ[f"upper_{n}"][0]); S0[0] = s * 1.24; E, W, T = [ARM0[k:k + 3] * (s, 1, 1) for k in (0, 3, 6)]
    B[f"upper_{n}"] = ("body", tuple(S0), tuple(E)); B[f"fore_{n}"] = (f"upper_{n}", tuple(E), tuple(W)); B[f"hand_{n}"] = (f"fore_{n}", tuple(W), tuple(T)); LEN[n] = (np.linalg.norm(E - S0), np.linalg.norm(W - E), np.linalg.norm(T - W))
    B[f"eye_{n}"] = ("head", (s * .23, -1.0, H + .42), (s * .36, -1.18, H + .80))
LA, LB = 1.12, 1.42
for i, (fx, fy) in enumerate(((2.62, -.62), (2.95, .42), (2.62, 1.55), (1.85, 2.45))):
    for n, s in SIDE.items():
        hip = bmap(LEGS_S[n, i][0]); hip[0] = s * abs(hip[0]) * .92; foot = A3(s * fx, fy, 0); d = unit(foot - hip * (1, 1, 0)); J = foot - d * .20 + A3(0, 0, .58); K, J = bend(hip, J, LA, LB, (0, 0, 1)); HIP[n, i] = hip; FEET.append((n, i, foot, d))
        B[f"a{i}_{n}"] = ("body", tuple(hip), tuple(K)); B[f"b{i}_{n}"] = (f"a{i}_{n}", tuple(K), tuple(J)); B[f"c{i}_{n}"] = (f"b{i}_{n}", tuple(J), tuple(foot))

def frame(u, up=(0, 0, 1)): u = unit(u); v = unit(np.cross(up, u)); return np.stack([u, v, np.cross(u, v)])
def carry(p, q, P, Q, k):
    """Moves a limb of the scan from its two joints to those of the monster, with its own thickness."""
    p, q, P, Q = [np.asarray(x, float) for x in (p, q, P, Q)]; A, Bf = frame(q - p), frame(Q - P); sc = np.array([np.linalg.norm(Q - P) / np.linalg.norm(q - p), k, k]); return lambda V: ((V - p) @ A.T * sc) @ Bf + P
def seg_dist(V, a, b): a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; u = np.clip((V - a) @ d / d.dot(d), 0, 1); return np.linalg.norm(V - a - u[:, None] * d, axis=1)
def pieces():
    """Cuts the scan into rigid parts, as a real shell is made. Returns part -> (vertices in scan metres, triangles)."""
    d = np.load(SCAN); V = d["V"].astype(float); F = d["F"]; V -= (V.min(0) + V.max(0)) / 2; V *= .029; names = ["body"] + list(SJ); D = np.zeros((len(names), len(V))); D[0] = np.min([seg_dist(V, a, b) / r for a, b, r in BODY_S], 0)
    for i, n in enumerate(names[1:], 1): D[i] = seg_dist(V, *SJ[n][:2]) / SJ[n][2]
    lab = D.argmin(0); fl = lab[F]; f = np.where((fl[:, 1] == fl[:, 2]), fl[:, 1], fl[:, 0])
    # Islands of a part that do not touch its main piece go to their neighbours.
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); eid = np.tile(np.arange(len(F)), 3); key = np.sort(E, 1); o = np.lexsort((key[:, 1], key[:, 0])); same = (key[o[1:]] == key[o[:-1]]).all(1); pa, pb = eid[o[:-1]][same], eid[o[1:]][same]
    for _ in range(4):
        c = np.arange(len(F)); ok = f[pa] == f[pb]
        while True:
            m = np.minimum(c[pa[ok]], c[pb[ok]]); c2 = c.copy(); np.minimum.at(c2, pa[ok], m); np.minimum.at(c2, pb[ok], m); c2 = c2[c2]
            if (c2 == c).all(): break
            c = c2
        size = np.bincount(c, minlength=len(F)); main = {}
        for k in range(len(names)): ids = np.nonzero(f == k)[0]; main[k] = c[ids[size[c[ids]].argmax()]] if len(ids) else -1
        stray = np.array([c[i] != main[f[i]] for i in range(len(F))]); print("@@ stray", stray.sum())
        if not stray.any(): break
        for _ in range(400):
            a = stray[pa] & ~stray[pb]; b = stray[pb] & ~stray[pa]
            if not (a.any() or b.any()): break
            f[pa[a]] = f[pb[a]]; stray[pa[a]] = False; f[pb[b]] = f[pa[b]]; stray[pb[b]] = False
    out = {}
    for k, n in enumerate(names): t = F[f == k]; u, inv = np.unique(t, return_inverse=True); out[n] = (V[u], inv.reshape(-1, 3))
    return out
def curvature(V, F):
    """Bumps above zero, hollows below, in units of the edge length."""
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); n = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3): np.add.at(n, F[:, k], fn)
    N = unit(n); d = V[E[:, 1]] - V[E[:, 0]]; L = np.linalg.norm(d, axis=1) + 1e-9; h = np.zeros(len(V)); c = np.zeros(len(V)); np.add.at(h, E[:, 0], (d * N[E[:, 0]]).sum(1) / L); np.add.at(c, E[:, 0], 1); np.add.at(h, E[:, 1], (-d * N[E[:, 1]]).sum(1) / L); np.add.at(c, E[:, 1], 1); h = -h / np.maximum(c, 1)
    for _ in range(2): s = np.zeros(len(V)); np.add.at(s, E[:, 0], h[E[:, 1]]); np.add.at(s, E[:, 1], h[E[:, 0]]); h = .5 * h + .5 * s / np.maximum(c, 1)
    return h, N

SHELL, UNDER, SPINE, BARN, GOLD, FLESH, JOINT, RUST, WOOD, WEED, SAIL, EYE, SANDM = ["Karkinos_" + x for x in ("Shell", "Under", "Spine", "Barnacle", "Gold", "Flesh", "Joint", "Rust", "Wood", "Weed", "Sail", "Eye", "Sand")]
def spike(m, p, d, L, r, w, mat=SPINE, bow=.25, n=9):
    p = np.asarray(p, float); d = unit(d); up = A3(0, 0, 1) - d * d[2]; T = np.linspace(0, 1, 7); m.t([p - d * r * .6 + d * L * t + up * bow * L * t * t for t in T], r * (1 - T) ** .8 * (1 + .12 * np.sin(T * 26)) + .002, mat, w, n, wear=.6)
def barnacle(m, p, d, r, w, rng):
    f = frame(d, (.3, 1, .2)); f = np.stack([f[1], f[2], f[0]]); h = r * rng.uniform(.8, 1.3); m.lathe([(r, -.3 * r), (r * .92, h * .3), (r * .62, h * .85), (r * .50, h), (r * .40, h * .92), (r * .22, h * .35), (.001, h * .3)], BARN, w, 10, p, f, wear=.5)
def link(m, c, u, v, L, r, w, mat=RUST):
    """One ring of a ship's chain: long side u, short side v."""
    a = np.linspace(0, W2, 15); m.t([c + u * (np.sign(C(q)) * L * .22 + C(q) * L * .30) + v * S(q) * L * .30 for q in a], r, mat, w, 6, wear=.7)
def chain(m, P, L, w, N=None):
    P = np.asarray(P, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(2, int(s[-1] / (L * .78))); at = lambda q: np.array([np.interp(q, s, P[:, k]) for k in range(3)])
    for i in range(n):
        c, a = at((i + .5) * s[-1] / n), unit(at((i + 1) * s[-1] / n) - at(i * s[-1] / n)); up = N[min(len(N) - 1, int((i + .5) / n * len(N)))] if N is not None else A3(0, 0, 1); x = unit(np.cross(a, up)); up = np.cross(x, a); link(m, c, a, x if i % 2 else unit(up + x * .25), L, L * .11, w)
def snap(bvh, pts, lift=.0, n=0):
    """Lays points on a surface."""
    if n: pts = CubicSpline(np.arange(len(pts)), pts)(np.linspace(0, len(pts) - 1, n))
    o, N = [], []
    for p in pts: l, q, *_ = bvh.find_nearest(Vector(p)); q = np.array(q); q = q if q.dot(np.asarray(p) - np.array(l)) > 0 or np.linalg.norm(np.asarray(p) - np.array(l)) < .02 else -q; o.append(np.array(l) + q * lift); N.append(q)
    return np.array(o), np.array(N)
def suture(m, P, N, w, step=.17, size=.12, r=.017, half=None, bvh=None):
    """Gold staples over a crack; half: weights of each side when the two sides can part."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); rng = np.random.default_rng(7)
    for q in np.arange(step * .5, s[-1], step):
        i = min(len(P) - 2, int(np.searchsorted(s, q)) - 1); i = max(i, 0); a = unit(P[min(i + 2, len(P) - 1)] - P[max(i - 2, 0)]); c = P[i] + (P[i + 1] - P[i]) * ((q - s[i]) / max(s[i + 1] - s[i], 1e-6)); n = N[i]; x = unit(np.cross(n, a) + a * rng.uniform(-.35, .35)); L = size * rng.uniform(.85, 1.2)
        A = [c + x * L * u + n * (r * .9 + .045 * (1 - u * u) - .05 * (abs(u) > .99)) for u in np.linspace(-1, 1, 11)]
        if bvh: A, _ = snap(bvh, [q_ + n * .03 for q_ in A], r * .75); A = np.array(A); A[1:-1] = A[1:-1] * .5 + (A[2:] + A[:-2]) * .25 + n * .008; A[0] -= n * .02; A[-1] -= n * .02
        if np.linalg.norm(np.diff(A, axis=0), axis=1).max() > L * .42: continue
        if half: m.t(A[:6], r, GOLD, half[0], 8, wear=.9); m.t(A[5:], r, GOLD, half[1], 8, wear=.9)
        else: m.t(A, r, GOLD, w, 8, wear=.9)
        for k in (0, -1): m.e(A[k], (r * 1.35,) * 3, GOLD, (half or (w, w))[k], 8)

def runs(P, N, gap=.16):
    """Splits a line where it jumps from one bump to another."""
    k = np.nonzero(np.linalg.norm(np.diff(P, axis=0), axis=1) > gap)[0] + 1; return [(a, b) for a, b in zip(np.split(P, k), np.split(N, k)) if len(a) > 3]
def model():
    rng = np.random.default_rng(11); Q = pieces(); print("@@ parts", {n: len(f) for n, (v, f) in Q.items()}, flush=True)
    bones = dict(B); T = {}
    for n, s in SIDE.items():  # The fingers follow the transform of their claw, so that they keep fitting.
        for a, k in (("upper", 1.62), ("fore", 1.62), ("hand", 2.55)): T[f"{a}_{n}"] = carry(*SJ[f"{a}_{n}"][:2], *B[f"{a}_{n}"][1:], k)
        w0, t0 = [np.array(B[f"hand_{n}"][q]) for q in (1, 2)]; u = unit(t0 - w0); sd = unit(np.cross(u, (0, 0, 1))); up = np.cross(sd, u); JAW[n] = (t0, u, sd, up, 1.38 if n == "l" else 1.52); bones[f"finger_{n}"] = (f"hand_{n}", tuple(t0 + up * .17 - u * .12), tuple(t0 + u * JAW[n][4]))
        for i in range(4):
            for a, k in (("a", 3.5), ("b", 3.3), ("c", 2.9)): T[f"{a}{i}_{n}"] = carry(*SJ[f"{a}{i}_{n}"][:2], *B[f"{a}{i}_{n}"][1:], k)
    T["body"] = bmap; m = Creature(bones); m.bones = bones; geo = {}
    # The back of the shell is another plate, held by the sutures.
    v, f = Q["body"]; c = v[f].mean(1); edge = .36 + .05 * np.sin(c[:, 0] * 15 + 1) + .035 * np.sin(c[:, 0] * 37) + .22 * np.clip(np.abs(c[:, 0] - .055) - .28, 0, 1); isl = (c[:, 1] > edge) & (c[:, 2] > -.06 + .03 * np.sin(c[:, 0] * 23) + .05 * np.sin(c[:, 1] * 17))
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); isl &= fn[:, 2] > -.2 * np.linalg.norm(fn, axis=1)
    def sub(sel): t = f[sel]; u, inv = np.unique(t, return_inverse=True); return v[u], inv.reshape(-1, 3)
    # Edge between the two plates.
    ed = lambda t: {tuple(sorted((int(a), int(b)))) for q in t for a, b in ((q[0], q[1]), (q[1], q[2]), (q[2], q[0]))}; E = ed(f[isl]) & ed(f[~isl]); adj = {}
    for a, b in E: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    loops, seen = [], set()
    for st in adj:
        if st in seen: continue
        L_ = [st]; seen.add(st)
        while True:
            nx = [x for x in adj[L_[-1]] if x not in seen]
            if not nx: break
            L_.append(nx[0]); seen.add(nx[0])
        loops.append(L_)
    loops.sort(key=len, reverse=True); rim = bmap(v[loops[0]]); print("@@ rim", [len(x) for x in loops[:4]])
    for _ in range(6): rim[1:-1] = rim[1:-1] * .5 + (rim[2:] + rim[:-2]) * .25
    Q["body"] = sub(~isl); Q["lid"] = sub(isl); T["lid"] = bmap
    for n, (v, f) in Q.items():
        if not len(f): print("@@ EMPTY", n); continue
        if n[:3] in ("fin", "fix") or n[0] == "c" and n[1].isdigit(): continue  # The thin fingers of the scan give way to modelled jaws.
        bone = n.replace("fix", "hand"); h, N0 = curvature(v, f); P = T[n](v); h2, N = curvature(P, f); leg = n[0] in "abc" and n[1].isdigit()
        if leg: q = P * 7.3; P = P + N * ((.020 * np.sin(q[:, 0] + 1.3 * np.sin(q[:, 2] * 1.7)) * np.sin(q[:, 1] * 1.4 + q[:, 2]) + .012 * np.sin(q[:, 0] * 3.1 + q[:, 2] * 2.6)))[:, None]
        dk = np.clip(N[:, 2] * -.6 + .1, 0, .5)
        col = np.stack([np.clip(h * 3.2, 0, 1), 1 - np.clip(-h * 4, 0, .8) - dk * .3, np.zeros(len(v)), np.zeros(len(v))], -1); a = len(m.f)
        m.raw(P, [tuple(x) for x in f.tolist()], P[:, :2], SHELL, bone, np.clip(col, 0, 1)); m.boxed.append((a, len(m.f), .55)); geo[n] = (P, f, N, h)
    bvh = {n: BVHTree.FromPolygons([Vector(p) for p in P], [tuple(t) for t in f.tolist()]) for n, (P, f, N, h) in geo.items()}
    # Joints: dark skin between the plates. The elbow hides torn flesh that shows once the claw is gone.
    for n, s in SIDE.items():
        g = lambda k, q: np.array(bones[k][q]); m.e(g(f"upper_{n}", 1), (.27, .27, .27), JOINT, f"upper_{n}", 20); m.e(g(f"hand_{n}", 1), (.235, .235, .235), JOINT, f"hand_{n}", 20); m.e(JAW[n][0] - JAW[n][1] * .08, (.27, .27, .30), JOINT, f"hand_{n}", 18); jaws(m, n); u = unit(g(f"fore_{n}", 1) - g(f"upper_{n}", 1)); e = g(f"fore_{n}", 1)
        m.e(e - u * .08, (.31, .31, .29), JOINT, f"fore_{n}", 18); m.e(e - u * .20, (.25, .25, .24), FLESH, f"upper_{n}", 18)
        for q in range(9): d = unit(rng.normal(size=3)); d = unit(d - u * d.dot(u)); o = e - u * .20 + d * rng.uniform(.03, .16); m.t([o, o + u * .14 + d * .03, o + u * .20 + d * .09 - A3(0, 0, .06)], [.028, .018, .004], GOLD if q % 3 == 0 else FLESH, f"upper_{n}", 7)
        for i in range(4):
            m.e(g(f"a{i}_{n}", 1), (.23, .23, .21), JOINT, "body", 14); m.e(g(f"b{i}_{n}", 1), (.185, .185, .185), JOINT, f"b{i}_{n}", 14); m.e(g(f"c{i}_{n}", 1), (.13, .13, .13), JOINT, f"c{i}_{n}", 12); a, b = g(f"a{i}_{n}", 1), g(f"b{i}_{n}", 1); u = unit(b - a); up = unit(A3(0, 0, 1) - u * u[2])
            for q in range(3): spike(m, a + u * (.42 + .24 * q) + up * .15, up + u * .3, .30 - .03 * q, .06, f"a{i}_{n}")
            a, b = b, g(f"c{i}_{n}", 1); u = unit(b - a); o = unit(A3(FEET[2 * i + (n == "r")][3][0], FEET[2 * i + (n == "r")][3][1], .5)); o = unit(o - u * o.dot(u))
            for q in range(3): spike(m, a + u * (.30 + .30 * q) + o * .13, o + u * .35, .25 - .03 * q, .05, f"b{i}_{n}")
            # Armour: a flared cuff with teeth over each joint, and a long bare claw as a foot.
            for bone, p0, p1, r in ((f"a{i}_{n}", g(f"a{i}_{n}", 1), g(f"a{i}_{n}", 2), .25), (f"b{i}_{n}", g(f"b{i}_{n}", 1), g(f"b{i}_{n}", 2), .19)):
                v = unit(p1 - p0); h = np.linalg.norm(p1 - p0); m.t([p0 + v * (h * e) for e in (.62, .70, .80, .89, .95, .93)], np.array([.62, .92, .98, 1.12, 1.24, .95]) * r, SHELL, bone, 16)
                x = unit(np.cross(v, (.3, .2, 1))); y = np.cross(v, x)
                for e in np.arange(6) * W2 / 6: d = x * C(e) + y * S(e); spike(m, p0 + v * h * .92 + d * r * 1.08, d * .8 + v, .17 * r / .25, .042, bone, SPINE, .1, 6)
            p0, p1 = g(f"c{i}_{n}", 1), g(f"c{i}_{n}", 2); v = unit(p1 - p0); h = np.linalg.norm(p1 - p0); arc = lambda e: p0 + v * h * e + o * .10 * S(PI * min(e, 1.)); bone = f"c{i}_{n}"
            m.t([arc(e) for e in (.02, .10, .20, .30, .40, .48, .56, .60, .57)], [.10, .165, .185, .178, .160, .158, .172, .150, .10], SHELL, bone, 16); m.t([arc(e) for e in (.52, .60, .68, .78, .88, .96, 1.03)], [.125, .132, .122, .098, .066, .034, .004], SPINE, bone, 12, wear=.9)
            for q in range(3): spike(m, arc(.16 + .15 * q) + o * .15, o - v * .3, .22 - .04 * q, .045, bone, SPINE, .2, 7)
            # Knee cap: hides the dark ball from outside and from above.
            k = g(f"b{i}_{n}", 1); d = unit(o + A3(0, 0, .9)); x = unit(np.cross(d, v)); m.fuse(lambda K: [K.ellipsoid(k + d * .07 + x * e * .10, (.20, .22, .17), "x", "root", 14, frame=np.stack([x, np.cross(d, x), d])) for e in (-1, 0, 1)], SHELL, f"b{i}_{n}", .055, 2, (.03, .16), .5, ratio=.34)
            for e in (-1, 0, 1): spike(m, k + d * .21 + x * e * .13, d + x * e * .5, .30 if e == 0 else .20, .06, f"b{i}_{n}")
    # What the plate hides: a soft back, ribbed, with the heart of light behind it.
    P, f, N, h = geo["lid"]; bulge = .13 + .035 * np.sin(P[:, 1] * 17) + .02 * np.sin(P[:, 0] * 9 + 1) * np.sin(P[:, 1] * 6); I = P - N * bulge[:, None]; E_ = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    for _ in range(9): sm = np.zeros_like(I); cn = np.zeros(len(I)); np.add.at(sm, E_[:, 0], I[E_[:, 1]]); np.add.at(sm, E_[:, 1], I[E_[:, 0]]); np.add.at(cn, E_[:, 0], 1); np.add.at(cn, E_[:, 1], 1); I = .45 * I + .55 * sm / cn[:, None]
    h_, _ = curvature(I, f); a_ = len(m.f); m.raw(I, [tuple(q) for q in f.tolist()], I[:, :2], FLESH, "body", np.clip(np.stack([np.clip(h_ * 5, 0, 1), 1 - np.clip(-h_ * 6, 0, .8), 0 * h_, 0 * h_], -1), 0, 1)); m.boxed.append((a_, len(m.f), .6)); soft = BVHTree.FromPolygons([Vector(q) for q in I], [tuple(q) for q in f.tolist()])
    for i in range(6): y = .32 + .105 * i; P, N = snap(soft, [bmap((.055 + x * (.42 - .20 * abs(i - 1.6) / 4), y, .5)) for x in np.linspace(-1, 1, 15)], .004); m.t(P, .022, "Karkinos_Joint" if i % 2 else "Karkinos_Glow", "body", 8, wear=.4, **({} if i % 2 else dict(glow=.8)))
    # Broken rim, crack and staples between the two plates.
    rs = rim[:: max(1, len(rim) // 140)]; both = BVHTree.FromPolygons([Vector(p) for p in np.concatenate([geo["body"][0], geo["lid"][0]])], [tuple(t) for t in geo["body"][1].tolist()] + [tuple(int(x) + len(geo["body"][0]) for x in t) for t in geo["lid"][1].tolist()]); RP, RN = snap(both, rs)
    for P, N in runs(RP, RN): m.t(P - N * .035, .045 + .012 * np.sin(np.arange(len(P)) * 1.7), UNDER, "body", 7, wear=.8); m.t(P + N * .004, .016, "Karkinos_Black", "lid", 6)
    top = RP[:, 2] > H + .05; run = np.nonzero(top)[0]; k0 = max(np.split(run, np.nonzero(np.diff(run) > 1)[0] + 1), key=len); ctr = geo["lid"][0].mean(0); hv = ("body", "lid"); x = np.cross(RN[k0[len(k0) // 2]], RP[k0[len(k0) // 2] + 1] - RP[k0[len(k0) // 2] - 1]); hv = hv if x.dot(ctr - RP[k0[len(k0) // 2]]) > 0 else hv[::-1]
    suture(m, RP[k0], RN[k0], "lid", .19, .19, .024, hv, both)
    # Older wounds, closed with gold: across the head shield and on both arms.
    def wound(part, bone, pts, step=.15, size=.10, r=.016):
        P, N = snap(bvh[part], pts, 0, 60)
        for a, b in runs(P, N): m.t(a + b * .002, .014, "Karkinos_Black", bone, 6); m.t(a + b * .006, .006, "Karkinos_Glow", bone, 5, glow=.6)
        suture(m, P, N, bone, step, size, r, None, bvh[part])
    wound("body", "body", [(.95, -.55, H + .9), (.55, -.35, H + 1.), (.25, -.62, H + 1.), (.02, -.95, H + .9)]); wound("body", "body", [(-1.2, .25, H + .5), (-.9, -.15, H + .8), (-.75, -.55, H + .6)])
    for n, k in (("l", (.25, .60)), ("r", (.45, .85))):
        a, b = [np.array(bones[f"hand_{n}"][q]) for q in (1, 2)]; u = b - a; sd = unit(np.cross(u, (0, 0, 1))); sd = sd if sd[1] < 0 else -sd; wound(f"hand_{n}", f"hand_{n}", [a + u * (k[0] + (k[1] - k[0]) * q) + A3(0, 0, .45 - .25 * q) + sd * (.05 + .45 * q) for q in np.linspace(0, 1, 5)], .16, .11)
    # Spines: the strongest bumps of the scan carry real thorns.
    def thorns(part, bone, count, gap, Lr, keep=lambda p, n: True):
        P, f, N, h = geo[part]; got = []
        for i in np.argsort(-h):
            if len(got) >= count: break
            if not keep(P[i], N[i]) or any(np.linalg.norm(P[i] - g) < gap for g in got): continue
            got.append(P[i]); L = rng.uniform(*Lr); spike(m, P[i] - N[i] * .03, N[i] + A3(0, 0, .15), L, L * .20, bone, n=9)
    out = lambda p, n: n[2] > -.35
    thorns("body", "body", 34, .27, (.22, .42), out); thorns("lid", "lid", 26, .27, (.20, .46), out)
    for n in "lr": thorns(f"upper_{n}", f"upper_{n}", 16, .26, (.18, .34)); thorns(f"fore_{n}", f"fore_{n}", 10, .22, (.18, .32)); thorns(f"hand_{n}", f"hand_{n}", 12, .27, (.20, .40)); [(thorns(f"a{i}_{n}", f"a{i}_{n}", 4, .17, (.12, .22)), thorns(f"b{i}_{n}", f"b{i}_{n}", 3, .19, (.10, .19))) for i in range(4)]
    # Barnacles, in families.
    for part, bone, k in (("body", "body", 9), ("lid", "lid", 6), ("upper_l", "upper_l", 3), ("hand_l", "hand_l", 4), ("hand_r", "hand_r", 3), ("fore_r", "fore_r", 2), ("upper_r", "upper_r", 3)):
        P, f, N, h = geo[part]
        for _ in range(k):
            i = rng.integers(len(P)); c = P[i]
            for _ in range(7): d = rng.normal(size=3) * .12; q, nn = snap(bvh[part], [c + d + N[i] * .02]); barnacle(m, q[0], nn[0], rng.uniform(.035, .085), bone, rng)
    # Eyes on stalks, a mouth of plates under the beak.
    for n, s in SIDE.items():
        a, b = [np.array(bones[f"eye_{n}"][q]) for q in (1, 2)]; m.t([a - (b - a) * .3, (a + b) / 2 + A3(s * .03, 0, 0), b], [.085, .06, .055], JOINT, f"eye_{n}", 12); m.e(b, (.115, .115, .13), "Karkinos_Black", f"eye_{n}", 18); m.e(b + A3(s * .02, -.045, .012), (.088, .085, .10), EYE, f"eye_{n}", 16, glow=1.); m.ring(b - (b - a) * .18, .085, .018, GOLD, f"eye_{n}", "z", 20)
        for q in range(3): m.e((s * (.10 + .10 * q), -1.06 + .10 * q, H - .02 - .03 * q), (.075, .05, .22 - .03 * q), UNDER, "jaw", 14, wear=.8); spike(m, (s * (.10 + .10 * q), -1.10 + .10 * q, H - .22 + .03 * q), (-s * .4, -.5, -1), .15, .03, "jaw")
        for q in range(2): o = A3(s * (.10 + .07 * q), -1.35 + .1 * q, H + .24); m.t(CubicSpline(np.arange(4), [o, o + A3(s * .25, -.45, .25), o + A3(s * .6, -.85, .15 - .1 * q), o + A3(s * 1.05, -1.1, -.25 - .2 * q)])(np.linspace(0, 3, 22)), np.linspace(.024, .003, 22), JOINT, "head", 6)
    # The wreck it carries: a broken mast with a rag of sail, an anchor and its chain.
    mb, _ = snap(bvh["body"], [(-.62, -.02, H + 1.2)]); mb = mb[0]; md = unit((-.34, .30, 1)); mt = mb + md * 2.0; X = unit(np.cross(md, (0, 1, 0))); T_ = np.linspace(0, 1, 16)
    m.t([mb - md * .30 + md * 2.3 * t + X * .03 * S(t * 5) for t in T_], .155 - .045 * T_, WOOD, "body", 16, wear=.9)
    for i in range(9): a = W2 * i / 9; o = mt + (X * C(a) + np.cross(md, X) * S(a)) * .075; L = rng.uniform(.10, .42); m.t([o - md * .1, o + md * L * .6, o + md * L], [.040, .026, .002], WOOD, "body", 6, wear=.9)
    for z in (.45, 1.25): m.lathe([(.17, -.05), (.185, -.03), (.185, .03), (.17, .05)], RUST, "body", 20, mb + md * z, np.stack([X, np.cross(md, X), md]), wear=.9)
    yc = mb + md * 1.45; yd = unit((.72, .55, -.16)); m.t([yc - yd * .62, yc, yc + yd * .85], [.05, .075, .045], WOOD, "body", 10, wear=.9); m.t([yc + X * .1 * C(a) + np.cross(md, X) * .13 * S(a) + md * (.03 * S(a * 2.5)) for a in np.linspace(0, W2 * 2, 40)], .02, "Karkinos_Thread", "body", 7)
    for i in range(6): p = yc + yd * (-.50 + .24 * i) - A3(0, 0, .04); ribbon(m, rng, p, (.35, 1, 0), SAIL, rng.uniform(.6, 1.25), .27, "body", .30)
    re_ = snap(bvh["body"], [(.55, .25, H + 1.)], -.03)[0][0]; m.t([mt - md * .3, mt * .5 + re_ * .5 - A3(0, 0, .08), re_], .014, "Karkinos_Thread", "body", 6)
    ap, an = snap(bvh["body"], [(.80, .02, H + 1.)]); ap = ap[0]; ad = unit((.42, -.10, 1.)); ax = unit(np.cross(ad, (0, 1, .2))); at = ap + ad * 1.05  # Anchor, one fluke deep in the shell.
    m.t([ap - ad * .22, ap + ad * .4, at], [.075, .06, .05], RUST, "body", 12, wear=.9); m.t([ap - ad * .1 + ax * .62 * S(q) + ad * .55 * (1 - C(q)) for q in np.linspace(-1.35, 1.35, 21)], .075 - .04 * np.abs(np.linspace(-1, 1, 21)) ** 2, RUST, "body", 10, wear=.9); m.t([at - ad * .14 - ax.dot(ax) * np.cross(ad, ax) * .42, at - ad * .14 + np.cross(ad, ax) * .42], .04, WOOD, "body", 10); m.ring(at + ad * .10, .12, .025, RUST, "body", "y", 20)
    for s in (-1, 1): q = 1.35 * s; o = ap - ad * .1 + ax * .62 * S(q) + ad * .55 * (1 - C(q)); spike(m, o - ad * .04, ad + ax * s * .1, .36, .13, "body", RUST, 0, 8)
    P, N = snap(bvh["body"], [at * .7 + ap * .3 + A3(.1, .1, .1), (.95, -.15, H + .8), (.55, -.30, H + 1.1), (.05, -.22, H + 1.1), (-.40, -.40, H + 1.), (-1.0, -.35, H + .7), (-1.35, -.10, H + .2)], .055, 60); chain(m, P, .20, "body", N)
    for n, k in (("r", .52), ("l", .30)):  # Chains around the arms, with a loose end.
        a, b = [np.array(bones[f"upper_{n}"][q]) for q in (1, 2)]; u = unit(b - a); x = unit(np.cross(u, (0, 0, 1))); y = np.cross(x, u); L = np.linalg.norm(b - a); R_ = [a + u * (L * k + .20 * q / W2) + (x * C(q) + y * S(q)) * .8 for q in np.linspace(0, W2 * (2 if n == "r" else 1), 60)]; P, N = snap(bvh[f"upper_{n}"], R_, .05); chain(m, P, .18, f"upper_{n}", N); o = P[P[:, 2].argmin()]; chain(m, [o, o - A3(.02, .03, .30), o - A3(0, .02, .62)], .18, f"upper_{n}", None)
    for i in range(24):  # Weeds.
        part = ("body", "body", "upper_l", "upper_r", "hand_l", "hand_r")[i % 6]; P, f, N, h = geo[part]; c = np.nonzero((N[:, 2] < .35) & (N[:, 2] > -.6))[0]; j = rng.choice(c); ribbon(m, rng, P[j] - N[j] * .02, N[j] * (1, 1, 0) + 1e-3, WEED, rng.uniform(.35, .85), rng.uniform(.10, .18), part, .10)
    return m, geo, bones
JAW = {}
def jaws(m, n):
    """Two great jaws, the upper one moving. Left: a crusher with molars. Right: a longer cutter with saw teeth."""
    o, u, sd, up, L = JAW[n]; fat = 1.18 if n == "l" else .94
    for g, bone in ((1, f"finger_{n}"), (-1, f"hand_{n}")):
        mid = lambda t: o + u * (L * t - .10) + up * g * ((.25 * (1 - t) + .27 * S(PI * t ** .85)) * (1. if g > 0 else .92)); th = lambda t: (.30 * (1 - t) ** .62 + .03) * fat; Q = np.linspace(0, .97, 15)
        m.fuse(lambda k: [k.ellipsoid(mid(t), (th(t) * 1.02 + .05, th(t) * .78, th(t)), "x", "root", 18, frame=np.stack([unit(mid(t + .02) - mid(t - .02)), sd, np.cross(unit(mid(t + .02) - mid(t - .02)), sd)])) for t in Q], SHELL, bone, .034, 3, (.030, .20), .55, ratio=.30)
        q = [mid(t) for t in np.linspace(.80, 1.06, 8)]; m.t(q, np.array([.165, .16, .145, .125, .10, .072, .04, .004]) * fat * 1.05, SPINE, bone, 14, wear=.9)
        k = 6 if n == "l" else 10
        for i in range(k):
            t = .16 + .66 * (i + .25 * (g < 0)) / k; T = unit(mid(t + .02) - mid(t - .02)); inn = unit(np.cross(T, sd) * g * (1 if np.dot(np.cross(T, sd), up) < 0 else -1)); c = mid(t) + inn * th(t) * .86
            if n == "l": m.e(c, (.095, .10, .085 * (1.35 - t * .6)), SPINE, bone, 12, frame=np.stack([T, sd, inn]), wear=.9)
            else: spike(m, c - inn * .02, inn + T * -.25, .20 - .08 * t, .062, bone, SPINE, 0, 8)
        for i in range(7 if g > 0 else 5): t = .06 + .115 * i; spike(m, mid(t) + up * g * th(t) * .92 + sd * .05 * (-1) ** i, up * g + u * .35 + sd * .25 * (-1) ** i, .34 - .032 * i, .065, bone)
        for i in range(5): t = rng_j.uniform(.05, .6); a = rng_j.uniform(-.5, .5); d = unit(sd * (1 if i % 2 else -1) + up * a); barnacle(m, mid(t) + d * th(t) * .74, d, rng_j.uniform(.035, .07), bone, rng_j)
        a = np.linspace(0, W2, 26); m.t([mid(.10) + (sd * C(q) * .82 + up * S(q) * 1.03) * (th(.10) + .012) for q in a], .020, GOLD, bone, 7, wear=.9)
rng_j = np.random.default_rng(21)

def finish(m, ob, geo):
    """Adds the UV sets read by the hero materials: trims, emblem, then grime of the ground and tone of the plate."""
    me = ob.data; L = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", L); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); z = V.reshape(-1, 3)[:, 2]; W = m.W; tone = (W.argmax(1) * .377 + .2) % 1
    for n in ("Trim", "Emblem"): me.uv_layers.new(name=n)
    me.uv_layers.new(name="Info").data.foreach_set("uv", np.stack([np.clip(.75 * smooth(.85, .0, z), 0, 1), tone], 1)[L].astype(np.float32).ravel()); me.uv_layers[0].active = True; me.uv_layers[0].active_render = True
META = {}
def prop(ob, name, m, keep, origin, thick=0.):
    """A loose copy of some bones, around one of them."""
    ids = [m.gn.index(k) for k in keep]; sel = m.W[:, ids].sum(1) > .5; me = ob.data.copy(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v in b.verts if not sel[v.index]], context="VERTS")
    for v in b.verts: v.co -= Vector(origin)
    b.to_mesh(me); b.free()
    if thick: q = o.modifiers.new("s", "SOLIDIFY"); q.thickness = thick; q.offset = -1
    o.vertex_groups.clear(); export_static(o, f"{EXP}{name}.fbx"); n = len(me.polygons); META[name] = dict(folder="/Game/Meshes/World", nanite=False, collision="none"); print(f"@@ {name} {n} faces", flush=True); bpy.data.objects.remove(o)
def small(name, build, view=False):
    m = Creature({"root": B["root"]}); build(m); m.occlude(6, .4); o = m.build(name); finish(m, o, None); export_static(o, f"{EXP}{name}.fbx"); META[name] = dict(folder="/Game/Meshes/World", nanite=False, collision="none"); print(f"@@ {name} tris {o['tris']}", flush=True)
    if view: preview([o], f"{OUT}{name}.png", (900, 500), ((-25, 25),), (0, 0, .1), 7 if "Mound" in name else .9, COLK)
    bpy.data.objects.remove(o)
def mound(m):
    rng = np.random.default_rng(5); T = np.linspace(0, W2, 73); R = np.linspace(0, 1, 26); G = np.zeros((73, 26, 3)); ph = rng.random(8) * 6
    for i, a in enumerate(T):
        wob = 1 + .10 * S(3 * a + ph[0]) + .06 * S(7 * a + ph[1]); r = R * 3.1 * wob; n = sum(np.sin(r * f * C(a) * 1.7 + ph[k]) * np.cos(r * f * S(a) * 1.9 + ph[k + 3]) / f for k, f in enumerate((1.6, 3.7, 7.9))); G[i] = np.stack([r * C(a), r * S(a), (.62 * (1 - R ** 2) ** 1.6 + .10 * n * (1 - R ** 4)) * 1. - .06 * R ** 6], -1)
    m.grid(G, SANDM, "root", thick=0, closed=True, wear=.0, flip=False)
    for i in range(26): a, r = rng.uniform(0, W2), rng.uniform(.7, 2.7); p = A3(C(a) * r, S(a) * r, .55 * (1 - (r / 3.1) ** 2) ** 1.6 - .02); d = unit((C(a) * .8, S(a) * .8, rng.uniform(.2, 1))); s = rng.uniform(.12, .38); m.box(p, (s * 1.3, s, s * .45), SANDM if i % 3 else "Karkinos_Barnacle", "root", frame=frame(d, rng.normal(size=3)), bevel=.45)
    for i in range(17): a, r = rng.uniform(0, W2), rng.uniform(.1, 1.7); m.t([(C(a) * r, S(a) * r, .1), (C(a) * r * 1.03, S(a) * r * 1.03, .62), (C(a) * r * 1.12, S(a) * r * 1.12, rng.uniform(.75, 1.15))], [.10, .06, .003], SPINE, "root", 9, wear=.7)
def stone(m):
    rng = np.random.default_rng(3); u = np.linspace(0, W2, 21); v = np.linspace(0, PI, 13); U, V_ = np.meshgrid(u, v, indexing="ij"); r = .24 * (1 + .16 * np.sin(U * 2 + 1) * np.sin(V_) + .10 * np.sin(V_ * 5 + U * 3)); r[-1] = r[0]; m.grid(np.stack([r * np.cos(U) * np.sin(V_), r * np.sin(U) * np.sin(V_), .8 * r * np.cos(V_)], -1), SHELL, "root", thick=0, closed=True, flip=True, wear=.6)
    for i in range(9): d = unit(rng.normal(size=3)); barnacle(m, d * .215, d, rng.uniform(.03, .06), "root", rng)
    for i in range(5): d = unit(rng.normal(size=3)); spike(m, d * .2, d, .13, .03, "root")

# ---------------------------------------------------------------- Clips
REST = ARM0; pt = lambda *x: A3(*x)
WIDE = pt(2.45, -.05, 1.75, 3.05, -.30, 2.0, 4.35, -1.45, 2.15); MID = pt(2.35, -1.35, 1.05, 2.60, -2.05, .95, 2.35, -3.95, .75); CROSS = pt(1.85, -1.60, 1.1, 1.40, -2.15, .95, -1.0, -3.05, .75)
UP = pt(1.95, -.85, 2.35, 1.95, -1.05, 3.0, 1.35, -2.1, 4.35); DOWN = pt(1.95, -1.45, 1.25, 1.75, -2.10, 1.15, 1.05, -3.75, .30); SPREAD = pt(2.45, -.95, 1.5, 2.85, -1.55, 1.55, 3.0, -3.45, 1.35); CLOSE = pt(1.90, -1.60, 1.35, 1.55, -2.25, 1.25, .55, -3.95, 1.05)
TUCK = pt(2.05, -1.30, 1.10, 1.75, -1.85, 1.0, .35, -2.45, .85); FLARE = pt(2.20, -.45, 2.45, 2.70, -.50, 3.05, 2.75, -1.10, 4.85); LOW = pt(2.30, -1.25, .95, 2.30, -1.95, .60, 1.05, -3.25, .35); GUARD = pt(2.10, -1.35, 1.70, 1.80, -1.95, 1.85, .45, -2.70, 2.15)
CURL = {i: A3(.55 + .12 * (i in (1, 2)), -.25 + .42 * i, H - 1.35) for i in range(4)}
DEEP = -4.7
def rig(R, bones):
    rot = lambda M: np.array(M.to_3x3())
    def pose(body=(0, 0, 0), loc=(0, 0, 0), feet=None, arms=(REST, REST), snapp=(8, 8), eyes=((0, 0, 0), (0, 0, 0)), head=(0, 0, 0), jaw=0., lid=0., curl=0., sink=0., dug=False):
        """arms: elbow, wrist and base of the fingers of the left claw, in the axes of the body; the right one is mirrored."""
        f = feet or (lambda n, i: (0, 0, 0)); p = {"body": (body, A3(*loc) + (0, 0, sink)), "head": (head, (0, 0, 0)), "jaw": ((jaw, 0, 0), (0, 0, 0)), "lid": ((lid, 0, 0), (0, 0, 0))}
        for k, (n, s) in enumerate(SIDE.items()): p[f"eye_{n}"] = (eyes[k], (0, 0, 0))
        def ik(n, D):
            if n != "body": return None
            o = {}; M = D["body"]; Rm = rot(M); yaw = math.radians(body[2]); Rz = np.array([[C(yaw), -S(yaw), 0], [S(yaw), C(yaw), 0], [0, 0, 1]])
            for k, (n, s) in enumerate(SIDE.items()):
                a = np.array(M @ Vector(bones[f"upper_{n}"][1])); Q = [np.array(M @ Vector(arms[k][j:j + 3] * (s, 1, 1))) for j in (0, 3, 6)]
                for q, L, b, zl in zip(Q, LEN[n], ("upper", "fore", "hand"), (.55, .62, .16)):
                    d = unit(q - a); low = min(.95, (zl - a[2]) / (L + (JAW[n][4] if b == "hand" else 0)))
                    if d[2] < low and not dug and sink > -.05: h = unit(d * (1, 1, 0)); d = h * math.sqrt(1 - low * low) + A3(0, 0, low)  # A claw lies on the ground, never under it.
                    e = a + d * L; o[f"{b}_{n}"] = R.swing(f"{b}_{n}", a, e); a = e
                h = Vector(bones[f"finger_{n}"][1]); o[f"finger_{n}"] = o[f"hand_{n}"] @ Matrix.Translation(h) @ Matrix.Rotation(math.radians(max(-3., snapp[k] - 4)), 4, Vector(JAW[n][2])) @ Matrix.Translation(-h)
            for n, i, foot, d in FEET:
                s = SIDE[n]; hip = np.array(M @ Vector(HIP[n, i])); off = np.array(f(n, i), float); F = Rz @ foot + off + (loc[0], loc[1], sink); dd = Rz @ d; lift = min(max(off[2], 0), 1); J = F - dd * (.20 + .30 * lift) + A3(0, 0, .58 - .1 * lift); up = A3(0, 0, 1)
                if curl: g = np.array(M @ Vector(CURL[i] * (s, 1, 1))); F = F + (g - F) * curl; J = J + (g + Rm @ A3(s * .32, 0, .30) - J) * curl; up = unit(up + (Rm @ A3(s * .9, 0, .5) - up) * curl)
                K, J = bend(hip, J, LA, LB, up); o[f"a{i}_{n}"] = R.swing(f"a{i}_{n}", hip, K); o[f"b{i}_{n}"] = R.swing(f"b{i}_{n}", K, J); o[f"c{i}_{n}"] = R.swing(f"c{i}_{n}", J, F)
            return o
        return R.solve(p, ik)
    w = lambda t, a, o=0.: a * S(W2 * t + o)
    def gait(t, dx, dy, lift, duty=.58):
        def f(n, i):
            p = (t + (0 if (i + (n == "r")) % 2 else .5) + .05 * i) % 1; k = .5 - p / duty if p < duty else -.5 + (p - duty) / (1 - duty); return (dx * k, dy * k, 0 if p < duty else lift * S(PI * (p - duty) / (1 - duty)))
        return f
    def look(t, a=9): return ((w(t, a), w(t, a * .7, 1), 0), (w(t, a, 2.2), w(t, a * .7, 3), 0))
    br = lambda t, o=0.: A3(0, 0, .05, 0, 0, .09, 0, -.05, .13) * S(W2 * t + o)
    def bake(n, d, fn): R.bake(f"A_Karkinos_{n}", d, fn)
    bake("Idle", 3.4, lambda t: pose((w(t, 1.2), w(t, 1., 1), w(t, 1.5, 2)), (0, 0, w(t, .05)), None, (REST + br(t, .4), REST + br(t, 1.6)), (8 + 7 * max(0, S(W2 * t * 2)) , 8 + 9 * max(0, S(W2 * t * 2 + 2.4))), look(t), jaw=w(3 * t, 6)))
    bake("IdleHurt", 2.6, lambda t: pose((9 + w(t, 2), w(t, 2.5, 1), w(t, 3, 2)), (0, .1, -.32 + w(t, .06)), None, (GUARD + br(t), GUARD + br(t, 2)), (5, 5), look(t, 14), jaw=10 + w(4 * t, 9)))
    # It goes towards its prey with one side forward, like every crab.
    st = 1.12
    bake("Walk", .84, lambda t: pose((2 + w(2 * t, 1.2), w(t, 2.5), -40), (0, 0, -.06 + w(2 * t, .045)), gait(t, 0, -st, .42), (REST + br(t) + A3(.1, .2, .1, .1, .2, .1, .3, .3, .1), REST + br(t, 2)), (12, 12), look(t), jaw=w(2 * t, 6)))
    bake("WalkB", .84, lambda t: pose((-2 + w(2 * t, 1.2), w(t, 2.5), 25), (0, 0, -.06 + w(2 * t, .045)), gait(t, 0, st, .42), (GUARD * .4 + REST * .6 + br(t), GUARD * .4 + REST * .6 + br(t, 2)), (12, 12), look(t)))
    bake("WalkL", .84, lambda t: pose((w(2 * t, 1.2), w(t, 2.5) - 3, 0), (0, 0, -.06 + w(2 * t, .045)), gait(t, st, 0, .42), (REST + br(t), REST + br(t, 2)), (12, 12), look(t)))
    bake("WalkR", .84, lambda t: pose((w(2 * t, 1.2), w(t, 2.5) + 3, 0), (0, 0, -.06 + w(2 * t, .045)), gait(t, -st, 0, .42), (REST + br(t), REST + br(t, 2)), (12, 12), look(t)))
    bake("Stagger", .7, lambda t: pose((env(t, (0, 0), (.25, -12), (1, 0)), 7 * S(13 * t) * (1 - t), 0), (0, env(t, (0, 0), (.25, .40), (1, 0)), env(t, (0, 0), (.25, -.18), (1, 0))), None, [env(t, (0, REST), (.25, WIDE * .4 + REST * .6), (1, REST))] * 2, (25 * (1 - t), 25 * (1 - t))))
    def reel(t):
        k = env(t, (0, 0), (.12, 1), (.80, 1), (1, 0)); sh = (1 - t) ** 2
        return pose((env(t, (0, 0), (.10, -20), (.32, 9), (.80, 9), (1, 0)), 12 * S(15 * t) * sh, 9 * S(8 * t) * sh), (.18 * S(12 * t) * sh, env(t, (0, 0), (.12, .65), (.80, .55), (1, 0)), env(t, (0, 0), (.10, .20), (.32, -.62), (.80, -.58), (1, 0))), lambda n, i: (0, 0, .5 * env(t, (0, 0), (.08, 1 if i < 2 else 0), (.24, 0), (1, 0))), [env(t, (0, REST), (.12, WIDE), (.38, LOW), (.80, LOW), (1, REST))] * 2, [env(t, (0, 8), (.1, 36), (.4, 14), (1, 8))] * 2, [(26 * k * S(18 * t), 0, 20 * k)] * 2, jaw=22 * k)
    bake("Break", 1.8, reel)
    def death(t):
        """Rears up, loses its balance, falls on its back, legs folding one last time."""
        ro = env(t, (0, 0), (.14, -5), (.27, 24), (.46, 172), (.54, 158), (.62, 166), (1, 165)); z = env(t, (0, 0), (.14, .32), (.27, .55), (.38, .80), (.46, -.42), (.52, -.28), (.60, -.44), (1, -.45)); cu = env(t, (0, 0), (.36, .05), (.52, .45), (.70, .72), (.80, .60), (1, 1)); tw = (1 - t) * S(38 * t) * (t > .46)
        lp = env(t, (0, REST), (.15, FLARE), (.36, WIDE), (.55, SPREAD), (1, TUCK)); rp = env(t, (0, REST), (.15, FLARE), (.40, UP), (.60, WIDE), (1, SPREAD * .5 + TUCK * .5)); return pose((env(t, (0, 0), (.14, -26), (.3, -10), (.5, 0), (1, 4)), ro + 2 * tw, env(t, (0, 0), (.5, 14), (1, 18))), (env(t, (0, 0), (.27, .15), (.46, .85), (1, .9)), env(t, (0, 0), (.14, .5), (1, .4)), z), lambda n, i: (0, 0, .5 * tw), (lp, rp), [env(t, (0, 8), (.15, 38), (.6, 25), (1, 4))] * 2, curl=float(cu), jaw=20 * (1 - t))
    bake("Death", 3.0, death)
    def intro(t):
        """The claws break the ground first, the body heaves out behind them; then it rears and snaps both claws."""
        z = env(t, (0, DEEP), (.40, DEEP), (.47, -2.9), (.53, .50), (.585, -.30), (.64, 0), (1, 0)); fl = env(t, (0, 0), (.64, 0), (.74, 1), (.93, 1), (1, 0)); cl = lambda o: 34 * abs(S(W2 * (t - .74) * 9 + o)) * fl; sh = fl * S(70 * t)
        lp = env(t, (0, UP), (.45, UP), (.53, FLARE), (.60, DOWN), (.65, DOWN), (.75, FLARE), (.93, FLARE), (1, REST)); rp = env(t, (0, UP), (.47, UP), (.54, FLARE), (.62, DOWN), (.66, DOWN), (.76, FLARE), (.93, FLARE), (1, REST))
        lg = env(t, (0, 1), (.49, 1), (.58, 0), (1, 0)); fz = env(t, (0, DEEP), (.44, DEEP), (.51, .15), (.585, 0), (1, 0)); return pose((env(t, (0, -30), (.46, -34), (.53, -22), (.60, 8), (.66, 2), (.76, -19), (.93, -17), (1, 0)), 1.5 * sh, 0), (0, .25 * fl, z - fz), lambda n, i: (0, .35 * fl * (i > 1), .45 * fl * (i == 0) * (1 + .3 * S(30 * t + (n == "r") * 2))), (lp, rp), (8 + cl(0), 8 + cl(1.2)), look(t, 10), jaw=14 * fl + 4 * sh, curl=float(.35 * lg), sink=float(fz))
    bake("Intro", 5.6, intro)
    def sweep(side):
        def fn(t):
            q = env(t, (0, 0), (.36, 1), (.41, 1.05), (.52, -1), (.66, -.9), (1, 0)); a = env(t, (0, REST), (.34, WIDE), (.40, WIDE + A3(0, .1, 0, 0, .2, .1, .1, .35, .1)), (.455, MID), (.52, CROSS), (.66, CROSS), (1, REST)); o = env(t, (0, REST), (.36, GUARD), (.55, SPREAD * .5 + REST * .5), (1, REST)); s = -side
            return pose((env(t, (0, 0), (.38, -4), (.47, 6), (1, 0)), s * 6 * q, s * -24 * q), (s * -.25 * q, env(t, (0, 0), (.38, .35), (.48, -.30), (.66, -.25), (1, 0)), -.12 * abs(q)), lambda n, i: (0, 0, .28 * (i % 2) * env(t, (0, 0), (.12, 1), (.24, 0), (.42, 0), (.47, .6), (.54, 0), (1, 0))), (a, o) if side < 0 else (o, a), (env(t, (0, 8), (.36, 34), (.5, 22), (1, 8)), 10) if side < 0 else (10, env(t, (0, 8), (.36, 34), (.5, 22), (1, 8))))
        return fn
    bake("SweepL", 1.8, sweep(-1)); bake("SweepR", 1.8, sweep(1))
    bake("Pinch", 1.8, lambda t: pose((env(t, (0, 0), (.36, -9), (.46, 7), (.65, 6), (1, 0)), 0, 0), (0, env(t, (0, 0), (.38, .70), (.46, -.55), (.65, -.5), (1, 0)), env(t, (0, 0), (.36, -.22), (.46, 0), (1, 0))), None, [env(t, (0, REST), (.34, SPREAD), (.40, SPREAD + A3(.1, .1, 0, .2, .2, 0, .4, .2, 0)), (.46, CLOSE), (.66, CLOSE), (1, REST))] * 2, [env(t, (0, 8), (.30, 42), (.43, 42), (.465, -8), (.66, -6), (1, 8))] * 2, jaw=env(t, (0, 0), (.4, 20), (1, 0))))
    bake("Slam", 2.0, lambda t: pose((env(t, (0, 0), (.33, -30), (.40, -33), (.455, 12), (.64, 9), (1, 0)), 0, 0), (0, env(t, (0, 0), (.38, .60), (.455, -.35), (.64, -.3), (1, 0)), env(t, (0, 0), (.12, -.22), (.38, .55), (.455, -.32), (.64, -.28), (1, 0))), lambda n, i: (0, 0, (.55 if i == 0 else 0) * env(t, (0, 0), (.3, 1), (.41, 1), (.455, 0), (1, 0))), [env(t, (0, REST), (.33, UP), (.40, UP + A3(0, .1, .1, 0, .3, .1, 0, .7, .1)), (.455, DOWN), (.66, DOWN), (1, REST))] * 2, [env(t, (0, 8), (.3, 30), (.46, 2), (1, 8))] * 2))
    bake("Spray", 1.9, lambda t: pose((env(t, (0, 0), (.36, -22), (.45, 6), (.6, 3), (1, 0)), 1.2 * S(60 * t) * env(t, (0, 0), (.1, 1), (.42, 1), (.5, 0), (1, 0)), 0), (0, env(t, (0, 0), (.38, .45), (.46, -.15), (1, 0)), env(t, (0, 0), (.36, .1), (.45, -.1), (1, 0))), None, [env(t, (0, REST), (.30, WIDE * .45 + REST * .55), (.55, SPREAD), (1, REST))] * 2, (18, 18), [(0, 0, env(t, (0, 0), (.36, 18), (.5, -12), (1, 0)))] * 2, (env(t, (0, 0), (.36, -14), (.45, 12), (1, 0)), 0, 0), env(t, (0, 0), (.30, 12), (.42, 42), (.6, 36), (1, 0))))
    def dig(t):
        z = env(t, (0, 0), (.07, .14), (.16, -.45), (.24, -.35), (.45, DEEP * .86), (.55, DEEP), (1, DEEP)); k = env(t, (0, 0), (.08, 1), (.4, 1), (.5, 0), (1, 0)); return pose((env(t, (0, 0), (.15, -8), (.45, -16), (1, 0)), 9 * k * S(52 * t), 16 * k * S(27 * t)), (0, 0, 0), lambda n, i: (0, 0, .35 * k * max(0, S(60 * t + i * 1.7 + (n == "r") * 3))), [env(t, (0, REST), (.10, LOW + A3(0, 0, 0, .1, .1, 0, .3, .3, 0) * S(50 * t + q)), (.28, GUARD), (.45, UP), (1, UP)) for q in (0, 2)], (25, 25), sink=float(z), curl=float(env(t, (0, 0), (.15, 0), (.4, .3), (1, .3))))
    bake("Bury", 2.0, dig)
    bake("Buried", 1.0, lambda t: pose((-20, 0, 0), arms=(UP, UP), sink=DEEP, curl=.3))
    def emerge(t):
        z = env(t, (0, DEEP), (.28, DEEP), (.38, -3.1), (.455, .70), (.56, -.36), (.68, 0), (1, 0)); fz = env(t, (0, DEEP), (.30, DEEP), (.44, .45), (.55, 0), (1, 0)); return pose((env(t, (0, -20), (.40, -36), (.47, -16), (.56, 10), (.70, 2), (1, 0)), 0, 0), (0, 0, z - fz), None, (env(t, (0, UP), (.38, UP), (.46, FLARE), (.60, SPREAD), (1, REST)), env(t, (0, UP), (.40, UP), (.48, FLARE), (.62, SPREAD), (1, REST))), [env(t, (0, 5), (.40, 40), (.5, 40), (.58, 0), (1, 8))] * 2, sink=float(fz), curl=float(env(t, (0, .3), (.40, .5), (.54, 0), (1, 0))), jaw=env(t, (0, 0), (.42, 30), (.7, 10), (1, 0)))
    bake("Emerge", 1.9, emerge)
    def rush(t):
        y = env(t, (0, 0), (.16, 82), (.76, 82), (1, 0)); g = env(t, (0, 0), (.36, .15), (.44, 1), (.70, 1), (.80, 0), (1, 0)); f = gait(t * 7, 0, -1.3, .45); return pose((0, env(t, (0, 0), (.36, 11), (.45, -9), (.72, -6), (1, 0)), y), (0, env(t, (0, 0), (.36, .85), (.45, -.1), (1, 0)), env(t, (0, 0), (.36, -.38), (.5, -.15), (1, 0))), lambda n, i: tuple(np.array(f(n, i)) * g), (env(t, (0, REST), (.3, GUARD), (.76, GUARD), (1, REST)), env(t, (0, REST), (.3, TUCK), (.76, TUCK), (1, REST))), (20, 20))
    bake("Rush", 2.0, rush)
    def stab(t):
        """The front legs do the work of the lost claws: they rise, then nail the ground, left and right."""
        u = env(t, (0, 0), (.30, 1), (.38, 1), (.45, 0), (1, 0)); fw = env(t, (0, 0), (.36, .1), (.45, 1), (.62, 1), (1, 0)); return pose((env(t, (0, 0), (.34, -23), (.45, 10), (.62, 8), (1, 0)), 0, 0), (0, env(t, (0, 0), (.36, .5), (.45, -.65), (.62, -.6), (1, 0)), env(t, (0, 0), (.36, .3), (.45, -.25), (1, 0))), lambda n, i: (-SIDE[n] * 1.65 * fw, -2.0 * fw - .5 * u, 2.0 * u) if i == 0 else (-SIDE[n] * .5 * fw, -1.5 * fw, 1.2 * u) if i == 1 else (0, -.3 * fw, 0), [env(t, (0, REST), (.34, WIDE), (.62, WIDE * .5 + REST * .5), (1, REST))] * 2, (20, 20), jaw=env(t, (0, 0), (.4, 30), (1, 0)))
    bake("Stab", 1.8, stab)
    bake("Crush", 2.1, lambda t: pose((env(t, (0, 0), (.30, -14), (.40, -8), (.455, 3), (1, 0)), 0, env(t, (0, 0), (.36, 10), (.46, 0), (1, 0))), (0, 0, env(t, (0, 0), (.12, -.42), (.34, 1.02), (.40, 1.08), (.455, -.62), (.52, -.48), (.60, -.60), (1, 0))), lambda n, i: (0, 0, 0), [env(t, (0, REST), (.34, FLARE), (.41, FLARE), (.47, WIDE * .6 + LOW * .4), (.65, WIDE * .6 + LOW * .4), (1, REST))] * 2, (28, 28), jaw=env(t, (0, 0), (.4, 26), (1, 0))))

    def hammer(side):
        """The other claw answers a sweep: it climbs at once, waits a beat, then falls like a hammer."""
        def fn(t):
            a = env(t, (0, REST), (.24, UP), (.41, UP + A3(0, .1, .1, 0, .4, .1, .1, .9, 0)), (.455, DOWN), (.66, DOWN), (1, REST)); o = env(t, (0, REST), (.3, LOW), (.6, LOW), (1, REST)); k = env(t, (0, 0), (.30, 1), (.41, 1.1), (.455, -.8), (.66, -.7), (1, 0)); s = -side
            return pose((env(t, (0, 0), (.38, -19), (.455, 11), (.66, 8), (1, 0)), s * -13 * k, s * -9 * k), (0, env(t, (0, 0), (.38, .4), (.455, -.45), (.66, -.4), (1, 0)), env(t, (0, 0), (.38, .22), (.455, -.30), (.66, -.26), (1, 0))), lambda n, i: (0, 0, .4 * (i == 0) * (SIDE[n] == s) * env(t, (0, 0), (.25, 1), (.41, 1), (.455, 0), (1, 0))), (a, o) if side < 0 else (o, a), (env(t, (0, 8), (.25, 40), (.44, 34), (.46, 0), (1, 8)), 8) if side < 0 else (8, env(t, (0, 8), (.25, 40), (.44, 34), (.46, 0), (1, 8))))
        return fn
    bake("HammerL", 1.7, hammer(-1)); bake("HammerR", 1.7, hammer(1))
    def kick(t):
        """Leans on its front, lifts the four back legs high, then drives them into the ground behind."""
        u = env(t, (0, 0), (.30, 1), (.40, 1.08), (.455, 0), (1, 0)); b = env(t, (0, 0), (.40, .1), (.455, 1), (.62, 1), (1, 0)); return pose((env(t, (0, 0), (.36, 20), (.41, 21), (.455, -11), (.62, -9), (1, 0)), 0, 0), (0, env(t, (0, 0), (.38, -.45), (.455, .5), (.62, .45), (1, 0)), env(t, (0, 0), (.36, .1), (.455, -.25), (.62, -.2), (1, 0))), lambda n, i: (0, .75 * b + .35 * u, 1.5 * u) if i > 1 else (0, 0, 0), [env(t, (0, REST), (.35, DOWN), (.60, DOWN * .5 + REST * .5), (1, REST))] * 2, (14, 14), [(0, 0, 40 * u), (0, 0, -40 * u)])
    bake("Kick", 1.7, kick)
    def rage(t):
        """The second phase: it shakes under its own shell, the plate bursts off its back, then it screams with every jaw open."""
        q = env(t, (0, 0), (.08, 1), (.40, 1), (.46, 0), (1, 0)); cry = env(t, (0, 0), (.46, 0), (.55, 1), (.85, 1), (1, 0)); cl = lambda o: 30 * abs(S(W2 * t * 8 + o)) * cry
        return pose((env(t, (0, 0), (.12, 13), (.38, 17), (.455, -24), (.60, -17), (.85, -15), (1, 0)), 5 * q * S(70 * t) + 1.5 * cry * S(80 * t), 4 * q * S(43 * t)), (0, env(t, (0, 0), (.4, -.2), (.5, .3), (1, 0)), env(t, (0, 0), (.12, -.5), (.38, -.62), (.455, .45), (.6, .22), (.85, .2), (1, 0))), lambda n, i: (0, 0, .5 * (i == 0) * cry * (1 + .4 * S(40 * t + 2 * (n == "r")))), [env(t, (0, REST), (.14, TUCK), (.40, TUCK), (.47, FLARE), (.86, FLARE), (1, REST))] * 2, (8 + cl(0), 8 + cl(1.3)), look(t * 3, 14), jaw=30 * cry, lid=-8 * q * abs(S(35 * t)))
    bake("Rage", 3.2, rage)
    def geyser(t):
        """Plants both claws in the sand, pumps three times with its whole weight, then tears them out: the ground answers."""
        dig = env(t, (0, 0), (.13, 1), (.40, 1), (.455, 0), (1, 0)); pump = dig * S(W2 * t * 9) * (.12 < t < .42); D = DOWN + A3(0, .1, -.05, 0, .05, -.10, 0, 0, -.15)
        arm = env(t, (0, REST), (.12, D), (.41, D), (.47, UP), (.66, UP * .7 + REST * .3), (1, REST)) + A3(0, 0, .12 * pump, 0, 0, .10 * pump, 0, 0, 0)
        return pose((env(t, (0, 0), (.13, 15), (.40, 19), (.47, -20), (.66, -12), (1, 0)), 2.5 * pump, 5 * pump), (0, env(t, (0, 0), (.13, -.25), (.40, -.32), (.47, .28), (1, 0)), env(t, (0, 0), (.13, -.30), (.40, -.42), (.47, .34), (.66, .15), (1, 0)) + .09 * pump), None, (arm, arm), (env(t, (0, 8), (.12, 0), (.42, 0), (.48, 42), (.7, 34), (1, 8)),) * 2, dug=t < .5, jaw=env(t, (0, 0), (.44, 0), (.5, 24), (.7, 14), (1, 0)))
    bake("Geyser", 2.1, geyser)

COLK = {}
VIEW = [("Idle", 0), ("Walk", .3), ("SweepL", .36), ("SweepL", .46), ("SweepL", .54), ("Pinch", .38), ("Pinch", .47), ("Slam", .38), ("Slam", .47), ("Spray", .44), ("Bury", .22), ("Emerge", .40), ("Emerge", .455), ("Intro", .53), ("Intro", .80), ("Rush", .5), ("Stab", .36), ("Stab", .47), ("Crush", .38), ("Crush", .47), ("HammerL", .40), ("HammerL", .47), ("Kick", .38), ("Kick", .47), ("Rage", .3), ("Rage", .7), ("Geyser", .30), ("Geyser", .48), ("Break", .4), ("IdleHurt", 0), ("Death", .3), ("Death", 1)]
FILM = [(c, f) for c in "SweepL HammerR Pinch Slam Spray Rush Stab Crush Geyser Kick Rage Bury Emerge Walk Break Death".split() for f in ((0, .125, .25, .375, .5, .625, .75, .875) if c == "Walk" else (.14, .30, .41, .455, .50, .60, .75, .92))]
if __name__ == "__main__":
    import time; a = sys.argv[sys.argv.index("--") + 1:]; view = "--view" in a; only = next((x[7:] for x in a if x.startswith("--anim=")), ""); t0 = time.time(); clear()
    if "--scan" in a: scan(); sys.exit()
    COLK.update({SHELL: (.115, .060, .042, 0, .55), UNDER: (.075, .045, .036, 0, .6), SPINE: (.24, .16, .095, 0, .5), BARN: (.44, .42, .36, 0, .8), GOLD: (.75, .48, .16, 1, .3), FLESH: (.30, .075, .085, 0, .35), JOINT: (.035, .022, .022, 0, .45), RUST: (.12, .055, .03, .6, .75), WOOD: (.075, .05, .034, 0, .85), WEED: (.028, .05, .016, 0, .7), SAIL: (.30, .26, .20, 0, .95), EYE: (1., .45, .08, 0, .2), SANDM: (.22, .17, .11, 0, .95), "Karkinos_Black": (.004, .004, .005, 0, .9), "Karkinos_Glow": (1, .55, .15, 0, .3), "Karkinos_Thread": (.25, .19, .12, 0, .9)})
    m, geo, bones = model(); m.occlude(7, .5); ob = m.build("SK_Karkinos", 55); arm = make_armature(bones); finish(m, ob, geo); m.skin(ob, arm); V = np.concatenate(m.v); print(f"@@ body tris {ob['tris']} bones {len(bones)} box {np.round(V.min(0), 2)} {np.round(V.max(0), 2)} {time.time() - t0:.0f}s", flush=True)
    if "--nomodel" not in a:
        export_skeletal(ob, arm, f"{EXP}SK_Karkinos.fbx")
        for n in "lr": prop(ob, f"SM_Karkinos_Claw{n.upper()}", m, [f"fore_{n}", f"hand_{n}", f"finger_{n}"], bones[f"fore_{n}"][1])
        prop(ob, "SM_Karkinos_Lid", m, ["lid"], bones["lid"][1], .09); ob.hide_render = True; small("SM_Karkinos_Mound", mound, view); small("SM_Karkinos_Stone", stone, view); ob.hide_render = False; json.dump(META, open(f"{EXP}boss_Karkinos.json", "w"), indent=1)
        for o in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA")]: bpy.data.objects.remove(o)
    if view: preview([ob], f"{OUT}body.png", (2000, 1500), ((-32, 14), (150, 20)), (0, -.6, 1.5), 7.4, COLK)
    if "--close" in a:
        for i, (yaw, pit, c, sp) in enumerate(((-20, 12, (0, -1.2, 1.7), 2.6), (165, 40, (0, .7, 1.9), 3.4), (30, 25, (1.6, -2.6, 1.3), 3.4), (-90, 8, (-1.8, .6, 1.), 4.))): preview([ob], f"{OUT}close{i}.png", (1100, 900), ((yaw, pit),), c, sp, COLK)
    if "--noanim" in a: sys.exit()
    R = Rig(arm, bones); every = R.bake; k = [0]
    if "--film" in a: a.append("--poses"); VIEW = FILM; bpy.ops.mesh.primitive_plane_add(size=11, location=(0, 0, -.01)); bpy.context.object.color = (.32, .30, .27, 1)
    def bake(name, dur, fn):
        if only not in name: return
        every(name, dur, fn); sc = bpy.context.scene
        for j, (p, f) in enumerate(VIEW):
            if "--poses" in a and name == "A_Karkinos_" + p: sc.frame_set(int(round(f * sc.frame_end))); sc.render.resolution_x, sc.render.resolution_y = 640, 480; cam = sc.camera; cam.data.ortho_scale = 11.5 if "--film" in a else 10; y, q = math.radians(-38), math.radians(14); d = Vector((S(y) * C(q), -C(y) * C(q), S(q))); cam.location = Vector((0, -.8, 1.6)) + d * 16; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = f"{OUT}pose_{j:02d}.png"; bpy.ops.render.render(write_still=True)
    R.bake = bake; rig(R, bones); print(f"@@ animated {time.time() - t0:.0f}s", flush=True)
