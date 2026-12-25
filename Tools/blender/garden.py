"""Living trees, the sewn tree of the lake, flowers, reeds, lilies, crystals, giant stitches, the sheet of the lake and the
carriers of the particle shaders. Usage: garden.py [--view] [name prefix ...]

Vertex colours of the plants that have a texture: R variation, G occlusion, A sway.
Slot Bloom has no texture: vertex colour is the colour, A is the sway, V of the UVs is the amount of light it gives.
Slot Crystal: R variation, G occlusion, B height along the shard."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from envkit import *
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; VIEW = "--view" in ARGS; WANT = [a for a in ARGS if not a.startswith("--")]
J = f"{EXP}garden.json"; meta = {}; want = lambda n: not WANT or any(n.startswith(w) for w in WANT)
def save(ob, folder="Nature", nanite=True, collision="none", nohit=()):
    export_static(ob, f"{EXP}{ob.name}.fbx"); meta[ob.name] = dict(folder=f"/Game/Meshes/{folder}", nanite=nanite, collision=collision, nohit=list(nohit)); print("@@", ob.name, tuple(round(x, 2) for x in ob.dimensions), "tris", ob.get("tris"), flush=True)
def normals(ob, parts, own=.25):
    """Leaves take the normals of the mass they belong to: light then rolls over the crown. parts: (start, end, centre, scale)."""
    me = ob.data; V = np.array([v.co for v in me.vertices]); N = np.array([v.normal for v in me.vertices]); Q = np.zeros_like(V)
    for a, b, c, k in parts: Q[a:b] = unit(unit((V[a:b] - c) * k) + N[a:b] * own * np.sign((N[a:b] * (V[a:b] - c)).sum(1, keepdims=True) + 1e-9))
    me.normals_split_custom_set_from_vertices(Q.tolist())
# --- Leaves: fronds cut in the atlas. Limits in the picture, height of the root, and side of the root.
ATLAS = ((.163, .987, .026, .469, .222, 1), (0., .425, .326, .728, .497, 1), (.244, 1., .588, .995, .798, -1))
def fronds(e, twigs, per, L0, centre, mat="Leaves", kmin=2, droop=.35, size=(.7, 1.25)):
    start = e.n; r = e.r; S = 5
    for P, _, k in twigs:
        if k < kmin: continue
        for _ in range(per if k > kmin else max(1, per // 2)):
            t = r.uniform(.3, 1) ** .8; i = min(int(t * (len(P) - 1)), len(P) - 2); p = P[i]; d = unit(P[i + 1] - P[i]); side = unit(np.cross(d, r.normal(size=3))); out = unit(p - centre); a = unit(d * .5 + side * .75 + out * .55 + [0, 0, .12]); L = L0 * r.uniform(*size)
            u0, u1, v0, v1, vr, s = ATLAS[r.choice(3, p=(.4, .25, .35))]; W = L * (v1 - v0) / (u1 - u0); x = np.linspace(0, 1, S); up = unit(np.array([0, 0, 1.]) + r.normal(size=3) * .45); b = unit(np.cross(a, up)); n = np.cross(b, a)
            line = p + np.outer(x, a) * L + np.outer(x ** 2, [0, 0, -1]) * L * droop * r.uniform(.4, 1.4); h = (vr - v0) / (v1 - v0); q = np.stack([line + b * W * h + n * W * .10, line, line - b * W * (1 - h) + n * W * .10], 1)
            uu = (u0 + (u1 - u0) * x) if s > 0 else (u1 - (u1 - u0) * x); uv = np.stack([np.repeat(uu[:, None], 3, 1), 1 - np.tile([v0, vr, v1] if s > 0 else [v1, vr, v0], (S, 1))], -1)
            if s < 0: q = np.stack([line + b * W * (1 - h) + n * W * .10, line, line - b * W * h + n * W * .10], 1)
            f = np.arange(S * 3).reshape(S, 3); F = np.stack([f[:-1, :-1].ravel(), f[:-1, 1:].ravel(), f[1:, 1:].ravel(), f[1:, :-1].ravel()], 1); C = np.zeros((S * 3, 4)); C[:, 0] = r.random(); C[:, 3] = np.repeat(.3 + .7 * x, 3); e.add(q, F, mat, C, uv.reshape(-1, 2))
    return start, e.n
def crown(e, a, b, centre):
    """Leaves deep in the crown receive less light."""
    V = np.concatenate(e.V); C = np.concatenate(e.C); d = np.linalg.norm((V[a:b] - centre) * [1, 1, 1.25], axis=1); C[a:b, 1] = np.clip(.22 + .85 * (d / np.percentile(d, 92)) ** 1.6, 0, 1); e.V, e.C = [V], [C]; e.F, e.M, e.U = [np.concatenate(e.F)], [np.concatenate(e.M)], [np.concatenate(e.U)]
clear(); view = []
for i, (H, r0, lean, spread, per, L0) in enumerate(((7.4, .30, .18, .95, 7, 1.45), (5.6, .26, -.35, 1.15, 7, 1.35), (9.6, .42, .06, .80, 7, 1.7), (4.0, .20, .42, 1.1, 8, 1.15)), 1):
    n = f"SM_LeafTree{i}"
    if not want(n): continue
    e = Env(140 + i); T = []; tree(e, H, r0, lean, spread, 3, T); q = np.concatenate([P for P, _, k in T if k >= 2]); c = q.mean(0) - [0, 0, (q[:, 2].max() - q[:, 2].min()) * .22]; a, b = fronds(e, T, per, L0, c); crown(e, a, b, c); ob = e.build(n, 60); normals(ob, [(a, b, c, np.array([1, 1, 1.1]))]); save(ob, collision="complex", nohit=["Leaves"]); view.append(ob)
if want("SM_SutureTree"):
    e = Env(177); T = []; tree(e, 15.5, 1.55, .10, .92, 4, T); q = np.concatenate([P for P, _, k in T if k >= 3]); c = q.mean(0) - [0, 0, 2.5]; r = e.r; P0, R0, _ = T[0]; z = P0[:, 2]
    trunk = lambda t, h, g=1.: np.array([np.interp(h, z, P0[:, 0]) + math.cos(t) * np.interp(h, z, R0) * g, np.interp(h, z, P0[:, 1]) + math.sin(t) * np.interp(h, z, R0) * g, h])
    for scar in (0., 2.2, 4.3):  # Three scars climb the trunk, closed by golden thread.
        for j, h in enumerate(np.arange(.5, 7.5, .34)):
            t0 = scar + h * .16; w = .30 + .05 * math.sin(h * 3); s = 1 if j % 2 else -1; x = np.linspace(-1, 1, 9); e.tube([trunk(t0 + w * a, h + .20 * s * a, 1.05 + .09 * (1 - a * a)) for a in x], .045, "GlowGold", 6, cap=True)
        e.tube([trunk(scar + h * .16, h, 1.01) for h in np.linspace(.2, 7.8, 40)], .06, "GlowGold", 5)
    for g in range(3): x = np.linspace(0, 1, 90); e.tube([trunk(g * 2.1 + a * 9.5, 1.2 + g * 1.5 + a * 2.4, 1.07) for a in x], .075, "Cable", 7)
    ends = [P[-1] for P, _, k in T if k >= 3]; r.shuffle(ends)
    for p in ends[:64]:  # Threads hang from the branches, each with its needle or its lantern.
        L = r.uniform(1.6, 5.2); L = min(L, p[2] - 2.6); x = np.linspace(0, 1, 6)
        if L < .8: continue
        e.tube(p + np.outer(x, [0, 0, -L]) + np.outer(np.sin(x * 3), [.06, .05, 0]), .013, "GlowGold", 4); q = p + [.01, .01, -L]
        if r.random() < .5: e.lathe([(.001, 0), (.035, -.10), (.02, -.42), (.001, -.62)], "Gold", q, 8)
        else: e.ball(q - [0, 0, .12], .085, "GlowGold", 10); e.lathe([(.02, .02), (.11, -.03), (.12, -.2), (.05, -.25)], "Brass", q, 6)
    a, b = fronds(e, T, 5, 2.1, c, "LeavesSuture", 3, .5); crown(e, a, b, c); ob = e.build("SM_SutureTree", 60); normals(ob, [(a, b, c, np.array([1, 1, 1.2]))]); save(ob, collision="complex", nohit=["LeavesSuture", "GlowGold", "Gold", "Brass"]); view.append(ob)
# --- Flowers made from the scanned ones
for k, kind, n, ratio, count, R, s0, s1, seed in ((1, "FlowerGazania", 6, .6, 22, 1.25, 1.7, 2.6, 31), (2, "FlowerUrsinia", 5, .28, 16, 1.2, 1.5, 2.4, 32), (3, "FlowerEmpodium", 5, .8, 26, 1.25, 1.5, 2.6, 33), (4, "ShrubSorrel1", 6, 1, 70, 1.2, 3.5, 6.5, 34)):
    if want(f"SM_FlowerPatch{k}"): g, m = tufts(kind, n, ratio); meta[f"SM_FlowerPatch{k}"] = patch(f"SM_FlowerPatch{k}", g, m, count, R, s0, s1, seed)
# --- Flowers made of coloured geometry
class Bloom:
    def __init__(s, seed): s.e = Env(seed); s.r = s.e.r
    def strip(s, P, W, side, c0, c1, glow=(0, 0), sway=(0, 1), cup=0., n=3):
        """Leaf or petal along the points P: half widths W, colours at both ends."""
        P = np.asarray(P, float); m = len(P); W = np.broadcast_to(np.asarray(W, float), (m,)); T = unit(np.gradient(P, axis=0)); B = unit(np.cross(T, np.broadcast_to(np.asarray(side, float), (m, 3)))); N = np.cross(B, T); x = np.linspace(-1, 1, n); G = P[:, None] + B[:, None] * (W[:, None] * x)[..., None] + N[:, None] * (W[:, None] * cup * x ** 2)[..., None]
        t = np.linspace(0, 1, m)[:, None, None]; C = np.concatenate([np.broadcast_to(np.array(c0) * (1 - t) + np.array(c1) * t, (m, n, 3)), np.broadcast_to(sway[0] + (sway[1] - sway[0]) * t, (m, n, 1))], -1); uv = np.stack([np.broadcast_to(t[..., 0], (m, n)), np.broadcast_to(glow[0] + (glow[1] - glow[0]) * t[..., 0], (m, n))], -1); s.sheet(G, C, uv)
    def sheet(s, G, C, uv, mat="Bloom"): m, n = G.shape[:2]; i = np.arange(m * n).reshape(m, n); s.e.add(G, np.stack([i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()], 1), mat, C.reshape(-1, 4), uv.reshape(-1, 2))
    def stem(s, P, r, c0, c1, glow=(0, 0), sway=(0, 1), n=4):
        P = np.asarray(P, float); m = len(P); T = unit(np.gradient(P, axis=0)); a = unit(np.cross(T, [.3, .9, .2])); b = np.cross(T, a); th = np.linspace(0, 2 * PI, n + 1); r = np.broadcast_to(np.asarray(r, float), (m,)); G = P[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None]); t = np.linspace(0, 1, m)[:, None, None]
        s.sheet(G, np.concatenate([np.broadcast_to(np.array(c0) * (1 - t) + np.array(c1) * t, (m, n + 1, 3)), np.broadcast_to(sway[0] + (sway[1] - sway[0]) * t, (m, n + 1, 1))], -1), np.stack([np.broadcast_to(t[..., 0], (m, n + 1)), np.broadcast_to(glow[0] + (glow[1] - glow[0]) * t[..., 0], (m, n + 1))], -1))
    def cup(s, p, axis, prof, c0, c1, glow, sway, n=7):
        """Bell or bud: profile (radius, height along the axis)."""
        ax = unit(np.asarray(axis, float)); a = unit(np.cross(ax, [.31, .2, .93])); b = np.cross(ax, a); th = np.linspace(0, 2 * PI, n + 1); pr = np.array(prof, float); m = len(pr); G = np.asarray(p) + pr[:, 1][:, None, None] * ax + pr[:, 0][:, None, None] * (np.cos(th)[None, :, None] * a + np.sin(th)[None, :, None] * b); t = np.linspace(0, 1, m)[:, None, None]
        s.sheet(G, np.concatenate([np.broadcast_to(np.array(c0) * (1 - t) + np.array(c1) * t, (m, n + 1, 3)), np.full((m, n + 1, 1), sway)], -1), np.stack([np.broadcast_to(t[..., 0], (m, n + 1)), np.broadcast_to(glow[0] + (glow[1] - glow[0]) * t[..., 0], (m, n + 1))], -1))
    def done(s, name, up=.55, **k):
        ob = s.e.build(name, 80); me = ob.data; N = np.array([v.normal for v in me.vertices]); N *= np.where(N[:, 2:] < 0, -1, 1); me.normals_split_custom_set_from_vertices(unit(N * (1 - up) + np.array([0, 0, up])).tolist()); save(ob, **k); view.append(ob)
spot = lambda r, R: (lambda a, q: np.array([math.cos(a) * q, math.sin(a) * q, 0.]))(r.uniform(0, 2 * PI), R * math.sqrt(r.random()))
def bells(name, seed):
    """Night bells: arched stems that bow under lanterns of cold light."""
    B = Bloom(seed); r = B.r
    for _ in range(11):
        o = spot(r, .95); a0 = r.uniform(0, 6.28)
        for _ in range(r.integers(6, 9)): a = r.uniform(0, 6.28); L = r.uniform(.16, .34); x = np.linspace(0, 1, 5); d = np.array([math.cos(a), math.sin(a), 0]); P = o + np.outer(x * L * .8, d) + np.outer(L * (1.1 * x - .95 * x ** 2), [0, 0, 1]); B.strip(P, .018 * np.array([.6, 1, .95, .6, .05]), (0, 0, 1), (.015, .05, .045), (.05, .16, .13), sway=(0, .35), cup=.5)
        for j in range(r.integers(2, 5)):
            a = a0 + j * 2.1 + r.uniform(-.4, .4); H = r.uniform(.34, .72); d = np.array([math.cos(a), math.sin(a), 0]); x = np.linspace(0, 1, 9); P = o + np.outer(H * (.16 * x + .42 * x ** 3), d) + np.outer(H * (1.18 * x - .34 * x ** 3), [0, 0, 1]); B.stem(P, .006 * (1 - .5 * x), (.03, .07, .06), (.06, .16, .2), glow=(0, .25))
            for u in np.linspace(.52, 1, r.integers(4, 7)):
                q = np.array([np.interp(u, x, P[:, k]) for k in range(3)]); s = r.uniform(.75, 1.25) * (1.25 - .4 * u); g = r.uniform(-.5, .5, 2); L = .04; h = q + [g[0] * .03, g[1] * .03, -L]; B.stem([q, (q + h) / 2 + [0, 0, .006], h], .0025, (.05, .14, .16), (.1, .3, .5), sway=(u, u), n=3); B.cup(h, (g[0] * .5, g[1] * .5, -1), [(.004 * s, 0), (.017 * s, .008 * s), (.022 * s, .03 * s), (.021 * s, .048 * s), (.034 * s, .066 * s)], (.03, .12, .75), (.42, .85, 1.), (.35, 1.), u, 6)
    B.done(name)
def spider(name, seed):
    """Red spider lilies: bare stems, six flowers of curled petals each, long threads."""
    B = Bloom(seed); r = B.r
    for _ in range(17):
        o = spot(r, 1.05); H = r.uniform(.42, .78); ln = r.normal(size=2) * .06; x = np.linspace(0, 1, 6); P = o + np.stack([ln[0] * x ** 2, ln[1] * x ** 2, H * x], 1); B.stem(P, .0085, (.05, .09, .03), (.16, .06, .03)); top = P[-1]; n = r.integers(5, 8)
        for j in range(n):
            a = 6.283 * j / n + r.uniform(-.2, .2); d = np.array([math.cos(a), math.sin(a), 0]); c = top + d * .035 + [0, 0, .02]; B.stem([top, c], .005, (.12, .06, .03), (.4, .03, .02), sway=(1, 1), n=3); ax = unit(d + [0, 0, .55]); e1 = unit(np.cross(ax, [0, 0, 1])); e2 = np.cross(ax, e1)
            for q in range(6): b = 6.283 * q / 6 + r.uniform(-.15, .15); w = e1 * math.cos(b) + e2 * math.sin(b); s = r.uniform(.085, .115); t = np.linspace(0, 1, 6); L = c + np.outer(s * (.62 * t - .55 * t ** 3), ax) + np.outer(s * (1.0 * np.sin(t * 2.1) * .95), w); B.strip(L, .0085 * np.array([.5, .95, 1.1, 1., .7, .1]) * (1 + .15 * np.sin(np.arange(6) * 3)), ax, (.62, .015, .02), (1., .07, .05), glow=(.12, .55), sway=(1, 1), cup=.35)
            for q in range(5): b = 6.283 * q / 5; w = e1 * math.cos(b) + e2 * math.sin(b) * .8 + [0, 0, .25]; t = np.linspace(0, 1, 6); s = r.uniform(.13, .17); L = c + np.outer(s * (.95 * t), ax) + np.outer(s * .55 * np.sin(t * 1.5), w) + np.outer(s * .35 * t ** 2, [0, 0, 1]); B.strip(L, .0016, w, (.9, .05, .04), (1., .35, .12), glow=(.3, 1), sway=(1, 1), n=2)
    B.done(name)
def reeds(name, seed):
    B = Bloom(seed); r = B.r
    for _ in range(34):
        o = spot(r, .85) - [0, 0, .5]; a = r.uniform(0, 6.28); d = np.array([math.cos(a), math.sin(a), 0]); H = r.uniform(1.5, 2.7); x = np.linspace(0, 1, 8); k = r.uniform(.12, .5); P = o + np.outer(H * k * x ** 2.4, d) + np.outer(H * (x - .28 * k * x ** 4), [0, 0, 1]); g = r.uniform(.7, 1.2); B.strip(P, .016 * np.array([.7, 1, 1, .95, .85, .65, .4, .04]), (-d[1], d[0], 0) if r.random() < .3 else d, np.array([.05, .10, .028]) * g, np.array([.30, .30, .10]) * g, sway=(0, .9), cup=.35)
    for _ in range(8):
        o = spot(r, .7) - [0, 0, .5]; H = r.uniform(2.0, 2.9); ln = r.normal(size=2) * .16; x = np.linspace(0, 1, 7); P = o + np.stack([ln[0] * x ** 2, ln[1] * x ** 2, H * x], 1); B.stem(P, .008, (.07, .11, .03), (.26, .25, .10), sway=(0, .8)); t = P[-1]; u = unit(P[-1] - P[-2]); q = t - u * .42; B.cup(q, u, [(.005, 0), (.024, .015), (.027, .06), (.027, .2), (.023, .235), (.004, .25)], (.13, .055, .02), (.20, .09, .035), (0, 0), .8, 7)
    B.done(name, .35)
def lilies(name, seed):
    """Floating leaves around lotus flowers that hold a light. The leaves lie at height 0."""
    B = Bloom(seed); r = B.r; D = []
    for _ in range(400):
        R = r.uniform(.13, .36); p = spot(r, 1.5)
        if all(np.linalg.norm(p - q) > (R + s) * .9 for q, s in D): D.append((p, R))
        if len(D) >= 19: break
    for p, R in D[3:]:
        a0 = r.uniform(0, 6.28); th = a0 + np.linspace(.14, 2 * PI - .14, 22); q = np.array([.0, .45, .85, 1.]); z = np.array([.004, .002, .004, .02]) + r.uniform(0, .008); G = np.stack([p[0] + R * q[:, None] * np.cos(th), p[1] + R * q[:, None] * np.sin(th), z[:, None] + .006 * np.sin(th * 5) * q[:, None]], -1); g = r.uniform(.75, 1.3); C = np.zeros((4, 22, 4)); C[..., :3] = np.array([[.10, .20, .05], [.045, .13, .035], [.05, .12, .04], [.20, .07, .05]])[:, None] * g; B.sheet(G, C, np.zeros((4, 22, 2)))
    for p, R in D[:3]:
        c = p + [0, 0, .015]
        for ring, (n, L, up) in enumerate(((9, .20, .22), (8, .17, .55), (6, .13, .95))):
            for j in range(n): a = 6.283 * (j + .5 * ring) / n; d = np.array([math.cos(a), math.sin(a), 0]); t = np.linspace(0, 1, 6); P = c + np.outer(L * np.sin(t * 1.35) * (1 - .45 * up), d) + np.outer(L * (up * t + .22 * t ** 2.5), [0, 0, 1]); B.strip(P, L * .24 * np.array([.35, .8, 1.05, 1., .7, .06]), (0, 0, 1) if up < .8 else -d, (1., .82, .55), (.95, .38, .55), glow=(.6, .12), sway=(0, 0), cup=-.45, n=5)
        B.cup(c + [0, 0, .01], (0, 0, 1), [(.012, 0), (.034, .02), (.036, .045), (.004, .055)], (1., .62, .15), (1., .8, .3), (1, 1), 0, 8)
    B.done(name, .6)
for n, f, s in (("SM_GlowBells1", bells, 41), ("SM_GlowBells2", bells, 42), ("SM_BloodLilies1", spider, 43), ("SM_BloodLilies2", spider, 44), ("SM_Reeds1", reeds, 45), ("SM_Reeds2", reeds, 46), ("SM_LilyPads1", lilies, 47), ("SM_LilyPads2", lilies, 48)):
    if want(n): f(n, s)
# --- Crystals: leaning shards around a taller one
for i, (n, H) in enumerate(((9, 1.7), (13, 1.15), (6, 2.4)), 1):
    if not want(f"SM_Crystal{i}"): continue
    e = Env(60 + i); r = e.r
    for j in range(n):
        a = j * 2.4 + r.uniform(0, .6); ln = 0. if j == 0 else r.uniform(.25, .95); L = H * (1 if j == 0 else r.uniform(.28, .75)); R = L * r.uniform(.10, .155); ax = unit(np.array([math.cos(a) * ln, math.sin(a) * ln, 1])); b1 = unit(np.cross(ax, [.2, .1, .95] if ln > .1 else [1, 0, 0])); b2 = np.cross(ax, b1); o = np.array([math.cos(a), math.sin(a), 0]) * (0 if j == 0 else r.uniform(.05, .22) * H * .6) - ax * .25; th = np.linspace(0, 2 * PI, 7) + r.uniform(0, 1); f = 1 + r.normal(size=6) * .14; f = np.append(f, f[0]); top = L * r.uniform(.68, .82); tip = r.normal(size=2) * R * .3; G = []
        for z, k in ((0, .82), (top * .55, 1), (top, .93)): G.append(o + ax * z + (np.cos(th) * f)[:, None] * b1 * R * k + (np.sin(th) * f)[:, None] * b2 * R * k + ax * (np.sin(th * 1. + 1) * R * .35)[:, None] * (z > top * .9))
        G.append(np.tile(o + ax * L + b1 * tip[0] + b2 * tip[1], (7, 1))); G = np.array(G); C = np.zeros((4, 7, 4)); C[..., 0] = r.random(); C[..., 1] = np.array([.25, .8, 1, 1])[:, None]; C[..., 2] = np.array([0, .5, .8, 1])[:, None]; e.grid(G, "Crystal", col=C.reshape(-1, 4))
    ob = e.build(f"SM_Crystal{i}", 12); save(ob, collision="complex"); view.append(ob)
# --- Giant stitch: a rope that enters the ground on both sides of the seam, through brass eyelets
if want("SM_Stitch"):
    e = Env(71); x = np.linspace(-3.1, 3.1, 90); line = np.stack([x, 0 * x, -.42 + 1.0 * (1 - np.abs(x / 3.1) ** 3.2)], 1); T = unit(np.gradient(line, axis=0)); up = np.cross(T, np.array([0, -1., 0])); sd = np.tile([0, 1., 0], (90, 1)); w = np.cumsum(np.r_[0, np.linalg.norm(np.diff(line, axis=0), axis=1)]) * 7.5
    for k in range(3): a = w + k * 2 * PI / 3; e.tube(line + sd * (np.cos(a) * .085)[:, None] + up * (np.sin(a) * .085)[:, None], .098, "Thread", 9, wear=.5)
    a = w + .55; e.tube(line + sd * (np.cos(a) * .165)[:, None] + up * (np.sin(a) * .165)[:, None], .016, "GlowGold", 5)
    for s in (-1, 1): th = np.linspace(0, 2 * PI, 25); ph = np.linspace(0, 2 * PI, 9); G = np.stack([s * 2.78 + (.30 + .065 * np.cos(ph))[:, None] * np.cos(th), (.30 + .065 * np.cos(ph))[:, None] * np.sin(th), .06 + np.repeat(.055 * np.sin(ph)[:, None], 25, 1)], -1); e.grid(G, "Brass", .6)
    ob = e.build("SM_Stitch", 60); save(ob, collision="complex"); view.append(ob)
# --- Sheet of the lake: one mesh where the water is, with some margin under the shore. R depth, G distance to the shore.
if want("SM_Lake"):
    D = np.load(f"{ROOT}/ArtSource/World/terrain.npz"); W, st, half = D["water"].astype(float), float(D["step"]), float(D["half"]); lk = json.load(open(f"{ROOT}/ArtSource/World/layout.json"))["places"]["lake"]; ii, jj = np.nonzero(W > -.75); sel = np.hypot(ii * st - half - lk[0], jj * st - half - lk[1]) < 95; ii, jj = ii[sel], jj[sel]; near = np.zeros_like(W, bool); near[ii, jj] = True; cell = near[:-1, :-1] | near[1:, :-1] | near[:-1, 1:] | near[1:, 1:]; a, b = np.nonzero(cell); idx = np.full(W.shape, -1); V, C = [], []
    for i, j in {(x + p, y + q) for x, y in zip(a.tolist(), b.tolist()) for p in (0, 1) for q in (0, 1)}: idx[i, j] = len(V); V.append((i * st - half - lk[0], -(j * st - half - lk[1]), 0)); C.append((np.clip(W[i, j] / 1.2, 0, 1), np.clip(W[i, j] / .35, 0, 1), 0, 1))
    F = np.stack([idx[a, b], idx[a, b + 1], idx[a + 1, b + 1], idx[a + 1, b]], 1); e = Env(1); e.add(V, F, "Water", np.array(C), np.array(V)[:, :2] / 10); ob = e.build("SM_Lake"); save(ob, "World", False); print("@@ lake", len(F), "up", ob.data.polygons[0].normal.z)
# --- Carriers of particles that live in the vertex shader. UV0 corner, UV1 and UV2 seeds.
def quads(name, n, mats, seed, size=(1, 1), pivot=.5, nanite=False):
    r = np.random.default_rng(seed); V, F, U0, U1, U2, M = [], [], [], [], [], []; k = 0
    for mi, (mat, cnt, sz, pv) in enumerate(mats):
        for _ in range(cnt):
            s = r.random(4)
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)): V.append(((a - .5) * sz[0], 0, (b - pv) * sz[1])); U0.append((a, 1 - b)); U1.append(s[:2]); U2.append(s[2:])
            F.append((k, k + 1, k + 2, k + 3)); M.append(mi); k += 4
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    for i, U in enumerate((U0, U1, U2)): me.uv_layers.new(name=f"UV{i}").data.foreach_set("uv", (np.array(U) if i == 0 else np.array(U) * [1, -1] + [0, 1]).ravel() if i else np.stack([np.array(U)[:, 0], 1 - np.array(U)[:, 1]], 1).ravel())
    C = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); C.data.foreach_set("color", np.ones(len(me.loops) * 4)); [me.materials.append(bpy.data.materials.get(m[0]) or bpy.data.materials.new(m[0])) for m in mats]; me.polygons.foreach_set("material_index", M); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); ob["tris"] = len(F) * 2; save(ob, "World", nanite)
if want("SM_Motes"): quads("SM_Motes", 0, [("Motes", 2600, (1, 1), .5)], 5)
if want("SM_Flame"): quads("SM_Flame", 0, [("Flame", 3, (1, 1), 0), ("Sparks", 16, (1, 1), .5)], 6)
meta = {**(json.load(open(J)) if os.path.exists(J) else {}), **meta}; json.dump(meta, open(J, "w"), indent=1)
if VIEW and view:
    x = 0
    for o in view: w = max(o.dimensions.x, o.dimensions.y); o.location.x = x + w / 2; x += w * 1.08
    col = dict(Bark=(.12, .1, .085, 0, .9), Leaves=(.1, .16, .04, 0, .7), LeavesSuture=(.5, .3, .1, 0, .7), Bloom=(.5, .5, .5, 0, .6), Crystal=(.3, .2, .6, 0, .2), Thread=(.45, .3, .1, 0, .8), Cable=(.1, .08, .07, 0, .8), GlowGold=(1, .66, .22)); z = max(o.dimensions.z for o in view)
    for m in bpy.data.materials:
        if m.name == "Bloom": m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); a = m.node_tree.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"; m.node_tree.links.new(a.outputs[0], b.inputs["Base Color"]); m.name = "GlowX"; m["b"] = 1
    preview(view, f"{ROOT}/Saved/garden{os.environ.get('TAG', '')}.png", (1800, 700), ((-20, 12),), (x / 2, 0, z * .45), max(x, z) * 1.05, col)
