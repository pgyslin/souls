"""Pieces of armour and clothing for the playable characters, built with the forge. Left pieces are mirrored to the right."""
from forge import *
DEG = PI / 180; F_ = A(0, -1, 0); UP = A(0, 0, 1)
FINGERS = ("index", "middle", "ring", "pinky")
def pleats(u, v, folds, seed=1, start=.45, high=(.6, 1.25), sway=.3, closed=False, round_=.85):
    """Height of irregular folds, 0 in the valleys and about 1 on the crests; `start` is the share of folds born under the top."""
    rng = np.random.default_rng(seed); ed = np.concatenate([[0], np.cumsum(rng.uniform(.55, 1.45, folds))]); ed /= ed[-1]; hi = rng.uniform(*high, folds); st = np.where(rng.random(folds) < start, rng.uniform(.08, .45, folds), -.4); lean = rng.uniform(-1, 1, folds); uu = u + sway * .035 * np.sin(v * 2.6 + 1.2 + seed) * (1 if closed else np.sin(np.clip(u, 0, 1) * PI)); uu = uu % 1 if closed else np.clip(uu, 0, 1)
    k = np.clip(np.searchsorted(ed, uu, side="right") - 1, 0, folds - 1); x = np.clip((uu - ed[k]) / (ed[k + 1] - ed[k]), 0, 1); x = np.clip(x + .12 * lean[k] * np.sin(x * PI), 0, 1); return np.sin(x * PI) ** round_ * hi[k] * smooth(st[k], st[k] + .4, v)
def taut(P, c, k=.9):
    """Closed line pulled tight: the convex outline seen from above, a little softened."""
    Q = P[:-1] - c; n = len(Q); a = np.arctan2(Q[:, 1], Q[:, 0]); o = sorted(range(n), key=lambda i: (Q[i, 0], Q[i, 1])); cr = lambda i, j, l: (Q[j, 0] - Q[i, 0]) * (Q[l, 1] - Q[i, 1]) - (Q[j, 1] - Q[i, 1]) * (Q[l, 0] - Q[i, 0]); h = []
    for it in (o, o[::-1]):
        b = []
        for i in it:
            while len(b) > 1 and cr(b[-2], b[-1], i) <= 0: b.pop()
            b.append(i)
        h += b[:-1]
    E = np.array([Q[i, :2] for i in h]); D = np.stack([np.cos(a), np.sin(a)], 1); r = np.full(n, 9.)
    for p, q in zip(E, np.roll(E, -1, 0)): e = q - p; m = A(e[1], -e[0]); d = D @ m; r = np.where(d > 1e-9, np.minimum(r, (p @ m) / np.maximum(d, 1e-9)), r)
    r0 = np.hypot(Q[:, 0], Q[:, 1]); r = r0 + (np.maximum(r, r0) - r0) * k
    f = max(4, int((n / 40) ** 2 * 2))  # The corners of the hull round off over some ten degrees.
    for i in range(f + f // 3): r = (np.roll(r, 1) + r * 2 + np.roll(r, -1)) / 4; r = np.maximum(r, r0) if i < f else r
    R_ = P.copy(); R_[:-1, :2] = c[:2] + D * r[:, None]; R_[-1] = R_[0]; return R_
def snug(P, c, lift=.0045, n=5):
    """A belt pulled on cloth: it bridges the hollows between two folds, but follows the shape of the body."""
    q = taut(P, c); d = P[:-1, :2] - c[:2]; r0 = np.hypot(*d.T); d = d / r0[:, None]; r1 = np.hypot(*(q[:-1, :2] - c[:2]).T); m = r0.copy()
    for _ in range(3): m = np.maximum.reduce([m, np.roll(m, 1), np.roll(m, -1)])
    for _ in range(n): m = (np.roll(m, 1) + m * 2 + np.roll(m, -1)) / 4
    r = np.maximum(r0, np.minimum(r1, m + lift))
    for _ in range(4): r = np.maximum(r0, (np.roll(r, 1) + r * 2 + np.roll(r, -1)) / 4)
    R = P.copy(); R[:-1, :2] = c[:2] + d * r[:, None]; R[-1] = R[0]; return R
class Kit(Hero):
    def __init__(s, cls, quinn=False):
        clear(); super().__init__(Body(quinn=quinn), cls); b = s.b; j = b.j; s.col = [(b.sv, b.sf, .010)]; s.CW = {"spine_04": .55, "spine_05": .45}; out = (1, 0, 0)
        s.arm = limb(b, j["upperarm_l"], j["lowerarm_l"], F_, side=out); s.arm.R[:, 3] = np.interp(np.arange(9), [0, 2, 5, 8], [.062, .062, .054, .052]); s.fore = limb(b, j["lowerarm_l"], j["hand_l"], F_, side=out); s.thigh = limb(b, j["thigh_l"], j["calf_l"], F_, side=out); s.thigh.R[:3, 3] = .086; s.calf = limb(b, j["calf_l"], j["foot_l"], F_, side=out); s.calf.R[-1] = [.040, .040, .035, .032]
    def slot(s, m): return super().slot(m if "_" in m else f"{s.name}_{m}")
    # --- Weights ---
    def rigid(s, only=None):
        """The whole piece moves as one, following the skin it covers."""
        def f(V):
            q = V[np.linspace(0, len(V) - 1, min(40, len(V))).astype(int)]; w = s.b.weights(q, only).mean(0); w[w < .08] = 0; return np.repeat((w / w.sum())[None], len(V), 0)
        return f
    def soft(s, only=None, k=10): return lambda V: s.b.weights(V, only, k)
    def skirtw(s, sway=.55, top=.98, low=.45, hip="pelvis"):
        """Cloth hanging from the hips: the closer to the hem, the more it follows the legs."""
        def f(V):
            t = smooth(top, low, V[:, 2]) * sway; x = smooth(-.10, .10, V[:, 0]); k = smooth(.57, .40, V[:, 2]) * .85; W = np.zeros((len(V), len(s.gn))); g = s.gn.index; W[:, g(hip)] = 1 - t; W[:, g("thigh_l")] = t * x * (1 - k); W[:, g("thigh_r")] = t * (1 - x) * (1 - k); W[:, g("calf_l")] = t * x * k; W[:, g("calf_r")] = t * (1 - x) * k; return W
        return f
    def capew(s, top=1.46, hip=.95):
        """Cape: shoulders at the top, then back, hips and a little of the legs."""
        def f(V):
            z = V[:, 2]; W = np.zeros((len(V), len(s.gn))); g = s.gn.index; a = smooth(1.04, 1.22, z); c = smooth(1.10, hip - .15, z); b = np.clip(1 - a - c, 0, 1); x = smooth(-.12, .12, V[:, 0])
            k = smooth(.78, .35, z)  # The hem opens for the legs behind it.
            for n, q in s.CW.items(): W[:, g(n)] += a * q
            W[:, g("spine_02")] += b * .5; W[:, g("spine_01")] += b * .5; t = .30 + .18 * k; W[:, g("pelvis")] += c * (1 - t); W[:, g("thigh_l")] += c * t * x * (1 - .35 * k); W[:, g("thigh_r")] += c * t * (1 - x) * (1 - .35 * k); W[:, g("calf_l")] += c * t * x * .35 * k; W[:, g("calf_r")] += c * t * (1 - x) * .35 * k; return W
        return f
    # --- Under the armour ---
    def shoulderw(s, out=.45):
        """Cloth laid on the shoulders: it follows the trunk near the neck and the shoulder plates outside, without a jump."""
        def f(V):
            g = s.gn.index; W = np.zeros((len(V), len(s.gn))); x = np.abs(V[:, 0]); a = smooth(.055, .175, x); b = out * smooth(.14, .25, x); l = smooth(-.03, .03, V[:, 0]); h = smooth(1.28, 1.46, V[:, 2]); W[:, g("spine_05")] = (1 - a) * (.35 + .65 * h); W[:, g("spine_04")] = (1 - a) * .65 * (1 - h)
            for q, e in ((l, "_l"), (1 - l, "_r")): W[:, g("clavicle" + e)] = a * (1 - b) * q; W[:, g("upperarm" + e)] = a * b * q
            return W
        return f
    def fit_in(s, G, C, tree, gap=.005, far=.2):
        """Pulls a net inside what is already built around the line C, one centre per column."""
        D = G - C[None]; l = np.linalg.norm(D, axis=2); D = D / l[..., None]; P = np.zeros(l.shape)
        for i, j in np.ndindex(P.shape):
            h = tree.ray_cast(Vector(C[j]), Vector(D[i, j]), l[i, j] + gap)
            if h[0] is not None: P[i, j] = l[i, j] + gap - h[3]
        for _ in range(3): R = np.pad(P, 1, mode="edge"); P = np.maximum.reduce([R[1:-1, 1:-1], R[2:, 1:-1], R[:-2, 1:-1], R[1:-1, 2:], R[1:-1, :-2]])
        for _ in range(5): R = np.pad(P, 1, mode="edge"); P = (R[1:-1, 1:-1] * 2 + R[2:, 1:-1] + R[:-2, 1:-1] + R[1:-1, 2:] + R[1:-1, :-2]) / 6
        return G - D * np.minimum(P, l * .6)[..., None]
    def padded(s, mat="Leather2", v0=-.10, v1=.50, off=.0075, rolls=9, only=("upperarm_l", "clavicle_l")):
        """Sleeves under the shoulder plates, seen from behind between the lames: quilted, or of mail over dark cloth with a brass hem. Buckled straps hold the lames."""
        n0 = len(s.P); wa = s.soft(list(only), 12)
        if mat.startswith("Mail"):
            s.sheet(s.arm.patch(-PI, PI, v0, v1, off - .0050), "Leather2", wa, closed=True, edges="", roll=0, size=.010, back=None, dents=0, tag="arm"); s.sheet(s.arm.patch(-PI, PI, v0, v1, off), mat, wa, closed=True, edges="", roll=0, size=.0070, back=None, dents=0, tag="arm", weark=.2, relief=lambda u, v, e, G: .0045 * np.abs(np.sin((v * 4.5 + .22 * np.sin(u * 2 * PI + 1) + .5 * noise3(G, .06, 4)) * PI)) ** .8)
        else: s.sheet(s.arm.patch(-PI, PI, v0, v1, off), mat, wa, closed=True, edges="V", roll=0, hem=.006, size=.0046, back="lip", dents=0, sharp=60., tag="arm", relief=lambda u, v, e, G: .0050 * (np.abs(np.sin(u * 22 * PI)) ** .45 - .6) + .0022 * np.exp(-(((v * 5) % 1 - .5) / .05) ** 2) * -1 + .0012 * fbm(G, .03, 3))
        n1 = len(s.P); [s.strap(s.arm, v_, 122 * DEG, 292 * DEG, .019, off + (.0085 if mat.startswith("Mail") else .0040), None, 196 * DEG, w=wa, n=60) for v_ in (.15, .31)]; [p.update(tag="arm") for p in s.P[n1:]]
        s.mirror(n0); return s.sheet(s.arm.patch(-PI, PI, v0, v1, off), mat, s.soft(list(only), 12), closed=True, edges="V", roll=0, hem=.006, size=.0052, back="lip", dents=0, sharp=60., tag="arm", relief=lambda u, v, e, G: .0052 * (np.abs(np.sin((v * rolls + .10 * np.sin(u * 2 * PI)) * PI)) ** .55 - .5) + .0014 * fbm(G, .03, 3)); s.mirror(n0)
    def ties(s, tree=None, vs=(.17, .33), width=.019, lift=.0030):
        """Buckled straps behind the arm, laid on the sleeve, that hold the lames of the shoulder."""
        n0 = len(s.P); tree = tree or s.bvh([p for p in s.P if p["tag"] == "sleeve" and p["V"][:, 0].min() > 0]); wa = s.soft(["upperarm_l", "clavicle_l"], 12)
        for v_ in vs:
            th = np.linspace(122, 286, 60) * DEG; C = s.arm.at([v_])[0][0]; P = np.array([s.arm([t], [v_], .09)[0, 0] for t in th]); D = unit(C - P); H = [tree.ray_cast(Vector(p), Vector(d), .12) for p, d in zip(P, D)]; L = np.array([np.linalg.norm(A(*h[0]) - C) if h[0] is not None else np.nan for h in H]); ok = ~np.isnan(L)
            if ok.sum() < 20: continue
            L = np.interp(np.arange(60), np.nonzero(ok)[0], L[ok]); L = np.convolve(np.pad(np.maximum(L, np.convolve(np.pad(L, 5, mode="edge"), np.ones(11) / 11, "valid")), 4, mode="edge"), np.ones(9) / 9, "valid"); Q = C - D * (L + lift)[:, None]; s.band(Q, -D, width, .0028, "Leather", wa, stitch="Thread"); i = 27; s.stamp(PROP("buckle"), Q[i] - D[i] * .0028, -D[i], "Rivet", wa, scale=width * 1.02, X=Q[i + 1] - Q[i - 1]); s.tongue(Q, -D, i, width, .0028, wa, .048, 1, "Leather", "Rivet", 2)
        [p.update(tag="arm") for p in s.P[n0:]]; s.mirror(n0)
    def scabbard(s, p, d, ln, n=(1, 0, 0), width=.064, thick=.021, mat="Leather", w="pelvis"):
        """Empty scabbard: wood covered with leather, chased mouth, ring and chape."""
        p, d = A(*p), unit(A(*d)); n = unit(A(*n) - d * d.dot(A(*n))); x = np.cross(d, n); pw = lambda c: np.sign(c) * np.abs(c) ** .82
        S = lambda o, a, b: (lambda u, v: (lambda th, t: p + d * (ln * t)[..., None] + x * (pw(np.cos(th)) * (width / 2 * (1 - .40 * t ** 1.6) + o))[..., None] + n * (pw(np.sin(th)) * (thick / 2 * (1 - .28 * t) + o))[..., None])(*np.broadcast_arrays(np.asarray(u)[:, None] * 2 * PI, lerp(a, b, np.asarray(v)[None])))); c = lambda t: p + d * ln * t
        s.sheet(S(0, .0, 1.), mat, w, closed=True, edges="", roll=0, size=.0062, back=None, out=c(.5), dents=.0004, relief=lambda u, v, e, G: .0012 * np.exp(-(np.abs(u - .75) / .012) ** 2) + .0007 * fbm(G, .03, 4) + .0011 * np.exp(-((((v * 9) % 1) - .5) / .06) ** 2) * (v > .40) * (v < .82)); s.sheet(S(-.004, .0, .02), "Black", w, closed=True, edges="", roll=0, back="full", thick=.002, size=.006, out=c(.01))
        for a, b in ((0., .085), (.300, .345), (.880, 1.004)): s.sheet(S(.0022, a, b), "Trim", w, closed=True, edges="vV", band=min(.040, (b - a) * ln * .49), trim="Trim", roll=.0020, size=.0042, back="lip", out=c((a + b) / 2), dents=.0002)
        s.turned([(.0004, .022), (.0060, .018), (.0085, .010), (.0060, .004), (.0170, -.002), (.0004, -.004)], "Trim", c(1.004), d, w, .002, sq=.62, X=x); return lambda t, o=.0: c(t) + n * (thick / 2 + o)
    def undersuit(s, regions, inflate=.003, wrinkle=.0025, seed=1):
        """Tight clothing over the skin. regions(V) gives a slot name index per vertex, from a list."""
        names, fn = regions; b = s.b; V, F = b.sv.copy(), np.array(b.sf, dtype=object); me = bpy.data.meshes.new("u"); me.from_pydata([tuple(v) for v in V], [], b.sf); ob = bpy.data.objects.new("u", me); bpy.context.collection.objects.link(ob); subdiv(ob, 1); dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); n = np.empty(len(m2.vertices) * 3, np.float32); m2.vertices.foreach_get("normal", n); n = n.reshape(-1, 3); V, L, T, U, _ = arrays(m2, True); bpy.data.objects.remove(ob)
        hand = np.abs(V[:, 0]) > .44; V = V + n * (inflate + wrinkle * fbm(V * [1, 1, 2.2], .05, seed) * ~hand)[:, None]; r = fn(V); fr = r[L[np.concatenate([[0], np.cumsum(T)[:-1]])]]; keep = fr >= 0; lk = np.repeat(keep, T); M = np.array([s.slot(m) for m in names])[np.maximum(fr[keep], 0)]; U = s.limb_uv(V, L, T); s.add(V, L[lk], T[keep], U[lk], M, None, weark=.3, tag="under")
    def limb_uv(s, V, L, T):
        """Texture coordinates in metres: along the arms, the legs and the trunk, around them for the other axis."""
        j = s.b.j; ax = np.abs(V[:, 0]); st = np.concatenate([[0], np.cumsum(T)[:-1]]); c = np.add.reduceat(V[L], st) / T[:, None]; U = np.zeros((len(V), 3, 2)); W = V * [1, 1, 1]; W[:, 0] = ax
        for k, (a, b, r) in enumerate((((0, -.01, 1.8), (0, -.01, .9), .15), (j["upperarm_l"], j["hand_l"], .055), (j["thigh_l"], j["foot_l"], .075))):
            a, b = A(*a), A(*b); t = unit(b - a); f = unit(A(0, 1, 0) - t * t[1]); g = np.cross(t, f); q = (V if k == 0 else W) - a; U[:, k] = np.stack([np.arctan2(q @ g, q @ f) * r, q @ t], 1)
        cx = np.abs(c[:, 0]); reg = np.where((cx > .19) & (c[:, 2] > .8), 1, np.where(c[:, 2] < .92, 2, 0)); lr = np.repeat(reg, T); out = U[L, lr]; R = np.array([.15, .055, .075])[reg] * 2 * PI; m0 = np.minimum.reduceat(out[:, 0], st); wrap = np.repeat(m0, T); big = out[:, 0] - wrap > np.repeat(R, T) / 2; out[:, 0] -= big * np.repeat(R, T); return out
    def gloves(s, mat="Leather2", cuff=.05, voxel=.0022, inflate=.0007, seam=True):
        """Fitted gloves cut from the hands of the body."""
        b = s.b; h = b.j["hand_l"]; ax = unit(b.j["lowerarm_l"] - h); src = np.array([i for i in range(len(b.co))]); 
        bpy.ops.import_scene.fbx(filepath=f"{ROOT}/ArtSource/Reference/SKM_Manny.fbx"); obs = list(bpy.context.selected_objects); o = next(x for x in obs if x.type == "MESH"); me = o.data; me.transform(o.matrix_world); me.name = "g"; ob = bpy.data.objects.new("glove", me.copy()); [bpy.data.objects.remove(x) for x in obs]; bpy.context.collection.objects.link(ob); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x < .3 or (np.array(v.co) - h).dot(ax) > cuff + .06], context="VERTS"); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.0004); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); print("@@ glove source", len(bm.verts), len(bm.faces), sum(e.is_boundary for e in bm.edges)); bm.to_mesh(ob.data); bm.free(); ob.vertex_groups.clear()
        r = ob.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel; q = ob.modifiers.new("s", "SMOOTH"); q.iterations = 7; q.factor = .5; m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); n = np.empty(len(m2.vertices) * 3, np.float32); m2.vertices.foreach_get("normal", n); n = n.reshape(-1, 3); V, L, T, U, _ = arrays(m2, True)
        d = (V - h) @ ax; V = V + n * (inflate + .0007 * fbm(V, .012, 4) - .0010 * np.maximum(0, noise3(V * [1, 1, 3], .010, 7)) ** 2 + .0035 * smooth(cuff - .012, cuff - .004, d))[:, None]; fd = d[L].reshape(-1, T[0]).max(1) if (T == T[0]).all() else np.array([d[q].max() for q in np.split(L, np.cumsum(T)[:-1])]); keep = fd < cuff; lk = np.repeat(keep, T); a = len(s.P); dors = A(1, 0, 0); jt = b.j; rid = np.zeros(len(V))
        for f in FINGERS + ("thumb",):  # Creases over the joints, deeper inside the hand.
            q = [jt[f"{f}_0{i}_l"] for i in (1, 2, 3)]; r = dict(index=.0100, middle=.0104, ring=.0100, pinky=.0088, thumb=.0114)[f]
            for i in (1, 2): t = unit(q[i] - q[i - 1]); x = (V - q[i]) @ t; far_ = np.linalg.norm(V - q[i] - x[:, None] * t, axis=1); rid += np.exp(-(x / .0062) ** 2) * (far_ < r * 1.7) * (.00050 * np.cos(x * 2 * PI / .0040) - .00025)
            if f != "thumb": x = np.linalg.norm(V - q[0] - dors * .008, axis=1); rid += .0014 * np.exp(-(x / .0085) ** 2)
        kn = [jt[f"{f}_01_l"] for f in FINGERS]; rows = [(lerp(kn[i], kn[i + 1], .5), lerp(h, kn[i] * .5 + kn[i + 1] * .5, .22) + (jt["index_01_l"] - jt["pinky_01_l"]) * .04 * (1 - i)) for i in range(3)]
        for p0, p1 in rows: t = p1 - p0; l = np.linalg.norm(t); t = t / l; x = np.clip((V - p0) @ t, 0, l); y = (V - p0 - x[:, None] * t); y = y - (y @ dors)[:, None] * dors; rid += .0011 * np.exp(-(np.linalg.norm(y, axis=1) / .0013) ** 2) * (n @ dors > .35) * smooth(0, .006, x) * smooth(l, l - .012, x)
        V = V + n * rid[:, None]; s.add(V, L[lk], T[keep], U[lk], mat, None, weark=.7, tag="glove"); g_ = s.P[-1]; g_["W"] = s.spread(g_, g_["W"], 9).astype(np.float32); g_["W"] /= g_["W"].sum(1, keepdims=True)
        if seam:  # Three rows of stitches on the back of the hand, one seam along its edge.
            tr = s.bvh([g_]); hw = s.rigid(["hand_l"])
            for p0, p1 in rows:
                for e in (-1, 1):
                    o_ = unit(np.cross(p1 - p0, dors)) * .0024 * e; hits = [tr.ray_cast(Vector(lerp(p0, p1, z) + o_ + dors * .05), Vector(-dors), .08) for z in np.linspace(.06, .96, 15)]; hits = [q for q in hits if q[0] is not None]
                    if len(hits) > 3: P = np.array([q[0] for q in hits]); s.stamp(PROP("stitch"), P + dors * .0002, np.array([q[1] for q in hits]), "Thread", hw, X=np.gradient(P, axis=0), scale=.95, sharp=80.); s.P[-1]["tag"] = "glove2"
        s.mirror(a)
    # --- Plates ---
    def plate(s, S, only=None, mat="Metal", trim="Trim", band=.010, w=None, **k): return s.sheet(S, mat, s.rigid(only) if w is None else w, band=band, trim=trim, **k)
    def lames(s, L, vs, a0, a1, only=None, over=.35, off=0., step=.0022, last_band=.010, band=0., mat="Metal", w=None, rivet=True, size=.007, closed=False, **k):
        """Overlapping strips along a loft; vs are the joints between strips."""
        n = len(vs) - 1; h = (vs[-1] - vs[0]) / n
        for i in range(n):
            o = off + (i % 1000) * step; S = L.patch(a0, a1, vs[i] - (over * h if i else 0), vs[i + 1], o); s.plate(S, only, mat, w=w[i] if isinstance(w, list) else w, band=last_band if i == n - 1 else band, size=size, closed=closed, **k)
            if rivet and i < n - 1:
                for u in (.06, .94) if not closed else (.25, .75): P, N = s.pick([u], [.86]); s.stamp(PROP("rivet"), P, N, "Rivet", s.P[-1]["W"][:1].repeat(1, 0), scale=.0034)
    def strap(s, L, v, a0, a1, width=.018, off=.004, only=None, buckle=None, mat="Leather", metal="Rivet", n=50, thick=.0028, tail=.0, w=None, tilt=0.):
        """Strap around a loft between two angles, with a buckle at the given angle."""
        th = np.linspace(a0, a1, n); vv = v + tilt * np.sin(th); P = np.array([L([t], [x], off)[0, 0] for t, x in zip(th, vv)]); Q = np.array([L([t], [x], off + .01)[0, 0] for t, x in zip(th, vv)]); N = unit(Q - P); w = w or s.rigid(only); s.band(P, N, width, thick, mat, w, stitch="Thread")
        if buckle is not None: i = int(np.clip((buckle - a0) / (a1 - a0) * (n - 1), 1, n - 2)); s.stamp(PROP("buckle"), P[i] + N[i] * thick, N[i], metal, w, scale=width * 1.02, X=P[i + 1] - P[i - 1]); s.tongue(P, N, i, width, thick, w, min(width * 2.6, .06), 1, mat, metal, 2)
    def roundel(s, c, n, r, only, mat="Metal", trim="Trim", flutes=12, boss=True, w=None, dome=.35):
        """Fluted disc with a chased rim."""
        f = frame(n); c = A(*c)
        def S(u, v): a = np.asarray(u)[:, None] * 2 * PI; q = np.asarray(v)[None] * r + .0004; h = dome * r * (1 - (q / r) ** 2) + .10 * r * np.exp(-((q / r) / .22) ** 2); return c + (np.cos(a) * q)[..., None] * f[0] + (np.sin(a) * q)[..., None] * f[1] + (h + 0 * a)[..., None] * f[2]
        w = w or s.rigid(only); s.sheet(S, mat, w, closed=True, edges="V", band=min(.012, r * .3), trim=trim, size=.0022, out=c - f[2] * .05, back="lip", relief=lambda u, v, e, G: .0016 * (np.abs(np.cos(u * PI * flutes)) ** 6 - .3) * smooth(.12, .4, v) * smooth(1, .85, v))
        if boss: s.stamp(PROP("stud"), c + f[2] * (dome * r + .10 * r), f[2], "Rivet", w, scale=r * .13)
    def torso_loft(s, off=0., waist=1.0, chest=1.0):
        z = A(1.020, 1.050, 1.080, 1.150, 1.250, 1.320, 1.380, 1.440, 1.490, 1.525); C = np.stack([z * 0, np.full(10, -.010), z], 1)
        R = np.stack([A(.166, .156, .152, .176, .196, .197, .184, .152, .116, .095) * chest, A(.116, .106, .102, .108, .130, .154, .164, .158, .140, .115), A(.180, .168, .163, .172, .188, .200, .206, .200, .165, .110) * waist, A(.180, .168, .163, .172, .188, .200, .206, .200, .165, .110) * waist], 1); return Loft(C, F_, R + off, sq=.86, side=(1, 0, 0))
    def zv(s, L, z): return float(np.interp(z, L.C[:, 2], L.t))
    def cuirass(s, L, flutes=True, scar_at=None, plackart=True, shoulder=True, keel=.012, neck=1.462, low=1.055, mat="Metal", trim="Trim", band=.012, back=True):
        """Breastplate with a keel, a cusped lower plate and radiating flutes; back plate; straps on the sides."""
        v = lambda z: s.zv(L, z); L.k = np.interp(L.C[:, 2], [1.02, 1.15, 1.30, 1.44, 1.5], [keel * .5, keel, keel * 1.1, keel * .4, 0]); L.kw = .10; w = s.CW
        # Half width in degrees: full at the waist, cut for the arms, narrow at the neck.
        ang = lambda z: np.interp(z, [1.0, 1.24, 1.30, 1.36, 1.41, 1.45, 1.50], [94, 93, 82, 64, 51, 46, 44]) * DEG; zz = np.linspace(0, 1, 60)
        def bound(sign, z0, z1): return lambda t: sign * ang(z0 + (z1 - z0) * np.asarray(t))
        top = lambda u: v(neck) - .055 * np.exp(-(np.abs(np.asarray(u) - .5) / .29) ** 2.4)
        def fan(amp, n, z0): return lambda u, vv, e, G: amp * (.62 - np.sqrt(np.sin(np.arctan2(G[..., 0], G[..., 2] - .86) * n) ** 2 + .020)) * smooth(z0, z0 + .03, G[..., 2]) * smooth(1.406, 1.394, G[..., 2] + .10 * (np.abs(u - .5) * 2) ** 2) * smooth(.03, .09, np.abs(u - .5)) * smooth(0, .06, .5 - np.abs(u - .5))
        def follow(G, uu):
            """Slides the points along each row so that the columns run along the flutes."""
            nu, nv = G.shape[:2]; j0 = int(np.abs(G[nu // 2, :, 2] - 1.30).argmin()); ph = np.arctan2(G[:, j0, 0], G[:, j0, 2] - .86); t = np.arange(nu) / (nu - 1.); k = smooth(.46, .34, np.abs(t - .5)); H, y = G.copy(), uu.copy()
            for j in range(nv):
                x = np.maximum.accumulate(G[:, j, 0] + np.arange(nu) * 1e-9); q = np.interp(np.tan(ph) * (np.interp(t, t, G[:, j, 2]) - .86), x, t); q = t + (q - t) * k; H[:, j] = CubicSpline(t, G[:, j])(q); y[:, j] = np.interp(q, t, uu[:, j])
            return H, y
        Sc = curve(np.array(scar_at, float), 60)[:, [0, 2]] if scar_at is not None else None; calm = lambda r: (lambda u, vv, e, G: r(u, vv, e, G) * (1 - .92 * np.exp(-(np.min(np.linalg.norm(G[..., None, [0, 2]] - Sc, axis=-1), -1) / .015) ** 4)))
        front_relief = lambda r: groove([scar_at], .0018, .0066, calm(r)) if scar_at is not None else r
        s.sheet(L.patch(bound(-1, 1.08, neck), bound(1, 1.08, neck), v(1.08), top, .010), mat, w, band=band, trim=trim, roll=.0032, size=.0022, relief=front_relief(fan(.0062, 62, 1.16)) if flutes else None, dents=.0002, thick=.0022, warp=follow if flutes else None, tag="cuirass"); ((s.gash(scar_at, .0042, mat, w, lip=.0006, deep=.0052, jag=.28, taper=.35, seed=4, core="Black"), s.suture(scar_at, w=w)) if scar_at is not None else None); s.rivets("v", .020, .05, .0034, "Rivet", w, .2, .8) if not plackart else None
        if plackart:
            cusp = lambda u: v(1.175) + .165 * np.exp(-(np.abs(np.asarray(u) - .5) / .085) ** 1.15) + .030 * np.exp(-((np.abs(np.asarray(u) - .5) - .27) / .05) ** 2)
            s.sheet(L.patch(-85 * DEG, 85 * DEG, v(low), cusp, .0145), mat, w, band=band, trim=trim, roll=.0026, size=.0026, thick=.0022, relief=(lambda u, vv, e, G: .0052 * (.62 - np.sqrt(np.sin((u - .5) * PI * 13) ** 2 + .10)) * smooth(.95, .45, vv) * smooth(.16, .34, vv)) if flutes else None); s.rivets("V", .019, .055, .0034, "Rivet", w); P, N = s.pick([.5], [.90]); s.stamp(PROP("stud"), P, N, "Rivet", w, scale=.006)
        if back:
            s.sheet(L.patch(lambda t: PI - bound(1, 1.05, 1.475)(t) * 1.02, lambda t: PI + bound(1, 1.05, 1.475)(t) * 1.02, v(1.05), lambda u: v(1.478) - .02 * np.exp(-((np.asarray(u) - .5) / .3) ** 4), .008), mat, w, band=band, trim=trim, roll=.0028, size=.0030, thick=.002, relief=(lambda u, vv, e, G: .0042 * (np.exp(-(np.abs(np.sin((u - .5) * PI * 9)) / .20) ** 2) - .25) * smooth(.42, .30, vv) * smooth(.03, .06, np.abs(u - .5)) + .0062 * np.exp(-(np.abs(u - .5) / .017) ** 1.4) * smooth(.98, .80, vv) + .0050 * (.60 - np.sqrt(np.sin(np.arctan2(G[..., 0], G[..., 2] - 1.02) * 17) ** 2 + .02)) * smooth(1.262, 1.285, G[..., 2]) * smooth(1.425, 1.410, G[..., 2] + .06 * (np.abs(u - .5) * 2) ** 2) * smooth(.05, .09, np.abs(u - .5)) + .0042 * np.exp(-((G[..., 2] - 1.252) / .0085) ** 2) * smooth(.03, .06, np.abs(u - .5))) if flutes else None)
            for z in (1.11, 1.19): s.strap(L, v(z), 72 * DEG, 108 * DEG, .022, .0165, w=w, buckle=92 * DEG); s.strap(L, v(z), -108 * DEG, -72 * DEG, .022, .0165, w=w, buckle=-92 * DEG)
            for e in (-1, 1) if shoulder else (): # Shoulder straps, from the back plate over the shoulder.
                P = curve([(e * .128, .118, 1.462), (e * .122, .060, 1.508), (e * .118, -.010, 1.516), (e * .114, -.080, 1.478), (e * .108, -.128, 1.430)], 40); q = unit(P - [e * .10, 0, 1.36]); s.band(P, q, .028, .003, "Leather", w, stitch="Thread"); s.stamp(PROP("buckle"), P[31] + q[31] * .003, q[31], "Rivet", w, scale=.028, X=P[32] - P[30])
        g = L(np.linspace(0, 2 * PI, 33)[:-1], np.linspace(0, .97, 14), .014); s.col.append((g.reshape(-1, 3), net_faces(32, 14, True).tolist(), .006))
    def fauld(s, zs=(1.062, 1.018, .974, .930), flare=.018, r0=.0, mat="Metal", scallop=.0, band=0., last=.011, a=PI, sq=.9):
        """Hoops around the hips, each hanging from the one above."""
        z = np.linspace(zs[0] + .012, zs[-1], 8); t = np.linspace(0, 1, 8); C = np.stack([z * 0, np.full(8, -.012), z], 1); f = flare * t; R = np.stack([.160 + f + .008 * t, .114 + f + .022 * t, .172 + f + .022 * t, .172 + f + .022 * t], 1) + r0; s.fl = L = Loft(C, F_, R, sq=sq, side=(1, 0, 0)); vz = lambda q: float(np.interp(-q, -z, t))
        n = len(zs) - 1
        for i in range(n):
            k = i / max(n - 1, 1); w = {"spine_01": .55 * (1 - k), "pelvis": .45 + .55 * k}; lo = (lambda u, i=i: vz(zs[i + 1]) - scallop * np.abs(np.sin(np.asarray(u) * PI * 8)) * .5) if scallop else vz(zs[i + 1]); s.sheet(L.patch(-a, a, vz(zs[i] + .012), lo, .003 + .0026 * i), mat, w, closed=a == PI, edges="vV" if a == PI else "uUvV", band=last if i == n - 1 else band, trim="Trim", roll=.0024, size=.008, back="lip"); u = np.linspace(0, 1, 9)[:-1] + 1 / 16; P, N = s.pick(u, u * 0 + .72); s.stamp(PROP("rivet"), P, N, "Rivet", w, scale=.0036)
        g = L(np.linspace(0, 2 * PI, 33)[:-1], np.linspace(0, 1, 6), .010); s.col.append((g.reshape(-1, 3), net_faces(32, 6, True).tolist(), .006))
    def tasset(s, z0=.945, z1=.690, a0=-52, a1=74, off=.038, mat="Metal", flutes=5, point=.055, band=.012, hinge=True):
        """Thigh plate hung from the fauld by two straps; left side, then mirrored."""
        L = s.thigh; n0 = len(s.P); vz = lambda z: (L.C[0, 2] - z) / (L.C[0, 2] - L.C[-1, 2]); w = {"pelvis": .35, "thigh_l": .65}
        low = lambda u: vz(z1) - point * (np.abs(np.asarray(u) - .5) * 2) ** 1.6; S = L.patch(lambda t: (a0 + 8 * np.asarray(t) ** 2) * DEG, lambda t: (a1 - 10 * np.asarray(t) ** 2) * DEG, vz(z0), low, off)
        s.sheet(S, mat, w, band=band, trim="Trim", roll=.0030, size=.0055, thick=.0022, back="full", relief=lambda u, v, e, G: .0024 * (np.exp(-(np.abs(np.sin((u - .5) * PI * flutes)) / .16) ** 2) - .25) * smooth(.02, .3, v) if flutes else 0 * u); s.rivets("v", .020, .04, .0034, "Rivet", w, .05, .95); s.rivets("V", .020, .05, .003, "Rivet", w, .08, .92)
        if hinge:
            for u in (.25, .75): P, N = s.pick([u, u], [.10, .02]); p = curve([P[1] + UP * .035 - N[1] * .012, P[1] + UP * .010 - N[1] * .002, P[0] + N[0] * .001, P[0] - UP * .022 + N[0] * .001], 16); s.band(p, np.repeat(N[:1], 16, 0), .024, .003, "Leather", w, stitch="Thread"); s.stamp(PROP("buckle"), p[9] + N[0] * .0032, N[0], "Rivet", w, scale=.024, X=(0, 0, 1))
        s.mirror(n0); g = S(np.linspace(0, 1, 12), np.linspace(0, 1, 12)).reshape(-1, 3); Q = net_faces(12, 12).tolist(); s.col += [(g, Q, .008), (g * [-1, 1, 1], Q, .008)]
    def legs(s, mat="Metal", trim="Trim", cuisse=True, flutes=True, wing=.041, band=.010, straps=True, boss=False):
        """Cuisse, poleyn with its lames and fan, closed greave."""
        n0 = len(s.P); T, K = s.thigh, s.calf; ridge = lambda n, a: (lambda u, v, e, G: a * (np.exp(-(np.abs(np.sin((u - .5) * PI * n)) / .18) ** 2) - .25) * smooth(0, .12, v) * smooth(1, .88, v)) if flutes else None
        if cuisse:
            s.plate(T.patch(-100 * DEG, 112 * DEG, lambda u: .19 - .05 * np.sin(np.asarray(u) * PI), .80, .011), ["thigh_l"], mat, trim, band, edges="uUv", relief=ridge(5, .0022), size=.006, roll=.0028); s.rivets("v", .018, .045, .0032, "Rivet", s.rigid(["thigh_l"]))
            if straps: [s.strap(T, v, 104 * DEG, 268 * DEG, .020, .008, ["thigh_l"], 236 * DEG) for v in (.40, .64)]
        # Knee: the loft runs across the joint.
        k = s.b.j["calf_l"]; up, dn = unit(T.C[0] - T.C[-1]), unit(K.C[-1] - K.C[0]); C = np.stack([k + up * .105, k + up * .060, k + up * .02, k + dn * .02, k + dn * .060, k + dn * .105]) + A(0, -.004, 0); R = A([.078, .060, .062, .064], [.082, .060, .063, .063], [.088, .058, .064, .062], [.088, .058, .062, .061], [.074, .066, .060, .057], [.064, .074, .058, .054]); L = Loft(C, F_, R.reshape(6, 4) * getattr(s, "stout", 1.), sq=.92, keel=.004, kw=.12, side=(1, 0, 0)); kn = {"thigh_l": .5, "calf_l": .5}
        for v0, v1, o, w in ((.02, .24, .010, {"thigh_l": .85, "calf_l": .15}), (.14, .36, .0125, {"thigh_l": .68, "calf_l": .32}), (.64, .86, .0125, {"thigh_l": .32, "calf_l": .68}), (.76, .99, .010, {"thigh_l": .12, "calf_l": .88})): s.sheet(L.patch(-88 * DEG, 88 * DEG, v0, v1, o, .14), mat, w, roll=.0022, size=.0065, thick=.002, tuck=.0035 if v0 in (.14,) else 0.); P, N = s.pick([.05, .95], [.5, .5]); s.stamp(PROP("rivet"), P, N, "Rivet", w, scale=.0038)
        def cop(u, v): G = L.patch(lambda t: -88 * DEG * (.82 + .18 * np.sin(np.asarray(t) * PI)), lambda t: 88 * DEG * (.82 + .18 * np.sin(np.asarray(t) * PI)), .27, .73, .015)(u, v); q = np.exp(-(((np.asarray(u)[:, None] - .5) / .30) ** 2 + ((np.asarray(v)[None] - .5) / .34) ** 2)); return G + F_ * (q * .016)[..., None]
        s.sheet(cop, mat, kn, band=.009, trim=trim, roll=.0026, size=.0045, thick=.002, relief=(lambda u, v, e, G: .0018 * (np.exp(-(np.abs(np.sin((u - .5) * PI * 7)) / .2) ** 2) - .25) * smooth(.42, .2, np.abs(v - .5) + np.abs(u - .5) * .4)) if flutes else None); P, N = s.pick([.06, .94], [.5, .5]); s.stamp(PROP("stud"), P, N, "Rivet", kn, scale=.0055)
        if straps: s.strap(L, .50, 96 * DEG, 264 * DEG, .020, .004, None, 226 * DEG, w=kn)
        if wing:  # Fan on the outside of the knee.
            c = k + A(.079, -.016, 0); f = frame(A(.93, -.36, 0), (0, -1, 0))
            def fan(u, v): a = np.asarray(u)[:, None] * 2 * PI; q = np.asarray(v)[None]; r = wing * (1 + .22 * np.cos(a) ** 2 - .12 * np.exp(-((np.abs(np.angle(np.exp(1j * (a - PI)))) / .5) ** 2))); return c + (np.cos(a) * r * q * 1.0)[..., None] * f[0] + (np.sin(a) * r * q * 1.12)[..., None] * f[1] + (.010 * (1 - q ** 2) + .006 * q ** 3 * np.cos(a) ** 2)[..., None] * f[2]
            s.sheet(fan, mat, kn, closed=True, edges="V", band=.008, trim=trim, roll=.0022, size=.0024, out=c - f[2] * .1, thick=.0018, back="full", relief=lambda u, v, e, G: .0022 * (np.abs(np.cos(u * PI * 14)) ** 5 - .3) * smooth(.22, .45, v) * smooth(1, .86, v), sharp=60.); s.stamp(PROP("stud"), c + f[2] * .0105, f[2], "Rivet", kn, scale=.0095)
        # Greave: two shells closed by hinges outside and straps inside, a padded roll over their top edge.
        cw = s.rigid(["calf_l"]); s.sheet(K.patch(-PI, PI, .095, .245, .0050), "Leather2", {"calf_l": .85, "thigh_l": .15}, closed=True, edges="", roll=0, size=.0060, back="lip", dents=0, sharp=60., relief=lambda u, v, e, G: .0095 * np.sin(np.clip(v, 0, 1) * PI) ** .6 * (.80 + .20 * np.abs(np.sin(u * PI * 16)) ** .6)); s.sheet(K.patch(-92 * DEG, 92 * DEG, .17, .885, .009), mat, cw, band=band, trim=trim, roll=.0024, size=.0055, thick=.002, relief=lambda u, v, e, G: .0085 * np.exp(-((np.abs(u - .5) + .010) / .052) ** 1.25) * smooth(0, .10, v) * smooth(1, .85, v) + (.0020 * (np.exp(-((np.abs(u - .5) - .085) / .011) ** 2) + np.exp(-((np.abs(u - .5) - .125) / .011) ** 2)) * smooth(.02, .06, v) * smooth(.62, .56, v) if flutes else 0) - .0016 * np.exp(-((np.abs(u - .5) - .17) / .03) ** 2) * smooth(0, .15, v) * smooth(1, .8, v)); K2 = K.patch(88 * DEG, 272 * DEG, .19, .885, .0072); s.sheet(K2, mat, cw, band=0, roll=.002, size=.007, thick=.002, relief=lambda u, v, e, G: .012 * np.exp(-((v - .26) / .20) ** 2) * np.sin(np.clip(u, 0, 1) * PI) ** .8 - .0018 * np.exp(-((u - .5) / .02) ** 2) * smooth(0, .1, v))
        if boss:  # Sun or shield riveted at the top of the greave, and a chased band above the ankle.
            c, q = K([0.], [.300], .0150)[0, 0], K([0.], [.300], .03)[0, 0]; s.roundel(c + unit(q - c) * .004, unit(q - c), .0285, None, trim, trim, 12, w=cw, dome=.32); s.sheet(K.patch(-90 * DEG, 90 * DEG, .765, .815, .0112), trim, cw, edges="vV", band=.012, trim=trim, roll=.0018, size=.0050, thick=.0018); P, N = s.pick([.06, .30, .70, .94], [.5] * 4); s.stamp(PROP("rivet"), P, N, "Rivet", cw, scale=.0032)
        for v in (.34, .74): p = K([92 * DEG], [v], .0125)[0, 0]; s.stamp(PROP("hinge"), p, (1, .05, 0), "Rivet", cw, scale=.0085, X=(0, 1, 0)); s.strap(K, v, -118 * DEG, -74 * DEG, .016, .0112, ["calf_l"], -96 * DEG)
        for i, (v0, v1, o) in enumerate(((.845, .915, .0066), (.885, .955, .0050), (.925, .992, .0036))): t = .2 + .3 * i; w = {"calf_l": 1 - t, "foot_l": t}; s.sheet(K.patch(-PI, PI, v0, v1, o + .003, .0), mat, w, closed=True, roll=.0019, size=.006, thick=.0016, tuck=.003, weark=.7); P, N = s.pick([.24, .76], [.6, .6]); s.stamp(PROP("rivet"), P, N, "Rivet", w, scale=.0028)
        s.mirror(n0); th = np.linspace(0, 2 * PI, 17)[:-1]
        for g in (T(th, np.linspace(.12, .84, 8), .020), L(th, np.linspace(.2, .8, 6), .034), K(th, np.linspace(.18, .93, 8), .018)): Q = net_faces(16, g.shape[1], True).tolist(); s.col += [(g.reshape(-1, 3), Q, .006), (g.reshape(-1, 3) * [-1, 1, 1], Q, .006)]
    def foot_loft(s, side=1, lift=0., toe=.0, wide=0., cap=False):
        a, d = s.b.j["foot_l"], s.b.j["ball_l"] - s.b.j["foot_l"]; d = unit(A(d[0], d[1], 0)); q = A(-d[1], d[0], 0); s.fd, s.fs = d, q; x = A(-.069, -.062, -.050, -.02, .03, .08, .13, .17, .205, .232 + toe * .5, .246 + toe); hw = A(.0025, .017, .0265, .036, .039, .046, .055, .053, .043, .026, .004) + wide; c = A(0, 0, 0, 0, .003, .007, .009, .006, .002, -.002, -.003); h = A(.062, .080, .094, .122, .126, .098, .074, .061, .053, .046, .038) + lift; b = x * 0 + .016; o = A(a[0], a[1], 0)
        if cap: x = np.concatenate([[x[0] - .0035], x, [x[-1] + .0035]]); c = np.concatenate([[c[0]], c, [c[-1]]]); hw = np.concatenate([[-.0058], hw, [-.0058]]); h, b = np.concatenate([[.033], h, [.0212]]), np.concatenate([[.0446], b, [.0328]])
        zc = (h + b) / 2; C = o + d * x[:, None] + q * c[:, None] + UP * zc[:, None]; L = Loft(C, UP, np.stack([h - zc, zc - b, hw, hw], 1), sq=.80, side=q); L.F[:] = UP; L.S[:] = q; return L, x, hw, c, o  # Sections stay upright.
    def sole(s, x, hw, c, o, mat="Leather2", thick=.013, heel=.022, grow=.0045, rise=0., inset=-.004, rise_toe=0., waist=.10):
        """Welted sole with a stacked heel and its nails."""
        d, q = s.fd, s.fs; xs = np.linspace(x[0] + inset, x[-1] - inset * 1.6, 60); w = np.maximum(np.interp(xs, x, hw), .002) * (1 - waist * np.exp(-((xs - .050) / .038) ** 2)); w = np.minimum(w, np.sqrt(np.maximum(0, 1 - (1 - np.clip((xs - xs[0]) / .030, 0, 1)) ** 2)) * .034 + 1e-4 + 9 * (xs > xs[0] + .030)); cc = np.interp(xs, x, c); Z = np.array([(a_, b_ + e) for a_, b_, e in zip(xs, cc, w)] + [(a_, b_ - e) for a_, b_, e in zip(xs[::-1], cc[::-1], w[::-1])]); Z = np.concatenate([Z, Z * 0], 1)[:, :3]; Z = curve(Z[np.linalg.norm(Z - np.roll(Z, 1, 0), axis=1) > 5e-4], 73, True)[:-1]
        for _ in range(3): Z = (np.roll(Z, 1, 0) + Z * 2 + np.roll(Z, -1, 0)) / 4
        T_ = unit(np.roll(Z, -1, 0) - np.roll(Z, 1, 0)); M_ = np.stack([T_[:, 1], -T_[:, 0]], 1); M_ = M_ * np.sign((M_ * (Z[:, :2] - Z[:, :2].mean(0))).sum()); L = [tuple(p) for p in Z[:, :2] + M_ * grow]; L = L if sum(p[0] * r_[1] - r_[0] * p[1] for p, r_ in zip(L, L[1:] + L[:1])) > 0 else L[::-1]; ow = s.rigid(["foot_l"]); tw = lambda V: (lambda t: {"foot_l": 1 - t, "ball_l": t})(smooth(.10, .17, (V - o) @ d))
        spring = lambda a: rise_toe * np.clip((np.asarray(a) - .155) / .09, 0, 1.2) ** 2
        def solid(L, z0, z1): V, F = extrude(L, z0, z1); V = np.array(V); V[:, 2] += spring(V[:, 0]) + (V[:, 2] < (z0 + z1) / 2) * (z0 > .001) * .0055 * np.exp(-((V[:, 0] - .050) / .032) ** 2); W = o + V[:, :1] * d + V[:, 1:2] * q + V[:, 2:] * UP; return bevel(mesh_ob(W, F), .0025, 2, 40)
        s.take(solid(L, .0015, .003 + thick + rise), mat, tw, weark=.22, dirt=.85); hl = [(min(a, -.004), b * .985) for a, b in L]; hl = [p for i, p in enumerate(hl) if p[0] < -.0041 or L[i - 1][0] < -.004 or L[(i + 1) % len(L)][0] < -.004]; s.take(solid(hl, .0, .0125), mat, ow, weark=.22, dirt=1.)
        LL = np.array(L) - M_[::(1 if np.allclose(np.array(L)[0], Z[0, :2] + M_[0] * grow) else -1)] * .0030; P = np.array([o + d * a + q * b + UP * (.0035 + thick + spring(a)) for a, b in LL]); P = curve(P, 150, True); T = np.gradient(P, axis=0); s.stamp(PROP("stitch"), P, np.repeat(UP[None], len(P), 0), "Thread", tw, X=T, sharp=80., dirt=.4)
    def sabatons(s, mat="Metal", trim="Trim", toe=.002, n=6, wide=0., tall=0.):
        """Laminated steel shoes over a leather sole."""
        n0 = len(s.P); L, x, hw, c, o = s.foot_loft(toe=toe, lift=-.013 + tall, wide=-.0045 + wide, cap=True); L2 = s.foot_loft(toe=toe - .01, lift=-.013 + tall, wide=-.0045 + wide)[0]; vx = lambda a: float(np.interp(a, x, L.t)); tw = lambda V: (lambda t: {"foot_l": 1 - t, "ball_l": t})(smooth(.10, .17, (V - o) @ s.fd)); s.sheet(L2.patch(-PI, PI, .01, .99, -.002), "Leather2", tw, closed=True, edges="", size=.009, back=None, dirt=.5)
        ta = np.linspace(PI / 2, PI, 60)
        def low(e, v0, v1, off, z=.0172):  # Every plate stops at the same height above the sole.
            def f(t): G = L(ta, v0 + (v1 - v0) * np.asarray(t, float), off)[..., 2]; return np.array([e * np.interp(-z, -G[:, j], ta) for j in range(G.shape[1])])
            return f
        on = lambda v0, v1, off: (low(-1, v0, v1, off), low(1, v0, v1, off), v0, v1, off)
        xs = .040 + .132 * np.linspace(0, 1, n) ** .82; s.sheet(L.patch(*on(0., vx(.050), .0065)), mat, s.rigid(["foot_l"]), edges="uUV", band=.009, trim=trim, roll=.0022, size=.0055, dirt=.10)
        for i in range(n - 1): m = (xs[i] + xs[i + 1]) / 2; t = float(smooth(.10, .17, m)); ww = {"foot_l": 1 - t, "ball_l": t}; s.sheet(L.patch(*on(vx(xs[i] - .012), vx(xs[i + 1] + .004), .0062 + .0013 * (n - 1 - i))), mat, ww, roll=.0023, size=.0045, dirt=.10, tuck=.0040, weark=.55, relief=lambda u, v, e, G: .0020 * np.exp(-(np.abs(u - .5) / .035) ** 1.5) - .0007 * np.exp(-((np.abs(u - .5) - .10) / .02) ** 2)); P, N = s.pick([.14, .86], [.66, .66]); s.stamp(PROP("rivet"), P, N, "Rivet", ww, scale=.0026)
        s.sheet(L.patch(*on(vx(.156), 1., .0062)), mat, "ball_l", edges="uU", tuck=.0045, band=.009, trim=trim, roll=.0022, size=.0045, dirt=.22, relief=lambda u, v, e, G: .0022 * np.exp(-((u - .5) / .03) ** 2)); s.sole(x, hw, c, o, "Sole", thick=.0100, grow=.0058, inset=-.0030, rise=.0, heel=.030, waist=.16); s.mirror(n0)
    def pauldron(s, size=1., mat="Metal", trim="Trim", n=4, haute=0., flutes=True, side="l", band=.012, front=78, back=84, crack=None):
        """Shoulder: a large fluted dome and lames running down the arm. haute raises a neck guard."""
        c = s.b.j["upperarm_l"] + A(-.012, -.004, -.004); up, out = unit(A(-.22, 0, 1)), unit(A(1, 0, .22)); d = unit(s.b.j["lowerarm_l"] - s.b.j["upperarm_l"]); n0 = len(s.P); r = A(.118, .112, .128) * size  # up, out, front-back
        def dome(u, v):
            ps = (-front + (front + back) * np.asarray(u)[:, None]) * DEG; ph = np.asarray(v)[None]; narrow = 1 - .10 * np.cos(ph * PI); a = lerp(-52, 74, ph) * DEG + 0 * ps; q = np.cos(ps * .98); m = np.sin(ps); e = .82; pw = lambda x: np.sign(x) * np.abs(x) ** e
            return c + (pw(np.cos(a)) * pw(q) * r[0])[..., None] * up + (pw(np.sin(a)) * pw(q) * r[1])[..., None] * out + (pw(m) * r[2] * narrow)[..., None] * A(0, 1, 0)
        rel = (lambda u, v, e, G: .0024 * (np.exp(-(np.abs(np.sin((u - .5) * PI * 9)) / .2) ** 2) - .25) * smooth(.10, .5, v) * smooth(.02, .15, np.abs(u - .5) + .1)) if flutes else None; w = {"clavicle_l": .55, "upperarm_l": .45}; cp = [dome([a], [b])[0, 0] for a, b in crack] if crack else None; s.sheet(dome, mat, w, band=band, trim=trim, roll=.0032, size=.0055, thick=.0024, out=c, relief=groove([cp], .0018, .0066, rel) if crack else rel, back="full"); s.rivets("V", .019, .035, .0034, "Rivet", w, .06, .94)
        if crack: q = s.pick([a for a, _ in crack], [b for _, b in crack])[0]; s.gash(q, .0046, mat, w, lip=.0006, deep=.0052, jag=.28, taper=.35, seed=6, core="Black"); s.suture(q, .019, .013, w=w)
        L = Loft(c + d * np.linspace(-.02, .23, 6)[:, None], F_, np.stack([A(.126, .118, .108, .098, .088, .080), A(.128, .120, .110, .100, .090, .082), A(.104, .102, .096, .088, .080, .074), A(.09, .09, .085, .08, .075, .07)], 1) * size, sq=.9, side=(1, 0, 0)); vs = np.linspace(.20, .20 + .155 * n, n + 1)
        for i in range(n): k = (i + 1) / n; ww = {"clavicle_l": .40 * (1 - k), "upperarm_l": 1 - .40 * (1 - k)}; s.sheet(L.patch(lambda t, i=i: -(98 - i * 3) * DEG, lambda t, i=i: (180 - 40 - i * 4) * DEG, vs[i] - (.05 if i else .15), vs[i + 1], -.0030 * i + (.005 if i else .002), .10 if i else 0.), mat, ww, edges="uUV", band=band * .85 if i == n - 1 else 0, trim=trim, roll=.0024, size=.0065, thick=.002, out=c + d * .08, back="full" if i == n - 1 else "lip", tuck=.0050); P, N = s.pick([.08, .5, .92], [.62] * 3); s.stamp(PROP("rivet"), P, N, "Rivet", ww, scale=.0036)
        if haute:
            def guard(u, v): u, h = np.asarray(u, float), np.asarray(v, float); b = dome(.10 + .78 * u, [.27])[:, 0]; nb = unit(b - c); ht = haute * (.10 + .90 * np.sin(np.clip(u, 0, 1) * PI) ** .9); return b[:, None] + nb[:, None] * (.0035 - .010 * smooth(.1, 0, h))[None, :, None] + UP * (ht[:, None] * h[None])[..., None] + A(1, 0, 0) * ((h ** 2.2)[None] * .34 * ht[:, None])[..., None] - A(1, 0, 0) * (np.sin(h * PI)[None] * .10 * ht[:, None])[..., None]
            s.sheet(guard, mat, w, band=band, trim=trim, roll=.0030, size=.0055, thick=.0022, back="full", out=c + A(-.4, 0, .05)); s.rivets("v", .010, .03, .0034, "Rivet", w, .05, .95)
        if side == "both": s.mirror(n0)
        elif side == "r": k = len(s.P); s.mirror(n0); del s.P[n0:k]
    def arms(s, mat="Metal", trim="Trim", flutes=True, band=.009, upper=True, wing=.046):
        """Upper cannon, elbow with its wing, forearm."""
        n0 = len(s.P); U, W = s.arm, s.fore; ridge = lambda n, a: (lambda u, v, e, G: a * (np.exp(-(np.abs(np.sin((u - .5) * PI * n)) / .2) ** 2) - .25) * smooth(0, .15, v) * smooth(1, .85, v)) if flutes else None; el = s.b.j["lowerarm_l"]
        if upper: s.plate(U.patch(-PI, PI, .42, .84, .0085), ["upperarm_l"], mat, trim, band, closed=True, size=.0065, relief=None)
        a, b = unit(U.C[0] - U.C[-1]), unit(W.C[-1] - W.C[0]); tip = unit(-(a + b) * 1.0 + A(.25, .2, 0)); ax = unit(b - a); C = el + np.stack([a * .085, a * .045, a * .012, b * .012, b * .045, b * .085]); R = np.array([[.056, .050, .056, .056], [.060, .050, .057, .057], [.066, .048, .058, .058], [.066, .048, .058, .058], [.061, .046, .058, .058], [.057, .046, .057, .057]]) * .93; L = Loft(C, tip, R, sq=.92, keel=.003, kw=.12, side=np.cross(tip, ax)); ew = {"upperarm_l": .5, "lowerarm_l": .5}
        for v0, v1, o, t in ((.06, .32, .003, .22), (.68, .95, .003, .78)): w = {"upperarm_l": 1 - t, "lowerarm_l": t}; s.sheet(L.patch(-100 * DEG, 100 * DEG, v0, v1, o, .16), mat, w, roll=.0021, size=.005, thick=.0018); P, N = s.pick([.06, .94], [.5, .5]); s.stamp(PROP("rivet"), P, N, "Rivet", w, scale=.0034)
        def cop(u, v): G = L.patch(lambda t: -104 * DEG * (.78 + .22 * np.sin(np.asarray(t) * PI)), lambda t: 104 * DEG * (.78 + .22 * np.sin(np.asarray(t) * PI)), .24, .76, .007)(u, v); q = np.exp(-(((np.asarray(u)[:, None] - .5) / .25) ** 2 + ((np.asarray(v)[None] - .5) / .32) ** 2)); return G + tip * (q * .015)[..., None]
        s.sheet(cop, mat, ew, band=band, trim=trim, roll=.0024, size=.0045, thick=.002, relief=(lambda u, v, e, G: .0016 * (np.exp(-(np.abs(np.sin((u - .5) * PI * 7)) / .2) ** 2) - .25) * smooth(.42, .2, np.abs(v - .5) + np.abs(u - .5) * .4)) if flutes else None)
        if wing: q = el + unit(np.cross(ax, tip)) * (.0515 if np.cross(ax, tip)[1] < 0 else -.0515) ; nn = unit(q - el); s.turned([(.0150, -.014), (.0165, .000), (.0165, .004), (.0110, .007), (.0110, .012)], trim, q, nn, ew, .003); s.roundel(q + nn * .0085, nn, wing * .92, None, mat, trim, 12, w=ew, dome=.22)
        s.plate(W.patch(-PI, PI, .17, .80, .0085), ["lowerarm_l"], mat, trim, band, closed=True, size=.0042, relief=lambda u, v, e, G: -.0030 * np.exp(-((u - .1000) / .0050) ** 2) + .0013 * np.exp(-((u - .1250) / .0110) ** 4) + .0055 * np.exp(-((v - .24) / .24) ** 2) * (.5 + .5 * np.cos((u - .62) * 2 * PI)) + (.0021 * (np.exp(-(np.abs(np.sin((u - .60) * PI * 22)) / .24) ** 2) - .22) * np.exp(-(np.abs(u - .60) / .155) ** 6) * smooth(.05, .16, v) * smooth(.80 - 1.5 * np.abs(u - .60), .70 - 1.5 * np.abs(u - .60), v) if flutes else 0)); fw = s.rigid(["lowerarm_l"])
        for v in (.34, .60): p = W([80 * DEG], [v], .0120)[0, 0]; q = W([80 * DEG], [v], .03)[0, 0]; s.strap(W, v, 188 * DEG, 262 * DEG, .015, .0112, None, 228 * DEG, w=fw); [s.stamp(PROP("rivet"), W([a_ * DEG], [v], .0142)[0], [unit(W([a_ * DEG], [v], .03)[0, 0] - W([a_ * DEG], [v], .01)[0, 0])], "Rivet", fw, scale=.0034) for a_ in (191, 259)]
        s.mirror(n0)
    def gauntlets(s, mat="Metal", trim="Trim", cuff=.021, spikes=False, knuckle=None):
        """Steel over the gloves: flared cuff, plates on the back of the hand, a plate per phalanx and a cap per joint."""
        under = [p for p in s.P if p["by"] == "arms" and p["V"][:, 0].min() > 0]; j = s.b.j; h = j["hand_l"]; up_ = unit(s.fore.C[0] - s.fore.C[-1])
        for p in s.P:
            if p["tag"] == "glove": m_ = A(np.sign(p["V"][:, 0].mean()), 1, 1); t = (p["V"] - h * m_) @ (up_ * m_); rd = p["V"] - h * m_ - t[:, None] * (up_ * m_); p["V"] = p["V"] - rd * (.24 * smooth(.002, .026, t))[:, None]
        n0 = len(s.P); W = s.fore; ax = unit(j["middle_01_l"] - h); dors = A(1, 0, .0); hw = s.rigid(["hand_l"]); d = unit(W.C[-1] - W.C[0]); cw = lambda V: (lambda t: s.wt({"lowerarm_l": 1 - t, "hand_l": t}, V))(.35 * smooth(-.035, .006, (V - h) @ d)); C = h + d * np.linspace(-.128, .002, 6)[:, None]; e = cuff * np.linspace(1, 0, 6) ** 1.5 + A(0, 0, 0, .0008, .0030, .0062); R = np.stack([.0405 + e, .0385 + e, .0385 + e, .0355 + e], 1); L = Loft(C, F_, R, sq=.95, side=(1, 0, 0)); S = L.patch(-PI, PI, .0, 1., .004)
        if under: t_ = np.linspace(0, 1, 40); S = surf(s.clear(S(np.linspace(0, 1, 73), t_), s.bvh(under), .0042, .06, c=(h + d * lerp(-.128, .002, t_)[:, None])[None]), True)
        s.sheet(S, mat, cw, closed=True, edges="vV", band=.010, trim=trim, roll=.0028, size=.0055, thick=.002, back="full", relief=lambda u, v, e, G: .0024 * (np.abs(np.cos(u * PI * 14)) ** 5 - .3) * smooth(1, .7, v) * smooth(0, .12, v)); s.rivets("V", .010, .03, .0028, "Rivet", cw)
        def back(o, a, b, wd, th): return Loft(a + (b - a) * np.linspace(0, 1, 5)[:, None], dors, np.stack([np.full(5, th), np.full(5, .014), wd, wd], 1), sq=.66, side=F_)
        kn = np.mean([j[f"{f}_01_l"] for f in FINGERS], 0); B = back(0, h - ax * .008 + F_ * .002, kn + unit(kn - h) * .007 + F_ * .004, A(.031, .036, .0415, .0450, .0460), .0215)
        for i, (a, b) in enumerate(((.0, .34), (.26, .62), (.54, .98))): s.sheet(B.patch(-86 * DEG, 86 * DEG, a, b, .0045 - .0012 * i), mat, hw, roll=.0018, band=.007 if i == 2 else 0, trim=trim, size=.0040, thick=.0016, tuck=.002 if i else 0.); P, N = s.pick([.09, .91], [.6, .6]); s.stamp(PROP("rivet"), P, N, "Rivet", hw, scale=.0024)
        # Wrist: two lames that slide between the cuff and the hand.
        for i, t in enumerate((.42, .64, .86)): s.sheet(Loft(h - ax * np.linspace(.026 - i * .012, -.008 - i * .012, 5)[:, None], dors, np.stack([np.full(5, .0270 + .001 * i), np.full(5, .026), np.linspace(.031, .032, 5), np.linspace(.031, .032, 5)], 1), sq=.88, side=F_).patch(-PI if i < 2 else -128 * DEG, PI if i < 2 else 128 * DEG, 0, 1, .0050 - .0012 * i), mat, {"lowerarm_l": 1 - t, "hand_l": t}, closed=i < 2, roll=.0018, size=.0045, thick=.0014, tuck=.002)
        for f in FINGERS + ("thumb",):
            q = [j[f"{f}_0{i}_l"] for i in (1, 2, 3)]; q.append(q[2] + unit(q[2] - q[1]) * (.027 if f != "pinky" else .022)); nrm = dors if f != "thumb" else unit(A(.25, -.55, .65)); r = dict(index=.0100, middle=.0104, ring=.0100, pinky=.0088, thumb=.0114)[f]; i0 = 0 if f != "thumb" else 1; dr = [unit(b - a) for a, b in zip(q, q[1:])]; bn = lambda i: f"{f}_0{i + 1}_l" if i >= 0 else "hand_l"
            for i in range(i0, 3):
                a, b = q[i], q[i + 1]; t = dr[i]; n_ = unit(nrm - t * nrm.dot(t)); ln = np.linalg.norm(b - a); x, k = (np.linspace(.04, .97, 5), A(1.10, 1.05, 1.00, .98, .98)) if i < 2 else (A(.12, .40, .66, .86, .98, 1.05), A(1.05, 1.02, .97, .85, .60, .20)); G = Loft(a + (b - a) * x[:, None], n_, np.stack([k, k * 0 + 1 if i < 2 else k, k * 1.03, k * 1.03], 1) * r, sq=.92, side=np.cross(t, n_)); s.sheet(G.patch(-112 * DEG, 112 * DEG, 0, 1, .0026), mat, bn(i), roll=.0012, size=.0026, thick=.0012, dents=.0002, back="full", relief=lambda u, v, e, G: .0007 * np.exp(-((u - .5) / .06) ** 2))
            for i in range(i0, 3):  # A cap over each joint, shared by the two bones.
                t = unit((dr[i - 1] if i else unit(q[0] - h)) + dr[i]); n_ = unit(nrm - t * nrm.dot(t)); k = r / .0100 * (1.18 if i == 0 else 1. if i == 1 else .90); G = Loft(q[i] + t * (A(-.0130, -.0085, -.003, .003, .0085, .0130) * k)[:, None], n_, np.stack([A(1.10, 1.19, 1.27, 1.27, 1.19, 1.10), np.ones(6), A(1.08, 1.13, 1.16, 1.16, 1.13, 1.08), A(1.08, 1.13, 1.16, 1.16, 1.13, 1.08)], 1) * r * (1.04 if i == 0 else 1), sq=.90, keel=.0012, kw=.2, side=np.cross(t, n_)); w = {bn(i - 1): .5, bn(i): .5}; s.sheet(G.patch(-100 * DEG, 100 * DEG, 0, 1, .0034), knuckle or mat, w, roll=.0013, size=.0024, thick=.0013, dents=.0001, back="full")
                if spikes and i == 0 and f != "thumb": s.stamp(PROP("spike"), q[i] + n_ * (r * 1.50 + .0040), n_, mat, w, scale=.0042)
        s.mirror(n0); steel = s.bvh(s.P[n0:]); s.P = [p for p in s.P if p["tag"] != "glove2"]; [s.inset(p, steel) for p in s.P if p["tag"] == "glove"]
    def inset(s, p, tree, gap=.0010, reach=.011):
        """Sinks a soft piece under the plates that cover it, so that it never shows through them."""
        V, L, T = p["V"], p["L"], p["T"]; st = np.concatenate([[0], np.cumsum(T)[:-1]]); a, b, c = V[L[st]], V[L[st + 1]], V[L[st + 2]]; fn = np.cross(b - a, c - a); N = np.zeros_like(V); np.add.at(N, L, np.repeat(fn, T, 0)); N = unit(N); d = np.zeros(len(V))
        for i, (v, n) in enumerate(zip(V, N)):
            h = tree.ray_cast(Vector(v - n * reach), Vector(n), reach * 1.6)
            if h[0] is not None: d[i] = max(0., reach + gap - h[3])
        N = unit(s.spread(p, N, 6)); d = s.spread(p, d, 44, .975); p["V"] = V - N * np.minimum(d, reach)[:, None]
    def gorget(s, mat="Metal", trim="Trim", n=3, flare=.055, top=1.572, tight=0., low=0., to=.98):
        """Neck guard: a collar of lames on a flared base."""
        C = A([0, .004, 1.440 - low], [0, .006, 1.468], [0, .008, 1.490], [0, .007, 1.515], [0, .004, 1.545], [0, .000, top]); e = flare * A(1., .55, .18, 0, 0, 0); R = np.stack([.128 + e * 1.0 - A(.012, .016, .018, .022, .024, .020), .100 + e * .9, .112 + e * 1.4 - A(0, .002, .01, .018, .022, .020), .112 + e * 1.4 - A(0, .002, .01, .018, .022, .020)], 1) - tight; L = Loft(C, F_, R, sq=.95, keel=.004, kw=.10, side=(1, 0, 0)); s.gl = L
        s.sheet(L.patch(-PI, PI, .0, .52, .006), mat, {"spine_05": .8, "neck_01": .2}, closed=True, edges="vV", band=.011, trim=trim, roll=.0028, size=.007, thick=.002); s.rivets("v", .019, .05, .0032, "Rivet", {"spine_05": .8, "neck_01": .2}, 0, .98)
        for i in range(n): a = .42 + (to - .42) * i / n; s.sheet(L.patch(-PI, PI, a, a + (to - .42) / n + .05 * (to > .9 or i < n - 1), .0055 - .0022 * i), mat, {"spine_05": .5 * (1 - i / n), "neck_01": .5, "neck_02": .5 * i / n}, closed=True, edges="vV", roll=.0022, band=.008 if i == n - 1 else 0, trim=trim, size=.007, thick=.0018, tuck=.002 if i else 0.)
    def mail_ring(s, L, v0, v1, off, w, mat="Mail", zig=0., flare=0., n=14):
        """Sleeve or skirt of mail around a loft, with a dagged edge."""
        lo = v1 if not zig else (lambda u: v1 - zig * (1 - np.abs(((np.asarray(u) * n) % 1) * 2 - 1))); s.sheet(L.patch(-PI, PI, v0, lo, off), mat, w, closed=True, edges="", roll=0, size=.010, back=None, dents=.002, relief=lambda u, v, e, G: flare * v * .010 * np.sin(u * 2 * PI * 9 + 3 * noise3(G, .1)), weark=.2)
    # --- Straps, belts, pouches ---
    def hoop(s, tree, c, n=90, off=.004, X=(1, 0, 0), Y=(0, -1, 0), far=.45, smooth_it=6, tilt=None, wide=0.):
        """Closed line around the body: rays from outside towards the centre, on what is already built."""
        X, Y, c = A(*X), A(*Y), A(*c); a = np.linspace(0, 2 * PI, n + 1); D = np.cos(a)[:, None] * X + np.sin(a)[:, None] * Y; P = []; up = np.cross(X, Y)
        for d in D:
            o = c + (tilt(d) if tilt else 0); r = [far - h[3] for e in ((-wide, -wide * .5, 0, wide * .5, wide) if wide else (0,)) for h in [tree.ray_cast(Vector(o + up * e + d * far), Vector(-d), far)] if h[0] is not None]; P.append(o + d * (max(r) if r else .15))
        P = np.array(P); P0 = P.copy(); up = np.cross(X, Y)
        for _ in range(smooth_it): q = P.copy(); q[:-1] = (np.roll(P[:-1], 1, 0) + np.roll(P[:-1], -1, 0)) / 2; q[-1] = q[0]; P = np.where((np.einsum("ij,ij->i", q - P0, D) > 0)[:, None], q, P0 + (q - P0) - D * np.einsum("ij,ij->i", q - P0, D)[:, None])
        return P + D * off, D
    def tongue(s, P, N, i, width, thick, w, ln=.09, way=1, mat="Leather", metal="Rivet", holes=4, stitch="Thread", hang=0.):
        """End of a strap that comes out of its buckle at P[i]: laid on the strap, held by a keeper, with its holes and a pointed end; `hang` lets it fall."""
        q = np.arange(i, i + way * (len(P) - 1), way) % (len(P) - 1) if np.allclose(P[0], P[-1]) else np.arange(i, len(P) if way > 0 else -1, way); C, M = P[q], N[q]; al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); ln = min(ln, al[-1] * .95); x = np.linspace(0, ln, 34); z = lambda K, t: np.stack([np.interp(t, al, K[:, c]) for c in range(3)], 1); Q, D = z(C, x), unit(z(M, x)); lift = thick + .0006 + .0012 * np.sin(np.linspace(0, PI, 34)); S = unit(np.cross(D[8], Q[9] - Q[7])); S = S * (1 if S[2] > 0 else -1)
        if hang:  # The end goes up behind the belt, folds over it and falls in front.
            s.tongue(P, N, i, width, thick, w, ln, way, mat, metal, 0, stitch); a = z(C, [ln * .90])[0]; o = unit(M[min(len(M) - 1, int(np.searchsorted(al, ln * .90)))] * [1, 1, 0]); b_ = thick * 2.2 + .0030; h = width * .5; L_ = curve([a + S * h * .5 - o * .0022, a + S * (h + .0030) - o * .0010, a + S * (h + .0046) + o * b_ * .55, a + S * (h + .0010) + o * (b_ + .0014), a + S * h * .3 + o * (b_ + .0020), a - S * h * .8 + o * (b_ + .0022), a - UP * (h + hang * .30) + o * (b_ + .0060), a - UP * (h + hang * .65) + o * (b_ + .0110), a - UP * (h + hang) + o * (b_ + .0130)], 90)
            T = unit(np.gradient(L_, axis=0)); X = unit(np.cross(S, o)); Nn = unit(np.cross(X, T)); Nn = Nn * np.sign(Nn[-1] @ o); k = np.linspace(0, 1, 90); tip = np.clip((1 - k) * np.linalg.norm(np.diff(L_, axis=0), axis=1).sum() / (width * .75), 0, 1); s.band(L_, Nn, width * .90 * (.16 + .84 * np.sqrt(1 - (1 - tip) ** 2)), thick * .85, mat, w, stitch=stitch); j = np.linspace(52, 78, holes).astype(int); s.stamp(PROP("eyelet"), L_[j] + Nn[j] * thick * .85, Nn[j], "Black", w, scale=width * .055); s.stamp(PROP("stud"), L_[-6] + Nn[-6] * thick * .85, Nn[-6], metal, w, scale=width * .10); return
        n = len(Q); k = np.linspace(0, 1, n); tip = np.clip((1 - k) * np.linalg.norm(np.diff(Q, axis=0), axis=1).sum() / (width * .75), 0, 1); wd = width * .90 * (.16 + .84 * np.sqrt(1 - (1 - tip) ** 2)); s.band(Q, D, wd, thick * .85, mat, w); T = unit(np.gradient(Q, axis=0)); G = Q + D * (lift * 0 + thick * .85)[:, None]
        s.P[-1]["V"] = s.P[-1]["V"] + np.repeat(D * lift[:, None], 12, 0)
        G = G + D * lift[:, None]; j = np.linspace(n * .42, n * .84, holes).astype(int); s.stamp(PROP("eyelet"), G[j], D[j], "Black", w, scale=width * .055)
        # The keeper.
        c, d, t = Q[7], D[7], unit(Q[8] - Q[6]); h = width * .56; hh = thick * 2 + .0030; path = curve([c - S * h - d * .001, c - S * h + d * hh * .7, c - S * h * .82 + d * hh, c + d * (hh + .0004), c + S * h * .82 + d * hh, c + S * h + d * hh * .7, c + S * h - d * .001], 22); nn = unit(path - (c - d * .012)); s.band(path, nn, max(.007, width * .22), .0020, mat, w)
    def belt(s, tree, z=1.005, y=-.012, width=.045, mat="Leather", w="pelvis", buckle=True, tilt=0., off=.003, thick=.004, stitch="Thread", studs=0, far=.42, bs=1., tail=.11, hang=0., way=1, wh=None):
        P, N = s.hoop(tree, (0, y, z), tilt=(lambda d: A(0, 0, tilt * d[0])), off=off, far=far, wide=width * .5, smooth_it=4); P = snug(P, A(0, y, 0)); T_ = np.gradient(P[:-1], axis=0); T_[0], T_[-1] = P[1] - P[-2], P[0] - P[-3]; N = unit(np.stack([-T_[:, 1], T_[:, 0], 0 * T_[:, 0]], 1)); N = N * np.sign((N * (P[:-1] - A(0, y, 0)) * [1, 1, 0]).sum(1, keepdims=True)); N = np.concatenate([N, N[:1]]); s.band(P, N, width, thick, mat, w, stitch=stitch, closed=True, crown=.0008); i = 90 // 4
        if buckle: s.stamp(PROP("buckle"), P[i] + N[i] * thick, N[i], "Rivet", w, scale=width * 1.05 * bs, X=(1, 0, 0)); s.tongue(P, N, i, width, thick, wh or w, tail, way, mat, hang=hang)
        if studs: k = np.linspace(0, 90, studs + 1)[:-1].astype(int); k = k[(np.abs(k - i) > 3) & ~((way * (k - i) > 0) & (way * (k - i) < 11) & bool(buckle))]; s.stamp(PROP("stud"), P[k] + N[k] * thick, N[k], "Rivet", w, scale=.0045)
        return P, N
    def pouch(s, p, n, size=(.075, .040, .085), mat="Leather", w="pelvis", flap=.55):
        """Stitched bag with a flap and a small buckle, hanging from a belt at p."""
        f = frame(n, np.cross(UP, n)); x, y = unit(np.cross(UP, A(*n))), unit(A(*n)); a, b, h = size; p = A(*p) - UP * h * .52
        def bag(u, v): t = np.asarray(u)[:, None] * 2 * PI; q = np.asarray(v)[None]; k = (np.sin(np.clip(q * 1.02, 0, 1) * PI) ** .28); bul = 1 + .10 * np.sin(q * PI); pw = lambda c, e: np.sign(c) * np.abs(c) ** e; return p + (pw(np.cos(t), .45) * a / 2 * k * bul)[..., None] * x + ((pw(np.sin(t), .6) * b / 2 * bul * k) + b / 2 + 0 * t)[..., None] * y + (h * (q - .5) + 0 * t)[..., None] * UP
        s.sheet(bag, mat, w, closed=True, edges="", roll=0, back=None, size=.0055, dents=.0012, out=p + y * b / 2)
        def fl(u, v): q = np.asarray(v)[None]; k = (np.asarray(u)[:, None] - .5) * 2; r = b / 2 + .004; l = q * (b + h * flap); top = np.clip(l / b, 0, 1); dn = np.maximum(l - b, 0); rnd = 1 - .25 * smooth(.75, 1, q) * np.abs(k) ** 2; return p + (k * (a / 2 + .003) * rnd)[..., None] * x + (top * (b + .004) - .001 + .003 * np.sin(q * PI) + 0 * k)[..., None] * y + (h * .5 + .003 + .006 * np.sin(top * PI) - dn * (1 - .18 * np.abs(k) ** 3) + 0 * k)[..., None] * UP
        s.sheet(fl, mat, w, roll=.0012, hem=.006, size=.005, thick=.0024, back="full", dents=.0008, out=p - y * .05); s.stamp(PROP("stud"), *s.pick([.5], [.86]), "Rivet", w, scale=.006); q = p + y * (b + .0005) - UP * h * .12
        s.band(np.array([q + UP * (.02 - .055 * t) + y * .004 * math.sin(t * PI) for t in np.linspace(0, 1, 12)]), np.repeat(y[None], 12, 0), .012, .002, "Leather2", w)
    # --- Simulated cloth ---
    def cloth(s, G, mat, w, hem=.010, band=0., trim="Hem", size=.011, thick=.0036, tear=None, sway=None, closed=False, edges="uUV", wr=.0012, uvs=1., U2=None, dirt=None, roll=.0, torn=None, fray=0, grain=(.52, 1.15), **k):
        """Finishes a settled net: thickness, hems, embroidered strips, fine wrinkles, dirt at the hem."""
        d = dirt or (lambda u, v: smooth(.72, 1, v) * .8); S = surf(G, closed)
        if torn is not None and band: g_ = np.linspace(0, 1, 1601); y_ = np.asarray(torn(g_), float); k_ = np.exp(-(np.linspace(-2.6, 2.6, 125)) ** 2); y_ = np.convolve(np.pad(y_, 62, mode="wrap" if closed else "edge"), k_ / k_.sum(), "valid"); torn = lambda u, g_=g_, y_=y_: np.interp(np.asarray(u, float) % 1 if closed else u, g_, y_)
        S = ragged(S, torn) if torn is not None else S
        if fray:  # Threads that hang from the torn edge, in small tufts.
            rng = np.random.default_rng(fray); fray = fray * 14; u = np.clip(np.sort(np.repeat(rng.random(fray // 7 + 1), 7)[:fray] + rng.normal(size=fray) * .0030), 0, 1); q = S(u, [.0, .97, 1.])[:, 1:]; p = q[:, 1]; dn = unit(unit(q[:, 1] - q[:, 0]) * .8 - UP + rng.normal(size=(fray, 3)) * .42); x = unit(np.cross(dn, rng.normal(size=(fray, 3)))); ln = (.002 + .010 * rng.random(fray) ** 2.6)[:, None]; wd = .00030; c_ = rng.normal(size=(fray, 3)) * .42; V = np.stack([p - x * wd - dn * .004, p + x * wd - dn * .004, p + (dn + c_ * .5) * ln * .5 + x * wd * .8, p + (dn + c_ * .5) * ln * .5 - x * wd * .8, p + (dn + c_ * 1.6) * ln + A(0, 0, -.25) * ln], 1).reshape(-1, 3); o = np.arange(fray)[:, None] * 5; L = np.concatenate([(o + [0, 1, 2, 3]).ravel(), (o + [3, 2, 4]).ravel(), (o + [3, 2, 1, 0]).ravel(), (o + [4, 2, 3]).ravel()]); T = np.concatenate([np.full(fray, 4), np.full(fray, 3)] * 2); s.add(V, L, T, V[L][:, [0, 2]], "Thread" if band else mat, w, sway=np.full(len(V), .6), weark=0, sharp=180., dirt=.2)["small"] = True
        def rub(u, v, e, P):  # The crests of the folds are worn, the noise makes small creases.
            r = max(2, int(P.shape[0] * .035)); K = np.ones(2 * r + 1) / (2 * r + 1); bl = np.stack([np.apply_along_axis(lambda x: np.convolve(np.pad(x, r, mode="edge"), K, "valid"), 0, P[..., c]) for c in range(3)], -1); N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))); N = N * np.sign((N * (P - P.reshape(-1, 3).mean(0) * [1, 1, 0]) * [1, 1, 0]).sum()); return wr * fbm(P, .045, 9), .34 * smooth(.0010, .0110, ((P - bl) * N).sum(-1)) * smooth(.0, .35, v) * np.clip(.65 + .7 * fbm(P * [1, 1, .4], .10, 21), 0, 1.2)
        return s.sheet(S, mat, w, closed=closed, roll=roll, hem=hem, band=band, trim=trim, edges=edges, size=size, thick=thick, back="full", dents=0, tear=tear, sway=sway if sway is not None else (lambda u, v: v ** 2 * .6 + 0 * u), dirt=d, U2=U2, uvs=uvs, relief=rub, sharp=60., grain=grain, **k)
    def cape(s, z=1.475, length=1.15, a0=112, a1=248, open_=(24, 24), off=.026, spread=.150, folds=8, amp=(.016, .040), nu=108, nv=92, frames=45, key="cape", bend=.5, grow=0., wind=(0, 0, 0), seed=1, top=None, env=None, pins=None):
        """Net of a cape hanging around the back, dropped on one smooth shape which stands for the body and its armour. Returns the net; its first column is the top line."""
        zz = A(1.56, 1.50, 1.44, 1.32, 1.20, 1.06, .95, .80, .50, .05); bk = A(.105, .130, .158, .180, .165, .158, .182, .172, .150, .145) + grow; sd = A(.150, .185, .205, .215, .205, .200, .215, .215, .205, .20) + grow
        if env is not None: bk, sd = env(zz, bk, sd)
        E = Loft(np.stack([zz * 0, zz * 0 - .010, zz], 1), F_, np.stack([bk * 0 + .15, bk, sd, sd], 1), sq=.95, side=(1, 0, 0)); u = np.linspace(0, 1, nu); G = np.zeros((nu, nv, 3)); rng = np.random.default_rng(seed); ph = np.cumsum(rng.uniform(.65, 1.35, folds + 1)); ph = np.interp(u, np.linspace(0, 1, folds + 1), (ph - ph[0]) / (ph[-1] - ph[0]) * folds * 2 * PI)
        for i, q in enumerate(np.linspace(0, 1, nv)):
            h = z - length * q; am = lerp(amp[0], amp[1], q ** .8) * (1 + .35 * np.interp(u, np.linspace(0, 1, 7), np.random.default_rng(seed + 5).uniform(-1, 1, 7))) * lerp(.25, 1, smooth(.02, .16, np.minimum(u, 1 - u))); th = lerp(a0 - open_[0] * q, a1 + open_[1] * q, u) * DEG; th = th + np.cos(ph) * am / .25 * .35
            for n in range(nu): G[n, i] = E([th[n]], [np.interp(-h, -zz, E.t)], off + spread * q ** 1.3 + am[n] * (1 + math.sin(ph[n])))[0, 0]
        if top is not None: G = top(G, u)
        pin = np.zeros((nu, nv)); pin[:, 0] = 1; pin[:, 1] = .7; pin = pin if pins is None else pin * pins(u)[:, None]; g = E(np.linspace(0, 2 * PI, 41)[:-1], np.linspace(0, 1, 24), .004); return relax(drape_net(G, pin, colliders=[(g.reshape(-1, 3), net_faces(40, 24, True).tolist(), .006)], frames=frames, wind=wind, key=key, bend=bend, mass=.35, air=2.5, gap=.0050))
    def mantling(s, z=1.488, length=1.22, a0=100, a1=260, open_=(16, 16), off=.024, spread=.13, folds=9, amp=(.012, .080), nu=200, nv=110, seed=1, swag=.016, sag=.030, under=.30, wr=.0045, key="mantling", frames=0, bend=3., back=.012, env=None, wind=(0, 0, 0), sway=.35):
        """Cape with sculpted folds: round ridges and tight valleys that start at different heights, soft swags between the shoulders; a short simulation settles it. Same net as cape()."""
        zz = A(1.56, 1.50, 1.44, 1.32, 1.20, 1.06, .95, .80, .50, .05); bk = A(.105, .130, .158, .180, .165, .158, .182, .172, .150, .145); sd = A(.150, .185, .205, .212, .212, .213, .214, .215, .218, .22)
        if env is not None: bk, sd = env(zz, bk, sd)
        E = Loft(np.stack([zz * 0, zz * 0 - .010, zz], 1), F_, np.stack([bk * 0 + .15, bk, sd, sd], 1), sq=.95, side=(1, 0, 0)); rng = np.random.default_rng(seed); u, v = np.linspace(0, 1, nu), np.linspace(0, 1, nv); ed = np.cumsum(rng.uniform(.6, 1.4, folds + 1)); ed = (ed - ed[0]) / (ed[-1] - ed[0]); hi = rng.uniform(.62, 1.25, folds); st = np.where(rng.random(folds) < .45, rng.uniform(.12, .42, folds), -.35); lean = rng.uniform(-1, 1, folds); G = np.zeros((nu, nv, 3))
        for i, q in enumerate(v):
            h = z - length * q - sag * np.sin(np.clip((u - .06) / .88, 0, 1) * PI) ** .8 * lerp(1, .3, q); uu = u + sway * .035 * np.sin(q * 2.6 + 1.2) * np.sin(u * PI); k = np.clip(np.searchsorted(ed, uu, side="right") - 1, 0, folds - 1); x = np.clip((uu - ed[k]) / (ed[k + 1] - ed[k]), 0, 1); x = np.clip(x + .10 * lean[k] * np.sin(x * PI), 0, 1); w = hi[k] * smooth(st[k], st[k] + .40, q)
            p = np.sin(x * PI) ** .85 * w; am = lerp(amp[0], amp[1], q ** .75); side = np.cos(x * PI) * np.sin(x * PI) ** .5 * w * am * -.62 * under; th = lerp(a0 - open_[0] * q, a1 + open_[1] * q, u) * DEG; e = E.at([float(np.interp(-(z - length * q), -zz, E.t))]); R0 = .22; th2 = th + side / R0
            sw = swag * np.sin(2 * PI * (q * 6.5 - 1.5 * (2 * u - 1) ** 2)) * np.exp(-((q - .10) / .13) ** 2) * np.sin(u * PI)
            r = off + spread * q ** 1.25 + am * p + sw
            for n in range(nu): G[n, i] = E([th2[n]], [np.interp(-h[n], -zz, E.t)], r[n])[0, 0]; G[n, i, 2] = h[n]
        G[..., 1] += back * np.linspace(1, 0, nv)[None] ** 3; d = unit((G - A(0, -.01, 0)) * [1, 1, 0]); G = G + d * (wr * (fbm(G * [1, 1, .40], .075, seed) + .6 * fbm(G * [1, 1, .8] + G[..., 2:] * A(.7, 0, 0), .035, seed + 3)) * smooth(0, .08, v)[None])[..., None]; pin = np.zeros((nu, nv)); pin[:, 0] = 1; pin[:, 1] = .8; g = E(np.linspace(0, 2 * PI, 41)[:-1], np.linspace(0, 1, 24), .004)
        return relax(drape_net(G, pin, colliders=[(g.reshape(-1, 3), net_faces(40, 24, True).tolist(), .006)], frames=frames, wind=wind, key=key, bend=bend, mass=.35, air=3., gap=.0050), 2) if frames else relax(G, 2)
    def clear(s, G, tree, gap=.006, far=.12, y=-.010, soft=3, c=None):
        """Pushes a net of cloth outside what is already built, away from the vertical axis of the body, or from the centres c."""
        D = unit((G - A(0, y, 0)) * [1, 1, 0]) if c is None else unit(G - c); P = np.zeros(G.shape[:2])
        for i in np.ndindex(P.shape):
            h = tree.ray_cast(Vector(G[i] + D[i] * far), Vector(-D[i]), far + gap)
            if h[0] is not None: P[i] = far - h[3] + gap
        Q = P.copy()
        for _ in range(soft): R = np.pad(Q, 1, mode="edge"); Q = np.maximum.reduce([R[1:-1, 1:-1], R[2:, 1:-1], R[:-2, 1:-1], R[1:-1, 2:], R[1:-1, :-2]])
        for _ in range(soft * 2): R = np.pad(Q, 1, mode="edge"); Q = (R[1:-1, 1:-1] * 2 + R[2:, 1:-1] + R[:-2, 1:-1] + R[1:-1, 2:] + R[1:-1, :-2]) / 6
        return G + D * np.maximum(P, Q)[..., None]
    def behind(s, G, tree, gap=.010, d=(0, 1, 0), far=.30, grow=9, soft=30):
        """Moves a hanging net along d until it clears what is built; the push is spread widely, so the folds keep their shape."""
        d = unit(A(*d)); P = np.zeros(G.shape[:2])
        for i in np.ndindex(P.shape):
            h = tree.ray_cast(Vector(G[i] + d * far), Vector(-d), far + gap)
            if h[0] is not None: P[i] = far - h[3] + gap
        for _ in range(grow): R = np.pad(P, 1, mode="edge"); P = np.maximum.reduce([R[1:-1, 1:-1], R[2:, 1:-1], R[:-2, 1:-1], R[1:-1, 2:], R[1:-1, :-2]])
        for _ in range(soft): R = np.pad(P, 1, mode="edge"); P = (R[1:-1, 1:-1] + R[2:, 1:-1] + R[:-2, 1:-1] + R[1:-1, 2:] + R[1:-1, :-2]) / 5
        return G + d * P[..., None]
    def envelope(s, grow=0., z=(1.16, 1.06, 1.00, .93, .80, .50, .02), front=(.128, .140, .152, .168, .180, .186, .190), back=(.108, .112, .124, .146, .150, .152, .160), side=(.158, .166, .180, .192, .200, .206, .212)):
        """Smooth shape on which skirts and tabards hang."""
        z = A(*z); return Loft(np.stack([z * 0, np.full(len(z), -.010), z], 1), F_, np.stack([A(*front), A(*back), A(*side), A(*side)], 1) + grow, sq=.93, side=(1, 0, 0))
    def drapery(s, E, z, length, a0=None, a1=None, open_=(0, 0), off=.012, spread=.08, folds=12, amp=(.004, .036), nu=220, nv=100, seed=1, start=.45, under=.35, wr=.0040, sway=.35, high=(.60, 1.25), flat=None, tree=None, gap=.006, power=1.2, round_=.85, low=None, vary=.42, broken=1., fine=.20, pins=(), pull=1.1):
        """Hanging cloth with sculpted folds around a vertical loft: closed, or open between two angles in degrees (0 in front, 90 on the left, 180 behind).
        `start` is the share of folds born under the top, `flat(u)` calms them, `low(u)` scales the length, `tree` keeps the cloth outside what is built."""
        closed = a0 is None; rng = np.random.default_rng(seed); u, v = np.linspace(0, 1, nu)[:, None], np.linspace(0, 1, nv)[None]; wide = np.exp(rng.normal(size=folds) * vary); ed = np.concatenate([[0], np.cumsum(wide)]); ed /= ed[-1]; hi = rng.uniform(*high, folds) * np.clip(wide / wide.mean(), .3, 1.9) ** .55; st = np.where(rng.random(folds) < start, rng.uniform(.08, .42, folds), -.35); lean = rng.uniform(-1, 1, folds); vb = rng.uniform(.50, .92, folds); bd = np.where(rng.random(folds) < .6, rng.uniform(.25, .6, folds), 0.) * broken
        ring = lambda q, s_, k_: noise3(np.stack(np.broadcast_arrays(np.cos(2 * PI * u) * q if closed else u * q * 4, np.sin(2 * PI * u) * q if closed else u * 0, v * s_), -1), 1., seed + k_); ins = 1. if closed else np.sin(np.clip(u, 0, 1) * PI) ** .6
        uu = u + (sway * .035 * np.sin(v * 2.6 + 1.2 + seed) + .55 * sway / folds * ring(1.6, 1.7, 31) * smooth(.05, .5, v)) * ins
        for p_ in pins: uu = uu + (u - p_) * pull * np.exp(-((u - p_) / .22) ** 2 - v / .24)  # The folds converge towards the pins.
        uu = uu % 1 if closed else np.clip(uu, 0, 1); k = np.clip(np.searchsorted(ed, uu, side="right") - 1, 0, folds - 1); x = np.clip((uu - ed[k]) / (ed[k + 1] - ed[k]), 0, 1); x = np.clip(x + .13 * lean[k] * np.sin(x * PI), 0, 1); calm = 1 if flat is None else flat(u); w = hi[k] * smooth(st[k], st[k] + .40, v) * calm
        w = w * (1 - bd[k] * np.exp(-((v - vb[k] - .05 * (x - .5) * lean[k]) / .055) ** 2))  # Some folds break above the hem.
        p = np.sin(x * PI) ** round_ * w + fine * calm * pleats(uu % 1 if closed else uu, v + 0 * u, max(3, int(folds * 2.7)), seed + 9, .85, (.0, 1.1), 0.) * smooth(.10, .55, v); am = lerp(amp[0], amp[1], v ** .75); h = (z(u) if callable(z) else z) - length * v * (1 if low is None else low(u)) + 0 * u; q = np.linspace(E.C[:, 2].min(), E.C[:, 2].max(), 300); C, _, _, R, sq, _ = E.at(np.interp(-q, -E.C[:, 2], E.t)); at = lambda a: np.interp(h, q, a); th = (u * 2 * PI + PI if closed else lerp(a0 - open_[0] * v, a1 + open_[1] * v, u) * DEG) + 0 * v; r = off + spread * v ** power + am * p; rad = np.maximum(at(R[:, 2]) + r, .05); th = th + np.cos(x * PI) * np.sin(x * PI) ** .5 * w * am * -.62 * under / rad
        c, n = np.cos(th), np.sin(th); e = at(sq); pw = lambda a: np.sign(a) * np.abs(a) ** e; G = np.stack([pw(n) * (np.where(n >= 0, at(R[:, 2]), at(R[:, 3])) + r), at(C[:, 1]) - pw(c) * (np.where(c >= 0, at(R[:, 0]), at(R[:, 1])) + r), h], -1); d = unit((G - A(0, -.01, 0)) * [1, 1, 0]); G = G + d * (wr * (fbm(G * [1, 1, .40], .075, seed) + .6 * fbm(G * [1, 1, .8] + G[..., 2:] * A(.7, 0, 0), .035, seed + 3)) * smooth(0, .08, v))[..., None]
        if closed: G[-1] = G[0]
        G = relax(G, 2)
        if tree is not None: G = relax(s.clear(G, tree, gap), 2)
        if closed: G[-1] = G[0]
        return G
    def cowl(s, low=1.500, top=1.848, rim=-.138, side=-.092, w=(.114, .134, .122, .108), back=.150, nu=170, nv=120, folds=11, amp=.011, seed=1, wr=.0014, tree=None, gap=.007, droop=.245, peak=None):
        """Hood sculpted from arches that turn around the neck, from the face opening to the nape. The folds gather towards both sides of the neck and sag behind the head."""
        v = np.linspace(0, 1, nv); rng = np.random.default_rng(seed); Ap = curve([(0, rim, top - .036), (0, rim + .055, top - .006), (0, -.005, top), (0, .070, top - .024), (0, .122, top - .078), (0, back, top - .160), (0, back - .002, top - droop), (0, back - .014, low + .045), (0, back - .022, low)], nv); En = curve([(.082, side - .014, low), (.112, -.055, low), (.124, -.005, low), (.118, .040, low)], nv); X = np.interp(v, np.linspace(0, 1, len(w)), w); G = np.zeros((nu, nv, 3))
        if peak is not None: Ap = curve([A(0, *q) for q in peak], nv)  # Another line over the head: (y, z) from the forehead to the nape.
        for i in range(nv):
            e, p = En[i], Ap[i]; a, b = lerp(e, p, .40), lerp(e, p, .82); a[2], b[2] = lerp(e[2], p[2], .48), lerp(e[2], p[2], .93); a[0], b[0] = X[i], X[i] * .70; m = A(-1, 1, 1); G[:, i] = curve([e, a, b, p, b * m, a * m, e * m], nu)
        c = A(0, 0, 1.66); uu, vv = np.linspace(0, 1, nu)[:, None], v[None]; t = np.abs(2 * uu - 1); o = np.sign(2 * uu - 1); x = vv + .055 * np.sin(t * 2.4 + 1.1) * smooth(.1, .5, vv) + .030 * noise3(np.stack(np.broadcast_arrays(uu * 3, vv * 2, uu * 0), -1), .5, seed) * smooth(.05, .3, vv); p = pleats(x, t * .9 + .1, folds, seed + 2, .5, (.35, 1.3), 0.)
        N = unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))); N = N * np.sign((N * (G - c)).sum()); h = amp * p * (smooth(.10, .55, t) * .75 + .9 * smooth(.52, .80, vv) * (1 - .5 * t)) * smooth(.02, .16, vv); G = relax(G + N * (h + wr * fbm(G, .055, seed) * smooth(0, .08, vv))[..., None], 2)
        if tree is not None: G = relax(s.clear(G, tree, gap, c=c), 2)
        return G
    def capelet(s, tree, z0=1.540, r0=(.125, .150, .140), r1=(.190, .205, .245), drop=.07, slope=.085, stand=.012, folds=16, amp=.018, seed=6, start=.5, nu=260, nv=72, cy=.006, gap=.010, flare=.018, share=.66, soft=5, **k):
        """Short cape sculpted on the shoulders: rays find the height of what it covers, then it hangs from the edge in irregular folds. Radii: front, back, sides. Returns a closed net."""
        th = np.linspace(0, 2 * PI, nu); v = np.linspace(0, 1, nv); c, n = np.cos(th), np.sin(th); f = lambda R: 1 / np.sqrt((c / np.where(c > 0, R[0], R[1])) ** 2 + (n / R[2]) ** 2); a, b = f(r0)[:, None], f(r1)[:, None]; q = np.clip(v / share, 0, 1)[None]; r = lerp(a, b, q ** 1.15); base = z0 + stand * np.exp(-q / .08) - slope * q ** 1.25 + 0 * r; X = np.stack([n[:, None] * r, cy - c[:, None] * r], -1); Z = np.full(base.shape, -9.)
        for i, j in np.ndindex(Z.shape):
            if v[j] <= share + .5 / nv:
                h = tree.ray_cast(Vector((X[i, j, 0], X[i, j, 1], 1.80)), Vector((0, 0, -1)), .5)
                if h[0] is not None: Z[i, j] = h[0][2] + gap
        J = v <= share + .5 / nv; Z = np.maximum(base, Z)[:, J]; pad = lambda Q: np.concatenate([Q[-13:-1], Q, Q[1:13]])
        Q = pad(Z)
        for _ in range(soft): R = np.pad(Q, 1, mode="edge"); Q = np.maximum.reduce([R[1:-1, 1:-1], R[2:, 1:-1], R[:-2, 1:-1], R[1:-1, 2:], R[1:-1, :-2]])
        for _ in range(soft * 6): R = np.pad(Q, 1, mode="edge"); Q = (R[1:-1, 1:-1] * 2 + R[2:, 1:-1] + R[:-2, 1:-1] + R[1:-1, 2:] + R[1:-1, :-2]) / 6
        Z = np.maximum(Q[12:-12], base[:, J] * 0 - 9); G = np.zeros((nu, nv, 3)); m = J.sum(); G[:, :m, :2] = X[:, :m]; G[:, :m, 2] = Z; t = (v[m:] - v[m - 1]) / (1 - v[m - 1]); o = np.stack([n, -c], 1); e = G[:, m - 1]; sl = np.clip((Z[:, -3] - Z[:, -1]) / np.linalg.norm(X[:, m - 1] - X[:, m - 3], axis=1), 0, 3)
        for i_, t_ in enumerate(t): G[:, m + i_, :2] = e[:, :2] + o * (flare * (t_ ** .5) + .012 * math.sin(t_ * PI / 2)); G[:, m + i_, 2] = e[:, 2] - drop * (t_ ** 1.25)
        G[-1] = G[0]; G = relax(G, 5); G[-1] = G[0]; return s.ruffle(G, folds, amp, seed, start, tree=tree, gap=gap * .7, **k)
    def ruffle(s, G, folds=14, amp=.016, seed=1, start=.55, c=None, tree=None, gap=.006, wr=.0014, sway=.25, power=.8, first=.02):
        """Adds sculpted folds, wider towards the hem, to a closed net already laid on the shoulders."""
        nu, nv = G.shape[:2]; uu, vv = np.linspace(0, 1, nu)[:, None], np.linspace(0, 1, nv)[None]; c = (lambda P: np.stack([P[..., 0] * .55, P[..., 0] * 0, np.full(P.shape[:2], 1.36)], -1))(G) if c is None else c; p = pleats(uu, vv, folds, seed, start, sway=sway, closed=True); N = unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))); N[0] = N[-1] = unit(N[0] + N[-1]); N = N * np.sign((N * (G - c)).sum()); G = G + N * (amp * p * np.clip(vv, 0, 1) ** power * smooth(0, first, vv) + wr * fbm(G, .05, seed))[..., None]; G[-1] = G[0]; G = relax(G, 2)
        if tree is not None: G = relax(s.clear(G, tree, gap, c=c), 2)
        G[-1] = G[0]; return G
    def sleeve(s, v0=.10, v1=.66, r0=.008, flare=.034, drop=.120, folds=8, amp=.013, nu=190, nv=170, seed=4, crush=.0115, inside=("pauldron",), mat="ClothA", lining=None, back=.8, narrow=0., laces=0, side="", hole=.070, **k):
        """Wide sleeve from under the shoulder plates to the forearm, crushed at the elbow, hanging under the arm. Left one, then its mirror."""
        n0 = len(s.P); a, b = s.arm, s.fore; ca = a.at(np.linspace(v0, .86, 8)); cb = b.at(np.linspace(.12, v1, 7)); sh = s.b.j["upperarm_l"]; pre = np.array([sh + A(-.066, -.006, .000), sh + A(-.030, -.004, .000)]) if hole else np.zeros((0, 3)); ctl = ca[0][ca[0][:, 0] > sh[0] + .012] if hole else ca[0]; P = curve(np.concatenate([pre, ctl, cb[0]]), nv); T = unit(np.gradient(P, axis=0)); q = np.linspace(0, 1, nv); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) / np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); el = s.b.j["lowerarm_l"]; ve = float(q[np.linalg.norm(P - el, axis=1).argmin()]); rad = np.interp(q, [0, ve, 1], [ca[3][0].max(), .062, .050]) + r0; rad = rad * (1 - narrow * smooth(.16, .0, q)); sx = (P - sh) @ unit(el - sh); rad = lerp(hole, rad, smooth(-.03, .07, sx)) if hole else rad; d = unit(-UP * .6 + A(0, back, 0)); D = unit(d - T * (T @ d)[:, None]); S_ = np.cross(T, D); th = np.linspace(0, 2 * PI, nu); u, v = np.linspace(0, 1, nu)[:, None], q[None]; hang = .5 + .5 * np.cos(th)[:, None]; low = smooth(ve - .05, 1, v)
        p = pleats(u, v, folds, seed, .4, sway=.25, closed=True); w = fbm(np.stack(np.broadcast_arrays(np.cos(th)[:, None], np.sin(th)[:, None], v * 3), -1), .9, seed); r = rad[None] + flare * low ** 1.5 + amp * p * smooth(.0, .9, v) + crush * (np.maximum(1 - np.abs(np.sin((v * 8.5 + .8 * w + .42 * np.sin(th)[:, None] + .2) * PI)) ** .85, .9 * (1 - np.abs(np.sin((v * 7.3 - .7 * w - .50 * np.sin(th)[:, None]) * PI)) ** .85)) - .25) * (np.exp(-((v - ve) / .17) ** 2) + .30 * smooth(.0, .3, v) * smooth(1, .75, v)) * (1.15 - .60 * hang)
        G = P[None] + D[None] * (np.cos(th)[:, None] * r)[..., None] + S_[None] * (np.sin(th)[:, None] * r)[..., None] + (D[None] * .72 + d * .28) * (drop * low ** 1.9 * hang ** 1.3)[..., None] + T[None] * (.030 * low ** 2 * hang)[..., None]; G[-1] = G[0]; G = relax(G, 1); G[-1] = G[0]; ax = unit(P[-1] - P[0])
        tr = [p for p in s.P if p["by"] in inside and p["V"][:, 0].min() > 0]
        if tr: G = s.fit_in(G, P, s.bvh(tr), .0050); G[-1] = G[0]
        def wt(V):
            t = smooth(-.05, .055, (V - el) @ ax)[:, None]; W = np.zeros((len(V), len(s.gn))); W[:, s.gn.index("upperarm_l")] = 1 - t[:, 0]; W[:, s.gn.index("lowerarm_l")] = t[:, 0]
            # The head of the sleeve is sewn in the armhole: there it stays with the shoulder.
            if hole: f = smooth(-.035, .085, (V - sh) @ unit(el - sh))[:, None]; W = W * f; W[:, s.gn.index("clavicle_l")] += (1 - f[:, 0]) * .72; W[:, s.gn.index("spine_05")] += (1 - f[:, 0]) * .28
            return W
        s.cloth(G, mat, wt, **{**dict(closed=True, edges="V", band=.028, hem=0, size=.0075, lining=lining, tag="sleeve", dirt=lambda u, v: .10 + .5 * smooth(.8, 1, v) + 0 * u, sway=lambda u, v: .25 * smooth(ve, 1, v) + 0 * u, out=P[nv // 2]), **k})
        if laces:  # Leather points that tie the sleeve to the harness.
            net = s.last; ax0 = unit(a.C[0] - a.C[-1]); wa = s.rigid(["upperarm_l"])
            for u_ in (np.arange(laces) + .5) / laces:
                p_, n_ = s.pick([u_], [.035]); p_, n_ = p_[0], n_[0]; t_ = unit(np.cross(n_, ax0)); s.stamp(PROP("eyelet"), [p_ + n_ * .0006], [n_], "Rivet", wa, scale=.0042); s.tube(curve([p_ - n_ * .002, p_ + n_ * .0045 + ax0 * .004, p_ + n_ * .0030 + ax0 * .016, p_ - n_ * .010 + ax0 * .034], 14), .0017, "Leather", wa, 7)
                for e_ in (-1, 1): s.tube(curve([p_ + n_ * .0040 + ax0 * .006, p_ + n_ * .0080 + t_ * e_ * .009 + ax0 * .010, p_ + n_ * .0070 + t_ * e_ * .013 - ax0 * .002, p_ + n_ * .0050 + t_ * e_ * .010 - ax0 * (.020 + .006 * e_)], 16), .0014, "Leather", wa, 6)
            s.last = net
        q_ = s.P[n0:]
        if side != "l": s.mirror(n0)
        if side == "r": s.P[n0:] = s.P[n0 + len(q_):]
    def cloak(s, z=1.462, length=1.18, pin=(.122, .112, 1.508), corner=(.192, .172, 1.392), sag=.052, up=.17, gather=.0065, swag=.016, tree=None, **k):
        """Cape hung from two pins behind the shoulders: gathered under them, swagged between them, its corners falling outside. Returns the net and the two pins."""
        zz = A(1.56, 1.50, 1.44, 1.32, 1.20, 1.06, .95, .80, .50, .05); bk = A(.105, .130, .158, .180, .165, .158, .182, .172, .150, .145); sd = A(.150, .185, .205, .212, .212, .213, .214, .215, .218, .22); E = Loft(np.stack([zz * 0, zz * 0 - .010, zz], 1), F_, np.stack([bk * 0 + .15, bk, sd, sd], 1), sq=.95, side=(1, 0, 0)); k = {**dict(a0=100, a1=260, open_=(16, 16), off=.022, spread=.105, folds=11, amp=(.010, .066), nu=340, under=.30, wr=.0045, power=1.25, pins=(up, 1 - up), nv=130), **k}; G = s.drapery(E, z, length, **k); nu, nv = G.shape[:2]; u, v = np.linspace(0, 1, nu), np.linspace(0, 1, nv); e = np.sign(G[0, 0, 0]); p, c = A(*pin), A(*corner); m = lambda q: q * [-1, 1, 1]
        out = curve([c, lerp(c, p, .5) + (.006, .006, .008), p], 60); mid = curve([p, (p[0] * .52, p[1] + .040, p[2] - sag * .72), (0, p[1] + .052, p[2] - sag), (-p[0] * .52, p[1] + .040, p[2] - sag * .72), m(p)], 120); T = np.zeros((nu, 3)); at = lambda K, t: np.stack([np.interp(t, np.linspace(0, 1, len(K)), K[:, j]) for j in range(3)], 1); a = u <= up; b = u >= 1 - up; o = ~(a | b); T[a] = at(out, 1 - (1 - u[a] / up) ** 1.5); T[b] = m(at(out, 1 - (1 - (1 - u[b]) / up) ** 1.5)); x = (u[o] - up) / (1 - 2 * up); T[o] = at(mid, lerp(x, .5 - .5 * np.cos(x * PI), .62)); T = T * [e, 1, 1]
        near = np.exp(-((u - up) / .10) ** 2) + np.exp(-((u - 1 + up) / .10) ** 2); K = (1 - smooth(0, .34, v)) ** 1.3; G = G + (T - G[:, 0])[:, None] * K[None, :, None]; d = unit((G - A(0, -.01, 0)) * [1, 1, 0]); G = G + d * (gather * near[:, None] * np.sin(u * 2 * PI * 38)[:, None] * np.exp(-v / .13)[None] * smooth(0, .015, v)[None])[..., None]
        y = np.clip((u - up) / (1 - 2 * up), 0, 1)[:, None]; dep = v[None] + .11 * (2 * y - 1) ** 2; G = G + d * (swag * np.maximum(0, np.sin(2 * PI * dep / .085)) ** 1.4 * np.sin(y * PI) ** .7 * np.exp(-((v[None] - .07) / .085) ** 2) * smooth(.004, .03, v)[None])[..., None]; G = relax(G, 1)
        if tree is not None: G = relax(s.clear(G, tree, .007), 1)
        return G, (G[int(up * (nu - 1)), 1], G[int((1 - up) * (nu - 1)), 1])
    def roll(s, P, r, mat="Hem", w=None, twist=60, strands=3, wrap=None, **k):
        """Twisted roll of cloth or cord along a line, to finish the top of a cape or a hood."""
        P = curve(P, max(24, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / .006))); T = unit(np.gradient(P, axis=0)); a = unit(np.cross(T, UP + .001)); b = np.cross(T, a); al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for i in range(strands): q = al * twist + 2 * PI * i / strands; s.tube(P + (np.cos(q)[:, None] * a + np.sin(q)[:, None] * b) * r * .52, r * .62, mat, w, 8, **k)
    def panel(s, P, length, flare=1.25, nu=34, nv=46, push=.05, pleats=4, amp=.010, frames=50, key="panel", bend=.8, wind=(0, 0, 0), extra=(), slope=0., N=None, calm=0.):
        """Net of a cloth hanging from a line of points, dropped on the legs."""
        P = curve(P, nu); N = unit((P - P.mean(0)) * [1, 1, 0] + (F_ if P[:, 1].mean() < 0 else -F_) * .25) if N is None else N; u = np.linspace(0, 1, nu); G = np.zeros((nu, nv, 3)); m = P.mean(0); G = np.stack([m + (P - m) * [lerp(1, flare, q), lerp(1, flare, q), 1] + N * (push * q ** .7 + amp * (.4 + q) * np.sin(u * 2 * PI * pleats + 1.5 * q) * (1 - calm * np.exp(-((u - .5) / .20) ** 2)))[:, None] - UP * (length * q * (1 + slope * (u - .5)))[:, None] for q in np.linspace(0, 1, nv)], 1); pin = np.zeros((nu, nv)); pin[:, 0] = 1; pin[:, 1] = .5
        return drape_net(G, pin, colliders=s.col + list(extra), frames=frames, key=key, bend=bend, wind=wind, mass=.3)
    def plume(s, C, length=.055, n=430, mat="Plume", w="head", width=.0038, up=(0, 0, 1), droop=.9, seed=1, sway=.5, core=.0016, tip=.35, lay=.55, uvc=8):
        """Ostrich feather: a bent quill with fine drooping barbs on both sides."""
        rng = np.random.default_rng(seed); C = curve(C, 60); T = unit(np.gradient(C, axis=0)); s.tube(C, core * np.linspace(1.3, .4, 60), mat, w, 5, weark=0); V, L, U, Sw, Nv, Oc = [], [], [], [], [], []; m = 5
        for i in range(n * 2):
            k = (i // 2 + rng.uniform(0, .9)) / n; e = 1 if i % 2 else -1; j = min(59, int(k * 59)); p, t = C[j], T[j]; o_ = unit(np.cross(t, A(*up)) + rng.normal(size=3) * .22); d = unit(o_ * e * (1 - lay * .5) + t * lay + A(*up) * rng.uniform(-.1, .45)); ln = length * (.55 + .75 * math.sin(min(1, k * 1.15 + .12) * PI) ** .6) * rng.uniform(.8, 1.15) * (1 if k < .8 else lerp(1, tip + .5, (k - .8) / .2)); x = unit(np.cross(d, np.cross(t, d)) + rng.normal(size=3) * .15); x = unit(t - d * t.dot(d)) if np.linalg.norm(t - d * t.dot(d)) > .1 else x; q = len(V); c = rng.integers(0, uvc); wd = width * rng.uniform(.8, 1.3)
            for y in range(m): z = y / (m - 1); V += [p + x * wd * (g - .5) * (1.15 - .85 * z ** 2.2) for g in (0, 1)]; U += [((c + .25 + .5 * g) / uvc, 1 - z) for g in (0, 1)]; Sw += [(k * .7 + .3 * z) * sway] * 2; Nv += [unit(p - C[j] + A(*up) * .010 + x * .004)] * 2; Oc += [.55 + .45 * z] * 2; p = p + d * ln / (m - 1); d = unit(d + A(0, 0, -1) * droop * (.18 + .5 * z) + t * .06)
            L += [(q + 2 * y, q + 2 * y + 1, q + 2 * y + 3, q + 2 * y + 2) for y in range(m - 1)]
        L = np.array(L); s.add(np.array(V), L.ravel(), np.full(len(L), 4), np.array(U)[L.ravel()], mat, w, sway=np.array(Sw), weark=0, sharp=180., nv=np.array(Nv), occ=np.array(Oc))
    def spur(s):
        """Rowel spur strapped on the heel."""
        n0 = len(s.P); a = s.b.j["foot_l"]; d, q = s.fd, s.fs; o = A(a[0], a[1], 0); f = lambda x, y, z: o + d * x + q * y + UP * z; w = s.rigid(["foot_l"]); s.band(curve([f(.035, .050, .088), f(-.02, .052, .080), f(-.066, .030, .074), f(-.080, 0, .073), f(-.066, -.030, .074), f(-.02, -.052, .080), f(.035, -.050, .088)], 40), None, .013, .004, "Trim", w); s.tube(curve([f(-.078, 0, .074), f(-.100, 0, .078), f(-.122, 0, .070)], 12), np.linspace(.0062, .0042, 12), "Trim", w, 10); c = f(-.128, 0, .066); th = np.linspace(0, 2 * PI, 17)[:-1]; R = np.where(np.arange(16) % 2, .0065, .0180); P = [c + d * math.cos(t) * r + UP * math.sin(t) * r for t, r in zip(th, R)]
        V = np.array([p + q * e * (.0008 if i % 2 else .0004) for e in (-1, 1) for i, p in enumerate(P)] + [c - q * .0026, c + q * .0026]); F = [(i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i) for i in range(16)] + [((i + 1) % 16, i, 32) for i in range(16)] + [(16 + i, 16 + (i + 1) % 16, 33) for i in range(16)]; ob = mesh_ob(V, F); me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); s.take(ob, "Metal", w, sharp=20.); s.stamp(PROP("stud"), [c + q * .002, c - q * .002], [q, -q], "Rivet", w, scale=.0035)
        for e in (-1, 1): s.stamp(PROP("stud"), f(.032, e * .054, .088), q * e, "Rivet", w, scale=.006)
        P = curve([f(.032, .056, .088), f(.050, .040, .112), f(.054, 0, .124), f(.050, -.040, .112), f(.032, -.056, .088)], 30); s.band(P, None, .014, .0028, "Leather", w); s.mirror(n0)
    def mane(s, C, r0, r1, n, length, width=.0042, mat="Fur", w="head", droop=.5, seed=1, lay=.55, N0=None, spread=PI, sway=.3, uvc=8):
        """Hair or fur cards growing from a curve."""
        rng = np.random.default_rng(seed); C = np.asarray(C, float); T = unit(np.gradient(C, axis=0)); V, L, U, Sw, Wr, Nv, Oc = [], [], [], [], [], [], []; m = 5
        for i in range(n):
            hue = rng.uniform(-.25, .2); k = rng.uniform(0, len(C) - 1.001); a = int(k); f = k - a; p, t = C[a] * (1 - f) + C[a + 1] * f, unit(T[a] * (1 - f) + T[a + 1] * f); g = k / (len(C) - 1); r = lerp(r0, r1, g); u = A(*N0) if N0 is not None else UP; u = unit(u - t * u.dot(t)); b = np.cross(t, u); q = rng.uniform(-spread, spread); d = u * math.cos(q) + b * math.sin(q); ln = length * rng.uniform(.7, 1.15) * (1 if np.ndim(length) == 0 else 1); x = unit(np.cross(d, t)); dr = unit(d * (1 - lay) + t * lay + rng.normal(size=3) * .12); pos = p + d * r; c = rng.integers(0, uvc); wd = width * rng.uniform(.75, 1.2); o = len(V)
            for y in range(m): z = y / (m - 1); V += [pos + x * wd * (e - .5) * (1.1 - .85 * z ** 2) for e in (0, 1)]; U += [((c + .25 + .5 * e) / uvc, 1 - z * .9) for e in (0, 1)]; Sw += [z * z * sway] * 2; Wr += [min(1, max(0, z ** 1.6 * .8 + hue * min(1, z * 3)))] * 2; Nv += [unit(d + x * hue * 1.5 + u * .2)] * 2; Oc += [.40 + .60 * z ** .6] * 2; pos = pos + dr * ln / (m - 1); dr = unit(dr - UP * droop * .35)
            L += [(o + 2 * y, o + 2 * y + 1, o + 2 * y + 3, o + 2 * y + 2) for y in range(m - 1)]
        L = np.array(L); s.add(np.array(V), L.ravel(), np.full(len(L), 4), np.array(U)[L.ravel()], mat, w, sway=np.array(Sw), wear=np.array(Wr), weark=0, sharp=180., nv=np.array(Nv), occ=np.array(Oc))
    def brush(s, C, N, half, length, n, width=.0034, mat="Plume", w="head", lean=.10, jit=.09, sway=.35, seed=1, droop=.0, seg=4, uvc=8, clump=26):
        """Upright horsehair planted along a ridge: C points, N directions, half width of the row, length one value or one per point."""
        rng = np.random.default_rng(seed); C, N = np.asarray(C, float), unit(np.asarray(N, float)); T = unit(np.gradient(C, axis=0)); L_ = np.broadcast_to(np.asarray(length, float), (len(C),)); k = rng.uniform(0, len(C) - 1.001, n); i = k.astype(int); f = (k - i)[:, None]; g = lambda K: K[i] * (1 - f) + K[i + 1] * f; p, t, m = g(C), unit(g(T)), unit(g(N)); b = unit(np.cross(t, m)); q = rng.uniform(-1, 1, n); p = p + b * (q * half)[:, None] - m * .003
        cl = np.random.default_rng(seed + 1).normal(size=(4096, 2)) * jit; c = (np.floor(k / (len(C) - 1) * clump * 4) * 7 + np.floor((q + 1) * 2.99)).astype(int) % 4096; d = unit(m + t * (lean + cl[c, :1] + rng.normal(size=(n, 1)) * jit * .5) + b * (q[:, None] * .22 + cl[c, 1:] + rng.normal(size=(n, 1)) * jit * .5)); ln = (L_[i] * (1 - f[:, 0]) + L_[i + 1] * f[:, 0]) * rng.uniform(.86, 1.06, n); x = unit(np.cross(d, rng.normal(size=(n, 3)))); hue = rng.uniform(-.25, .20, n); col = rng.integers(0, uvc, n); V, U, Sw, Wr = [], [], [], []
        for y in range(seg + 1): z = y / seg; h = (width * (1 - .80 * z ** 1.6) / 2); V.append(np.stack([p - x * h, p + x * h], 1)); U.append(np.stack([np.stack([(col + a) / uvc, np.full(n, 1 - z * .88)], 1) for a in (.3, .7)], 1)); Sw.append(np.full((n, 2), z * z * sway)); Wr.append(np.repeat(np.clip(z ** 1.8 * .8 + hue * min(1, 3 * z), 0, 1)[:, None], 2, 1)); p = p + d * (ln / seg)[:, None]; d = unit(d - UP * droop * .35)
        V, U, Sw, Wr = np.stack(V, 1).reshape(-1, 3), np.stack(U, 1).reshape(-1, 2), np.stack(Sw, 1).ravel(), np.stack(Wr, 1).ravel(); o = (np.arange(n) * (seg + 1) * 2)[:, None, None]; Q = (o + np.array([[2 * a, 2 * a + 1, 2 * a + 3, 2 * a + 2] for a in range(seg)])[None]).reshape(-1, 4); s.add(V, Q.ravel(), np.full(len(Q), 4), U[Q.ravel()], mat, w, sway=Sw, wear=Wr, weark=0, sharp=180., nv=np.repeat(unit(b * (np.sign(q) * np.abs(q) ** .5 * 1.1 + hue * .8)[:, None] + m * .55), (seg + 1) * 2, 0), occ=np.tile(np.repeat(.45 + .55 * np.linspace(0, 1, seg + 1) ** .6, 2), n))
    def turned(s, prof, mat, c, n, w, size=.004, X=None, sq=1., **k):
        """Turned piece from (radius, height) pairs along the direction n."""
        f = frame(n, X); c = A(*c); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A(*[A(*p) for p in prof]), axis=0), axis=1))]); d /= d[-1]; R, Z = A(*[p[0] for p in prof]), A(*[p[1] for p in prof]); h = (Z.max() + Z.min()) / 2 if R.min() > .001 or np.ptp(Z) > .15 * R.max() else Z.min() - R.max()  # A flat disc looks along n.
        def S(u, v): a, q = np.asarray(u)[:, None] * 2 * PI, np.asarray(v)[None]; r = np.interp(q, d, R); return c + (np.cos(a) * r)[..., None] * f[0] + (np.sin(a) * r * sq)[..., None] * f[1] + (np.interp(q, d, Z) + 0 * a)[..., None] * f[2]
        k = {**dict(edges="", roll=0, back=None, dents=0, respace=False, sharp=32.), **k}; return s.sheet(S, mat, w, closed=True, size=size, out=c + f[2] * h, cuts=d[1:-1], **k)
    def gem(s, c, n, r, mat="Gem", setting="Trim", w=None, h=.55):
        """Round polished stone in its bezel."""
        s.turned([(math.sin(x) * r + .0002, math.cos(x) * r * h) for x in np.linspace(0, PI / 2, 9)], mat, c, n, w, r * .24, glow=lambda u, v: 0 * u + 1.); s.turned([(r * .96, r * .02), (r * 1.02, r * .24), (r * 1.18, r * .20), (r * 1.36, -.25 * r)], setting, c, n, w, r * .24)
    def seal(s, p, n, w, length=.13, strips=2, r=.013, seed=1, tree=None):
        """Oath on parchment held by a wax seal; tree is the plate under it."""
        nn = unit(A(*n))
        def lay(Q, lift):
            if tree is None: return Q + lift[..., None] * nn
            R = Q.copy()
            for i in np.ndindex(Q.shape[:-1]): h = tree.ray_cast(Vector(Q[i] + nn * .06), Vector(-nn), .12); R[i] = (np.array(h[0]) if h[0] is not None else Q[i]) + nn * lift[i]
            return R
        p = lay(A(*p)[None], np.zeros(1))[0]
        rng = np.random.default_rng(seed); n = unit(A(*n)); p = A(*p); x = unit(np.cross(UP, n)); dn = unit(-UP + n * n[2]); a = np.linspace(0, 2 * PI, 25)
        for i in range(strips):
            ph = rng.uniform(0, 6); ln = length * (1 - .22 * i); sl = (i - .5 * (strips - 1)) * .35; wd = length * .19
            def S(u, v): u, v = np.asarray(u)[:, None], np.asarray(v)[None]; return lay(p + ((u - .5) * wd + v * ln * sl * .5 + .002 * np.sin(v * 5 + ph))[..., None] * x + (v * ln - r * .5 + 0 * u)[..., None] * dn, np.broadcast_to(.0015 + i * .0016 + (.003 + .004 * np.sin(v * 7 + ph)) * v * smooth(0, .3, v) + .002 * np.cos((u - .5) * 5) * v + .008 * v ** 3, np.broadcast_shapes(u.shape, v.shape)))
            s.sheet(S, "Paper", w, roll=0, size=.005, thick=.0008, back="full", dents=.0006, edges="", dirt=lambda u, v: .25 + .5 * v ** 2, tear=lambda u, v, G: v > .93 + .06 * noise3(G, .006, 4 + i), sway=lambda u, v: v ** 2 * .35)
        def W(u, v): t, q = np.asarray(u)[:, None] * 2 * PI, np.asarray(v)[None]; rr = r * q * (1 + (.10 * np.sin(3 * t + 1) + .06 * np.sin(7 * t)) * q ** 3) + .0003; h = .0050 * (1 - .75 * smooth(.62, .74, q) + .55 * smooth(.74, .84, q) - .8 * smooth(.88, 1, q)) + .0011 * np.cos(4 * t) * smooth(.15, .3, q) * smooth(.6, .45, q); return p + (np.cos(t) * rr)[..., None] * x + (np.sin(t) * rr)[..., None] * dn + (h + .003)[..., None] * n
        s.sheet(W, "Wax", w, closed=True, edges="", roll=0, size=.0017, back=None, dents=0, out=p - n * .1)
    def favour(s, L, v, off=.012, mat="ClothC", w=None, width=.030, tails=(.20, .15), ang=60, seed=2):
        """Ribbon knotted around an arm, given by someone."""
        w = w or s.rigid(); rng = np.random.default_rng(seed); th = np.linspace(-PI, PI, 60) + ang * DEG; P = np.array([L([t], [v + .012 * math.sin(2 * t)], off)[0, 0] for t in th]); Q = np.array([L([t], [v], off + .02)[0, 0] for t in th]); T = unit(np.gradient(P, axis=0)); N = unit(Q - P); B = np.cross(N, T); f = lambda u, v_: np.stack([[P[min(59, int(round(a * 59)))] + B[min(59, int(round(a * 59)))] * (b - .5) * width * (1 - .55 * abs(2 * a - 1) ** 6) + N[min(59, int(round(a * 59)))] * .0022 * math.sin(b * 9 + 3 * math.sin(a * 11)) for b in v_] for a in u]); s.sheet(surf(f(np.linspace(0, 1, 60), np.linspace(0, 1, 9))), mat, w, roll=0, hem=.003, size=.0045, thick=.0016, back="full"); c, n, t = P[0] + N[0] * .004, N[0], T[0]; dn_ = unit(L.C[-1] - L.C[0])
        s.sheet(lambda u, v_: (lambda a, b: c + (np.sin(b) * np.cos(a) * .013 * (1 + .15 * np.sin(3 * a)))[..., None] * t + (np.sin(b) * np.sin(a) * .015)[..., None] * B[0] + (np.cos(b) * .010)[..., None] * n)(np.asarray(u)[:, None] * 2 * PI, .05 + np.asarray(v_)[None] * (PI - .1)), mat, w, closed=True, edges="", roll=0, back=None, size=.0035, relief=lambda u, v_, e, G: .0012 * np.sin(u * 2 * PI * 5 + v_ * 6))
        for i, ln in enumerate(tails):
            e = -1 if i else 1; ph = rng.uniform(0, 6)
            def S(u, v_): u, v_ = np.asarray(u)[:, None], np.asarray(v_)[None]; x = (u - .5) * width * (.35 + .65 * smooth(0, .3, v_)); return c + (e * .010 * smooth(0, .15, v_) + e * v_ * .035 + x)[..., None] * t + (n * .004 + 0) + (.007 * np.sin(v_ * 9 + ph + u * 1.5) * smooth(0, .3, v_) + .012 * v_)[..., None] * n + (v_ * ln + .006 * np.abs(u - .5) * 2 * smooth(.9, 1, v_))[..., None] * dn_
            s.sheet(S, mat, w, roll=0, hem=.003, edges="uU", size=.0055, thick=.0014, back="full", tear=lambda u, v_, G: v_ > .90 + .09 * noise3(G, .008, 7 + i), sway=lambda u, v_: v_ ** 2 * .8, dirt=lambda u, v_: .5 * v_)
    # --- Scans, fur, chains ---
    def relic(s, name, c, scale=1., mat="Metal2", w="head", rot=0., keep=None, mirror=False, weark=1., push=0., **k):
        """Scanned object centred at c: x and y on the middle of its box, z on its top."""
        V, F = scan(name); lo, hi = V.min(0), V.max(0); V = V - A((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]); a, b = math.cos(rot), math.sin(rot); V = np.stack([V[:, 0], V[:, 1] * a - V[:, 2] * b, V[:, 1] * b + V[:, 2] * a], 1) * scale * ([-1, 1, 1] if mirror else [1, 1, 1]) + A(*c); F = F[:, ::-1] if mirror else F
        if keep is not None: F = F[keep(V)[F].all(1)]
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ax = np.abs(fn).argmax(1); la = np.repeat(ax, 3); L = F.ravel(); U = np.stack([np.where(la == 0, V[L, 1], V[L, 0]), np.where(la == 2, V[L, 1], V[L, 2])], 1); m = mat if isinstance(mat, str) else np.array([s.slot(x) for x in mat[0]])[scan_mark(name) if mat[1] == "mark" else mat[1](V[F].mean(1), unit(fn))]; return s.add(V, L, np.full(len(F), 3), U, m, w, weark=weark, sharp=60., **k)
    def pelt(s, S, n, length=.06, width=.03, mat="Fur", w=None, lift=.35, droop=.5, seed=1, uvc=8, seg=4, flow=(0, 1), jit=.35, sway=.25, gate=None, taper=1., curl=0., rows=0, size_v=None, out=None, blades=0):
        """Cards of fur or feathers planted on a surface S(u, v), lying along v. rows arranges them in overlapping rows."""
        vane = "Feather" in mat or "Leaf" in mat; uvc = 4 if vane else uvc  # Four feathers or four leaves share a texture, eight locks of fur do.
        rng = np.random.default_rng(seed); gu, gv = np.linspace(0, 1, 60), np.linspace(0, 1, 40); G = S(gu, gv); D = np.gradient(G, axis=1) * flow[1] + np.gradient(G, axis=0) * flow[0]; D = unit(D); N = unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))); c = G.reshape(-1, 3).mean(0) if out is None else A(*out); N = N if (N * (G - c)).sum() > 0 else -N
        if rows: r = np.repeat(np.arange(rows), int(n / rows)); q = np.tile(np.arange(int(n / rows)), rows); uu = ((q + .5 * (r % 2) + rng.uniform(-.2, .2, len(q))) / int(n / rows)) % 1; vv = (r + rng.uniform(-.12, .12, len(r))) / rows
        else: uu, vv = rng.random(n), rng.random(n)
        o_ = np.argsort(-vv); uu, vv = np.clip(uu[o_], 0, 1), np.clip(vv[o_], 0, 1)
        if gate is not None: k = gate(uu, vv) > rng.random(len(uu)); uu, vv = uu[k], vv[k]
        x, y = uu * 59, vv * 39; i, j = np.minimum(x.astype(int), 58), np.minimum(y.astype(int), 38); a, b = (x - i)[:, None], (y - j)[:, None]; bl = lambda K: (K[i, j] * (1 - a) + K[i + 1, j] * a) * (1 - b) + (K[i, j + 1] * (1 - a) + K[i + 1, j + 1] * a) * b
        P, d, m = bl(G), unit(bl(D)), unit(bl(N)); t = unit(np.cross(d, m))
        if blades:  # Tufts of fine tapered hairs which meet at the tip.
            o = np.tile(np.linspace(-.5, .5, blades), len(P)) + rng.uniform(-.12, .12, len(P) * blades); P, d, m, t = (np.repeat(x, blades, 0) for x in (P, d, m, t)); vv = np.repeat(vv, blades); P = P + t * (o * width)[:, None] + d * (rng.uniform(-.25, .25, len(P)) * length * .4)[:, None]; base_an = np.repeat(rng.normal(size=len(P) // blades) * jit, blades) - o * width / length * 1.1 + rng.normal(size=len(P)) * .10; taper = .12
        an = base_an if blades else rng.normal(size=len(P)) * jit; d = d * np.cos(an)[:, None] + t * np.sin(an)[:, None]; t = unit(np.cross(d, m)); ln = length * rng.uniform(.75, 1.2, len(P)) * (1 if size_v is None else size_v(vv)); wd = (width / blades * 1.15 if blades else width) * rng.uniform(.8, 1.2, len(P)); el = lift * rng.uniform(.6, 1.4, len(P)); col = rng.integers(0, uvc, len(P)); V, U, Sw, Wr = [], [], [], []; hue = rng.uniform(-.28, .22, len(P)); hue = np.repeat(hue[::blades], blades)[:len(P)] * .7 + hue * .3 if blades else hue; pos = P - m * .002; dr = unit(d + m * el[:, None]); M = len(P); tw = rng.normal(size=M) * .25
        nc = 3 if vane else 2; sd_ = [-.62, 0., .62] if vane else [-.55, .55]  # A feather is folded along its shaft.
        for q in range(seg + 1):
            z = q / seg; h = (wd * (1 - (1 - taper) * z) / 2)[:, None]; tt = unit(t + m * (tw * (1 + z))[:, None]); V += [np.stack([pos - tt * h, pos + unit(m - dr * (m * dr).sum(1, keepdims=True)) * h * (.30 + .10 * z), pos + tt * h] if vane else [pos - tt * h, pos + tt * h], 1)]; a_, b_, c_ = (.3, .7, .88) if blades else (.02, .98, .98); U += [np.stack([np.stack([(col + x_) / uvc, np.full(M, 1 - z * c_)], 1) for x_ in ((a_, .5, b_) if vane else (a_, b_))], 1)]; Sw.append(np.full((M, nc), z * z * sway)); Wr.append(np.repeat(np.clip(z ** 1.6 * .85 + hue * min(1, z * 3), 0, 1)[:, None], nc, 1)); pos = pos + dr * (ln / seg)[:, None]; dr = unit(dr + A(0, 0, -1) * droop * .3 - m * (el * .35 + curl)[:, None])
        V = np.stack(V, 1).reshape(-1, 3); U = np.stack(U, 1).reshape(-1, 2); Sw = np.stack(Sw, 1).ravel(); Wr = np.stack(Wr, 1).ravel(); z_ = np.tile(np.repeat(np.linspace(0, 1, seg + 1), nc), M); Nv = unit(np.repeat(m + t * (tw * .8)[:, None] + d * .15, (seg + 1) * nc, 0) + (np.repeat(t, (seg + 1) * nc, 0) * np.tile(sd_, M * (seg + 1))[:, None] if vane else 0.) + d.repeat((seg + 1) * nc, 0) * (z_ * .35)[:, None]); o = (np.arange(M) * (seg + 1) * nc)[:, None, None]; L = (o + np.array([[nc * q + c, nc * q + c + 1, nc * q + nc + c + 1, nc * q + nc + c] for q in range(seg) for c in range(nc - 1)])[None]).reshape(-1, 4); W = s.wt(w, P); return s.add(V, L.ravel(), np.full(len(L), 4), U[L.ravel()], mat, np.repeat(W, (seg + 1) * nc, 0), sway=Sw, wear=Wr, weark=0, sharp=180., nv=Nv, occ=.38 + .62 * z_ ** .8)
    def chain(s, P, r=.0055, mat="Metal", w="pelvis", end=None, hook=True):
        """Real links along a line."""
        P = np.asarray(P, float)
        if hook: n_ = unit((P[0] - A(0, -.01, 0)) * [1, 1, 0]); s.stamp(PROP("stud"), [P[0] + n_ * .001], [n_], mat, w, scale=r * 1.15); s.stamp(PROP("ring"), [P[0] + n_ * r * .9 - UP * r * 1.2], [n_ + UP * .35], mat, w, scale=r * 1.35)  # Staple and ring that hold it.
        P = np.asarray(P, float); ln = np.linalg.norm(np.diff(curve(P, 60), axis=0), axis=1).sum(); n = max(3, int(ln / (r * 2.5))); C = curve(P, n); T = unit(np.gradient(C, axis=0)); N0 = unit(np.cross(T, A(.3, .9, .2))); N1 = np.cross(T, N0); N = np.where((np.arange(n) % 2 == 0)[:, None], N0 + N1 * .35, N1 - N0 * .35); s.stamp(PROP("link"), C, N, mat, w, scale=r, X=T, sharp=80.); return C
    # --- Garments ---
    def laid(s, tree, P, d=(0, 1, 0), lift=.006, far=.25):
        """Moves a line of points onto the pieces it would cross, seen along d."""
        P = np.asarray(P, float).copy(); d = unit(A(*d))
        for i, p in enumerate(P):
            h = tree.ray_cast(Vector(p - d * far), Vector(d), far * 2)
            if h[0] is not None and h[3] - far < lift: P[i] = np.array(h[0]) - d * lift
        return P
    def coat(s, by, off=.004, first=1):
        """Outer faces of rigid pieces already built, as colliders for cloth; `first` keeps that many pieces of each kind."""
        o = [p for p in s.P if p["by"] == by and "grid" in p][:first]; return [(p["V"], p["L"][:p["grid"] * 4].reshape(-1, 4).tolist(), off) for p in o]
    def coif(s, R, v0=.0, v1=1., zig=.10, n=11, mat="Mail", folds=.006):
        """Curtain of mail from the helm down over the collar; R lists (z, y, front, back, side)."""
        R = np.array(R, float); L = Loft(np.stack([R[:, 0] * 0, R[:, 1], R[:, 0]], 1), F_, np.stack([R[:, 2], R[:, 3], R[:, 4], R[:, 4]], 1), sq=.97, side=(1, 0, 0)); lo = lambda u: v1 - zig * (1 - np.abs(((np.asarray(u) * n) % 1) * 2 - 1))
        w = lambda V: (lambda a, b: {"head": a, "neck_01": (1 - a) * (1 - b), "spine_05": (1 - a) * b})(smooth(1.555, 1.635, V[:, 2]), smooth(1.545, 1.50, V[:, 2])); s.sheet(L.patch(-PI, PI, v0, lo), mat, w, closed=True, edges="", roll=0, size=.0055, back=None, dents=.0006, relief=lambda u, v, e, G: folds * v ** 1.3 * (np.sin(u * 2 * PI * 9 + 2.4 * noise3(G, .09)) + .4 * np.sin(u * 2 * PI * 17 + 1)), weark=.2, tag="soft"); return L
    def bodycol(s, off=.004): return (s.b.sv, s.b.sf, off)
    def slack(s, L, v0, v1, ease=.012, squash=.10, a0=None, a1=None, nu=56, nv=60, frames=36, key="sleeve", bend=.35, mass=.25, col=None, twist=0., gather=0., pinrows=2, noise=.004, move=None, gravity=1., tension=14.):
        """Tube of cloth around a loft whose ends come closer: it wrinkles by itself. Returns a closed net (or an open one between two angles)."""
        closed = a0 is None; th = np.linspace(0, 2 * PI, nu + 1)[:-1] if closed else np.linspace(a0, a1, nu); t = np.linspace(0, 1, nv); e = ease(t) if callable(ease) else np.full(nv, ease); G = L(th, v0 + (v1 - v0) * t, 0.); C = L.at(v0 + (v1 - v0) * t)[0]; D = unit(G - C[None]); G = G + D * e[None, :, None]; G = G + D * (noise * fbm(G, .05, 3))[..., None]; ax = C[-1] - C[0]; m = (squash * (t - .5))[None, :, None] * ax; M = G - m if move is None else move(G); pin = np.zeros((nu, nv)); pin[:, :pinrows] = 1; pin[:, -pinrows:] = 1
        if gather: pin[:, pinrows:-pinrows] = 0
        R = drape(G.reshape(-1, 3), net_faces(nu, nv, closed), pin.reshape(-1), colliders=[s.bodycol()] if col is None else col, frames=frames, mass=mass, bend=bend, tension=tension, gravity=gravity, key=key, pinned_move=M.reshape(-1, 3), quality=7).reshape(nu, nv, 3); return np.concatenate([R, R[:1]]) if closed else R
    def skirt(s, z=1.02, length=.80, a0=None, a1=None, r=None, flare=.16, folds=11, amp=(.004, .034), nu=132, nv=70, frames=45, key="skirt", bend=.4, seed=2, off=.016, wind=(0, 0, 0), extra=(), push=None):
        """Skirt of a robe or a coat, closed or open between two angles, simulated on the legs."""
        L = r or s.fauld_loft(); closed = a0 is None; th = np.linspace(0, 2 * PI, nu + 1)[:-1] if closed else np.linspace(a0, a1, nu) * DEG; u = np.linspace(0, 1, nu); rng = np.random.default_rng(seed); ph = np.cumsum(rng.uniform(.6, 1.4, folds + 1)); ph = np.interp(np.arange(nu) / nu if closed else u, np.linspace(0, 1, folds + 1), (ph - ph[0]) / (ph[-1] - ph[0]) * folds * 2 * PI); G = np.zeros((nu, nv, 3)); T = L(th, [s.zv(L, z)], off)[:, 0]; D = unit((T - A(0, -.012, z)) * [1, 1, 0]); vr = 1 + .4 * np.sin(th * 2 + seed)
        for i, q in enumerate(np.linspace(0, 1, nv)): am = lerp(amp[0], amp[1], q ** .9) * vr; G[:, i] = T + D * (flare * q ** 1.05 + am * (1 + np.sin(ph)))[:, None] + np.stack([-D[:, 1], D[:, 0], D[:, 0] * 0], 1) * (np.cos(ph) * am * .5)[:, None] - UP * length * q + (push(q, th) if push else 0)
        pin = np.zeros((nu, nv)); pin[:, 0] = 1; pin[:, 1] = .6; return drape_net(G, pin, closed=closed, colliders=[s.bodycol(.008)] + list(extra), frames=frames, key=key, bend=bend, mass=.3, wind=wind, air=2.)
    def fauld_loft(s, grow=0.):
        z = A(1.16, 1.10, 1.05, 1.00, .95, .90, .84, .76); R = np.stack([A(.128, .122, .130, .140, .146, .148, .148, .146), A(.112, .108, .118, .134, .148, .152, .148, .140), A(.158, .150, .162, .178, .190, .196, .198, .196), A(.158, .150, .162, .178, .190, .196, .198, .196)], 1) + grow; return Loft(np.stack([z * 0, np.full(8, -.010), z], 1), F_, R, sq=.92, side=(1, 0, 0))
    def hood(s, z=1.655, rim=-.105, w=.118, h=.185, deep=.165, point=.05, sag=.03, low=1.50, nu=64, nv=44, ease=1.1, frames=30, key="hood", open_=.0, bend=.7, back=.06, sim=True, fold=.010):
        """Hood: arches from the face opening to the back of the head, relaxed on a round head."""
        c = A(0, .0, z); u = np.linspace(-1, 1, nu); G = np.zeros((nu, nv, 3))
        for i, q in enumerate(np.linspace(0, 1, nv)):
            y = lerp(rim, deep, q); sh = math.sqrt(max(0, 1 - max(0, (q - .45) / .55) ** 2.2)); ww, hh = w * (1 + .10 * math.sin(q * PI)) * (sh * .93 + .07), h * (1 + .06 * math.sin(min(1, q * 1.6) * PI)) * (sh * .90 + .10) - sag * q ** 2; a = u * (PI / 2); x = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .78 * ww; zz = np.cos(a) ** .72 * hh; dn = np.maximum(0, np.abs(u) - .62) / .38; zz = zz - dn ** 1.1 * (z - low) * lerp(1, .80, q); x = x * (1 - .22 * dn * (1 - q) - .10 * dn) ; yy = y + (np.cos(a) * .02 * (1 - q)) * -1 + dn * (.03 * (1 - q) - back * q * .3) + point * q ** 3 * np.cos(a); rip = fold * np.sin(u * 9 + q * 7) * smooth(.12, .5, q) * smooth(1, .8, q) + fold * .6 * np.sin(q * 21 + 2 * u) * smooth(.2, .5, np.abs(u)); G[:, i] = c + np.stack([x * (1 + rip * 5), yy, zz + rip * .6], 1)
        if not sim: return G
        pin = np.zeros((nu, nv)); pin[:, 0] = 1; pin[:, 1] = .7; pin[:3] = 1; pin[-3:] = 1; pin[:, -1] = .8; th = np.linspace(0, 2 * PI, 25)[:-1]; E = np.stack([A(0, -.012, z - .02) + np.stack([np.sin(t) * np.cos(th) * .092, np.sin(t) * np.sin(th) * .115, np.full(24, math.cos(t) * .150)], 1) for t in np.linspace(.05, PI - .05, 16)], 1); return drape_net(G, pin, colliders=[(E.reshape(-1, 3), net_faces(24, 16, True).tolist(), .006)], frames=frames, key=key, bend=bend, mass=.2)
    def mantle(s, z0=1.535, r0=(.092, .085, .098), r1=(.205, .185, .300), drop=.24, nu=120, nv=46, amp=.012, folds=13, key="mantle", frames=40, bend=.5, seed=3, off=.012, extra=(), dag=0., cy=.006, a0=None, a1=None):
        """Short cape or cowl around the shoulders, laid on the body."""
        closed = a0 is None; th = np.linspace(0, 2 * PI, nu + 1)[:-1] if closed else np.linspace(a0, a1, nu) * DEG; rng = np.random.default_rng(seed); ph = np.cumsum(rng.uniform(.6, 1.4, folds + 1)); ph = np.interp(np.arange(nu) / nu, np.linspace(0, 1, folds + 1), (ph - ph[0]) / (ph[-1] - ph[0]) * folds * 2 * PI); c, n = np.cos(th), np.sin(th); G = np.zeros((nu, nv, 3)); f = lambda R: np.sqrt(1 / ((c / np.where(c > 0, R[0], R[1])) ** 2 + (n / R[2]) ** 2))
        for i, q in enumerate(np.linspace(0, 1, nv)): k = min(1, q / .55); d = max(0, (q - .55) / .45); r = lerp(f(r0), f(r1), math.sin(k * PI / 2)) + .02 * d + off + amp * q * (1 + np.sin(ph)); G[:, i] = np.stack([n * r, cy - c * r, z0 + .035 * (1 - k) - .055 * k ** 2 * (1 + .0 * c) - drop * d - .045 * k * np.abs(n) ** 2 * 0 + 0 * c], 1)
        pin = np.zeros((nu, nv)); pin[:, 0] = 1; pin[:, 1] = .6; return drape_net(G, pin, closed=closed, colliders=[s.bodycol(.006)] + list(extra), frames=frames, key=key, bend=bend, mass=.3)
    def scarf(s, z=1.515, r=(.105, .098, .110), h=.075, thick=.034, turns=3, mat="ClothB", w=None, seed=1, wr=.010, cy=.004, droop=.016, sunk=0.):
        """Cloth wound around the neck: soft rim, long folds that start, cross, overlap the next one below and die out."""
        w = w or s.soft(["neck_01", "spine_05", "neck_02"]); rng = np.random.default_rng(seed); N = turns * 3 + 1; p = rng.uniform(0, 6.28, (N, 6)); m = rng.integers(1, 3, N); hh = rng.uniform(.62, 1.15, N); ww = rng.uniform(.8, 1.35, N) / N; H = h * .5 + thick * .75
        def S(u, v):
            a, q = np.broadcast_arrays(np.asarray(u, float)[:, None] * 2 * PI, np.asarray(v, float)[None]); c, n = np.cos(a), np.sin(a); R = np.sqrt(1 / ((c / np.where(c > 0, r[0], r[1])) ** 2 + (n / r[2]) ** 2)); f = lerp(152 * DEG, -74 * DEG, q); pw = lambda x: np.sign(x) * np.abs(x) ** .82; loose = 1 + .16 * np.sin(a * 2 + p[0, 5]) + .10 * np.sin(a * 3 + p[1, 5]); x = thick * (.40 + .70 * pw(np.cos(f)) * loose); zz = H * pw(np.sin(f)) * (1 + .10 * np.sin(a * 2 + p[2, 5])); T = 0 * q
            for j_ in range(N):
                at = .10 + .84 * (j_ + .5) / N + (.085 * np.sin(a + p[j_, 0]) + .040 * np.sin(2 * a + p[j_, 1]) + .012 * np.sin(5 * a + p[j_, 2])) * np.sin(np.clip(q, 0, 1) * PI) ** .4; e = (q - at) / (ww[j_] * (1 + .30 * np.sin(a * 2 + p[j_, 3]))); live = np.clip(.62 + .80 * np.sin(a * m[j_] + p[j_, 4]), 0, 1); live = live * live * (3 - 2 * live); T = T + (hh[j_] * (.26 + .74 * live) * np.where(e < 0, np.exp(-(np.abs(e) / .86) ** 1.7), np.exp(-(np.abs(e) / .27) ** 2.4))) ** 3.2
            d = T ** (1 / 3.2); fine = (np.abs(np.sin(q * 46 + 1.9 * np.sin(a * 2 + p[3, 5]) + 1.1 * np.sin(a * 5 + p[4, 5]))) ** .8 - .5) * np.clip(np.sin(a * 2 + p[5, 5]) * .8 + .5, 0, 1) + .8 * (np.abs(np.sin(a * 13 + q * 9 + 1.6 * np.sin(a * 3 + p[1, 5]))) ** .8 - .55) * np.clip(np.sin(a * 3 + p[2, 4]) - .1, 0, 1); end = np.minimum(1, np.minimum(q, 1 - q) / .10) ** .6
            k = (thick * .92 * d + wr * .30 * fine * (.4 + d)) * end; x = x + np.cos(f) * k; zz = zz + np.sin(f) * k * .85 - droop * np.clip(c, -.35, 1) * (.25 + .75 * q) + .006 * np.sin(a + p[0, 0]); x = x - sunk * smooth(.42, .72, q); return np.stack([n * (R + x), cy - c * (R + x), z + zz], -1)
        return s.sheet(S, mat, w, closed=True, edges="", roll=0, back=None, size=.0034, dents=0, relief=lambda u, v, e, G: wr * .09 * fbm(G, .014, seed + 5), sharp=75., dirt=.2, out=None)
    def shoe(s, L, x, o, toe=0., x0=-.047, x1=.206):
        """The foot as one closed skin: the sections of the loft, ended by a rounded heel and a rounded toe."""
        v0, v1 = (float(np.interp(a, x, L.t)) for a in (x0, x1)); q0, q1 = .10, .80
        def make(a0, a1, b0, b1, off):
            def S(u, v):
                u, v = np.asarray(u, float), np.asarray(v, float); a = lerp(a0, a1, u); lo, hi = (np.broadcast_to(np.asarray(b(u) if callable(b) else b, float), u.shape) for b in (b0, b1)); t = lo[:, None] + (hi - lo)[:, None] * v[None]; G = np.empty(t.shape + (3,))
                for i in range(len(u)):
                    y = np.clip(lerp(v0, v1, np.clip((t[i] - q0) / (q1 - q0), 0, 1)), 0, 1); G[i] = L([a[i]], y, off)[0]
                for m, w, d, dep, ph in ((t < q0, v0, -s.fd, .021 + off, (q0 - t) / q0), (t > q1, v1, s.fd, .040 + toe + off, (t - q1) / (1 - q1))):
                    if m.any(): c = L.at([w])[0][0]; f = ph * PI / 2; r = np.sqrt(np.maximum(0, 1 - np.sin(f) ** 2.3)); E = c + (G - c) * r[..., None] + d * (dep * np.sin(f))[..., None] - UP * (.0050 * np.sin(f) ** 2 * (d @ s.fd > 0))[..., None]; G = np.where(m[..., None], E, G)
                return G
            return S
        return make
    def boot(s, top=.72, mat="Leather", cuff=.045, straps=2, toe=.0, wide=.003, folds=.0035, cap=True, sole=True, heel=.022, laces=False, trim=None):
        """Leather boot: vamp and shaft with ankle folds, turned cuff, straps, stitched toe cap, welted sole."""
        n0 = len(s.P); L, x, hw, c, o = s.foot_loft(toe=toe, wide=wide); K = s.calf; vx = lambda a: float(np.interp(a, x, L.t)); tw = lambda V: (lambda t: {"foot_l": 1 - t, "ball_l": t})(smooth(.10, .17, (V - o) @ s.fd)); fw = s.rigid(["foot_l"]); shoe = s.shoe(L, x, o, toe); s.sheet(shoe(-PI, PI, 0, 1, .004), mat, tw, closed=True, edges="", size=.0052, back=None, dirt=.5, relief=lambda u, v, e, G: folds * .6 * np.sin((G - o) @ s.fd * 330 + 2 * noise3(G, .05)) * np.exp(-((((G - o) @ s.fd) - .115) / .030) ** 2) * smooth(.03, .06, G[..., 2]) + .0012 * fbm(G, .03, 4), dents=.0008)
        a, k = s.b.j["foot_l"], s.b.j["calf_l"]; vt = lambda z: float(np.interp(-z, -K.C[:, 2], K.t)); C = np.array([K.at([vt(z)])[0][0] for z in np.linspace(top * .5 if top > 1 else top, .115, 10)]); C = np.concatenate([C, [o + A(0, .004, .095) - s.fd * .004, o + UP * .06 - s.fd * .010]]); R = [K.at([min(vt(z), .97)])[3][0] + lerp(.012, .013, i / 9) for i, z in enumerate(np.linspace(top, .115, 10))]; R = np.array(R + [A(.052, .052, .044, .044), A(.060, .060, .044, .044)]); S = Loft(C, F_, R, sq=.96, side=(1, 0, 0)); sw = lambda V: (lambda t, q: {"calf_l": (1 - t) * (1 - q), "foot_l": t, "thigh_l": (1 - t) * q})(smooth(.150, .075, V[:, 2]), smooth(.50, .62, V[:, 2]) * .5); rel = lambda u, v, e, G: folds * (np.sin(G[..., 2] * 165 + 2.6 * np.sin(u * 2 * PI + 1) + 2 * noise3(G, .06, 2)) * np.exp(-((G[..., 2] - .150) / .055) ** 2) + .55 * fbm(G * [1, 1, 1.8], .05, 6)); s.sheet(S.patch(-PI, PI, 0, 1), mat, sw, closed=True, edges="v", hem=.008, roll=0, size=.0068, back="lip", relief=rel, dents=.0008, dirt=lambda u, v: smooth(.5, 1, v) * .6); s.bl = S
        if cuff: s.sheet(S.patch(-PI, PI, lambda u: 0 * u - .003, lambda u: cuff / max(top - .1, .1) * (1 + .25 * np.cos(np.asarray(u) * 2 * PI)), .006), "Leather2" if mat == "Leather" else "Leather", sw, closed=True, edges="vV", hem=.007, band=.012 if trim else 0, trim=trim, roll=0, size=.007, thick=.003, back="lip", relief=lambda u, v, e, G: .003 * fbm(G, .06, 8) + .004 * v)
        for i in range(straps): v = lerp(.86, .28, i / max(straps - 1, 1)) if straps > 1 else .82; s.strap(S, v, -PI, PI, .020, .0055, w=sw, buckle=62 * DEG, tilt=.012 * (-1) ** i)
        if cap:  # Toe cap with a dipped edge and two rows of stitches.
            s.sheet(shoe(-PI, PI, lambda u: .745 + .030 * np.cos(np.asarray(u) * 2 * PI), 1, .0058), "Leather2" if mat == "Leather" else "Leather", "ball_l", closed=True, edges="v", hem=.0045, roll=0, size=.0046, thick=.002, back="lip", dirt=.45, dents=.0006)
            for q_ in (.040, .062): P, N = s.pick(np.linspace(.17, .83, 64), np.full(64, q_)); s.stamp(PROP("stitch"), P + N * .0003, N, "Thread", "ball_l", X=np.gradient(P, axis=0), scale=1.25, sharp=80., dirt=.3)
        tree = s.bvh(s.P[n0:n0 + 2]); c0 = o - s.fd * .012; th = np.linspace(-100, 100, 41) * DEG; zz = np.linspace(.016, .096, 15); RR = np.zeros((41, 15))
        for i_, j_ in np.ndindex(RR.shape): d_ = -s.fd * math.cos(th[i_]) + s.fs * math.sin(th[i_]); h_ = tree.ray_cast(Vector(c0 + d_ * .16 + UP * zz[j_]), Vector(-d_), .15); RR[i_, j_] = np.linalg.norm((A(*h_[0]) - c0)[:2]) if h_[0] is not None else 0
        full = .046 + .012 * np.cos(th)[:, None] ** 2 * smooth(.10, .03, zz)[None]; RR = np.maximum(RR, full * (np.abs(th) < 40 * DEG)[:, None]); RR = np.maximum(RR, .034); K_ = np.pad(RR, 3, mode="edge")
        for _ in range(3): K_ = (np.roll(K_, 1, 0) + np.roll(K_, -1, 0) + np.roll(K_, 1, 1) + np.roll(K_, -1, 1) + K_ * 2) / 6
        RR = np.maximum(K_[3:-3, 3:-3], RR - .001) + .0022; top_ = lambda u: 1 - .34 * np.abs(2 * np.asarray(u) - 1) ** 1.6
        def counter(u, v): u, v = np.asarray(u, float), np.asarray(v, float); t_ = v[None] * top_(u)[:, None] * 14; i_ = u * 40; ia = np.minimum(i_.astype(int), 39); f_ = (i_ - ia)[:, None]; ja = np.minimum(t_.astype(int), 13); g_ = t_ - ja; I_ = ia[:, None]; q = (RR[I_, ja] * (1 - g_) + RR[I_, ja + 1] * g_) * (1 - f_) + (RR[I_ + 1, ja] * (1 - g_) + RR[I_ + 1, ja + 1] * g_) * f_; a_ = np.interp(u, np.linspace(0, 1, 41), th)[:, None]; return c0 + (-np.cos(a_) * q)[..., None] * s.fd + (np.sin(a_) * q)[..., None] * s.fs + (zz[0] + (zz[-1] - zz[0]) * t_ / 14)[..., None] * UP
        s.sheet(counter, "Leather2" if mat == "Leather" else "Leather", tw, edges="uUV", hem=.005, roll=0, size=.0050, thick=.0022, back="lip", dents=.0004, dirt=.6, out=c0 + UP * .05)
        P, N = s.pick(np.linspace(.05, .95, 54), np.full(54, .90)); s.stamp(PROP("stitch"), P + N * .0003, N, "Thread", tw, X=np.gradient(P, axis=0), scale=1.25, sharp=80., dirt=.3)
        if sole: s.sole(x, hw + .002, c, o, mat="Sole", thick=.0095, heel=heel, rise=.004)
        s.mirror(n0)
    def vest(s, L, z0, z1, a0, a1, off, mat, w=None, hem=.010, band=0., trim="Hem", relief=None, size=.0075, neck=None, thick=.004, edges="uUvV", **k):
        """Fitted panel of leather or quilted cloth on the torso."""
        v = lambda z: s.zv(L, z); f = lambda q: q if callable(q) else (lambda t: 0 * np.asarray(t) + q); return s.sheet(L.patch(a0, a1, v(z0) if not callable(z0) else (lambda u: np.array([v(q) for q in np.atleast_1d(z0(u))])), v(z1) if not callable(z1) else (lambda u: np.array([v(q) for q in np.atleast_1d(z1(u))])), off), mat, w or s.soft(["spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "pelvis"]), roll=0, hem=hem, band=band, trim=trim, size=size, thick=thick, back="lip", relief=relief, edges=edges, **k)
def relax(G, n=3, k=.45):
    """Takes the kinks out of a settled net; its edges do not move."""
    G = G.copy()
    for _ in range(n): G[1:-1, 1:-1] += k * ((G[2:, 1:-1] + G[:-2, 1:-1] + G[1:-1, 2:] + G[1:-1, :-2]) / 4 - G[1:-1, 1:-1])
    return G
def sewn(down, size, side=1, cx=0.):
    """Emblem square laid on the flat cloth, `down` metres under its top edge: it bends with the folds."""
    def f(u, v, G): n_ = max(2, len(G) // 14); Gs = np.pad(G, ((n_, n_), (0, 0), (0, 0)), mode="reflect", reflect_type="odd"); Gs = np.concatenate([Gs[:1] * 0, np.cumsum(Gs, 0)]); Gs = (Gs[2 * n_ + 1:] - Gs[:-2 * n_ - 1]) / (2 * n_ + 1); x = np.concatenate([np.zeros((1, G.shape[1])), np.cumsum(np.linalg.norm(np.diff(Gs, axis=0), axis=2), 0)]); x = x - x[len(x) // 2]; j = np.abs(np.linspace(0, 1, G.shape[1]) - .5) < .35; x = x[:, j].mean(1, keepdims=True); y = np.concatenate([np.zeros((G.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1).mean(0)[None]; s_ = np.sign(G[-1, 0, 0] - G[0, 0, 0]) * side; return np.stack(np.broadcast_arrays((x * s_ - cx) / size + .5, (y - down) / size + .5), -1)
    return f
def face(cx, cz, size, side=1):
    """Emblem square seen from the front (1) or from behind (-1), whatever the folds do."""
    return lambda u, v, G: np.stack([side * (G[..., 0] - cx) / size + .5, .5 - (G[..., 2] - cz) / size], -1)
def quilt(n=9, amp=.0045, diamond=True, scale=22.):
    """Relief of padded cloth: diamonds or vertical rolls."""
    if diamond: return lambda u, v, e, G: amp * ((np.abs(np.sin((u * n + G[..., 2] * scale) * PI)) * np.abs(np.sin((u * n - G[..., 2] * scale) * PI))) ** .45 - .6)
    return lambda u, v, e, G: amp * (np.abs(np.sin(u * n * PI)) ** .5 - .6)
def shell(L, n=32, m=14, off=.01, v0=0., v1=1.): g = L(np.linspace(0, 2 * PI, n + 1)[:-1], np.linspace(v0, v1, m), off); return g.reshape(-1, 3), net_faces(n, m, True).tolist(), .006
