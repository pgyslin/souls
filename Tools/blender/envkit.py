"""Fast static mesh builder for buildings, machines and ruins: everything is made of real blocks, plates and tubes (Nanite)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
EXP = f"{ROOT}/ArtSource/Export/"
def rot(yaw=0, pitch=0, roll=0):
    a, b, c = np.radians([yaw, pitch, roll]); Z = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); X = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]]); return Z @ Y @ X
def _block():
    """Cube with one bevel: 24 vertices, tagged as edge everywhere; faces stay flat."""
    V, F, ids = [], [], {}
    for ax in range(3):
        for s in (-1, 1):
            q = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0, 0, 0]; o = [i for i in range(3) if i != ax]; p[ax] = s; p[o[0]] = a; p[o[1]] = b; ids[(ax, tuple(p))] = len(V); q.append(len(V)); V.append((ax, p))
            if (s > 0) != (ax != 1): q = q[::-1]
            F.append(q)
    P = np.array([p for _, p in V], float); A = np.array([a for a, _ in V])
    for a in (0, 1, 2):  # Bevel strips along each edge, then the corners.
        b, c = [i for i in range(3) if i != a]
        for sb in (-1, 1):
            for sc in (-1, 1):
                def g(ax, sa): p = [0, 0, 0]; p[a] = sa; p[b] = sb; p[c] = sc; return ids[(ax, tuple(p))]
                q = [g(b, -1), g(b, 1), g(c, 1), g(c, -1)]; F.append((q, a, b, c, sb, sc))
    out = []
    for f in F:
        if isinstance(f, tuple):
            q = f[0]; C = lambda i: np.where(np.arange(3) == A[i], P[i], P[i] * .8); v = [C(i) for i in q]; n = np.cross(v[1] - v[0], v[2] - v[0]); m = np.zeros(3); m[f[2]] = f[4]; m[f[3]] = f[5]
            out.append(q if n.dot(m) > 0 else q[::-1])
        else: out.append(f)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                t = [ids[(ax, (sx, sy, sz))] for ax in range(3)]; C = lambda i: np.where(np.arange(3) == A[i], P[i], P[i] * .8); v = [C(i) for i in t]
                if np.cross(v[1] - v[0], v[2] - v[0]).dot([sx, sy, sz]) < 0: t = t[::-1]
                out.append(t + [t[-1]])
    for i, f in enumerate(out[:6]):
        v = P[f]; 
        if np.cross(v[1] - v[0], v[2] - v[0]).dot(v.mean(0)) < 0: out[i] = f[::-1]
    return P, A, np.array(out)
BP, BA, BF = _block()
class Env:
    def __init__(s, seed=1): s.V, s.F, s.M, s.C, s.U, s.n, s.mats = [], [], [], [], [], 0, []; s.caps = False; s.r = np.random.default_rng(seed)
    def add(s, V, F, mat, C=None, uv=None):
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F, int); F = F if F.shape[1] == 4 else np.concatenate([F, F[:, -1:]], 1)
        if mat not in s.mats: s.mats.append(mat)
        s.V.append(V); s.F.append(F + s.n); s.M.append(np.full(len(F), s.mats.index(mat))); s.C.append(np.tile([0., 1, 0, 0], (len(V), 1)) if C is None else C); s.U.append(np.full((len(V), 2), np.nan) if uv is None else uv); s.n += len(V)
    def blocks(s, c, size, R=None, mat="Brick", bevel=.03, jit=.012, tilt=1.2, rough=.012, wear=.7, dark=None):
        """Many bevelled blocks at once. c: centres (n,3), size: (n,3) full sizes, R: (n,3,3) frames whose rows are the local axes."""
        c = np.asarray(c, float).reshape(-1, 3); n = len(c)
        if not n: return
        size = np.broadcast_to(np.asarray(size, float), (n, 3)); R = np.broadcast_to(np.eye(3) if R is None else np.asarray(R, float), (n, 3, 3)); h = size[:, None] / 2; b = np.minimum(bevel, size.min(1) * .3)[:, None, None]
        isax = BA[None, :, None] == np.arange(3)[None, None]; P = BP[None] * (h - b * ~isax) ; cor = (BP > 0) @ [1, 2, 4]
        P = P + (s.r.normal(size=(n, 8, 3)) * rough)[:, cor]; t = np.radians(s.r.normal(size=(n, 3)) * tilt); Q = P + np.cross(t[:, None], P); W = np.einsum("nij,nki->nkj", R, Q) + (c + s.r.normal(size=(n, 3)) * jit)[:, None]
        k = np.arange(n)[:, None, None] * 24; col = np.zeros((n, 24, 4)); col[..., 0] = wear * s.r.uniform(.15, 1, (n, 1)); col[..., 1] = s.r.uniform(.62, 1, (n, 1)) * (1 if dark is None else np.asarray(dark).reshape(-1, 1)); s.add(W, (BF[None] + k).reshape(-1, 4), mat, col.reshape(-1, 4))
    def block(s, c, size, mat="Brick", yaw=0, pitch=0, roll=0, **k): s.blocks([c], [size], rot(yaw, pitch, roll).T[None], mat, **{**dict(jit=0, tilt=0), **k})
    def wall(s, f, L, H, mat="Brick", bw=.95, bh=.45, depth=.35, hole=None, top=None, core="StoneDark", nu=None, **k):
        """Masonry over a surface f(u,v) giving (point, along, out). hole(u,v) removes blocks; top(u) limits the height."""
        rows = int(round(H / bh)); C, S, R = [], [], []
        for j in range(rows):
            u = -bw * (.5 if j % 2 else 0) * .9
            while u < L - .05:
                w = bw * s.r.uniform(.75, 1.3); a, b = max(u, 0), min(u + w, L); u += w
                if b - a < .12: continue
                um, vm = (a + b) / 2, (j + .5) * bh
                if hole and hole(um, vm, (b - a) / 2, bh / 2): continue
                if top and vm > top(um) + s.r.normal() * .12: continue
                p, t, o = [np.asarray(x, float) for x in f(um, vm)]; C.append(p + o * s.r.uniform(-.035, .035)); S.append((b - a - .018, depth * s.r.uniform(.9, 1.1), bh - .018)); t = t if np.cross(t, o)[2] > 0 else -t; R.append([t, o, np.cross(t, o)])  # Never a mirrored frame: it would turn the blocks inside out.
        s.blocks(C, S, R, mat, **k)
    def flat(s, a, b, z0, H, mat="Brick", sides=(1, -1), thick=.9, hole=None, top=None, fill=True, **k):
        """Two-faced straight wall from a to b."""
        a, b = np.array([*a, 0.]), np.array([*b, 0.]); d = b - a; L = np.linalg.norm(d); d /= L; o = np.array([-d[1], d[0], 0.])
        for q in sides: s.wall(lambda u, v: (a + d * u + o * q * (thick / 2 - .15) + [0, 0, z0 + v], d, o * q), L, H, mat, hole=hole, top=top, **k)
        if fill:
            n = max(1, int(L / 1.5)); u = (np.arange(n) + .5) * L / n; h = [max(.3, min(H, top(x)) - .35) if top else H - .1 for x in u]; ok = [not (hole and hole(x, .5 * hh, .3, .2)) for x, hh in zip(u, h)]
            for x, hh, g in zip(u, h, ok):
                if g: s.block(a + d * x + [0, 0, z0 + hh / 2], (L / n + .02, thick - .55, hh), "StoneDark", math.degrees(math.atan2(d[1], d[0])), bevel=.02)
    def arc(s, c, r, z0, H, a0, a1, mat="Brick", out=1, **k):
        c = np.array([*c, 0.]); L = r * abs(a1 - a0); g = 1 if a1 > a0 else -1; bw = k.pop("bw", .95)
        def f(u, v): a = a0 + g * u / r; e = np.array([math.cos(a), math.sin(a), 0]); return c + e * r + [0, 0, z0 + v], np.array([-e[1], e[0], 0]), e * out
        s.wall(f, L, H, mat, bw=min(bw, r * .45), **k)
    def tube(s, P, r, mat, n=10, wear=.4, cap=False, uvk=1.):
        P = np.asarray(P, float); m = len(P); T = unit(np.gradient(P, axis=0)); r = np.broadcast_to(np.asarray(r, float), (m,)); a = unit(np.cross(T[0], [0, 0, 1] if abs(T[0][2]) < .9 else [1, 0, 0])); G = np.zeros((m, n + 1, 3)); th = np.linspace(0, 2 * PI, n + 1)
        for i in range(m): a = unit(a - T[i] * a.dot(T[i])); b = np.cross(T[i], a); G[i] = P[i] + r[i] * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b)
        if cap or s.caps: G = np.concatenate([np.repeat(P[:1, None], n + 1, 1), G, np.repeat(P[-1:, None], n + 1, 1)])
        s.grid(G, mat, wear, uvk)
    def grid(s, G, mat, wear=.3, uvk=1., flip=False, col=None):
        G = np.asarray(G, float); m, n = G.shape[:2]; i = np.arange(m * n).reshape(m, n); F = np.stack([i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()], 1); F = F[:, ::-1] if flip else F
        lu = np.concatenate([np.zeros((1, n)), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)]).mean(1, keepdims=True).repeat(n, 1); lv = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1)
        L = np.zeros((m, n)); 
        if m > 2: d = G[2:] + G[:-2] - 2 * G[1:-1]; du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); N = unit(np.cross(dv, du)) * (-1 if flip else 1); L[1:-1] = np.clip(-(d * N[1:-1]).sum(-1) / np.maximum(np.linalg.norm(d, axis=-1), 1e-6) * np.minimum(np.linalg.norm(d, axis=-1) * 6, 1), 0, 1)
        C = np.zeros((m * n, 4)); C[:, 0] = wear * (.25 + .75 * L.ravel()); C[:, 1] = 1
        if col is not None: C = col
        s.add(G, F, mat, C, np.stack([lu, lv], -1).reshape(-1, 2) * uvk)
    def lathe(s, prof, mat, c=(0, 0, 0), n=32, R=None, wear=.4, a0=0, a1=2 * PI, uvk=1.):
        p = np.asarray(prof, float); th = np.linspace(a0, a1, n + 1); G = np.stack([p[:, 0][:, None] * np.cos(th), p[:, 0][:, None] * np.sin(th), np.repeat(p[:, 1][:, None], n + 1, 1)], -1); s.grid((G @ np.asarray(R) if R is not None else G) + np.asarray(c), mat, wear, uvk)
    def ball(s, c, r, mat, n=20, wear=.3, R=None):
        v = np.linspace(0, PI, n // 2 + 2); s.lathe(np.stack([np.sin(v), -np.cos(v)], 1), mat, (0, 0, 0), n, None, wear) if False else None
        th = np.linspace(0, 2 * PI, n + 1); G = np.stack([np.sin(v)[:, None] * np.cos(th), np.sin(v)[:, None] * np.sin(th), np.repeat(-np.cos(v)[:, None], n + 1, 1)], -1) * np.asarray(r); s.grid((G @ np.asarray(R) if R is not None else G) + np.asarray(c), mat, wear)
    def rocks(s, c, spread, n, size, mat="Brick", up=.25):
        """Rubble pile."""
        a = s.r.uniform(0, 2 * PI, n); d = np.sqrt(s.r.random(n)); P = np.stack([np.cos(a) * d * spread, np.sin(a) * d * spread, (1 - d) * spread * up + .1], 1) + np.asarray(c); q = [rot(*s.r.uniform(-180, 180, 3)) for _ in range(n)]; s.blocks(P, s.r.uniform(.5, 1.2, (n, 3)) * size, q, mat, rough=.05)
    def rough(s, V, F, mat, colour=None): s.add(V, F, mat, colour)
    def fuse(s, build, mat, voxel=.1, smooth_it=2, noise=(.1, 1.), colour=None, ratio=1.):
        t = Env(int(s.r.integers(1e6))); t.caps = True; build(t); me = bpy.data.meshes.new("f"); me.from_pydata(np.concatenate(t.V).tolist(), [], [tuple(dict.fromkeys(q)) for q in np.concatenate(t.F).tolist() if len(set(q)) > 2]); ob = bpy.data.objects.new("f", me); bpy.context.collection.objects.link(ob); m = Model(None, ["root"])
        r = ob.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel
        if smooth_it: q = ob.modifiers.new("s", "SMOOTH"); q.iterations = smooth_it; q.factor = .5
        for i, (amp, sz, ty) in enumerate(((noise[0], noise[1], "RIDGED_MULTIFRACTAL"), (noise[0] * .4, noise[1] * .3, "FBM"))):
            tx = bpy.data.textures.new(f"n{i}", "MUSGRAVE"); tx.noise_scale = sz; tx.musgrave_type = ty; d = ob.modifiers.new(f"d{i}", "DISPLACE"); d.texture = tx; d.strength = amp; d.mid_level = .6 if i == 0 else 0
        if ratio < 1: d = ob.modifiers.new("dc", "DECIMATE"); d.ratio = ratio
        e = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); e.calc_loop_triangles(); n = len(e.vertices); V = np.empty(n * 3); e.vertices.foreach_get("co", V); V = V.reshape(-1, 3); N = np.empty(n * 3); e.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); T = np.empty(len(e.loop_triangles) * 3, int); e.loop_triangles.foreach_get("vertices", T); E = np.empty(len(e.edges) * 2, int); e.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); bpy.data.objects.remove(ob)
        L = np.zeros(n); k = np.zeros(n); d = V[E[:, 1]] - V[E[:, 0]]; np.add.at(L, E[:, 0], (d * N[E[:, 0]]).sum(1)); np.add.at(L, E[:, 1], -(d * N[E[:, 1]]).sum(1)); np.add.at(k, E.ravel(), 1); L = -L / np.maximum(k, 1) / voxel
        c = np.tile([0., 1, 0, 0], (n, 1)); c[:, 0] = np.clip(L * 3, 0, 1); c[:, 1] = 1 - np.clip(-L * 5, 0, .8)
        if colour: colour(V, N, c)
        s.add(V, T.reshape(-1, 3), mat, c)
    def build(s, name, sharp=40, ao=0.):
        V, F, M, C, U = np.concatenate(s.V), np.concatenate(s.F), np.concatenate(s.M), np.concatenate(s.C), np.concatenate(s.U); tri = F[:, 2] == F[:, 3]; cnt = np.where(tri, 3, 4); st = np.concatenate([[0], np.cumsum(cnt)[:-1]]); mask = np.ones_like(F, bool); mask[tri, 3] = False; li = F[mask]
        me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(len(li)); me.loops.foreach_set("vertex_index", li); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", st); me.polygons.foreach_set("material_index", M)
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ax = np.abs(n).argmax(1); lp = np.repeat(np.arange(len(F)), cnt); a = ax[lp]; P = V[li]; box = np.stack([np.where(a == 0, P[:, 1], P[:, 0]), np.where(a == 2, P[:, 1], P[:, 2])], 1); u = U[li]; u = np.where(np.isnan(u), box, u)
        me.uv_layers.new(name="UV").data.foreach_set("uv", u.ravel()); me.update(calc_edges=True)
        if ao:
            nrm = np.zeros_like(V); 
            for q in range(4): np.add.at(nrm, F[:, q], n)
            nrm = unit(nrm); bvh = BVHTree.FromPolygons([Vector(p) for p in V], F.tolist()); D = unit(np.random.default_rng(1).normal(size=(6, 3)))
            for i in range(len(V)):
                h = 0; o = Vector(V[i] + nrm[i] * .02)
                for d in D: g = bvh.ray_cast(o, Vector(d if d.dot(nrm[i]) > 0 else -d), ao); h += 0 if g[0] is None else 1 - g[3] / ao
                C[i, 1] *= 1 - min(1, h / 6 * 1.4) * .8
        ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); ca.data.foreach_set("color", C[li].ravel()); me.validate()
        for m in s.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp)); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); ob["tris"] = int((cnt - 2).sum()); return ob
def cable(a, b, sag, n=24): t = np.linspace(0, 1, n); P = np.outer(1 - t, a) + np.outer(t, b); P[:, 2] -= sag * 4 * t * (1 - t); return P
# --- Plants ---
def tree(e, H, r0, lean, spread, depth=4, twigs=None):
    """Bare tree. twigs, a list, receives the line, the radii and the order of every limb."""
    def limb(p, d, L, r, k):
        n = 11 if k == 0 else 8; P = [np.array(p, float)]; d = unit(np.array(d, float)); bends = e.r.normal(size=3) * (.10 if k == 0 else .22)
        for i in range(n - 1): d = unit(d + bends * .45 + e.r.normal(size=3) * (.07 if k == 0 else .15) + np.array([0, 0, .05 if k < 2 else -.03])); P.append(P[-1] + d * L / (n - 1))
        P = np.array(P); t = np.linspace(0, 1, n); R = r * (1 - t * (.84 if k < depth else .93)); 
        if k == 0: R = R * (1 + 1.3 * np.exp(-t * 14))
        fine = np.linspace(0, 1, n * 3); Pf = np.stack([np.interp(fine, t, P[:, a]) for a in range(3)], 1); Pf[1:-1] = (Pf[:-2] + Pf[1:-1] * 2 + Pf[2:]) / 4; Rf = np.interp(fine, t, R) * (1 + e.r.normal(size=len(fine)) * (.07 if k < 2 else .02))
        if twigs is not None: twigs.append((Pf, Rf, k))
        e.tube(Pf, Rf, "Bark", 14 if k == 0 else 9 if k < 3 else 5, wear=.15, cap=True, uvk=.6)
        if k >= depth: return
        m = e.r.integers(4, 7) if k == 0 else e.r.integers(3, 5)
        for j in range(m):
            u = e.r.uniform(.38 if k == 0 else .25, .97); q = np.array([np.interp(u, t, P[:, a]) for a in range(3)]); a = j * 2.4 + e.r.uniform(0, 1.2); s = np.array([np.cos(a), np.sin(a), e.r.uniform(.1, .8)]); dd = unit(d * .45 + s * spread); limb(q, dd, L * e.r.uniform(.38, .62) * (1.15 - .4 * u), np.interp(u, t, R) * .62, k + 1)
    limb((0, 0, -.5), (lean, 0, 1), H, r0, 0)
    for j in range(6): a = j * 1.05 + e.r.uniform(0, .4); d = np.array([np.cos(a), np.sin(a), 0]); L = e.r.uniform(1., 2.1) * r0 * 4; s = np.linspace(0, 1, 9); e.tube(np.outer(s, d * L) + np.stack([0 * s, .15 * np.sin(s * 5 + j), .28 - .75 * s ** 1.4], 1), r0 * .55 * (1 - s * .85), "Bark", 8, wear=.2, cap=True, uvk=.6)
# Patches: many tufts merged into one mesh so that few instances cover the ground.
def tufts(kind, variants, ratio):
    out = []
    for i in range(1, variants + 1):
        bpy.ops.object.select_all(action="DESELECT"); bpy.ops.import_scene.fbx(filepath=f"{EXP}SM_{kind}_{i}.fbx"); o = bpy.context.selected_objects[0]; bpy.context.view_layer.objects.active = o
        if ratio < 1: m = o.modifiers.new("d", "DECIMATE"); m.ratio = ratio; bpy.ops.object.modifier_apply(modifier="d")
        me = o.data; V = np.array([v.co for v in me.vertices]); F = np.array([p.vertices[:3] for p in me.polygons if len(p.vertices) == 3]); lp = np.array([p.loop_indices[:3] for p in me.polygons if len(p.vertices) == 3]); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); out.append((V, F, uv.reshape(-1, 2)[lp.ravel()])); mat = me.materials[0].name.split(".")[0]; bpy.data.objects.remove(o)
    return out, mat
def patch(name, src, mat, n, R, smin, smax, seed):
    r = np.random.default_rng(seed); VV, FF, UU, k = [], [], [], 0
    for _ in range(n):
        V, F, U = src[r.integers(len(src))]; a = r.uniform(0, 2 * PI); q = R * r.random() ** .6; b = r.uniform(0, 2 * PI); s = r.uniform(smin, smax) * (1.1 - .45 * q / R); c, d = np.cos(a), np.sin(a); VV.append(V @ np.array([[c, d, 0], [-d, c, 0], [0, 0, 1]]) * s * [1, 1, r.uniform(1., 1.6)] + [q * np.cos(b), q * np.sin(b), -.03]); FF.append(F + k); UU.append(U); k += len(V)
    V, F, U = map(np.concatenate, (VV, FF, UU)); me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.uv_layers.new(name="UV").data.foreach_set("uv", U.ravel()); C = np.ones((len(U), 4)); C[:, 2] = 0; me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color", C.ravel()); me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat)); me.shade_smooth()
    me.normals_split_custom_set_from_vertices(unit(np.array([v.normal for v in me.vertices]) * .4 + [0, 0, 1]).tolist()); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); export_static(o, f"{EXP}{name}.fbx"); print("@@", name, len(F), V.max(0).round(2), flush=True); return dict(folder="/Game/Meshes/Nature", nanite=True, collision="none")
