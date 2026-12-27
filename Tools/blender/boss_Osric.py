"""Osric, le Roi Cousu: seven kings sewn into one body under one crown.
Usage: boss_Osric.py body|ghost|maul [--draft] [--export] [--no-look] [--head] [--close] [--hand] [--feet] [--belt] [--pose]. Pictures in Saved/Agents/Osric/work."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heroes import *
import arsenal
WORK = f"{ROOT}/Saved/Agents/Osric/work/"
def cropped(name, tris, front, lo):
    """Prepares the death mask of a scan without its neck: lo is the share of the height that is cut away below."""
    key = f"mask_{name}_{tris}"
    if key in PROPS: return
    V, F = scan(name); a, b = V.min(0), V.max(0); F = F[(V[F][..., 2] > lerp(a[2], b[2], lo)).all(1)]; u, i = np.unique(F, return_inverse=True); V, F = V[u], i.reshape(-1, 3); a, b = V.min(0), V.max(0); F = F[(V[F][..., 1] < lerp(a[1], b[1], front)).all(1)]; u, i = np.unique(F, return_inverse=True)
    o = mesh_ob(V[u], i.reshape(-1, 3).tolist(), key); m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1., tris / len(F)); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.calc_loop_triangles(); v = np.array([q.co for q in me.vertices]); f = np.array([q.vertices[:] for q in me.loop_triangles]); bpy.data.objects.remove(o); a, b = v.min(0), v.max(0); PROPS[key] = ((v - (a + b) / 2 * [1, 0, 1] - [0, b[1], 0]) / (b[2] - a[2]), f)
def thin(k, rates, rest=.4):
    """Collapses the edges that carry no detail, so that the body stays within its budget."""
    for p in k.P:
        n = int((np.asarray(p["T"]) - 2).sum()); goal = n * rates.get(p["by"], rest)
        if n < 400 or goal > n * .95: continue
        V, inv = np.unique(np.round(p["V"], 6), axis=0, return_inverse=True); inv = inv.ravel(); me = bpy.data.meshes.new("t"); fill(me, V, inv[p["L"]], p["T"])
        for q in ("U", "U1", "U2"): me.uv_layers.new(name=q).data.foreach_set("uv", np.asarray(p[q], np.float32).ravel())
        [me.materials.append(None) for _ in k.mats]; me.polygons.foreach_set("material_index", np.asarray(p["M"], np.int32)); ob = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(ob); d = ob.modifiers.new("d", "DECIMATE"); d.ratio = goal / n; m = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); W, L, T, U, M = arrays(m)
        for q in ("U", "U1", "U2"): u = np.empty(len(L) * 2, np.float32); m.uv_layers[q].data.foreach_get("uv", u); p[q] = u.reshape(-1, 2).astype(float)
        kd = KDTree(len(p["V"])); [kd.insert(v, i) for i, v in enumerate(p["V"])]; kd.balance(); i = np.array([kd.find(v)[1] for v in W]); p.update(V=W, L=L, T=T, M=M, W=p["W"][i], a=[x[i] for x in p["a"]], nv=None, occ=None); bpy.data.objects.remove(ob); [bpy.data.meshes.remove(x) for x in (me, m)]
def dye(k, start, side, table):
    """Gives another metal to the pieces made since `start` on one side of the body (-1 right, 1 left, 0 both)."""
    for p in k.P[start:]:
        if side and np.sign(p["V"][:, 0].mean()) != side: continue
        M = np.asarray(p["M"]).copy()
        for a, b in table.items(): M[np.asarray(p["M"]) == k.slot(a)] = k.slot(b)
        p["M"] = M
def on(tree, x, z, d=(0, 1, 0), y0=-.8):
    """Point and outward direction of what is built, seen from the front (or along d)."""
    d = unit(A(*d)); o = A(x, 0, z) + d * y0 if abs(d[1]) > .5 else A(0, x, z) + d * y0; h = tree.ray_cast(Vector(o), Vector(d), 1.6); assert h[0] is not None, (x, z); n = A(*h[1]); return A(*h[0]), n if n @ d < 0 else -n
def staples(k, tree, c, n, rx, rz, num, w, size=.012, wire=.0021, gap=(), seed=1, mat="Rivet", tilt=0.):
    """Ring of gold staples that hold a face on the body: each one starts on the face and ends in the plate."""
    n = unit(A(*n)); x = unit(np.cross(UP, n)); u = np.cross(n, x); x, u = x * math.cos(tilt) + u * math.sin(tilt), u * math.cos(tilt) - x * math.sin(tilt); rng = np.random.default_rng(seed)
    for i in range(num):
        a = 2 * PI * i / num + rng.uniform(-.12, .12)
        if any(lo < (a / DEG) % 360 < hi for lo, hi in gap): continue
        q = []
        for r in (1 - size / rx, 1 + size / rx * 1.15): o = c + (x * math.cos(a) * rx + u * math.sin(a) * rz) * r; h = tree.ray_cast(Vector(o + n * .16), Vector(-n), .32); q.append((A(*h[0]), A(*h[1])) if h[0] is not None else None)
        if None in q or np.linalg.norm(q[0][0] - q[1][0]) > size * 6: continue
        (p, m), (r, s) = q; m, s = (v if v @ n > -.2 else -v for v in (m, s)); top = lerp(p, r, .5) + unit(m + s + n) * (wire * 2.0 + .22 * np.linalg.norm(p - r)); k.tube(curve([p - m * .003, p + m * wire * 1.2, top, r + s * wire * 1.2, r - s * .003], 13), wire * (1 + .5 * np.abs(np.linspace(-1, 1, 13)) ** 5), mat, w, 7)
def king(k, name, c, n, h, mat, w, tris=5200, front=.55, tilt=0., rx=.36, rz=.47, num=15, soul=True, seed=1, sink=.012, gap=()):
    """One of the six other kings: his death mask sewn on the body, a faint light between the face and the plate."""
    n = unit(A(*n)); t = k.bvh([p for p in k.P if p["tag"] not in ("under",)]); x = unit(np.cross(UP, n)); up = np.cross(n, x); X = -(x * math.cos(tilt) + up * math.sin(tilt)); q0 = len(k.P); cropped(name, tris, front, .24 if name == "visage" else 0.); deathmask(k, name, c - n * sink, n, h, mat, w, front, tris, X=X)
    if soul: a = np.linspace(0, 2 * PI, 41)[:-1]; k.tube(np.array([(lambda o: (lambda g: A(*g[0]) - n * .001 if g[0] is not None else o)(t.ray_cast(Vector(o + n * .12), Vector(-n), .24)))(c + (x * math.cos(b) * rx + up * math.sin(b) * rz) * h * .88) for b in a]), .0034, "Soul", w, 6, closed=True, glow=.55)
    staples(k, k.bvh([p for p in k.P if p["tag"] not in ("under",)]), c, n, rx * h, rz * h, num, w, size=.05 * h + .005, seed=seed, tilt=0., gap=gap); return k.P[q0]
def crown(k, c, r, h, mat, w, kind="lily", tilt=(0, 0), n=8, flare=.10, band=.022, seed=1, thick=.0036, gems=True, broken=(), sq=1.14, ragged_=0.):
    """One crown of gold sheet: a jewelled hoop and its points, tilted by two angles in degrees."""
    ax = unit(A(math.sin(tilt[0] * DEG), math.sin(tilt[1] * DEG), 1)); fx = unit(np.cross((0, 1, 0), ax)); fy = np.cross(ax, fx); c = A(*c); rng = np.random.default_rng(seed); amp = rng.uniform(.86, 1.10, n); [amp.__setitem__(b % n, .30) for b in broken]
    def top(u):
        q = (np.asarray(u, float) % 1) * n; i = np.minimum(q.astype(int), n - 1); x = np.abs(q - i - .5) * 2; a = amp[i]
        if kind == "lily": s = np.maximum(np.interp(x, [0, .10, .20, .27, .40, .52, .60, .74, 1.], [1., .84, .66, .46, .56, .52, .30, .14, .10]), 0)
        elif kind == "ray": s = np.maximum(1 - x * 2.1, .06) if n < 12 else np.maximum(1 - x * 1.5, .05)
        elif kind == "wall": s = np.where(x < .52, .55, .12)
        elif kind == "leaf": s = .10 + .90 * np.maximum(1 - (x / .78) ** 2, 0) ** .62
        else: s = .12 + .88 * np.exp(-(x / .20) ** 2)
        return band + (h - band) * np.clip(s, 0, 1) * a - ragged_ * rng_noise(u, seed)
    def S(u, v): u, v = np.asarray(u, float), np.asarray(v, float); z = top(u)[:, None] * v[None]; a = u[:, None] * 2 * PI; R = r * (1 + flare * (z / h) ** 1.3 * 1.) ; return c + (np.sin(a) * R)[..., None] * fx - (np.cos(a) * R * sq)[..., None] * fy + z[..., None] * ax
    k.sheet(S, mat, w, closed=True, edges="vV", size=.0030, roll=.0016, thick=thick, back="full", dents=.0009, weark=1.2, out=c, relief=lambda u, v, e, G: (lambda z: .0022 * (np.exp(-((z - .003) / .0022) ** 2) + np.exp(-((z - band * .92) / .0022) ** 2)) + .0012 * np.abs(np.cos(u * PI * n * 3)) ** 4 * (z < band * .8))((G - c) @ ax)); net = k.last
    if gems:
        for i in range(n): a = 2 * PI * (i + .5) / n; d = unit(math.sin(a) * fx - math.cos(a) * fy); p = c + (math.sin(a) * fx - math.cos(a) * sq * fy) * r * 1.02 + ax * band * .48; k.gem(p + d * .0012, d, .0052 if i % 2 else .0070, **({} if w == "root" else dict(w=w)))
    k.last = net
    return ax
def rng_noise(u, seed): return .5 + .5 * np.sin(np.asarray(u) * 2 * PI * 7 + seed) * np.sin(np.asarray(u) * 2 * PI * 17 + seed * 2.1)
def dead_arm(k, elbow, hand, roll, mat, e=1, cuff="ClothB"):
    """Forearm and hand of another king, copied from the body and sewn between the shoulder blades."""
    b = k.b; V = np.array(b.sv, float); x0, x1 = b.j["lowerarm_l"], b.j["hand_l"]; ax = unit(x1 - x0); s = (V - x0) @ ax; keep = (V[:, 0] > .1) & (s > .02) & (np.linalg.norm((V - x0) - s[:, None] * ax, axis=1) < .16); F = [f for f in b.sf if all(keep[i] for i in f)]; ids = np.unique(np.concatenate([list(f) for f in F])); m = {int(j): i for i, j in enumerate(ids)}; W = V[ids]; F = [[m[int(i)] for i in f] for f in F]
    fr = frame(ax, (0, 0, 1)); L = (W - x0) @ fr.T; ln = np.linalg.norm(x1 - x0); L[:, :2] *= (.80 + .10 * smooth(ln * .9, ln, L[:, 2]))[:, None] * np.interp(L[:, 2], [0, ln * .4, ln * .85, ln], [.85, .92, .82, 1.])[:, None]; L[:, 0] *= e; d = unit(A(*hand) - A(*elbow)); g = frame(d, (math.cos(roll * DEG), math.sin(roll * DEG), .0)); P = A(*elbow) + L @ g
    if e < 0: F = [f[::-1] for f in F]
    if np.linalg.det(g) * np.linalg.det(fr) < 0: F = [f[::-1] for f in F]
    ob = subdiv(mesh_ob(P, F), 1); w = lambda Q: (lambda t: {"head": t, "spine_05": 1 - t})(smooth(.0, 1., ((Q - A(*elbow)) @ d) / np.linalg.norm(A(*hand) - A(*elbow)))); k.take(ob, mat, w, sharp=60., weark=.8)["tag"] = "soft"
    t = np.linspace(0, 1, 26); C = A(*elbow) + d * .01 + d * (t * .20)[:, None]; k.sheet(Loft(C, F_, np.repeat((.036 + .030 * t ** 2)[:, None], 4, 1), side=(1, 0, 0)).patch(-PI, PI), cuff, w, closed=True, edges="V", roll=0, hem=.005, size=.005, thick=.003, back="full", dents=0, sharp=60., relief=lambda u, v, q, G: .005 * np.abs(np.sin((v * 5 + .4 * np.sin(u * 2 * PI)) * PI)), tag="soft")
    c = A(*elbow) + d * ln * .86; f = frame(d); k.tube(np.array([c + (f[0] * math.cos(q) + f[1] * math.sin(q) * .9) * .0300 for q in np.linspace(0, 2 * PI, 25)[:-1]]), .0045, "Rivet", w, 8, closed=True, flat=.7)
def limb_seam(k, bone, t, r, w, n=11, mat="Soul"):
    """Where a limb of one king meets another: a dark seam, its light and its staples."""
    a, b = bone; a, b = k.b.j[a], k.b.j[b]; d = unit(b - a); c = lerp(a, b, t); f = frame(d); tr = k.bvh([p for p in k.P if p["tag"] not in ("cape",)])
    def out(q, s): o = c + d * s; v = f[0] * math.cos(q) + f[1] * math.sin(q); h = tr.ray_cast(Vector(o + v * .16), Vector(-v), .16); return (A(*h[0]) if h[0] is not None else o + v * r), v
    k.tube(np.array([out(q, 0)[0] - out(q, 0)[1] * .0005 for q in np.linspace(0, 2 * PI, 31)[:-1]]), .0036, mat, w, 6, closed=True, glow=.7)
    for q in np.linspace(0, 2 * PI, n + 1)[:-1]: (p, v), (m, _), (s, _) = out(q, -.017), out(q, 0), out(q, .017); k.tube(curve([p - v * .003, p + v * .002, lerp(p, s, .5) + v * (.006 + max(0, (m - lerp(p, s, .5)) @ v)), s + v * .002, s - v * .003], 11), .0022, "Rivet", w, 7)
def robew(k, sway=.95, top=1.0, low=.50):
    """Heavy robe: both legs push it together, the shins hardly lift it."""
    def f(V):
        t = smooth(top, low, V[:, 2]) * sway; x = smooth(-.15, .15, V[:, 0]); c = smooth(.57, .30, V[:, 2]) * .30; W = np.zeros((len(V), len(k.gn))); g = k.gn.index
        for n, q in (("pelvis", 1 - t), ("thigh_l", t * x * (1 - c)), ("thigh_r", t * (1 - x) * (1 - c)), ("calf_l", t * x * c), ("calf_r", t * (1 - x) * c)): W[:, g(n)] = q
        return W
    return f
def Osric(light=False):
    k = Kit("Osric"); T = k.torso_loft(chest=1.05, waist=.98)
    k.undersuit((["ClothC", "Mail", "Leather2"], lambda V: np.where((np.abs(V[:, 0]) > .440) | (V[:, 2] > 1.56), -1, np.where(V[:, 2] < .93, 2, np.where((V[:, 2] > 1.30) | (np.abs(V[:, 0]) > .22), 1, 0)))), .005); k.gloves("Leather2", .085)
    k.cuirass(T, mat="Metal2", plackart=True, shoulder=False, keel=.014); q = len(k.P); k.fauld(mat="Bronze", zs=(1.062, 1.018, .974), band=.010); q = len(k.P); k.legs(mat="Metal", wing=.046, boss=True); k.sabatons(mat="Metal"); dye(k, q, -1, dict(Metal="Metal2")); dye(k, q, 1, dict(Metal="Bronze"))
    # Right shoulder of a black knight king; the left one is lighter, silver, and carries a face.
    k.gorget(mat="Bronze", n=2); q = len(k.P); k.pauldron(1.26, mat="Metal2", side="r", n=5); k.pauldron(1.06, mat="Metal", side="l", n=3); q = len(k.P); k.arms(mat="Metal"); k.gauntlets(mat="Metal", knuckle="Trim"); dye(k, q, -1, dict(Metal="Metal2")); k.padded("Mail")
    k.sleeve(lining="ClothC", mat="ClothB", v0=.34, amp=.016, v1=.60, flare=.048, drop=.150, edges="vV", side="l", seed=9)
    # Two robes of two kings sewn together at the middle, each with its own length.
    hips = k.bvh([p for p in k.P if p["by"] in ("cuirass", "fauld", "legs")]); E = k.envelope(-.002); sk = robew(k)
    G = k.drapery(E, 1.000, .820, off=.004, spread=.110, folds=21, amp=(.004, .044), nu=420, nv=120, seed=5, start=.35, vary=.6, tree=hips, gap=.011); k.cloth(G, "ClothC", sk, closed=True, edges="", hem=0, wr=.0030, torn=rags(4, .32, 17, True), fray=260, size=.0088, dirt=mud(.40, .72, 3), tag="robe"); robe = k.bvh([p for p in k.P if p["tag"] == "robe" or p["by"] in ("fauld", "cuirass")])
    G = k.drapery(E, 1.004, .74, -52, 1, (5, 0), off=.013, spread=.135, folds=6, amp=(.004, .040), nu=150, nv=120, seed=15, start=.30, tree=robe, gap=.010); k.cloth(G, "ClothB", sk, band=.040, hem=0, size=.0085, torn=tatters(5, .030, .012, 3, .06, .014), fray=60, lining="ClothB", dirt=mud(.45, .75, 4), tag="robe"); left_ = k.last
    G = k.drapery(E, 1.004, .66, -1, 50, (0, 5), off=.014, spread=.132, folds=6, amp=(.004, .038), nu=150, nv=110, seed=18, start=.30, tree=robe, gap=.011); k.cloth(G, "ClothA", sk, band=.046, hem=0, size=.0085, torn=tatters(8, .040, .014, 3, .05, .012), fray=60, lining="ClothC", dirt=mud(.45, .75, 6), tag="robe")
    rb = k.bvh([p for p in k.P if p["tag"] == "robe"])
    for z in np.linspace(.965, .42, 19): p, n = on(rb, .001, z); d = [on(rb, e * .017, z + .004 * math.sin(z * 90)) for e in (-1, 1)]; k.tube(curve([d[0][0] - d[0][1] * .002, d[0][0] + d[0][1] * .003, p + n * .010, d[1][0] + d[1][1] * .003, d[1][0] - d[1][1] * .002], 11), .0020, "Rivet", sk, 6)
    b = k.bvh([p for p in k.P if p["by"] in ("cuirass", "fauld") or p["tag"] == "robe"]); k.belt(b, 1.068, width=.046, off=.004, w=k.CW, bs=1.2, studs=14); k.belt(b, .992, width=.036, off=.006, tilt=.05, hang=.24, way=-1, wh=k.skirtw(.80, .97, .62), studs=10)
    P, N = k.hoop(b, (0, -.012, .994), n=361, off=.010)  # Seals of the seven oaths on the belt.
    for i, a in enumerate((34, 318, 290)): k.seal(P[a] + N[a] * .006, unit(N[a] * [1, 1, 0]), k.skirtw(.8, .97, .62), .14, 2, .013, 3 + i, tree=b)
    pl = k.bvh([p for p in k.P if p["by"] in ("cuirass", "fauld", "robe", "belt")]); cw = k.CW
    if light: return ghost(k)
    # The faces: gold in the middle of the chest, silver at its right, stone on the belly, bone near the left arm.
    p, n = on(pl, .058, 1.372); king(k, "athena", p, n + A(.05, 0, .10), .165, "Gold", cw, 6500, .50, tilt=-.16, rx=.37, num=17, seed=1)
    p, n = on(pl, -.090, 1.330); king(k, "mars", p, n + A(-.05, 0, .05), .175, "Silver", cw, 6000, .50, tilt=.18, num=15, seed=2)
    p, n = on(pl, -.004, 1.185); king(k, "visage", p, n + A(0, 0, .12), .142, "Stone", cw, 5600, .55, tilt=.08, num=15, seed=3)
    sh = k.bvh([p for p in k.P if p["by"] in ("pauldron",) and p["V"][:, 0].mean() > 0]); c = k.b.j["upperarm_l"]; v = unit(A(.62, -.62, .48)); h = sh.ray_cast(Vector(c + v * .4), Vector(-v), .6); king(k, "goethe", A(*h[0]), v, .150, "Bone", {"clavicle_l": .5, "upperarm_l": .5}, 5600, .50, tilt=-.10, num=13, seed=4)
    bk = k.bvh([p for p in k.P if p["by"] in ("cuirass",)])
    for bn, t, r, w in ((("upperarm_l", "lowerarm_l"), .60, .06, "upperarm_l"), (("upperarm_r", "lowerarm_r"), .60, .06, "upperarm_r")): limb_seam(k, bn, t, r, w)
    # Burial mantle, the ermine and its black tails.
    back = k.bvh([p for p in k.P if p["by"] in ("Osric", "cuirass", "gorget", "fauld", "cloth", "pauldron") and p["tag"] not in ("under", "sleeve")]); G, pins = k.cloak(length=1.34, tree=back, folds=13, amp=(.014, .092), vary=.8, seed=12, spread=.150); G = k.clear(G, back, .016); cpw = (lambda a, b: (lambda V: (lambda t: a(V) * (1 - t) + b(V) * t)(smooth(1.02, .72, V[:, 2])[:, None])))(k.capew(), robew(k, .60)); k.cloth(G, "ClothA", cpw, band=.060, hem=0, size=.0095, U2=sewn(.44, .42, -1), lining="ClothC", edges="uUV", torn=tatters(9, .040, .012, 4, .06, .014), fray=140, dirt=mud(.50, .75, 7), tag="cape"); [seam(k, u_, .05, .95, cpw) for u_ in (.235, .765)]; patch(k, .58, .70, .66, .78, "ClothB", cpw, 3); patch(k, .28, .37, .80, .89, "ClothC", cpw, 5); patch(k, .44, .52, .86, .93, "ClothB", cpw, 8)
    domes = k.coat("pauldron", .008); m = k.mantle(z0=1.552, r0=(.118, .112, .128), r1=(.170, .205, .262), drop=.082, amp=.008, folds=9, key="osric_mantle", off=.018, a0=40, a1=320, nu=110, nv=34, extra=[shell(T, off=.030)] + domes); S = surf(m); fw = k.soft(["clavicle_l", "clavicle_r", "spine_05", "spine_04", "upperarm_l", "upperarm_r"], 14); k.sheet(S, "ClothA", fw, roll=0, hem=.006, size=.011, thick=.004, back="full")
    k.pelt(S, 1350, .056, .025, "Fur", fw, lift=.36, droop=.50, seed=2, seg=2, out=(0, 0, 1.30), blades=5, jit=.34); k.pelt(S, 60, .060, .012, "Fur2", fw, lift=.52, droop=.45, seed=7, seg=3, out=(0, 0, 1.30), blades=5, jit=.10, rows=4)
    # The king who wears the crown: an old man, half of his face still under gold. White beard.
    z0 = 1.690; k.relic("goethe", (-.004, -.052, z0 + .118), .96, "Flesh", "head"); face_ = k.P[-1]; C0 = A(0, .000, 1.668); k.sheet(lambda u, v_: (lambda a, t: C0 + np.stack(np.broadcast_arrays(np.cos(a) * np.sin(t) * .072, np.sin(a) * np.sin(t) * np.where(np.sin(a) < 0, .066, .088), np.cos(t) * .100), -1))(np.asarray(u)[:, None] * 2 * PI, .05 + np.asarray(v_)[None] * (PI - .1)), "Black", "head", closed=True, edges="", roll=0, back=None, size=.014, dents=0); skull = k.P[-1]
    V, L = face_["V"], face_["L"].reshape(-1, 3); c = V[L].mean(1); gold = c[:, 0] > .010 + .010 * np.sin(c[:, 2] * 60); M = np.asarray(face_["M"]).copy(); M[gold] = k.slot("Gold"); face_["M"] = M
    ft = k.bvh([face_])
    for z in np.linspace(z0 + .060, z0 - .078, 9):
        q = [on(ft, .010 + .010 * math.sin(z * 60) + e * .009, z) for e in (-1, 0, 1)]; k.tube(curve([q[0][0] + A(0, .002, 0), q[0][0] - A(0, .002, 0), q[1][0] - A(0, .0052, 0), q[2][0] - A(0, .002, 0), q[2][0] + A(0, .002, 0)], 11), .0014, "Rivet", "head", 6)
    k.coif([(1.640, -.002, .066, .100, .080), (1.600, -.002, .078, .110, .088), (1.560, -.002, .102, .122, .110), (1.520, -.002, .138, .140, .146)])
    ch = k.bvh([p for p in k.P if p["by"] in ("cuirass", "coif", "gorget", "deathmask") or any(p is q_ for q_ in (skull, face_))]); beard(k, face_, ch, z0, .135, 1700, width=.0027); q_ = k.P[-1]["V"]; q_[:, 1] += .070 * smooth(1.615, 1.47, q_[:, 2])
    hair = lambda u, v: (lambda a, z: np.stack(np.broadcast_arrays(np.sin(a) * (.086 + .012 * np.asarray(v)[None]), .018 + np.cos(a) * (.098 + .012 * np.asarray(v)[None]), z), -1))(lerp(-118, 118, np.asarray(u)[:, None]) * DEG, 1.765 - np.asarray(v)[None] * .10); k.pelt(hair, 300, .190, .020, "Plume2", (lambda V: (lambda t: {"head": t, "spine_05": 1 - t})(smooth(1.50, 1.60, V[:, 2]))), lift=.10, droop=.35, seed=5, seg=4, out=(0, 0, 1.7), blades=5, jit=.12, sway=.3)
    # Seven crowns, one inside the other, none of them straight.
    w = "head"; o = A(0, .008, 0); crown(k, o + A(0, 0, 1.752), .0980, .070, "Bronze", w, "wall", (3, 4), 9, .06, .024, 1); crown(k, o + A(.004, 0, 1.770), .1010, .092, "Gold", w, "lily", (-7, -5), 8, .16, .024, 2, broken=(5,)); crown(k, o + A(-.004, .002, 1.792), .0945, .100, "Silver", w, "ray", (8, 2), 13, .22, .018, 3, gems=False, broken=(3, 9)); crown(k, o + A(.003, .004, 1.812), .0900, .100, "Metal2", w, "thorn", (-5, 7), 9, .20, .020, 4, broken=(2,)); crown(k, o + A(0, .004, 1.838), .0850, .105, "Trim", w, "lily", (6, -6), 9, .18, .022, 5); crown(k, o + A(-.004, .006, 1.866), .0770, .100, "Bone", w, "thorn", (-9, 3), 7, .14, .018, 6, gems=False, broken=(4,)); crown(k, o + A(.002, .006, 1.892), .0680, .125, "Gold", w, "lily", (4, 5), 6, .30, .020, 7)
    k.sheet(lambda u, v: (lambda a, q: o + np.stack(np.broadcast_arrays(np.sin(a) * np.sin(q) * .088, -np.cos(a) * np.sin(q) * .100, 1.760 + np.cos(q) * .150), -1))(np.asarray(u)[:, None] * 2 * PI, .02 + np.asarray(v)[None] * 1.55), "ClothC", w, closed=True, edges="", roll=0, back=None, size=.010, dents=.002)
    a = np.linspace(0, 2 * PI, 41)[:-1]
    for z, r in ((1.785, .094), (1.835, .086), (1.885, .072)): k.tube(np.stack([np.sin(a) * r, .010 - np.cos(a) * r * 1.13, z + .006 * np.sin(a * 2 + z * 40)], 1), .0050, "Soul", w, 6, closed=True, glow=.6)
    for e in (-1, 1):  # Hands of the dead hold the crown up: it is too heavy for one man.
        dead_arm(k, (e * .155, .150, 1.440), (.137 if e > 0 else -.112, .080, 1.755), 0 if e > 0 else 180, "Flesh" if e > 0 else "Bone", e, "ClothA" if e > 0 else "ClothC")
    k.battle(("cuirass", "pauldron", "arms", "legs", "fauld"), 34, 40, seed=8, ln=(.02, .070), wd=(.0007, .0017), size=(.014, .045), deep=(.0014, .0040), slots=("Metal", "Metal2", "Bronze"))
    return k
def ghost(k):
    """One king alone, without the others: mantle, beard and a single crown. The ghost material covers everything."""
    back = k.bvh([p for p in k.P if p["by"] in ("Osric", "cuirass", "gorget", "fauld", "cloth", "pauldron") and p["tag"] not in ("under", "sleeve")]); G, pins = k.cloak(length=1.30, tree=back, folds=11, amp=(.014, .092), vary=.8, seed=22, spread=.150); G = k.clear(G, back, .016); k.cloth(G, "ClothA", k.capew(), band=0, hem=0, size=.014, edges="uUV", torn=rags(9, .30, 12), tag="cape")
    z0 = 1.690; k.relic("goethe", (-.004, -.052, z0 + .118), .96, "Flesh", "head"); face_ = k.P[-1]; C0 = A(0, .000, 1.690); k.sheet(lambda u, v_: (lambda a, t: C0 + np.stack(np.broadcast_arrays(np.cos(a) * np.sin(t) * .080, np.sin(a) * np.sin(t) * np.where(np.sin(a) < 0, .066, .098), np.cos(t) * .115), -1))(np.asarray(u)[:, None] * 2 * PI, .05 + np.asarray(v_)[None] * (PI - .1)), "Black", "head", closed=True, edges="", roll=0, back=None, size=.014, dents=0); skull = k.P[-1]
    k.coif([(1.640, -.002, .066, .100, .080), (1.560, -.002, .102, .122, .110), (1.520, -.002, .138, .140, .146)]); ch = k.bvh([p for p in k.P if p["by"] in ("cuirass", "coif", "gorget", "relic") or p is skull]); beard(k, face_, ch, z0, .235, 900, width=.0036)
    crown(k, (0, .008, 1.752), .098, .130, "Gold", "head", "lily", (0, 0), 8, .22, .026, 2, gems=False); return k
def maul():
    """Mace of state as tall as a man: seven ribs, seven small faces, one closed crown at the end."""
    k = arsenal.Gear("Osric", "Maul"); k.grip(-.150, .110, .0165, mat="Leather", turns=21); H = .70
    k.turned([(.0150, .108), (.0215, .116), (.0170, .130), (.0150, .150), (.0150, .300), (.0225, .312), (.0225, .330), (.0160, .344), (.0160, .520), (.0240, .532), (.0270, .548), (.0240, .562), (.0190, .580), (.0230, H - .06), (.0330, H - .04), (.0300, H - .02)], "Metal2", 36); k.turned([(.0230, .306), (.0262, .312), (.0262, .330), (.0230, .336)], "Trim", 36); k.turned([(.0250, .526), (.0310, .538), (.0310, .558), (.0250, .570)], "Trim", 36)
    k.turned([(.0150, -.148), (.0200, -.156), (.0165, -.170), (.0150, -.190), (.0150, -.330), (.0220, -.342), (.0300, -.362), (.0330, -.385), (.0270, -.408), (.0130, -.422), (.0002, -.440)], "Metal2", 36); k.turned([(.0335, -.392), (.0365, -.385), (.0335, -.378)], "Trim", 36)
    t = np.linspace(0, 1, 66); [k.tube(np.stack([np.cos(t * 26 + a) * .0158, np.sin(t * 26 + a) * .0158, lerp(z0, z1, t)], 1), .0022, "Trim", "root", 7) for a in (0, PI) for z0, z1 in ((.150, .300), (.344, .520), (-.190, -.330))]
    # Head: dark core that glows between seven ribs, a small face under each arch.
    core = lambda z: float(np.interp(z, [H - .03, H + .04, H + .16, H + .28, H + .34], [.034, .066, .078, .062, .036]))
    k.turned([(core(z), z) for z in np.linspace(H - .03, H + .34, 26)], "Metal2", 56); [k.turned([(core(z_) + .001, z_ - .007), (core(z_) + .006, z_), (core(z_) + .001, z_ + .007)], "Trim", 56) for z_ in (H + .055, H + .262)]
    rib = [(.030, -.045), (.070, -.020), (.118, .050), (.150, .120), (.172, .150), (.158, .172), (.166, .200), (.140, .222), (.118, .262), (.080, .306), (.040, .335), (.040, .300), (.062, .270), (.072, .200), (.074, .120), (.060, .050), (.034, -.010)]
    for i in range(7):
        a = 2 * PI * i / 7; d, s = A(math.cos(a), math.sin(a), 0), A(-math.sin(a), math.cos(a), 0); R = np.array([d, UP, s]); V, F = extrude([(x, y + H) for x, y in rib[::-1]], -.0075, .0075); k.take(bevel(mesh_ob(np.asarray(V, float) @ R, F), .0042, 2, 30), "Bronze" if i % 2 else "Metal2", "root", sharp=30.)
        P = np.array([d * (x + .003) + UP * (y + H) for x, y in rib[1:11]]); k.tube(curve(P, 60), .0046, "Trim", "root", 8); k.gem(d * .172 + UP * (H + .150), d, .0100, facets=8)
        b_ = a + PI / 7; n = A(math.cos(b_), math.sin(b_), 0); deathmask(k, ("athena", "visage", "goethe", "saxilby", "visage", "goethe", "athena")[i], n * .070 + UP * (H + .152), n + UP * .05, .142, ("Gold", "Silver", "Stone", "Bone", "Bronze", "Gold", "Silver")[i], "root", .5, 1000); [k.tube(np.array([A(math.cos(b_ + e * q), math.sin(b_ + e * q), 0) * (core(z) + .0015) + UP * z for z, q in zip(np.linspace(H + .064, H + .253, 24), .24 + .10 * np.sin(np.linspace(0, PI, 24)))]), .0030, "Soul", "root", 6, glow=.8) for e in (-1, 1)]; [k.turned([(.0050, -.006), (.0062, 0), (.0002, .006)], "Rivet", 10, n * core(H + z) + UP * (H + z), n) for z in (.036, .285)]
    k.turned([(.050, H + .325), (.060, H + .335), (.060, H + .352), (.046, H + .360), (.030, H + .372)], "Trim", 42)
    crown(k, (0, 0, H + .345), .056, .075, "Gold", "root", "lily", (0, 0), 7, .22, .016, 3, sq=1.)
    k.turned([(.030, H + .350), (.038, H + .372), (.034, H + .394), (.020, H + .412), (.0002, H + .418)], "Trim", 32, smooth_it=True); cross(k, (0, 0, H + .455), (0, -1, 0), .042, "root") if False else k.turned([(.004, H + .414), (.007, H + .424), (.0125, H + .436), (.0002, H + .452)], "Soul", 8, glow=.9); return k
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; B = {**tints("Osric"), "Soul": (.62, .44, 1., 0, .4)}
    if "maul" in a:
        clear(); k = maul(); ob = k.finish_arm("--draft" not in a); V = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3); print("@@ maul", np.round(np.ptp(V, 0), 3), sum(len(p.vertices) - 2 for p in ob.data.polygons))
        if "--export" in a: n = "SM_Osric_Maul"; ob.name = n; ob.data.vertices.foreach_set("co", (V * [-1, -1, 1] + [-.098, -.016, 0]).astype(np.float32).ravel()); ob.data.update(); export_static(ob, f"{ROOT}/ArtSource/Export/{n}.fbx"); json.dump({n: dict(folder="/Game/Meshes/Weapons", nanite=True, collision="none")}, open(f"{ROOT}/ArtSource/Export/Osric.json", "w"), indent=1); ob.data.vertices.foreach_set("co", V.ravel()); ob.data.update(); print("@@ exported", n)
        if "--no-look" not in a: look([ob], WORK + "maul.jpg", ((-20, 4, (0, 0, .32), 1.65), (-20, 8, (0, 0, .90), .52), (60, 40, (0, 0, .90), .52)), colors=B, size=(700, 1000))
        sys.exit()
    gh = "ghost" in a; k = Osric(gh); k.cull(); k.settle(); k.name = "Osric"
    R = dict(Osric=.125, undersuit=.22, legs=.10, cuirass=.17, gauntlets=.14, gloves=.13, pelt=1., beard=1., crown=.26, pauldron=.20, arms=.20, sabatons=.18, tongue=.16, dead_arm=.25, deathmask=.55, gash=.12, padded=.15, staples=.45, belt=.25, limb_seam=.5, sole=.4, seal=.5, sleeve=.28, gorget=.3, fauld=.35, patch=.14, turned=.16, relic=.30, seam=.25)
    thin(k, {q: v * (.17 if gh and v < 1 else .5 if gh else .655 if v < 1 else 1) for q, v in R.items()}, .10 if gh else .28); by = {}
    for p in k.P: by[p["by"]] = by.get(p["by"], 0) + int((np.asarray(p["T"]) - 2).sum())
    print("@@ by", sorted(by.items(), key=lambda x: -x[1])[:16]); ob = k.finish(ao="--draft" not in a); print("@@ final", sum(len(p.vertices) - 2 for p in ob.data.polygons)); pre = "ghost" if gh else "body"
    if gh: k.name = "OsricGhost"
    if "--export" in a: k.export()
    for f, v in (("full", ((-28, 6, (0, 0, 1.03), 2.25), (152, 8, (0, 0, 1.03), 2.25), (80, 4, (0, 0, 1.03), 2.25))), ("head", ((0, 0, (0, -.02, 1.76), .62), (-45, 4, (0, -.02, 1.76), .62), (180, 0, (0, -.02, 1.70), .72))), ("close", CLOSE), ("hand", HAND), ("belt", BELT), ("feet", FEET)):
        if f == "full" or "--" + f in a: look([ob], f"{WORK}{pre}_{f}.jpg", v, colors=B, size=(760, 1000) if f == "full" else (900, 900)); print("@@ look", f)
