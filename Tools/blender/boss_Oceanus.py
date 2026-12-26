"""Oceanus le Noyé: a drowned marble colossus on the Manny skeleton, and his weapon, a broken mast.
Usage: boss_Oceanus.py [body] [weapon] [props] [--stone] [--draft] [--head --hand --belt --feet --close --back] [--export]
The scanned statue comes from Saved/Agents/Oceanus/repose.py (work/parts.npz); --stone fuses it again and keeps the result in work/stone.npz (fuse.py first)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import *
from wardrobe import *
from heroes import tatters, rags, moth, sewn
from arsenal import Gear
WORK = f"{ROOT}/Saved/Agents/Oceanus/work/"; EXP = f"{ROOT}/ArtSource/Export/"

# --- The stone: one closed skin from the pieces of the scan ---
def tree_of(V, F): return BVHTree.FromPolygons([Vector(v) for v in V], [tuple(f) for f in F])
def ob_arrays(ob, *mods):
    for name, ty, kw in mods:
        m = ob.modifiers.new(name, ty)
        for a, b in kw.items(): setattr(m, a, b)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); me.calc_loop_triangles(); F = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", F); bpy.data.meshes.remove(me); bpy.data.objects.remove(ob); return V.reshape(-1, 3).astype(float), F.reshape(-1, 3)
def quick(V, F): me = bpy.data.meshes.new("q"); fill(me, V, np.asarray(F).ravel(), np.full(len(F), 3)); ob = bpy.data.objects.new("q", me); bpy.context.collection.objects.link(ob); return ob
def largest(V, F, least=400):
    """Keeps the pieces of skin of a sensible size."""
    lab = np.arange(len(V)); e0, e1 = np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]]
    while True:
        old = lab.copy(); m = np.minimum(lab[e0], lab[e1]); np.minimum.at(lab, lab[e0], m); np.minimum.at(lab, lab[e1], m); np.minimum.at(lab, e0, m); np.minimum.at(lab, e1, m); lab = lab[lab]
        if (old == lab).all(): break
    n = np.bincount(lab[F[:, 0]], minlength=len(V)); F = F[n[lab[F[:, 0]]] >= least]; u = np.unique(F); m = np.zeros(len(V), int); m[u] = np.arange(len(u)); return V[u], m[F]
def stone():
    """Meshes the signed fields written by Saved/Agents/Oceanus/fuse.py."""
    import openvdb as vdb; out = {}
    for n, tris in (("body", 64000), ("head", 52000)):
        d = np.load(WORK + f"field_{n}.npz"); g = vdb.FloatGrid(float(.02)); g.copyFromArray(d["f"].astype(np.float32)); P, T, Q = g.convertToPolygons(isovalue=0., adaptivity=0.); F = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]] + ([T] if len(T) else [])).astype(int); V = np.asarray(P, float) * float(d["h"]) + d["lo"]
        if ((np.cross(V[F[:, 1]], V[F[:, 2]]) * V[F[:, 0]]).sum()) < 0: F = F[:, ::-1]
        V, F = largest(V, F, 3000); print("@@", n, len(F)); V, F = ob_arrays(quick(V, F), ("s", "SMOOTH", dict(iterations=2 if n == "body" else 1, factor=.4)), ("d", "DECIMATE", dict(ratio=min(1, tris / len(F))))); out[n] = V, F; print("@@", n, len(V), len(F), V.min(0).round(3), V.max(0).round(3))
    np.savez_compressed(WORK + "stone.npz", V=out["body"][0].astype(np.float32), F=out["body"][1], HV=out["head"][0].astype(np.float32), HF=out["head"][1]); return *out["body"], *out["head"]

# --- Things of the sea ---
def prop_barnacle(seed=0):
    rng = np.random.default_rng(seed); n = 9; a = np.linspace(0, 2 * PI, n + 1)[:-1]; rows = [(1.0, -.25), (.72, .55), (.48, .95), (.34, .88), (.24, .45)]; V = [(math.cos(t) * r * (1 + .13 * math.cos(t * 6 + seed) * (1 - .5 * i / 4)), math.sin(t) * r * (1 + .13 * math.cos(t * 6 + seed) * (1 - .5 * i / 4)), z + (.10 * math.cos(t * 3 + seed) if 1 < i < 4 else 0)) for i, (r, z) in enumerate(rows) for t in a]; m = len(rows); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)] + [tuple((m - 1) * n + j for j in range(n))]
    return bake(mesh_ob(V, F))
def prop_mussel():
    u, v = np.linspace(0, 1, 7), np.linspace(0, 2 * PI, 8)[:-1]; V = []; [V.extend([(x * 2 - 1 + .1, math.cos(q) * .46 * math.sin(PI * min(1, x * .92 + .04)) ** .65, .10 + math.sin(q) * .40 * math.sin(PI * min(1, x * .85 + .05)) ** .8) for q in v]) for x in u]; n = 7; F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(6) for j in range(n)] + [tuple(range(n)), tuple(range(6 * n, 7 * n))[::-1]]; return bake(mesh_ob(V, [f[::-1] for f in F]))
def prop_scallop():
    nu, nv = 28, 6; top, bot = [], []
    for i in range(nu):
        a = lerp(-1.18, 1.18, i / (nu - 1))
        for j in range(nv): r = .06 + .94 * j / (nv - 1); rr = r * (1 - .10 * abs(a) ** 2); h = .34 * math.sin(PI * min(1, .10 + r * .80)) * (1 - (a / 1.4) ** 2) + .035 * r * math.cos(i / (nu - 1) * 2 * PI * 9) + .05; top.append((math.sin(a) * rr, math.cos(a) * rr, h)); bot.append((math.sin(a) * rr, math.cos(a) * rr, h - .06))
    I = lambda i, j, o=0: o + i * nv + j; N = nu * nv; F = [(I(i, j), I(i, j + 1), I(i + 1, j + 1), I(i + 1, j)) for i in range(nu - 1) for j in range(nv - 1)] + [(I(i, j, N), I(i + 1, j, N), I(i + 1, j + 1, N), I(i, j + 1, N)) for i in range(nu - 1) for j in range(nv - 1)] + [(I(i, nv - 1), I(i, nv - 1, N), I(i + 1, nv - 1, N), I(i + 1, nv - 1)) for i in range(nu - 1)]; return bake(mesh_ob(top + bot, [f[::-1] for f in F]))
class Sea:
    def roll(k, P, r, mat="Rope", w=None, twist=60, strands=3, wrap=None, **q):
        P = np.asarray(P, float); P = curve(P, max(10, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / (r * 1.5)))); T = unit(np.gradient(P, axis=0)); a = unit(np.cross(T, UP + .001)); b = np.cross(T, a); al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); q.pop("closed", None)
        for i in range(strands): c = al * twist + 2 * PI * i / strands; k.tube(P + (np.cos(c)[:, None] * a + np.sin(c)[:, None] * b) * r * .52, r * .64, mat, w, 5, **q)
    def suture(k, P, step=.03, size=.013, mat="Gold", w=None, wire=.002):
        V, N = k.net["V"][0], k.net["N"][0]; P = curve(P, max(3, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / step))); T = unit(np.gradient(P, axis=0)); rng = np.random.default_rng(3)
        for p, t in zip(P, T): i = np.linalg.norm(V - p, axis=1).argmin(); n = N[i]; c = V[i] + n * .001; x = unit(np.cross(n, t) + t * rng.uniform(-.25, .25)); h = size * rng.uniform(.85, 1.15); k.tube(np.array([c - x * h - n * .004, c - x * h * .94 + n * .0022, c + n * .0042, c + x * h * .94 + n * .0022, c + x * h - n * .004]), wire, mat, w, 5)
    def weed(k, p, n, length, width, seed=1, w=None, tree=None, sway=.7, mat="Weed", curl=1., gap=.008):
        """A ribbon of kelp that falls along what is under it. p start, n outside."""
        rng = np.random.default_rng(seed); tree = tree or k.tr; p, n = A(*p), unit(A(*n)); m = max(10, int(length / .036)); st = length / m; P, Nn = [p.copy()], [n.copy()]; d = unit(A(0, 0, -1) + n * .5)
        for i in range(m):
            d = unit(d * .55 + A(0, 0, -1) * .55 + rng.normal(size=3) * .10); q = P[-1] + d * st; h = tree.find_nearest(Vector(q))
            if h[0] is not None:
                a, b = A(*h[0]), A(*h[1]); s_ = (q - a) @ b
                if s_ < gap and np.linalg.norm(q - a) < .06: q = q + b * (gap - s_); n = unit(n * .5 + b * .5)
            d = unit(q - P[-1]); P.append(q); Nn.append(n)
        t = np.linspace(0, 1, m + 1 + m // 2); P = curve(np.array(P), len(t)); Nn = np.stack([np.interp(t, np.linspace(0, 1, m + 1), np.array(Nn)[:, c]) for c in range(3)], 1); T = unit(np.gradient(P, axis=0)); S = unit(np.cross(T, Nn)); Nn = np.cross(S, T); wd = width * np.minimum(1, .28 + 2.6 * t) * np.maximum(1 - t ** 4, .03) * (1 + .18 * np.sin(t * length * 60 + seed)); x = np.linspace(-1, 1, 3); ph = rng.uniform(0, 6); ruf = lambda e: np.sin(t * length * (95 + 25 * e) + ph + e * 2) * .16 * width * curl
        G = np.stack([P + S * (e * wd / 2)[:, None] + Nn * ((.10 * width * (1 - abs(e)) ** 1. + ruf(e) * abs(e) ** 1.5 + .0015))[:, None] for e in x], 1); nn = 3; I = np.arange(len(t) * nn).reshape(len(t), nn); Q = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); al = t * length; UV = np.stack(np.broadcast_arrays(al[:, None], (x * width / 2)[None]), -1).reshape(-1, 2); W3 = G.reshape(-1, 3); th = np.repeat(Nn, nn, 0) * .0016; B = Q[:, ::-1] + len(W3); rim = []
        for c in (0, nn - 1): a_, b_ = I[:-1, c], I[1:, c]; o = len(W3); rim.append(np.stack([a_, b_, b_ + o, a_ + o] if c == 0 else [b_, a_, a_ + o, b_ + o], 1))
        L = np.concatenate([Q[:, ::-1], B[:, ::-1], *rim]); V = np.concatenate([W3 + th, W3 - th]); q = V[Q]; turn = (np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * np.repeat(Nn[:-1], nn - 1, 0)).sum() < 0
        if turn: L = np.concatenate([Q[:, ::-1], B[:, ::-1], *rim])
        else: L = np.concatenate([Q, B, *[r[:, ::-1] for r in rim]])
        sw = np.tile(np.repeat(t ** 1.5 * sway, nn), 2); wr = np.tile(np.repeat(np.clip(.35 * t + .2 * np.sin(t * 40 + ph), 0, .8), nn), 2); pt = len(P)
        if w is None or callable(w): W0 = k.wt(w, P[:1]); W1 = k.wt(w, P); W = (W0 * .55 + W1 * .45); W = np.tile(np.repeat(W, nn, 0), (2, 1))
        else: W = w
        k.add(V, L.ravel(), np.full(len(L), 4), np.tile(UV, (2, 1))[L.ravel()], mat, W, sway=sw, wear=wr, weark=.2, sharp=180.)
    def beam(k, P, w, t, mat="Wreck", W="root", up=(0, 0, 1), seed=1, n=26, broken=(True, True), rot=.0035, taper=None):
        """Old timber along a curve: section w by t, eaten edges, splintered ends."""
        rng = np.random.default_rng(seed); P = curve(np.array(P, float), n); T = unit(np.gradient(P, axis=0)); u = np.broadcast_to(np.asarray(up, float), P.shape); S = unit(np.cross(T, u)); U = np.cross(S, T); sec = [(-1, -.8), (-.86, -1), (-.3, -1), (.3, -1), (.86, -1), (1, -.8), (1, 0), (1, .8), (.86, 1), (.3, 1), (-.3, 1), (-.86, 1), (-1, .8), (-1, 0)]; m = len(sec); tt = np.linspace(0, 1, n); tp = np.ones(n) if taper is None else np.array([taper(x) for x in tt]); G = np.stack([P + S * (x * w / 2 * tp)[:, None] + U * (y * t / 2 * tp)[:, None] for x, y in sec], 1); al = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        ph = np.arange(m); g_ = np.stack([np.broadcast_to(al[:, None] * .35, (n, m)), np.broadcast_to(ph[None] * .021, (n, m)), np.full((n, m), seed * 1.7)], -1); C = P[:, None]; out = unit(G - C); G = G + out * (rot * fbm(g_, .030, seed) - rot * 1.2 * np.maximum(0, noise3(g_, .055, seed + 5)) ** 2)[..., None]
        for e, on in ((0, broken[0]), (-1, broken[1])):  # The fibres end at different lengths.
            if on: k_ = rng.uniform(-.055, .035, m) * min(1.6, w / .05); k_ = k_ + np.roll(k_, 1) * .4; G[e] += T[e] * (k_ * (1 if e else -1))[:, None] * -1 if False else T[e] * (k_ * (-1 if e == 0 else 1))[:, None]
        cen = [P[0] + T[0] * .02, P[-1] - T[-1] * .02]; V = np.concatenate([G.reshape(-1, 3), cen]); I = np.arange(n * m).reshape(n, m); J = np.roll(I, -1, 1); Q = np.stack([I[:-1], J[:-1], J[1:], I[1:]], -1).reshape(-1, 4); q = V[Q]; Cq = np.repeat((P[:-1] + P[1:]) / 2, m, 0); fl = (np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * (q.mean(1) - Cq)).sum() < 0; Q = Q[:, ::-1] if fl else Q; a_ = n * m; e0 = np.stack([J[0], I[0], np.full(m, a_)], 1); e1 = np.stack([I[-1], J[-1], np.full(m, a_ + 1)], 1)
        if fl: e0, e1 = e0[:, ::-1], e1[:, ::-1]
        L = np.concatenate([Q.ravel(), e0.ravel(), e1.ravel()]); F = np.r_[np.full(len(Q), 4), np.full(2 * m, 3)]; per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(sec) * [w / 2, t / 2], axis=0), axis=1))]; UV = np.concatenate([np.stack(np.broadcast_arrays(per[None], al[:, None]), -1).reshape(-1, 2), [[0, 0], [0, 0]]]); wr = np.zeros(len(V)); wr[:m] = wr[a_ - m:a_] = .55
        return k.add(V, L, F, UV[L], mat, W, wear=wr, sharp=48., weark=.9, dirt=.35)
    def cable(k, P, r, w, mat="Rope", strands=3, twist=None): k.roll(np.array(P, float), r, mat, w, strands=strands, twist=twist or .42 / r)
    def ringrope(k, c, ax, r, w, turns=3, pitch=1.75, seed=1, only=None, off=.8, X=None):
        """Rope wound several times around a limb."""
        f = frame(ax, X); rng = np.random.default_rng(seed); n = turns * 26; P = []
        for i in range(n):
            a = i / 26 * 2 * PI; o = A(*c) + f[2] * ((i / 26 - turns / 2) * r * pitch * 1.05 + rng.normal() * r * .05); d = f[0] * math.cos(a) + f[1] * math.sin(a); h = k.tr.ray_cast(Vector(o + d * .16), Vector(-d), .16); P.append(A(*h[0]) + d * r * off if h[0] is not None else (P[-1] if P else o + d * .05))
        P = np.array(P); K = np.ones(5) / 5; P = np.stack([np.convolve(np.pad(P[:, j], 2, mode="edge"), K, "valid") for j in range(3)], 1); k.cable(P, r, w); return P
    def anchor(k, c, down, face, L, w, mat="Iron", ring=True):
        """Stock anchor of wrought iron, L its height; c the ring end, down along the shank."""
        z = unit(A(*down)); y = unit(A(*face) - z * z.dot(A(*face))); x = np.cross(y, z); at = lambda a, b, d: A(*c) + x * a * L + y * b * L + z * d * L
        k.tube(np.linspace(at(0, 0, .02), at(0, 0, .97), 14), np.linspace(.030, .046, 14) * L, mat, w, 12, flat=.8, up=y); a_ = np.linspace(-1, 1, 29); C = np.array([at(.40 * math.sin(q * 1.18) / math.sin(1.18), 0, .98 - .30 * (1 - math.cos(q * 1.18)) / (1 - math.cos(1.18))) for q in a_]); k.tube(C, L * (.050 - .026 * np.abs(a_)), mat, w, 12, flat=.75, up=y)
        for e in (-1, 1): p = C[2 if e < 0 else -3]; t = unit(C[0] - C[4]) if e < 0 else unit(C[-1] - C[-5]); s_ = unit(np.cross(y, t)); s_ = s_ if s_ @ (at(0, 0, .3) - p) > 0 else -s_; V = [p + t * L * .15 + s_ * L * .0, p - t * L * .055 + y * L * .085 + s_ * L * .012, p - t * L * .085 + s_ * L * .02, p - t * L * .055 - y * L * .085 + s_ * L * .012]; V2 = [v + s_ * L * .028 for v in V]; q = V + V2; F = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]; vv = np.array(q); n_ = np.cross(vv[1] - vv[0], vv[3] - vv[0]) @ s_; F = F if n_ < 0 else [f[::-1] for f in F]; k.take(bevel(mesh_ob(q, F), L * .006, 2, 30), mat, w, weark=1.1)
        k.beam([at(-.34, .05, .10), at(.34, .05, .10)], L * .075, L * .075, "Wreck", w, up=z, seed=5, n=10, broken=(False, False), taper=lambda t: 1 - .35 * abs(2 * t - 1))
        for e in (-.10, .10): a = np.linspace(0, 2 * PI, 21); k.tube(np.array([at(e, .05 + math.cos(q) * .048, .10 + math.sin(q) * .048) for q in a]), L * .009, mat, w, 6, closed=True)
        if ring: a = np.linspace(0, 2 * PI, 25); k.tube(np.array([at(math.cos(q) * .07, 0, -.045 + math.sin(q) * .07) for q in a]), L * .015, mat, w, 8, closed=True)
    def links2(k, P, r, w, mat="Iron", N=None):
        """Studded anchor chain along a line."""
        P = np.asarray(P, float); ln = np.linalg.norm(np.diff(curve(P, 80), axis=0), axis=1).sum(); n = max(3, int(ln / (r * 2.45))); C = curve(P, n); T = unit(np.gradient(C, axis=0)); N0 = np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(N)), np.asarray(N)[:, j]) for j in range(3)], 1) if N is not None else np.broadcast_to(A(.3, .9, .2), C.shape); N0 = unit(N0 - T * (N0 * T).sum(1, keepdims=True)); N1 = np.cross(T, N0); al = np.arange(n) % 2 == 0; k.stamp(PROP("link"), C, unit(np.where(al[:, None], N0 + N1 * .30, N1 - N0 * .30)), mat, w, scale=r, X=T, sharp=80., weark=1.2)["small"] = False
        return C
class Ocean(Sea, Kit):
    def seek(k, p, d, far=.5):
        h = k.tr.ray_cast(Vector(A(*p)), Vector(unit(A(*d))), far); return (A(*h[0]), A(*h[1])) if h[0] is not None else None
    def project(k, pts, d, back=.25, n=80, lift=0.):
        """A line drawn in space, pressed on the stone along d."""
        P = []
        for p in curve(np.array(pts, float), n):
            q = k.seek(p - unit(A(*d)) * back, d, back * 2.2)
            if q: P.append(q[0] - unit(A(*d)) * lift)
        return np.array(P)
    def crack(k, pts, d, width=.0050, staples=True, seed=1, size=.013, step=.030, w=None):
        """A break of the marble closed with gold, held by staples."""
        P = k.project(pts, d); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); n = max(8, int(L / .012)); P = curve(P, n); rng = np.random.default_rng(seed); f = unit(A(*d)); T = unit(np.gradient(P, axis=0)); S = unit(np.cross(T, f)); P = P + S * (np.interp(np.arange(n), np.arange(0, n + 2, 2), rng.normal(size=len(np.arange(0, n + 2, 2)))) * .0034)[:, None]; nr = [k.tr.find_nearest(Vector(q)) for q in P]; N_ = np.array([q[1] for q in nr]); ix = slice(None); P = np.array([q[0] for q in nr]) + N_ * width * .12; t = np.linspace(0, 1, len(P)); k.tube(P, width * .75 * np.maximum(np.sin(np.clip(t, .02, .98) * PI), 0) ** .35 * rng.uniform(.7, 1.3, len(P)), 'Gold', w, 6, flat=.45, up=N_[ix], sharp=180.)
        if staples: k.last = k.net; k.suture(P[1:-1], step, size, "Gold", w, wire=.0021)
    def settlers(k, c, r, n, size, seed=1, kinds=("Barnacle",), facing=None, w=None):
        """A colony on the surface around c: big ones in the middle."""
        rng = np.random.default_rng(seed); V, N = k.SV, k.SN; d = np.linalg.norm(V - A(*c), axis=1); i = np.nonzero((d < r) & ((N @ unit(A(*facing)) > .1) if facing is not None else True))[0]
        if not len(i): return
        p = np.exp(-(d[i] / (r * .55)) ** 2); j = rng.choice(i, min(n * 4, len(i)), replace=False, p=p / p.sum()); got = []; n = int(n * .55)
        for q in j:
            s_ = size * rng.uniform(.45, 1.25) * (1.15 - .6 * d[q] / r)
            if all(np.linalg.norm(V[q] - V[a]) > (s_ + b) * .72 for a, b in got): got.append((q, s_))
            if len(got) >= n: break
        q = np.array([g[0] for g in got]); s_ = np.array([g[1] for g in got]); wh = rng.integers(0, 3, len(q))
        for e in range(3):
            m = wh == e
            if m.any(): k.stamp(k.barn[e], V[q[m]] - N[q[m]] * .0008, unit(N[q[m]] + rng.normal(size=(m.sum(), 3)) * .16), "Barnacle", w, scale=s_[m], spin=1, seed=seed + e, weark=.8, sharp=60.)["small"] = True
    def shells(k, c, r, n, size, seed=1, mussel=True, w=None, facing=None):
        rng = np.random.default_rng(seed); V, N = k.SV, k.SN; d = np.linalg.norm(V - A(*c), axis=1); i = np.nonzero((d < r) & ((N @ unit(A(*facing)) > .1) if facing is not None else True))[0]
        if not len(i): return
        got = []
        for q in rng.permutation(i):
            if all(np.linalg.norm(V[q] - V[a]) > size * (1.05 if mussel else 1.6) for a in got): got.append(q)
            if len(got) >= n: break
        q = np.array(got); k.stamp(k.mus if mussel else k.scal, V[q] + N[q] * size * (.10 if mussel else .02), unit(N[q] + rng.normal(size=(len(q), 3)) * (.35 if mussel else .12)), "Mussel" if mussel else "Shell", w, scale=size * rng.uniform(.75, 1.2, len(q)), spin=1, seed=seed, weark=.7, sharp=50.)["small"] = True
def Oceanus():
    k = Ocean("Oceanus"); d = np.load(WORK + "stone.npz"); V, F, HV, HF = d["V"].astype(float), d["F"], d["HV"].astype(float), d["HF"]; b, j = k.b, k.b.j; k.barn = [prop_barnacle(i) for i in range(3)]; k.mus, k.scal = prop_mussel(), prop_scallop(); mir = lambda p: A(*p) * [-1, 1, 1]
    # --- Marble. Green in the hollows and low down, eaten and pale on the ridges.
    def put(V, F, w, tag):
        me = bpy.data.meshes.new("s"); fill(me, V, F.ravel(), np.full(len(F), 3)); n = np.empty(len(V) * 3, np.float32); me.vertices.foreach_get("normal", n); n = n.reshape(-1, 3).astype(float); _, L, T, U, _ = arrays(me, True); up = n[:, 2]; g = np.clip(.62 * smooth(.05, .8, up) + .55 * smooth(-.05, .55, fbm(V, .11, 4)) + .8 * smooth(.62, .05, V[:, 2]) * (.6 + .4 * noise3(V, .05, 2)), 0, 1.1); run = smooth(.25, .75, noise3(V * [1, 1, .07], .022, 8)); g = np.clip(g * .9 + run * .35, 0, 1.15)
        p = k.add(V, L, T, U, "Stone", w, dirt=g, weark=.85, sharp=180., tag=tag); return n
    W = b.weights(V, None, 10); n = put(V, F, W, "stone"); p = k.P[-1]; ed = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); c_ = np.maximum(np.bincount(ed.ravel(), minlength=len(V)), 1)[:, None]
    for _ in range(14): s_ = np.zeros_like(W); np.add.at(s_, ed[:, 0], W[ed[:, 1]]); np.add.at(s_, ed[:, 1], W[ed[:, 0]]); W = .4 * W + .6 * s_ / c_
    p["W"] = (W / W.sum(1, keepdims=True)).astype(np.float32)
    # The head is one block; the end of the beard and the nape follow the trunk a little.
    g = k.gn.index; H = np.zeros((len(HV), len(k.gn))); a = smooth(1.55, 1.38, HV[:, 2]) * .55 * (HV[:, 1] < -.05); a2 = smooth(1.60, 1.53, HV[:, 2]) * (HV[:, 1] >= -.05); H[:, g("head")] = 1 - a - a2; H[:, g("neck_02")] = a * .6 + a2 * .7; H[:, g("neck_01")] = a * .4 + a2 * .3; hn = put(HV, HF, H, "head")
    k.SV, k.SN = np.concatenate([V, HV]), np.concatenate([n, hn]); k.net = dict(V=k.SV[None], N=k.SN[None]); k.tr = k.bvh(k.P[:2]); head = {"head": 1.}
    headw = lambda V: np.eye(len(k.gn))[np.full(len(V), g("head"))]
    k.gloves("Stone", .040, .0034, .0030, False); hands = [q for q in k.P if q["tag"] == "glove"]
    for q in hands: q["a"][3] = np.clip(.45 + .5 * fbm(q["V"], .05, 4), 0, 1)
    k.tr = k.bvh(k.P); chest = {"spine_04": .4, "spine_05": .6}
    # Drowned light in the eyes.
    for e, x, z in ((1, .049, 1.6420), (-1, -.018, 1.6525)):
        q = k.seek((x, -.45, z), (0, 1, 0), .6)
        if q: k.stamp(PROP("bead"), [q[0] + A(0, .0035, 0)], [(0, -1, 0)], "Glow", "head", scale=.0066, glow=1.)
    # --- Breaks of the marble, closed with gold.
    k.crack([(-.045, -.3, 1.775), (-.062, -.3, 1.735), (-.050, -.3, 1.700), (-.066, -.3, 1.662), (-.060, -.3, 1.625)], (0, 1, 0), .0034, True, 3, .008, .022, headw)
    k.crack([(.16, -.3, 1.44), (.115, -.3, 1.385), (.128, -.3, 1.325), (.075, -.3, 1.27), (.088, -.3, 1.205), (.045, -.3, 1.150), (.055, -.3, 1.085)], (0, 1, 0), .0066, True, 5)
    k.crack([(.075, -.3, 1.27), (.010, -.3, 1.262), (-.045, -.3, 1.290), (-.105, -.3, 1.272), (-.150, -.3, 1.300)], (0, 1, 0), .0050, True, 6)
    k.crack([(-.07, .35, 1.28), (-.03, .35, 1.215), (-.055, .35, 1.150), (.01, .35, 1.090), (-.01, .35, 1.030)], (0, -1, 0), .0060, True, 7)
    k.crack([(.235, -.3, 1.44), (.262, -.3, 1.395), (.250, -.3, 1.350), (.292, -.3, 1.300), (.300, -.3, 1.245)], (0, 1, 0), .0055, True, 8, w=["upperarm_l"])
    k.crack([(-.38, -.35, 1.24), (-.395, -.35, 1.19), (-.425, -.35, 1.165), (-.43, -.35, 1.115)], (0, 1, 0), .0050, True, 9, w=["lowerarm_r"])
    for e, s_ in ((1, 11), (-1, 13)): k.crack([(e * .165, -.3, .715), (e * .130, -.3, .660), (e * .150, -.3, .610), (e * .100, -.3, .560)], (0, 1, 0), .0058, True, s_, w=["thigh_l" if e > 0 else "thigh_r"]); k.crack([(e * .110, -.3, .440), (e * .140, -.3, .385), (e * .120, -.3, .320), (e * .150, -.3, .245)], (0, 1, 0), .0055, e > 0, s_ + 1, w=["calf_l" if e > 0 else "calf_r"])
    # --- The wreck on his back: ribs of a hull that rise over the shoulders, strakes nailed across, one iron band.
    back = {"spine_04": .35, "spine_05": .65}; z0 = 1.13
    ribs = [(-.36, 1.96, .30), (-.235, 2.06, .36), (-.09, 1.94, .37), (.075, 2.02, .38), (.225, 1.84, .34), (.345, 1.72, .27)]; keepB = []
    for i, (x, zt, y) in enumerate(ribs):
        s_ = np.sign(x); lo = .20 + .10 * (1 - abs(x) / .36); P = [(x * .30, lo + .015, 1.10 + .05 * abs(x)), (x * .62, lo + .055, 1.27), (x * .92, y - .015, 1.47), (x * 1.18, y + .02, lerp(1.47, zt, .55)), (x * 1.30, y - .055, zt)]; k.beam(P, .036, .062, "Wreck", back, up=(1, 0, 0) if False else (0, 1, .25), seed=20 + i, n=34, broken=(True, True), taper=lambda t: 1.08 - .38 * t ** 2); keepB.append(P)
    rib = lambda z, x: float(np.interp(z, [1.1, 1.27, 1.47, 1.72], [.27, .315, .355, .385])) - .33 * x * x
    for i, (z, xa, xb, tilt) in enumerate(((1.175, -.150, .165, .02), (1.262, -.225, .205, -.015), (1.350, -.265, .285, .025), (1.440, -.350, .265, .0), (1.532, -.300, .345, -.030), (1.628, -.375, .130, .035))):
        xs = np.linspace(xa, xb, 7); P = [(x, rib(z, x) + .040, z + tilt * x / .3 + .010 * math.sin(i * 2 + x * 9)) for x in xs]; k.beam(P, .078, .017, "Wreck2" if i % 2 else "Wreck", back, up=(0, 1, 0), seed=40 + i, n=30)
        for x, *_ in ribs:
            xr = x * float(np.interp(z, [1.1, 1.27, 1.47, 1.72], [.30, .62, .92, 1.12]))
            if xa + .02 < xr < xb - .02:
                for e in (-.020, .020): k.stamp(PROP("rivet"), [(xr, rib(z, xr) + .0500, z + tilt * xr / .3 + e)], [(0, 1, 0)], "Iron", back, scale=.0068)
    # --- Anchor chain: twice around the shoulders, one end down the chest, the anchor on the left side of the back.
    def around(z, tilt, r, a0, a1, n=70, drop=0., lift=1.0):
        P, N = [], []
        for q in np.linspace(a0, a1, n):
            c = A(0, .01, z + tilt * math.sin(q) + drop * -math.cos(q)); dr = A(math.sin(q), -math.cos(q), 0); h = k.trs.ray_cast(Vector(c + dr * .60), Vector(-dr), .6); P.append(A(*h[0]) + dr * r * lift if h[0] is not None else c + dr * .2); N.append(dr)
        P = np.array(P); K = np.ones(7) / 7; P = np.stack([np.convolve(np.pad(P[:, i], 3, mode="edge"), K, "valid") for i in range(3)], 1); return P, np.array(N)
    k.trs = k.bvh([q for q in k.P if q["tag"] in ("stone",)]); sw = lambda V: b.weights(V, ["spine_03", "spine_04", "spine_05", "clavicle_l", "clavicle_r"], 14)
    # Baldric from the right shoulder to the left hip, then a second fall.
    for i, (pts, r) in enumerate((([(-.165, .16, 1.40), (-.175, .06, 1.62), (-.165, -.05, 1.62), (-.150, -.30, 1.47), (-.085, -.34, 1.34), (.010, -.34, 1.235), (.105, -.33, 1.145), (.190, -.24, 1.085), (.250, -.05, 1.055), (.240, .12, 1.07), (.12, .30, 1.13)], .0165), ([(.170, .16, 1.42), (.180, .06, 1.62), (.170, -.05, 1.62), (.165, -.30, 1.46), (.150, -.34, 1.34), (.165, -.33, 1.24), (.205, -.22, 1.165)], .0150))):
        C = curve(np.array(pts), 90); P, N = [], []
        for p in C:
            q = p - A(0, .02, min(p[2], 1.46)); q = unit(q); o = p + q * .12; h = k.trs.ray_cast(Vector(o), Vector(-q), .45); a_ = A(*h[0]) if h[0] is not None else p; P.append(a_ + q * r * .75); N.append(q)
        P = np.array(P); K = np.ones(9) / 9; P = np.stack([np.convolve(np.pad(P[:, c], 4, mode="edge"), K, "valid") for c in range(3)], 1); k.links2(P, r, sw, "Iron", np.array(N))
    k.anchor((.215, .455, 1.56), (-.16, .0, -1), (.0, 1, .05), .50, back); k.links2([(.215, .455, 1.59), (.17, .43, 1.68), (.06, .435, 1.705), (-.08, .44, 1.67), (-.235, .40, 1.60)], .0145, back)
    # --- Waist: torn sail, a net over it, a hawser as belt.
    k.tr = k.bvh([q for q in k.P if q["tag"] in ("stone",)]); E = k.envelope(.012); G = k.drapery(E, 1.045, .60, off=.016, spread=.050, folds=15, amp=(.004, .038), nu=170, nv=80, seed=21, start=.4, tree=k.tr, gap=.010, sway=.6, vary=.6, low=lambda u: 1 - .22 * np.exp(-((np.asarray(u) - .52) / .10) ** 2) + .10 * np.sin(np.asarray(u) * 2 * PI * 2 + 1)); k.cloth(G, "Sail", k.skirtw(.80, .98, .50), closed=True, edges="V", hem=.006, torn=rags(31, .42, 15, closed=True), fray=50, tear=moth(9, 5, .3, .8), size=.0155, dirt=lambda u, v: .45 + .55 * smooth(.35, 1, v), lining="Sail"); p = k.P[-1]; p["tag"] = "sail"
    G2 = k.drapery(E, 1.040, .47, off=.030, spread=.075, folds=11, amp=(.003, .030), nu=120, nv=50, seed=22, start=.4, tree=k.bvh([q for q in k.P if q["tag"] == "sail"]), gap=.007, sway=.4); S = surf(G2, True); wn = k.skirtw(.78, .98, .50); nu, tr = 34, .47
    for s_ in (-1, 1):
        for i in range(nu):
            if (i * 7 + s_) % 11 == 0: continue
            e = 1 if (i * 5) % 7 else .62; v = np.linspace(0, e, 22); u = (i / nu + s_ * v * .30) % 1; P = np.concatenate([S([a_], [c_]) for a_, c_ in zip(u, v)])[:, 0]; k.tube(P, .0023, "Net", wn, 3, sway=np.repeat(v * .5, 4), sharp=180.)
    tb = k.bvh([q for q in k.P if q["tag"] == "sail"]); hw = lambda V: b.weights(V, ["pelvis", "spine_01"], 12)
    for z, r, t_ in ((1.052, .0150, .012), (1.020, .0125, -.020)):
        P, D = k.hoop(tb, (0, -.012, z), n=110, off=r * .8, smooth_it=10, tilt=lambda d, t_=t_: UP * t_ * d[0]); k.roll(P, r, "Rope", hw, strands=3, twist=30, closed=False)
    for x, l_, s_ in ((.10, .26, 3), (.125, .19, 4)): q = k.seek((x, -.5, 1.03), (0, 1, 0), .8) or (A(x, -.17, 1.03), None); p0 = A(*q[0]); p0[1] = min(p0[1], -.185) - .022; P = [p0, p0 + A(.006, -.030, -.03), p0 + A(.010, -.042, -l_ * .5), p0 + A(-.004, -.050, -l_)]; k.roll(np.array(P), .0100, "Rope", wn, strands=3, twist=42)
    k.roll(np.array([(.080 + .034 * math.cos(q), -.232 + .012 * math.sin(2 * q), 1.030 + .030 * math.sin(q)) for q in np.linspace(0, 2 * PI, 24)]), .0105, "Rope", hw, strands=3, twist=42)
    # --- Ropes on the wrists, the elbow and the knees.
    k.tr = k.bvh([q for q in k.P if q["tag"] in ("stone", "glove")])
    for e in (-1, 1): sd = "_l" if e > 0 else "_r"; h, f, t, c = (A(*j[n_ + sd]) for n_ in ("hand", "lowerarm", "calf", "foot")); ax = unit(f - h); k.ringrope(h + ax * .022, ax, .0085, {"lowerarm" + sd: .75, "hand" + sd: .25}, 6 if e < 0 else 5, seed=3 + e); k.ringrope(lerp(t, c, .82), unit(t - c), .0090, ["calf" + sd], 3, seed=5 + e)
    k.ringrope(lerp(A(*j["lowerarm_l"]), A(*j["hand_l"]), .45), unit(A(*j["lowerarm_l"]) - A(*j["hand_l"])), .0085, ["lowerarm_l"], 4, seed=9); k.ringrope(lerp(A(*j["thigh_r"]), A(*j["calf_r"]), .72), unit(A(*j["thigh_r"]) - A(*j["calf_r"])), .0100, ["thigh_r"], 4, seed=12)
    # --- Colonies.
    for c, r, n_, s_, fc in (((.215, -.06, 1.50), .13, 90, .0125, None), ((-.235, .02, 1.47), .11, 60, .0110, None), ((-.10, -.17, 1.33), .07, 26, .0085, (0, -1, 0)), ((.17, -.05, 1.20), .08, 34, .0095, (1, -.4, 0)), ((.125, -.09, .52), .09, 46, .0100, None), ((-.150, -.02, .36), .10, 40, .0100, None), ((-.13, -.12, .66), .07, 26, .0090, (0, -1, 0)), ((.150, .02, .15), .09, 50, .0085, None), ((-.40, -.02, 1.16), .08, 36, .0085, None), ((.42, -.09, 1.12), .06, 20, .0075, None), ((-.12, -.03, 1.71), .055, 26, .0070, None), ((.02, .20, 1.18), .09, 34, .0095, (0, 1, 0)), ((-.14, -.14, .06), .07, 24, .0070, (0, 0, 1))): k.settlers(c, r, n_, s_, int(abs(c[0]) * 1000 + c[2] * 100), facing=fc)
    k.shells((.245, .00, 1.47), .10, 13, .021, 2); k.shells((-.16, -.05, .47), .08, 9, .018, 3); k.shells((-.09, -.10, 1.755), .05, 6, .0125, 4, w=headw); k.shells((.16, -.12, 1.42), .05, 2, .027, 5, False, facing=(0, -1, .3)); k.shells((-.215, -.07, 1.47), .06, 3, .030, 6, False, facing=(-.5, -1, .4)); k.shells((.10, -.13, .60), .05, 2, .025, 7, False, facing=(0, -1, 0)); k.shells((-.05, -.13, 1.785), .035, 1, .022, 8, False, w=headw)
    # --- Weed: from the crown, over the shoulders, from the belt, on the shins; it hides the joints of the stone.
    allb = k.bvh([q for q in k.P if q["tag"] in ("stone", "head", "glove", "sail")]); rng = np.random.default_rng(8)
    for i in range(24):
        a = lerp(-2.2, 2.2, i / 23) + rng.normal() * .05 + PI; c0 = A(0, -.075, 1.70); d = unit(A(math.sin(a), -math.cos(a), rng.uniform(.75, 1.5))); h = k.seek(c0 + d * .30, -d, .3) if False else (lambda q: (A(*q[0]), A(*q[1])) if q[0] is not None else None)(allb.ray_cast(Vector(c0 + d * .30), Vector(-d), .30))
        if h: k.weed(h[0] + h[1] * .004, h[1], rng.uniform(.18, .46), rng.uniform(.018, .032), 100 + i, headw if i % 3 else (lambda V: H_blend(k, V)), allb, .45, "Weed" if i % 4 else "Weed2")
    for i, (x, y, z) in enumerate(((.115, -.05, 1.60), (.105, -.02, 1.585), (.120, -.08, 1.60), (-.110, -.05, 1.60), (-.100, -.02, 1.585), (-.118, -.08, 1.59), (.10, .02, 1.60), (-.10, .02, 1.60))): k.weed((x, y, z), (np.sign(x), -.3, .1), rng.uniform(.18, .34), .034, 150 + i, headw if i % 2 else (lambda V: H_blend(k, V)), allb, .4, "Weed" if i % 3 else "Weed2")
    for i in range(26):
        e = rng.choice([-1, 1]); x = e * rng.uniform(.10, .24); y = rng.uniform(-.09, .06); q = allb.ray_cast(Vector((x, y, 1.75)), Vector((0, 0, -1)), .5)
        if q[0] is not None: k.weed(A(*q[0]) + UP * .012, unit(A(e * .5, -1 if y < 0 else .6, .4)), rng.uniform(.16, .42), rng.uniform(.018, .034), 200 + i, sw, allb, .4, "Weed" if i % 3 else "Weed2")
    ts = k.bvh([q for q in k.P if q["tag"] == "sail"])
    for i in range(34):
        a = 2 * PI * (i + rng.uniform(-.3, .3)) / 34; dr = A(math.sin(a), -math.cos(a), 0); q = ts.ray_cast(Vector(A(0, -.012, 1.03) + dr * .5), Vector(-dr), .5)
        if q[0] is not None: k.weed(A(*q[0]) + dr * .030, dr, rng.uniform(.28, .62), rng.uniform(.022, .042), 300 + i, wn, ts, .6, "Weed" if i % 3 else "Weed2", gap=.034)
    for i, (x, zt, y) in enumerate(ribs):
        for q in range(4): t = rng.uniform(.35, .95); P = curve(np.array([(x * .62, .27, 1.27), (x * .92, y - .015, 1.47), (x * 1.18, y + .02, lerp(1.47, zt, .55)), (x * 1.30, y - .055, zt)]), 20)[int(t * 19)]; k.weed(P + A(0, .034, 0), (rng.normal() * .4, 1, 0), rng.uniform(.14, .36), rng.uniform(.016, .030), 400 + i * 9 + q, back, allb, .7, "Weed" if q % 2 else "Weed2")
    k.tr = k.bvh([q for q in k.P if q["tag"] in ("stone",)])
    for i in range(10):
        e = rng.choice([-1, 1]); a = rng.uniform(0, 2 * PI); z = rng.uniform(.30, .52); c = A(e * .13, 0, z); dr = A(math.sin(a), -math.cos(a), 0); q = k.tr.ray_cast(Vector(c + dr * .15), Vector(-dr), .15)
        if q[0] is not None: k.weed(A(*q[0]) + dr * .002, dr, rng.uniform(.10, .22), rng.uniform(.014, .024), 500 + i, ["calf_l" if e > 0 else "calf_r"], k.tr, .25, "Weed", gap=.004)
    # Barnacles on the wood of the wreck too.
    wood = [q for q in k.P if q.get("by") == "beam" or (len(q["M"]) and k.mats[q["M"][0]].endswith(("Wreck", "Wreck2")))]; SV, SN = [], []
    for q in wood: me = bpy.data.meshes.new("w"); fill(me, q["V"], q["L"], q["T"]); nn = np.empty(len(q["V"]) * 3, np.float32); me.vertices.foreach_get("normal", nn); SV.append(q["V"]); SN.append(nn.reshape(-1, 3))
    old = k.SV, k.SN; k.SV, k.SN = np.concatenate(SV), np.concatenate(SN).astype(float)
    for i, c in enumerate(((-.30, .36, 1.50), (.28, .36, 1.48), (-.10, .40, 1.36), (.08, .41, 1.66), (-.36, .36, 1.70), (.12, .36, 1.24))): k.settlers(c, .12, 22, .0105, 60 + i, w=back); k.shells(c, .10, 4, .016, 70 + i, w=back)
    k.SV, k.SN = old
    # The hand that will rise from the water: glove and forearm of the statue, saved for the props.
    h = A(*j["hand_l"]); ax = unit(A(*j["lowerarm_l"]) - h); gl = next(q for q in k.P if q["tag"] == "glove" and q["V"][:, 0].mean() > 0); st = k.P[0]; F_ = st["L"].reshape(-1, 3); c = st["V"][F_].mean(1); F_ = F_[(((c - h) @ ax) < .20) & (((c - h) @ ax) > .040) & (c[:, 0] > .3)]; np.savez(WORK + "hand.npz", V=np.concatenate([gl["V"], st["V"]]), L=np.concatenate([gl["L"], F_.ravel() + len(gl["V"])]), T=np.concatenate([gl["T"], np.full(len(F_), 3)]), h=h, ax=ax); return k
class Spar(Sea, Gear):
    settlers, shells = Ocean.settlers, Ocean.shells
    def ground(k):
        """The colonies settle on everything built so far."""
        SV, SN = [], []
        for q in k.P: me = bpy.data.meshes.new("w"); fill(me, q["V"], q["L"], q["T"]); n = np.empty(len(q["V"]) * 3, np.float32); me.vertices.foreach_get("normal", n); SV.append(q["V"]); SN.append(n.reshape(-1, 3).astype(float)); bpy.data.meshes.remove(me)
        k.SV, k.SN = np.concatenate(SV), np.concatenate(SN); k.tr = k.bvh(); k.barn = [prop_barnacle(i) for i in range(3)]; k.mus, k.scal = prop_mussel(), prop_scallop()
def Weapon(k):
    """Broken mast: iron bands, a broken yard with a rag of sail, and three hooks of the wreck as a trident."""
    z = np.linspace(-.62, 1.36, 60); k.beam(np.stack([.006 * np.sin(z * 4), .004 * np.cos(z * 5), z], 1), .062, .062, "Wreck", "root", up=(0, 1, 0), seed=3, n=60, broken=(True, True), rot=.0030, taper=lambda t: .62 + .75 * t ** 1.3)
    for a, b, r in ((-.17, .19, .0060), (.80, .90, .0068), (-.50, -.44, .0068)):
        n = int((b - a) / (r * 1.75)) * 16; th = np.arange(n) / 16 * 2 * PI; zz = np.linspace(a, b, n); R = (.031 * (.62 + .75 * ((zz + .62) / 1.98) ** 1.3)) * 1.02 + r * .7; k.tube(np.stack([.006 * np.sin(zz * 4) + np.cos(th) * R, .004 * np.cos(zz * 5) + np.sin(th) * R, zz], 1), r, "Rope", "root", 6)
    for zc, h in ((1.02, .060), (1.22, .070), (.62, .040), (-.36, .035)): R = .031 * (.62 + .75 * ((zc + .62) / 1.98) ** 1.3) * 1.06; k.turned([(R, zc - h / 2), (R + .007, zc - h / 2), (R + .008, zc), (R + .007, zc + h / 2), (R, zc + h / 2)], "Iron", 28, (.006 * math.sin(zc * 4), 0, 0), smooth_it=False); k.stamp(PROP("rivet"), [(math.cos(a) * (R + .007), math.sin(a) * (R + .007), zc) for a in np.linspace(0, 2 * PI, 9)[:-1]], [(math.cos(a), math.sin(a), 0) for a in np.linspace(0, 2 * PI, 9)[:-1]], "Iron", "root", scale=.0058)
    def hook(P, r, seed):
        C = curve(np.array(P, float), 40); t = np.linspace(0, 1, 40); k.tube(C, r * (1 - .35 * t) * (1 - .92 * smooth(.86, 1., t)), "Iron", "root", 10, flat=.78, up=(0, 1, 0)); tip, d = C[-7], unit(C[-1] - C[-7]); s_ = np.sign(C[-1][0]) or 1
        for e in ((-s_,) if abs(C[-1][0]) > .03 else (-1, 1)): k.tube(curve(np.array([tip + d * .030, tip - d * .010 + A(e * .022, 0, 0), tip - d * .060 + A(e * .050, 0, 0)]), 10), np.linspace(.010, .0012, 10), "Iron", "root", 7, flat=.6, up=(0, 1, 0))
    hook([(.0, 0, 1.18), (.0, 0, 1.40), (.004, 0, 1.62), (0, 0, 1.80)], .0200, 1); hook([(.030, 0, 1.19), (.120, 0, 1.25), (.190, .0, 1.38), (.182, .0, 1.53), (.160, 0, 1.66)], .0175, 2); hook([(-.030, 0, 1.23), (-.110, .0, 1.27), (-.175, .0, 1.37), (-.176, 0, 1.48), (-.150, 0, 1.585)], .0170, 3)
    k.beam([(-.30, .046, .93), (-.05, .050, .955), (.22, .050, .950), (.40, .044, .925)], .046, .044, "Wreck2", "root", up=(0, 1, 0), seed=8, n=26, taper=lambda t: .75 + .4 * math.sin(t * PI))
    for e in (-1, 1): a = np.linspace(-1, 1, 24); k.roll(np.array([(e * x * .055, .045 + .042 * math.cos(x * PI), .945 + x * .060) for x in a]), .0075, "Rope", "root", twist=60)
    k.ground(); rng = np.random.default_rng(4)
    for i, (x, l, w_) in enumerate(((-.24, .34, .075), (-.17, .50, .090), (-.09, .40, .080), (.12, .30, .070), (.20, .46, .085), (.30, .24, .06))): k.weed((x, .078, .955), (0, 1, .1), l, w_, 30 + i, "root", k.tr, .8, "Sail", 1.6)
    for i in range(9): x = rng.uniform(-.28, .36); k.weed((x, .02, .955), (0, -1, .1), rng.uniform(.15, .42), rng.uniform(.016, .030), 50 + i, "root", k.tr, .8, "Weed" if i % 3 else "Weed2")
    for i in range(5): a = rng.uniform(0, 6.28); k.weed((math.cos(a) * .05, math.sin(a) * .05, 1.22), (math.cos(a), math.sin(a), 0), rng.uniform(.14, .30), .022, 70 + i, "root", k.tr, .8, "Weed")
    for i, z_ in enumerate((-.52, -.30, .38, .56, .72, 1.12, 1.30)): k.settlers((.02, 0, z_), .10, 16, .0095, 20 + i, w="root"); k.shells((-.02, 0, z_), .09, 3, .015, 40 + i, w="root")
    k.links2([(.045, 0, 1.24), (.115, -.03, 1.10), (.150, -.04, .98), (.20, .02, .945)], .0125, "root")
def Isle(k):
    """Dry circle: sunken paving held together with gold, a broken kerb around it."""
    rng = np.random.default_rng(2); R = 3.25
    for i in range(22):
        a = 2 * PI * i / 22; ln = 2 * PI * R / 22 * rng.uniform(.78, .93); hh = rng.uniform(.14, .34) * (.45 if i % 7 == 3 else 1); V, F = boxm(ln, .34, hh); V = np.array(V); V[:, 2] += hh / 2 - .10; V[:4, :] *= 1.; V[V[:, 2] > 0, 0] *= rng.uniform(.88, .99); ob = bevel(mesh_ob(V, F), .035, 2, 30); subdiv(ob, 0); ob.location = (math.cos(a) * R, math.sin(a) * R, 0); ob.rotation_euler = (rng.normal() * .06, rng.normal() * .05, a + PI / 2 + rng.normal() * .05); bpy.context.view_layer.update(); k.take(ob, "Stone", "root", dirt=.6, sharp=50.)
    for ring, (r0, r1, n) in enumerate(((.0, .95, 5), (.98, 1.98, 10), (2.01, 3.04, 15))):
        for i in range(n):
            a0, a1 = 2 * PI * i / n + .02 / max(r0, .5), 2 * PI * (i + 1) / n - .02 / max(r0, .5); m = 6; P = [(math.cos(t) * r1, math.sin(t) * r1) for t in np.linspace(a0, a1, m)] + ([(math.cos(t) * r0, math.sin(t) * r0) for t in np.linspace(a1, a0, m)] if r0 > 0 else [(.0, .0)]); V, F = extrude(P, -.12, rng.uniform(.015, .045)); k.take(bevel(mesh_ob(V, F), .012, 1, 40), "Stone", "root", dirt=rng.uniform(.3, .8), sharp=50.)
    for r in (.965, 1.995): a = np.linspace(0, 2 * PI, 90); k.tube(np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a + .012], 1), .022, "Gold", "root", 6, closed=True)
    for i in range(10): a = 2 * PI * i / 10; k.tube(np.array([(math.cos(a) * r, math.sin(a) * r, .012) for r in (.97, 1.5, 1.99)]), .018, "Gold", "root", 6)
def Hand(k):
    d = np.load(WORK + "hand.npz"); f = frame(-d["ax"], (0, -1, 0)); V = (d["V"] - d["h"]) @ f.T * 4.4; V[:, 2] += 1.0; k.add(V, d["L"], d["T"], V[d["L"]][:, [0, 2]], "Stone", "root", dirt=np.clip(.5 + .5 * fbm(V, .5, 4) + .4 * smooth(1.2, .2, V[:, 2]), 0, 1.1), sharp=180.); P = np.stack([np.cos(np.linspace(0, 5 * 2 * PI, 110)) * .21, np.sin(np.linspace(0, 5 * 2 * PI, 110)) * .17, np.linspace(.78, 1.06, 110)], 1); k.tube(P, .036, "Rope", "root", 7); k.ground()
    for i in range(8): a = i * .8; k.weed((math.cos(a) * .22, math.sin(a) * .2, 1.0 + .5 * (i % 3)), (math.cos(a), math.sin(a), 0), .5 + .1 * (i % 4), .10, 80 + i, "root", k.tr, .5, "Weed" if i % 3 else "Weed2", gap=.02)
    k.settlers((.1, 0, .6), .45, 26, .05, 5, w="root"); k.settlers((0, .1, 1.5), .4, 18, .04, 6, w="root")
def AnchorProp(k): k.anchor((-.62, 0, 0), (1, 0, 0), (0, 0, 1), 1.25, "root"); k.ground(); k.settlers((.4, 0, 0), .4, 26, .020, 3, w="root")
def H_blend(k, V):
    g = k.gn.index; W = np.zeros((len(V), len(k.gn))); a = smooth(1.66, 1.46, V[:, 2]); W[:, g("head")] = 1 - a; W[:, g("neck_01")] = a * .5; W[:, g("spine_05")] = a * .5; return W
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if "--stone" in a:
        V, F, HV, HF = stone(); clear()
        for v, f in ((V, F), (HV, HF)): o = quick(v, f); o.data.materials.append(bpy.data.materials.get("Stone") or bpy.data.materials.new("Stone")); o.data.shade_smooth(); o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color", np.tile([0, 1, 0, 0], len(o.data.loops)).astype(np.float32))
        look(None, f"{ROOT}/Saved/Agents/Oceanus/stone.jpg", ((-25, 5), (155, 6), (0, 4, (0, -.05, 1.60), .62), (180, 4, (0, -.05, 1.60), .62), (60, 6, (0, 0, .95), 1.1)), colors=dict(Stone=(.55, .55, .50, 0, .6)), size=(760, 1000)); print("@@ look")
    if "body" in a:
        k = Oceanus(); ob = k.finish(ao="--draft" not in a); sys.path.insert(0, ROOT + "/Tools")
        try: col = tints("Oceanus")
        except Exception as e: print("@@ no looks", e); col = {}
        VIEWS = dict(head=((-18, 2, (0, -.06, 1.62), .62), (40, 2, (0, -.06, 1.62), .62), (180, 4, (0, 0, 1.60), .70), (-90, 2, (0, -.05, 1.62), .62)), hand=HAND, belt=BELT, feet=FEET, close=((-22, 4, (0, -.02, 1.45), .80), (22, 4, (0, 0, 1.05), .80), (-30, 10, (0, 0, .42), .92)), back=((165, 6, (0, .1, 1.45), 1.0), (120, 6, (0, .1, 1.45), 1.0), (-140, 6, (0, .1, 1.45), 1.0)))
        look([ob], f"{ROOT}/Saved/Agents/Oceanus/m_full.jpg", ((-28, 6, (0, .05, 1.02), 2.35), (152, 8, (0, .05, 1.02), 2.35), (80, 4, (0, .05, 1.02), 2.35), (0, 0, (0, .05, 1.02), 2.35)), colors=col, size=(760, 1000))
        for f, v in VIEWS.items():
            if "--" + f in a or "--all" in a: look([ob], f"{ROOT}/Saved/Agents/Oceanus/m_{f}.jpg", v, colors=col, size=(850, 950))
        print("@@ look")
        if "--export" in a: k.export()
    meta = {}
    for n, f, hand in (("Weapon", Weapon, True), ("Isle", Isle, False), ("Hand", Hand, False), ("Anchor", AnchorProp, False)):
        if ("weapon" if hand else "props") not in a: continue
        clear(); k = Spar("Oceanus", n); f(k); ob = k.finish_arm("--draft" not in a); m = "SM_Oceanus_" + n; ob.name = m; sys.path.insert(0, ROOT + "/Tools"); V = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3); c = (V.max(0) + V.min(0)) / 2; sp = float(1.15 * (V.max(0) - V.min(0)).max()); print("@@", m, V.min(0).round(2), V.max(0).round(2)); look([ob], f"{ROOT}/Saved/Agents/Oceanus/w_{n}.jpg", ((160, 5, tuple(c), sp), (-25, 25 if n == "Isle" else 5, tuple(c), sp)), colors=tints("Oceanus"), size=(700, 900))
        if hand: ob.data.vertices.foreach_set("co", (V * [-1, -1, 1] + [-.098, -.016, 0]).astype(np.float32).ravel()); ob.data.update()
        if "--export" in a: export_static(ob, f"{EXP}{m}.fbx")
    if "--export" in a: json.dump({"SM_Oceanus_Weapon": dict(folder="/Game/Meshes/Weapons", nanite=True, collision="none"), **{f"SM_Oceanus_{n}": dict(folder="/Game/Meshes/World", nanite=True, collision="none") for n in ("Isle", "Hand", "Anchor")}}, open(EXP + "boss_Oceanus.json", "w"), indent=1)
