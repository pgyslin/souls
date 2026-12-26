"""L'Écorché, from the scan of Ligier Richier's transi (threedscans.com): the statue is straightened, laid in the bind pose, sewn with gold and dressed with a torn shroud.
Usage: boss_Ecorche.py body|heart|weapon [--draft] [--export] [--head --hand ...]. Pictures in Saved/boss_Ecorche*.jpg."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heroes import *
from arsenal import Gear, export_static
from mathutils import Quaternion
import json, bmesh
OUT = ROOT + "/Saved/Agents/Ecorche/work/"
IP = np.interp
def Q(axis, deg): return np.array(Matrix.Rotation(math.radians(deg), 3, axis))
def straight(V):
    """Takes the hip-shot stance out of the trunk: middle line, depth and height by level."""
    x, y, z = V.T; x0 = IP(z, [.70, .80, .90, 1.09, 1.25, 1.35], [-.030, -.036, -.022, -.002, -.012, -.035]); yc = IP(z, [.75, .83, 1.0, 1.15, 1.3, 1.4], [.03, .03, .03, .045, .075, .08])
    return np.stack([(x - x0) * 1.22, (y - yc) * 1.22, IP(z, [-1, .13, .46, .83, 1.262, 1.5, 3], [-1, .13, .46, .935, 1.436, 1.72, 3.22])], 1)
def mesh(V, F, name="m"): me = bpy.data.meshes.new(name); fill(me, V, np.asarray(F).ravel(), np.full(len(F), 3)); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); return ob
def out(ob):
    me = ob.data; me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); F = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", F); bpy.data.objects.remove(ob); return V.reshape(-1, 3).astype(float), F.reshape(-1, 3)
def keep(V, F, m, big=True):
    """Faces whose three points are kept, then the largest piece."""
    F = F[m[F].all(1)]
    if big and len(F):
        p = np.arange(len(V)); a = np.concatenate([F[:, :2], F[:, 1:]])
        while True:
            q = p.copy(); m_ = np.minimum(p[a[:, 0]], p[a[:, 1]]); np.minimum.at(q, a[:, 0], m_); np.minimum.at(q, a[:, 1], m_); q = q[q]
            if (q == p).all(): break
            p = q
        c = np.bincount(p[F[:, 0]]); F = F[p[F[:, 0]] == c.argmax()]
    u = np.zeros(len(V), bool); u[F] = True; n = np.cumsum(u) - 1; return V[u], n[F], u
def bone(p, q, pole, P, R, pole2, wide=1.22):
    """Carries what surrounds the bone p-q of the statue to the bone P-R of the mannequin; pole and pole2 are the same side of the limb."""
    p, q, P, R = [A(*x) for x in (p, q, P, R)]; a, b = frame(q - p, pole), frame(R - P, pole2); s = np.linalg.norm(R - P) / np.linalg.norm(q - p); return lambda V: P + ((V - p) @ a.T * [wide, wide, s]) @ b
def along(V, p, q): p, q = A(*p), A(*q); d = q - p; return (V - p) @ d / np.linalg.norm(d)
# Joints read on the statue, in metres.
S = dict(hip=(.045, .030, .830), knee=(-.002, -.070, .455), ankle=(-.008, -.022, .130), ball=(.040, -.112, .078), shoulder=(.098, .085, 1.262), elbow=(.262, .010, 1.412), wrist=(.322, -.076, 1.612), knuckle=(.292, -.095, 1.690))
def left_half(b):
    """Trunk, arm and leg of his left side, laid in the bind pose."""
    d = np.load(SCANS + "transi.npz"); V, F = d["V"].astype(float), d["F"].astype(np.int64); j = b.j; W = straight(V); x, y, z = V.T
    legz = smooth(.86, .76, z + .25 * (x - .04))  # The groin is higher than the outside of the hip.
    k = {n: bone(*q) for n, q in dict(
        thigh=(S["hip"], S["knee"], (0, -1, 0), j["thigh_l"], j["calf_l"], (0, -1, 0), 1.18), calf=(S["knee"], S["ankle"], (0, -1, 0), j["calf_l"], j["foot_l"], (0, -1, 0), 1.18), foot=(S["ankle"], S["ball"], (0, 0, 1), j["foot_l"], j["ball_l"], (0, 0, 1), 1.18),
        upper=(S["shoulder"], S["elbow"], (.45, -.8, 0), j["upperarm_l"], j["lowerarm_l"], (.6, -.8, .2), 1.15), fore=(S["elbow"], S["wrist"], (.6, -.8, 0), j["lowerarm_l"], j["hand_l"], (.5, -.5, .5), 1.15)).items()}
    tk = along(V, S["knee"], S["hip"]); kn = smooth(.045, -.045, tk); an = smooth(.030, -.030, along(V, S["ankle"], S["knee"]) - .006)
    sh = smooth(-.035, .055, along(V, S["shoulder"], S["elbow"])) * (z > 1.14) * (x > .03); el = smooth(-.045, .045, along(V, S["elbow"], S["wrist"])) * (x > .15)
    leg = k["thigh"](V) * (1 - kn)[:, None] + (k["calf"](V) * (1 - an)[:, None] + k["foot"](V) * an[:, None]) * kn[:, None]; arm = k["upper"](V) * (1 - el)[:, None] + k["fore"](V) * el[:, None]
    P = W * (1 - legz - sh)[:, None] + leg * legz[:, None] + arm * sh[:, None]
    # Left of the middle line for the trunk; closer to the left leg than to the right one below; no neck, no hand, no base.
    seg = lambda p, q: np.linalg.norm(V - (A(*p) + np.clip(((V - A(*p)) @ (A(*q) - A(*p))) / ((A(*q) - A(*p)) @ (A(*q) - A(*p))), 0, 1)[:, None] * (A(*q) - A(*p))), axis=1)
    R_ = dict(hip=(-.105, .040, .83), knee=(-.085, .035, .47), ankle=(-.066, .045, .13), ball=(-.13, .0, .08)); dl = np.minimum.reduce([seg(S["hip"], S["knee"]), seg(S["knee"], S["ankle"]), seg(S["ankle"], S["ball"])]); dr = np.minimum.reduce([seg(R_["hip"], R_["knee"]), seg(R_["knee"], R_["ankle"]), seg(R_["ankle"], R_["ball"])])
    m = np.where(z > .79, W[:, 0] > -.03, dl < dr) & (z > .066) & ~((z > 1.300) & (np.hypot(x + .035, y - .070) < .058)) & (along(V, S["wrist"], S["knuckle"]) < .012) & ~((y > .085) & (z < .80) & (z > .60)) & ~((W[:, 2] < .925) & (P[:, 0] < .060) & (P[:, 2] > .76))
    P, F, u = keep(P, F, m); return P, F, V[u]
def thin(k, rates):
    """Collapses the edges that carry no detail: flat bronze keeps few triangles, chains and jewels keep theirs."""
    for p in k.P:
        n = int((np.asarray(p["T"]) - 2).sum()); goal = n * rates.get(p["by"], rates.get(k.mats[np.asarray(p["M"])[0]].split("_")[-1], 1.))
        if n < 400 or goal > n * .95: continue
        V, inv = np.unique(np.round(p["V"], 6), axis=0, return_inverse=True); inv = inv.ravel(); me = bpy.data.meshes.new("t"); fill(me, V, inv[p["L"]], p["T"])
        for q in ("U", "U1", "U2"): me.uv_layers.new(name=q).data.foreach_set("uv", np.asarray(p[q], np.float32).ravel())
        [me.materials.append(None) for _ in k.mats]; me.polygons.foreach_set("material_index", np.asarray(p["M"], np.int32)); ob = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(ob); d = ob.modifiers.new("d", "DECIMATE"); d.ratio = goal / n; m = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); W, L, T, U, M = arrays(m)
        for q in ("U", "U1", "U2"): u = np.empty(len(L) * 2, np.float32); m.uv_layers[q].data.foreach_get("uv", u); p[q] = u.reshape(-1, 2).astype(float)
        kd = KDTree(len(p["V"])); [kd.insert(v, i) for i, v in enumerate(p["V"])]; kd.balance(); i = np.array([kd.find(v)[1] for v in W]); p.update(V=W, L=L, T=T, M=M, W=p["W"][i], a=[x[i] for x in p["a"]], nv=None, occ=None); bpy.data.objects.remove(ob); [bpy.data.meshes.remove(x) for x in (me, m)]
def less(ob, n):
    """Decimates to about n triangles; the borders stay in place."""
    me = ob.data; me.calc_loop_triangles(); t = len(me.loop_triangles)
    if t > n: d = ob.modifiers.new("d", "DECIMATE"); d.ratio = n / t
    return ob
def tidy(V, F, seam=False):
    """Largest hole borders are left, small ones closed; with seam the mesh is cut on the middle line."""
    ob = mesh(V, F); bm = bmesh.new(); bm.from_mesh(ob.data)
    if seam: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(-1, 0, 0), clear_outer=True, dist=1e-5)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary and not (seam and abs(e.verts[0].co.x) < 1e-4)], sides=0 if not seam else 260); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(ob.data); bm.free(); return ob
def front(tree, x, z, y=-.6):
    h = tree.ray_cast(Vector((x, y, z)), Vector((0, 1, 0)), 1.2); return A(*h[0]) if h[0] is not None else A(x, 0, z)
def headmap(j):
    c = A(-.045, .085, 1.385); R = Q("Y", ROLL) @ Q("X", 26) @ Q("Z", -48); return lambda V: j["head"] + A(0, -.004, .004) + ((V - c) * 1.24) @ R.T
ROLL = 0.
def handmap(j): return bone(S["wrist"], S["knuckle"], (0, 1, .3), j["hand_l"], j["middle_01_l"], j["index_01_l"] - j["pinky_01_l"], 1.22)
HC = A(.270, -.080, 1.765)
def Body(draft):
    k = Kit("Ecorche"); b, j = k.b, k.b.j; d = np.load(SCANS + "transi.npz"); V, F = d["V"].astype(float), d["F"].astype(np.int64); x, y, z = V.T
    # The dried body: his left side, then its reflection. The chest is open on his left.
    P, f, _ = left_half(b); ob = less(tidy(P, f, True), 44000); w0 = lambda q: None
    p = k.take(ob, "Skin", None, tag="skin"); W = p["W"]; p["W"] = k.spread(p, W, 6); k.mirror(parts=[p]); q = k.P[-1]
    ch = lambda v, g=1.: (((v[:, 0] - .052) / (.040 * g)) ** 2 + ((v[:, 2] - 1.318) / (.078 * g)) ** 2 < 1) & (v[:, 1] < -.03); full = k.bvh([p]); st = np.arange(0, len(p["L"]), 3); hit = ch(p["V"])[p["L"]].reshape(-1, 3).any(1); lk = np.repeat(~hit, 3)
    for n in ("U", "U1", "U2"): p[n] = p[n][lk]
    p["L"] = p["L"][lk]; p["T"] = p["T"][~hit]; p["M"] = np.asarray(p["M"])[~hit]
    a = np.linspace(0, 2 * PI, 49); rng = np.random.default_rng(4); r_ = 1.05 + .10 * np.interp(a, np.linspace(0, 2 * PI, 13), np.append(rng.normal(size=12), 0)); rim = np.array([front(full, .052 + math.cos(t) * .042 * r, 1.318 + math.sin(t) * .080 * r) for t, r in zip(a, r_)]); rim[:, 1] = np.convolve(np.pad(rim[:, 1], 3, mode="wrap"), np.ones(7) / 7, "valid"); rim[-1] = rim[0]
    k.tube(rim, .0085 + .003 * np.sin(a * 5), "Skin", None, 10, closed=True, flat=.75); c = A(.052, 0, 1.318)
    for i in range(0, 48, 5): u = unit((rim[i] - c) * [1, 0, 1]); e = rim[i] + A(0, -.008, 0); m = np.linspace(-1, 1, 9); k.tube(np.array([e + u * (.004 + .017 * t) + A(0, .013 * t * t - .001, 0) for t in m]), .0019, "Rivet", None, 7)
    # Inside: black, with a weak red light where the heart was.
    G = lambda u, v: (lambda t, h: np.stack(np.broadcast_arrays(np.sin(t) * np.sin(h) * .118, -.020 - np.cos(t) * np.sin(h) * .088, 1.285 - np.cos(h) * .165), -1))(np.asarray(u)[:, None] * 2 * PI, .02 + np.asarray(v)[None] * (PI - .04)); s_ = k.sheet(G, "Black", {"spine_04": .6, "spine_03": .4}, closed=True, edges="", roll=0, size=.020, back=None, dents=0, tag="under")
    c = s_["V"].mean(0); v3 = s_["V"][s_["L"][:4]]; inward = (np.cross(v3[2] - v3[0], v3[3] - v3[1]) @ (v3.mean(0) - c)) < 0
    if not inward: st = np.concatenate([[0], np.cumsum(s_["T"])]); r = np.repeat(st[:-1] + st[1:] - 1, s_["T"]) - np.arange(len(s_["L"])); s_["L"] = s_["L"][r]; s_["U"] = s_["U"][r]
    rw = {"spine_04": .7, "spine_03": .3}
    for i, (q0, q1, r) in enumerate((((.050, -.030, 1.245), (.056, -.045, 1.335), .013), ((.020, -.020, 1.290), (.080, -.040, 1.310), .008), ((.045, -.035, 1.330), (.030, -.015, 1.400), .006))): t = np.linspace(0, 1, 14); k.tube(curve([q0, (A(*q0) + A(*q1)) / 2 + A(.006 * (i - 1), -.012, 0), q1], 14), r * np.sin(.15 + t * (PI - .3)) ** .6, "Glow", rw, 10, glow=.55 - .1 * i)
    # Skull and neck, turned to the front.
    W_ = straight(V); t = smooth(1.295, 1.375, z); ax = np.hypot(x + .035, y - .070); m = (z > 1.255) & (np.where(z < 1.34, ax < .098, x < .11)); H = W_ * (1 - t)[:, None] + headmap(j)(V) * t[:, None]; hv, hf, _ = keep(H, F, m); ob = less(tidy(hv, hf), 26000)
    hw = lambda v: (lambda s: s * (k.wt("head", v)) + (1 - s) * k.b.weights(v, ["spine_05", "neck_01", "neck_02", "head"]))(smooth(1.555, 1.625, v[:, 2] - .25 * (v[:, 1] - .01))[:, None]); sk = k.take(ob, "Skin", hw, tag="skin"); sk["W"] = k.spread(sk, sk["W"], 6)
    # Hand that held the heart, without it.
    al = along(V, S["wrist"], S["knuckle"]); near = np.linalg.norm(V - (A(*S["wrist"]) + (A(*S["knuckle"]) - A(*S["wrist"])) * .8), axis=1) < .16; m = (al > -.012) & near & (((V - HC) / A(.041, .035, .046)) ** 2).sum(1).__gt__(1.); hv, hf, _ = keep(handmap(j)(V), F, m); k.take(less(tidy(hv, hf), 15000), "Skin", "hand_l", tag="skin")
    n0 = len(k.P); k.gloves("Skin", .030, inflate=-.0026, seam=False); k.P[n0:] = [q for q in k.P[n0:] if q["V"][:, 0].mean() < 0]
    # Thread wound around the wrists, the neck and the ankles hides the joints.
    def wound_(c, ax_, r, h, turns, mat, w, seed=1, rr=.0026):
        fr_ = frame(unit(A(*ax_))); t = np.linspace(0, 1, int(turns * 26)); g = np.random.default_rng(seed); wob = np.interp(t, np.linspace(0, 1, 9), g.normal(size=9)) * h * .10; an = t * turns * 2 * PI
        tree = k.bvh([q for q in k.P if q["tag"] == "skin" or q["by"] == "gloves"]); Pt = []
        for q, o, s in zip(an, wob, t):
            o_ = A(*c) + fr_[2] * ((s - .5) * h + o); dr = np.cos(q) * fr_[0] + np.sin(q) * fr_[1]; hh = tree.ray_cast(Vector(o_ + dr * r * 2.2), Vector(-dr), r * 2.2); Pt.append((A(*hh[0]) if hh[0] is not None else o_ + dr * r) + dr * rr * .7)
        Pt = np.array(Pt); Pt = np.stack([np.convolve(np.pad(Pt[:, c], 4, mode="edge"), np.ones(9) / 9, "valid") for c in range(3)], 1); ctr = A(*c); od = Pt - ctr; od = unit(od - np.outer(od @ fr_[2], fr_[2])); Pt = Pt + od * (rr * 1.1 + .0012); k.tube(Pt, rr, mat, w, 6); return Pt
    fa = lambda s: unit(j["lowerarm_" + s] - j["hand_" + s])
    wound_(j["hand_l"] + fa("l") * .006, fa("l"), .036, .062, 12, "ThreadR", {"hand_l": .5, "lowerarm_l": .5}, 1, .0034); wound_(j["hand_r"] + fa("r") * .020, fa("r"), .036, .060, 11, "Thread", {"hand_r": .5, "lowerarm_r": .5}, 2, .0034)
    wound_((0, .030, 1.500), (0, -.25, 1), .075, .052, 5, "Rivet", None, 3, .0032); wound_((0, .020, 1.530), (0, -.25, 1), .070, .030, 3, "ThreadR", None, 5, .0026)
    # Gold staples down the middle line: that is what holds the ribs together.
    body = k.bvh([p, q]); zz = np.concatenate([np.arange(1.445, 1.13, -.021), np.arange(1.13, .99, -.030)])
    for i, h in enumerate(zz):
        l = .017 + .008 * (i % 3 == 0); tl = .004 * math.sin(i * 2.3); e = [front(body, sx * l, h + sx * tl) for sx in (-1, 1)]; c_ = front(body, 0, h); c_[1] = min(c_[1], (e[0][1] + e[1][1]) / 2) - .0065; k.tube(curve([e[0] + A(0, .006, 0), e[0] + A(0, -.004, 0), c_, e[1] + A(0, -.004, 0), e[1] + A(0, .006, 0)], 13), .0030, "Rivet", None, 8)
    zb = np.arange(1.40, 1.02, -.034); back_ = lambda h: (lambda r: A(*r[0]) if r[0] is not None else A(0, .1, h))(body.ray_cast(Vector((.004, .6, h)), Vector((0, -1, 0)), 1.2))
    for i, h in enumerate(zb):  # Backbone.
        c_ = back_(h); k.turned([(.0002, .020), (.010, .018), (.015, .010), (.017, 0), (.017, -.012)], "Bone", c_ + A(0, .004, 0), unit(A(0, 1, -.35)), None, .003, sq=.72)
    # Hips wound with rags, then the torn shroud on the shoulders.
    E = k.envelope(-.030); sw = k.skirtw(.80, .98, .55); tr = k.bvh([p, q])
    G = k.drapery(E, lambda u: 1.056 - .012 * np.sin(np.asarray(u) * 2 * PI), .30, 0, 360, off=.010, spread=.020, folds=16, amp=(.003, .014), nu=260, nv=60, seed=3, tree=tr, gap=.006); k.cloth(G, "ClothB", k.skirtw(.70, .98, .60), closed=False, edges="", hem=0, torn=rags(6, .55, 17), fray=160, size=.008, lining="ClothB")
    G = k.drapery(E, lambda u: 1.044 + .010 * np.sin(np.asarray(u) * 6), .62, -24, 20, (3, 3), off=.022, spread=.040, folds=4, amp=(.003, .026), nu=120, nv=110, seed=8, tree=tr, gap=.018); k.cloth(G, "ClothA", sw, edges="", hem=0, torn=rags(12, .40, 7), tear=moth(3, 5), fray=100, size=.008, lining="ClothB")
    G = k.drapery(E, lambda u: 1.044 - .012 * np.sin(np.asarray(u) * PI), .74, 62, 300, (10, 10), off=.024, spread=.085, folds=13, amp=(.004, .042), nu=300, nv=110, seed=15, tree=tr, gap=.020); k.cloth(G, "ClothA", sw, edges="", hem=0, torn=rags(9, .60, 13), tear=moth(5, 7), fray=220, size=.009, lining="ClothB")
    hp = k.bvh([q for q in k.P if "Cloth" in k.mats[np.asarray(q["M"])[0]]]); 
    for zc, tl, mt in ((1.016, .030, "ThreadR"), (1.004, -.040, "Rivet"), (1.028, .008, "ThreadR")): R_, N_ = k.hoop(hp, (0, -.012, zc), n=140, off=.005, tilt=lambda d, tl=tl: A(0, 0, tl * d[0])); k.tube(R_, .0036, mt, "pelvis", 7, closed=True)
    # The shroud hangs behind the arms, which stay free: it follows the back only.
    trunk = lambda q: dict(q, L=q["L"][(lm := np.repeat((np.abs(q["V"][q["L"][::3], 0]) < .165) & (q["V"][q["L"][::3], 2] > .95), 3))], T=q["T"][lm[::3]]); back = k.bvh([trunk(q_) for q_ in (p, q)] + [q_ for q_ in k.P if "Cloth" in k.mats[np.asarray(q_["M"])[0]]])
    G, pins = k.cloak(length=1.34, tree=back, folds=8, amp=(.012, .088), vary=.95, spread=.125, seed=6); G = k.clear(relax(k.clear(G, back, .016), 1), back, .012); k.cloth(G, "ClothA", k.capew(), edges="", hem=0, wr=.0030, torn=rags(23, .62, 17), tear=moth(9, 3), fray=320, size=.010, lining="ClothB", tag="shroud")
    # Three great needles are still planted in his back and shoulder, their threads hanging.
    for i, (at_, dr, L_) in enumerate((((-.120, .070, 1.450), (.30, -.42, -.86), .62), ((-.050, .115, 1.400), (.12, -.62, -.78), .70), ((-.170, .060, 1.430), (.52, -.25, -.82), .46))):
        dr = unit(A(*dr)); pw = {"spine_05": .7, "clavicle_r": .3}; e = needle(k, A(*at_) - dr * (L_ * .5 - .10), dr, L_, .0068, pw, "Trim"); g = np.random.default_rng(i); t = np.linspace(0, 1, 40); ln = .62 + .2 * i; pt = e + np.stack([-.06 * t - .02 * np.sin(t * 5 + i), .10 * np.sin(t * PI * .7) + .05 * t, -ln * t ** 1.25 + .02 * np.sin(t * PI)], 1); k.tube(pt, .0030 * (1 - .4 * t), "ThreadR", pw, 6, sway=np.repeat(t * .6, 7)); k.tube(e + np.stack([np.cos(t * 6 * PI) * .012, np.sin(t * 6 * PI) * .012, -.02 + .03 * t], 1), .0026, "ThreadR", pw, 6)
    return k
def Coeur():
    """The heart, built where the hand of the bind pose holds it: dark stone, gold staples, veins that glow. HR: half sizes."""
    k = Gear("Ecorche"); rx, ry, rz = .056, .048, .066
    def S_(u, v):
        t, h = np.asarray(u)[:, None] * 2 * PI, .03 + np.asarray(v)[None] * (PI - .06); z = np.cos(h); r = np.sin(h) ** .85 * (1 + .30 * z - .10 * z ** 3); xx = np.sin(t) * r; yy = -np.cos(t) * r; cr = np.exp(-((xx - .25 * z) / .16) ** 2); bump = 1 - .11 * cr * (z > -.75) - .07 * np.exp(-((z - .42 - .12 * np.sin(t)) / .10) ** 2); return np.stack(np.broadcast_arrays(xx * rx * bump - .010 * (1 - z), yy * ry * bump, (z - .10 * cr * smooth(.5, 1, z)) * rz), -1)
    P0 = k.sheet(S_, "Heart", "root", closed=True, edges="", roll=0, back=None, size=.0024, dents=0, relief=lambda u, v, e, G: .0016 * (np.abs(np.sin(u * 14 * PI + v * 9 + 2 * np.sin(v * 7))) ** 3) * np.sin(v * PI), glow=lambda u, v: 0 * u + 0 * v); g = k.last; tree = k.bvh([P0])
    def on(t, z, l=.0006): o = A(math.sin(t), -math.cos(t), 0); h = tree.ray_cast(Vector(o * .3 + A(0, 0, z * rz)), Vector(-o), .5); return A(*h[0]) + o * l if h[0] is not None else A(0, 0, z * rz)
    rng = np.random.default_rng(11)
    def vein(t, z, dt, dz, r, n, depth=0):
        Q_ = []
        for i in range(n): Q_.append(on(t, z)); t += dt + rng.normal() * .10; z = np.clip(z + dz, -.93, .80)
        Q_ = curve(np.array(Q_), n * 5); s = np.linspace(0, 1, len(Q_)); k.tube(Q_, r * (1 - .75 * s), "Glow", "root", 7, glow=np.repeat(.95 - .35 * s, 8))
        if depth < 2:
            for i in range(2, n - 1, 2): vein(t - dt * (n - i), z - dz * (n - i), dt * -1.6 + rng.normal() * .15, dz * .8, r * .6, max(4, n - 3), depth + 1)
    for t0 in (.3, 1.7, 3.0, 4.3, 5.4): vein(t0, .62, .06, -.17, .0026, 9)
    for q, r, m in (((A(.004, 0, .050), A(.006, .002, .078), A(-.004, .004, .100), A(-.030, .004, .108), A(-.044, .004, .092)), .0165, 0), ((A(-.026, -.008, .044), A(-.034, -.014, .068), A(-.030, -.018, .090)), .0125, 1), ((A(.032, .008, .040), A(.044, .012, .060), A(.052, .010, .080)), .0105, 2), ((A(.006, .004, .100), A(.012, .004, .122)), .0072, 3), ((A(-.012, .004, .106), A(-.012, .006, .128)), .0066, 4)):
        c = curve(q, 26) if len(q) > 2 else np.linspace(*q, 14); s = np.linspace(0, 1, len(c)); k.tube(c, r * (1 + .10 * np.sin(s * 22) * (r > .01) + .12 * smooth(.85, 1, s)), "Heart", "root", 16); e = unit(c[-1] - c[-3]); k.turned([(r * 1.12, -.001), (r * .80, .0006), (r * .72, -.006), (.0002, -.007)], "Glow", 18, c[-1], e, glow=.7); i = len(c) // 2; k.turned([(r * 1.02, -.004), (r * 1.16, -.002), (r * 1.16, .002), (r * 1.02, .004)], "Trim", 20, c[i], unit(c[i + 1] - c[i - 1]))
    # A wound closed with gold, and the red thread that goes to his needle.
    cut = np.array([on(t, z) for t, z in ((-.35, .50), (-.20, .25), (-.28, 0), (-.12, -.25), (-.05, -.5))]); k.last = g; k.gash(cut, .0060, "Heart", "root", lip=.0012, deep=.0030, jag=.3, core="Glow", shine=.9); k.last = g; k.suture(cut, .0140, .0095, "Rivet", "root", wire=.0014)
    for z0, tl in ((-.42, .5), (.15, -.4)): t = np.linspace(0, 2 * PI, 90); k.tube(np.array([on(a, z0 + tl * .35 * math.sin(a + 1), .0012) for a in t]), .0017, "Trim", "root", 6, closed=True)
    return k
def Aiguille():
    """Hooked needle cut from a long bone; the red thread is wound under the hand and runs in its eye."""
    k = Gear("Ecorche"); n = 150; z = np.linspace(-.40, 1.20, n); q = (z + .40) / 1.60; bow = .035 * np.sin(q * PI) ; hook = smooth(.93, 1., q); c = np.stack([-bow + .0 * z, 0 * z, z], 1); r = np.interp(q, [0, .03, .08, .25, .34, .60, .86, 1], [.012, .024, .021, .0150, .0155, .0185, .0130, .0075]) * (1 + .03 * np.sin(q * 90) * np.exp(-((q - .5) / .2) ** 2))
    k.tube(c, r, "Bone", "root", 20, flat=.72, up=(0, 1, 0), wear=None)
    # Point: goes on straight, then a barb comes back like the hook of a crochet.
    t = np.linspace(0, 1, 60); e = c[-1]; pt = e + np.stack([.030 * np.sin(t * PI * .55) * t, 0 * t, .26 * t], 1); k.tube(pt, np.maximum(.0082 * (1 - t) ** .75 * (1 + .7 * np.exp(-((t - .18) / .12) ** 2)), .0005), "Bone", "root", 16, flat=.62, up=(0, 1, 0), wear=.3 + .6 * np.repeat(t, 17))
    h = curve([(e[0] - .004, 0, 1.31), (.022, 0, 1.335), (.052, 0, 1.320), (.068, 0, 1.285), (.066, 0, 1.245), (.050, 0, 1.215)], 60); k.tube(h, np.maximum(.0120 * (1 - t) ** .7, .0006), "Bone", "root", 14, flat=.60, up=(0, 1, 0), wear=.2 + .7 * np.repeat(t, 15)); 
    # Knuckles of the bone at the foot, around the eye.
    for s in (-1, 1): k.sheet(lambda u, v, s=s: (lambda a, b: np.stack(np.broadcast_arrays(s * .017 + np.cos(a) * np.sin(b) * .023 - .004, np.sin(a) * np.sin(b) * .021, -.415 + np.cos(b) * .027), -1))(np.asarray(u)[:, None] * 2 * PI, .02 + np.asarray(v)[None] * (PI - .04)), "Bone", "root", closed=True, edges="", roll=0, back=None, size=.003, dents=.0004)
    a = np.linspace(0, 2 * PI, 41); k.tube(np.stack([-.004 + np.cos(a) * .017, 0 * a, -.455 + np.sin(a) * .030], 1), .0056, "Trim", "root", 10, closed=True)
    # Grip of thread, gold rings, coils near the hook.
    def coil(z0, z1, rr, mat, turns, seed=0): t = np.linspace(0, 1, int(turns * 18)); zz = z0 + (z1 - z0) * t; R = np.interp(zz, z, r) + rr * .7; X = np.interp(zz, z, c[:, 0]); an = t * turns * 2 * PI; k.tube(np.stack([X + np.cos(an) * R, np.sin(an) * R * .76, zz + .0012 * np.sin(an * .37 + seed)], 1), rr, mat, "root", 6)
    coil(-.115, .125, .0030, "ThreadR", 40); coil(1.02, 1.12, .0030, "ThreadR", 15, 2); coil(-.30, -.25, .0026, "Thread", 9, 3)
    for h_ in (-.125, .135, 1.005, 1.135, -.315, -.24): R = float(np.interp(h_, z, r)); X = float(np.interp(h_, z, c[:, 0])); k.turned([(R * .8, -.007), (R * 1.18, -.006), (R * 1.30, 0), (R * 1.18, .006), (R * .8, .007)], "Trim", 26, (X, 0, h_), X=(1, 0, 0), sq=.78)
    s = np.linspace(0, 1, 60); k.tube(curve([(-.004, .004, -.430), (.040, .012, -.52), (.010, .020, -.68), (-.030, .006, -.80), (.004, -.010, -.93), (.020, 0, -1.02)], 60), .0034 * (1 - .4 * s), "ThreadR", "root", 7); k.tube(curve([(-.012, -.006, -.440), (-.050, -.012, -.50), (-.055, 0, -.60), (-.070, .010, -.70)], 40), .0030, "ThreadR", "root", 7)
    ln = curve([(c[int(n * .93), 0] + .02, 0, 1.03), (.050, .012, .82), (.056, .014, .55), (.030, .010, .28), (.018, .004, .13)], 60); k.tube(ln, .0026, "ThreadR", "root", 6)
    return k
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; draft = "--draft" in a; col = tints("Ecorche"); meta_f = ROOT + "/ArtSource/Export/boss_Ecorche.json"
    for n in [x for x in a if not x.startswith("--") and x.isalpha()]:
        if n == "body":
            k = Body(draft); d = {}
            for p in k.P: q = (k.mats[np.asarray(p["M"])[0]], p["by"], p["tag"]); d[q] = d.get(q, 0) + int((p["T"] - 2).sum())
            print("@@ tris", sum(d.values()), sorted(d.items(), key=lambda q: -q[1])[:12]); k.cull(tag="none"); k.settle(); thin(k, dict(gloves=.42, ClothA=.40, ClothB=.45)); ob = k.finish(ao=not draft)
            for f, v in [(f, v) for f, v in (("head", ((0, 0, (0, -.02, 1.62), .50), (50, 5, (0, -.02, 1.62), .50), (180, 0, (0, -.02, 1.45), .80))), ("hand", HAND), ("feet", FEET), ("close", CLOSE)) if "--" + f in a] + [("", FULL)]: look([ob], f"{OUT}body{'_' + f if f else ''}.jpg", v, colors=col); print("@@ look", f)
            if "--export" in a: k.export()
            continue
        left = n == "heart"; nm = "SM_Ecorche_Coeur" if left else "SM_Ecorche_Weapon"; clear(); b_ = Kit("Ecorche").b if left else None; k = Coeur() if left else Aiguille(); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if left and o.type in ("ARMATURE", "MESH")]; ob = k.finish_arm(not draft); V = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float); ob.data.calc_loop_triangles(); print("@@", nm, len(ob.data.loop_triangles), V.min(0).round(3), V.max(0).round(3))
        look([ob], f"{OUT}{n}.jpg", ((0, 4, (0, 0, .02), .26), (90, 4, (0, 0, .02), .26), (180, 4, (0, 0, .02), .26)) if left else ((0, 0, (0, 0, .3), 2.1), (0, 0, (.03, 0, 1.20), .6), (30, 0, (0, 0, -.2), .6)), colors=col, size=(700, 900))
        if "--export" in a:
            if left:  # From the bind pose to the axes of the hand bone.
                h = json.load(open(ROOT + "/ArtSource/Reference/poses.json"))["ref"]["hand_l"]["w"]; c = handmap(b_.j)(HC[None])[0]; C = c + V; x_, y_, z_, w_ = h[3:7]; R = np.array(Quaternion((w_, x_, y_, z_)).to_matrix()); l = (C * [100, -100, 100] - A(*h[:3])) @ R / 100; Q_ = l * [1, -1, 1]
            else: Q_ = V * [-1, -1, 1] + [-.098, -.016, 0]
            ob.data.vertices.foreach_set("co", Q_.astype(np.float32).ravel()); ob.data.update(); ob.name = nm; export_static(ob, f"{ROOT}/ArtSource/Export/{nm}.fbx"); m = json.load(open(meta_f)) if os.path.exists(meta_f) else {}; m[nm] = dict(folder="/Game/Meshes/Weapons", nanite=True, collision="none"); json.dump(m, open(meta_f, "w"), indent=1); print("@@ exported", nm, Q_.mean(0).round(3))
