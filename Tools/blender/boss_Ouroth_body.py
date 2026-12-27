"""Ouroth: flesh, bones, sutures, wheel of worlds. model() returns the mesh and the bones. Used by boss_Ouroth.py."""
from boss_Ouroth_base import *
QUICK = "--draft" in sys.argv
OPEN = (0., 1.215, .074, .125)  # Wound of the chest in the scan: centre x, z, half width, half height.

def finger_weights(V, ch):
    """How much of each finger every point of the hand belongs to, and the place along its bones."""
    D, S = [], []
    for j in range(5):
        P = FS[j]; d = np.full(len(V), 9.)
        for a, b in zip(P[:-1], P[1:]): e = b - a; u = np.clip((V - a) @ e / e.dot(e), 0, 1); d = np.minimum(d, np.linalg.norm(V - a - u[:, None] * e, axis=1))
        D.append(d); S.append(smooth(-.012, .010, (V - P[0]) @ unit(P[1] - P[0])))
    D, S = np.stack(D, 1), np.stack(S, 1); W = 1 / (D + .001) ** 6; W /= W.sum(1, keepdims=True); return W * S * smooth(.034, .020, D.min(1))[:, None]
def limb(V, ch, FM, k, up):
    """Carries an arm with its hand. Returns the places, and the weights over (upper, fore, hand) and over the bones of the fingers."""
    P, W = ch(V); near = (V - WR) @ unit(MC - WR) > -.01; F_ = np.zeros((len(V), 5)); F_[near] = finger_weights(V[near], ch); W = W.copy(); O = P * (1 - F_.sum(1, keepdims=True)); FW = {}
    for j in range(5):
        n = len(FS[j]); c = Chain(FS[j], [HN] * n, FM[j], [up] * n, k[:n] if j else k[1:n + 1], [0, .008, .007, 0][:n - 1] + [0]); q, w = c(V); O += q * F_[:, j, None]
        for i in range(n - 1): FW[j, i] = w[:, i] * F_[:, j]
    W *= (1 - F_.sum(1, keepdims=True)); return O, W, FW
def relief(c, n, r, name, V, amount=1., turn=0., axes=None):
    """A face pressed from the inside against the skin. Returns the push along n for each point."""
    H, X, Zr = relief.H; x, u = axes; d = V - c; a, b, h = d @ x / r, d @ u / r, d @ n; g = len(H); i = np.clip((a * .5 + .5) * (g - 1), 0, g - 1.001); j = np.clip((b * .5 + .5) * (g - 1), 0, g - 1.001); i0, j0 = i.astype(int), j.astype(int); fi, fj = i - i0, j - j0
    z = H[i0, j0] * (1 - fi) * (1 - fj) + H[i0 + 1, j0] * fi * (1 - fj) + H[i0, j0 + 1] * (1 - fi) * fj + H[i0 + 1, j0 + 1] * fi * fj; rad = np.hypot(a, b * .85); m = rad < 1.6
    return np.where(m, r * amount * z * smooth(1.08, .62, rad), 0)
def load_relief():
    """Depth map of the face of the scan, with the eyes hollowed and the mouth open: people scream in there."""
    d = np.load(SCAN + "ouroth_body.npz"); V, F = d["V"].astype(float), d["F"]; b = tree(*take(V, F, V[:, 2] > 1.42)); g = 72; q = np.linspace(-1, 1, g); X, Zr = np.meshgrid(q, q, indexing="ij"); H = np.zeros((g, g))
    for i in range(g):
        for j in range(g):
            zz = Zr[i, j]; zz = zz + .16 * smooth(-.15, -.75, zz); h = b.ray_cast(Vector((X[i, j] * .092, -1, 1.560 + zz * .118)), Vector((0, 1, 0))); H[i, j] = (-.035 - h[0][1]) / .10 if h[0] is not None else 0
    H = np.clip(H, 0, 2); D = lambda a, b: np.exp(-((np.abs(a) - .36) / .19) ** 2 - ((b - .13) / .12) ** 2) + np.exp(-(a / .20) ** 2 - ((b + .52) / .22) ** 2)
    for _ in range(2): H[1:-1, 1:-1] = H[1:-1, 1:-1] * .5 + (H[:-2, 1:-1] + H[2:, 1:-1] + H[1:-1, :-2] + H[1:-1, 2:]) * .125
    H = H * .62 - .20 * (np.exp(-((np.abs(X) - .36) / .19) ** 2 - ((Zr - .13) / .12) ** 2)) - .40 * np.exp(-(X / .20) ** 2 - ((Zr + .52) / .22) ** 2); relief.H = (H, X, Zr); relief.D = D
# Faces under the skin: place near the body, size, turn.
FACES = [((-1.05, -1.0, 4.15), .34, .2), ((.95, -.6, 2.75), .30, -.35), ((-.70, -.8, 2.35), .27, .3), ((1.95, -.5, 4.2), .27, -.2), ((-2.2, -.3, 3.7), .27, .15), ((.55, 1.2, 3.6), .36, .1), ((-.75, 1.2, 2.9), .32, -.2), ((1.0, .9, 2.3), .27, .2)]
TOWERS = [(.62, .66, 4.72, .30, 1.45, .23, 0), (-.66, .64, 4.74, -.34, 1.15, .27, 1), (.18, .86, 4.60, .04, 1.95, .19, 2), (1.28, .25, 4.72, .62, .85, .17, 0), (-1.36, .20, 4.72, -.66, .95, .16, 2)]

def model():
    rng = np.random.default_rng(9); bones = bones_(); m = Beast(bones); load_relief(); d = np.load(SCAN + "ouroth_body.npz"); V0, F0 = d["V"].astype(float), d["F"]; V0, F0 = take(V0, F0, (V0[:, 2] > CUT - .004) | (np.abs(V0[:, 0]) > .27)); V0, F0 = big(V0, F0); sg = np.where(V0[:, 0] >= 0, 1., -1.); U = V0 * np.stack([sg, np.ones_like(sg), np.ones_like(sg)], 1); E0 = edges(F0)
    # --- The scan takes the shape of the giant.
    pl = (U - A3(.165, 0, 1.26)) @ unit(A3(.95, 0, .10)); arm = smooth(-.012, .058, pl) * (U[:, 2] < 1.45); hd = smooth(1.475, 1.530, U[:, 2] - .35 * (U[:, 1] + .03)); T = trunk(U); T = T * (1 - hd[:, None]) + headmap(U) * hd[:, None]; A, AW, FW = limb(U, ARM, FD, [8.6, 9.4, 9.0, 8.4], (0, .1, 1)); P = T * (1 - arm[:, None]) + A * arm[:, None]
    rim = np.zeros(len(P), bool); e_, n_ = np.unique(np.sort(np.concatenate([F0[:, [0, 1]], F0[:, [1, 2]], F0[:, [2, 0]]]), 1), axis=0, return_counts=True); rim[e_[n_ == 1].ravel()] = True; edge = relax(rim.astype(float)[:, None], E0, 14)[:, 0]; hold = 1 - np.clip(edge * 6, 0, 1); fing = sum(FW.values()) * arm
    hx, hy, hz = np.abs(V0[:, 0]), V0[:, 1], V0[:, 2]; dig = .15 * np.exp(-((hx - .033) / .017) ** 2 - ((hz - 1.578) / .013) ** 2) * (hy < -.08) + .20 * np.exp(-((hx - .056) / .022) ** 2 - ((hz - 1.532) / .020) ** 2 - ((hy + .085) / .035) ** 2) + .13 * np.exp(-((hx - .070) / .020) ** 2 - ((hz - 1.600) / .025) ** 2 - ((hy + .080) / .03) ** 2) - .07 * np.exp(-((hz - 1.592) / .008) ** 2 - ((hx - .030) / .024) ** 2) * (hy < -.09); hn = normals(P, F0); P = P - hn * (sg * dig * hd)[:, None]
    # Muscles: what stands above the smooth body is raised again, at two sizes.
    s1, s2 = relax(P, E0, 14), relax(P, E0, 90); P = P + ((P - s1) * .55 + (s1 - s2) * .85) * (hold * (1 - .75 * hd) * (1 - .7 * np.clip(fing + smooth(.90, .86, U[:, 2]) * arm, 0, 1)))[:, None]
    P *= np.stack([sg, np.ones_like(sg), np.ones_like(sg)], 1); N = normals(P, F0); body = hold * (1 - hd)
    P += N * ((fbm(P, .9, 3, 3) * .055 + fbm(P, 3.1, 5, 3) * .016) * body)[:, None]; N = normals(relax(P, E0, 20), F0); b0 = tree(P, F0); lumps = np.zeros(len(P))
    for c, r, tu in FACES: q, n = snap(b0, [c]); e = np.linalg.norm(P - q[0], axis=1); lumps = np.maximum(lumps, r * .10 * smooth(r * 1.9, r * .9, e) * body)
    for x, y, z, tl, hh, rr, kind in TOWERS: q, n = snap(b0, [(x, y, z)]); e = np.linalg.norm(P - q[0], axis=1); lumps += .34 * np.exp(-(np.maximum(e - rr * .8, 0) / .20) ** 2) * (e < 1.4) * body  # The skin is pulled up around each tower.
    P += N * lumps[:, None]
    # --- Weights: the same places as the shape, so that nothing tears.
    z = U[:, 2]; a2 = smooth(.018, .095, pl) * (z < 1.45); g = lambda a, b: smooth(a, b, z); c1, c2, c3 = g(1.0, 1.10), g(1.15, 1.27), g(1.425, 1.500); c4 = hd; w = {"body": 1 - c1, "spine": c1 * (1 - c2), "chest": c1 * c2 * (1 - c3), "neck": c1 * c2 * c3 * (1 - c4), "head": c1 * c2 * c3 * c4}; w = {k: x * (1 - arm) for k, x in w.items()}
    for n, s in SIDE:
        on = (sg == s); w[f"clav_{n}"] = np.clip(arm - a2, 0, 1) * on
        for i, b in enumerate(("upper", "fore", "hand")): w[f"{b}_{n}"] = a2 * AW[:, i] * on
        for (j, i), x in FW.items(): w[f"f{j}{i}_{n}"] = a2 * x * on
    W = bw(m, w)
    # --- Wounds: the chest, the lower face, the nose.
    cx, cz, hw, hh = OPEN; front = V0[:, 1] < -.02; ang = np.arctan2((V0[:, 2] - cz) / hh, (V0[:, 0] - cx) / hw); rad = np.hypot((V0[:, 0] - cx) / hw, (V0[:, 2] - cz) / hh); ragged = 1 + .10 * np.sin(5 * ang + 1) + .07 * np.sin(11 * ang) + .05 * np.sin(23 * ang + 2); hole = front & (rad < ragged)
    line = 1.533 + .010 * np.sin(V0[:, 0] * 95 + 1) + .006 * np.sin(V0[:, 0] * 230) - .22 * np.clip(V0[:, 1] + .135, 0, .10); mouth = (V0[:, 1] < -.046 - .25 * np.clip(1.50 - V0[:, 2], 0, .1)) & (V0[:, 2] < line) & (V0[:, 2] > 1.452 + .10 * np.abs(V0[:, 0])); nose = (np.hypot(V0[:, 0] / .017, (V0[:, 2] - 1.543) / .024) < 1 + .2 * np.sin(ang * 7)) & (V0[:, 1] < -.13); gone = mouth | nose
    sock = np.exp(-((hx - .033) / .021) ** 2 - ((hz - 1.574) / .017) ** 2) * (hy < -.08) * hd; char = np.clip(.9 * sock + smooth(1.02, .86, U[:, 2]) * arm * 1.0 + .25 * smooth(1.2, .95, z) * (1 - arm), 0, 1); wet = np.exp(-((rad - ragged) / .16) ** 2) * front; X = np.concatenate([W, char[:, None], wet[:, None], lumps[:, None]], 1); nb = W.shape[1]
    def skin(sel, tris, mat, over=None):
        v, f, x = take(P, F0, sel, X); v = hem(v, f); v, f, x = thin(v, f, x, tris); w_ = x[:, :nb]; w_ = np.where(w_ < .02, 0, w_); w_ /= w_.sum(1, keepdims=True)
        if over: w_ = m.wt(over, v)
        a = len(m.v); put(m, v, f, mat, w_, .42, k=3.4); m.info[a] = np.clip(x[:, nb], 0, 1); return v, f
    m.info = {}; m.clean = []; tris = 80000 if QUICK else 86000; sv, sf = skin(~hole & ~gone, tris, SKIN); m.back = sb = tree(sv, sf); far = np.abs(sv[:, 0]) < 1.55 - .25 * smooth(2.6, 2.0, sv[:, 2]); m.torso = tree(sv, sf[far[sf].all(1)])
    cv, cf, cx_ = take(P + N * .012, F0, hole & ~gone, X); cv = hem(cv, cf); cv, cf, cx_ = thin(cv, cf, cx_, 9000); a = len(m.v); put(m, cv, cf, SKIN, "sew", .42); m.info[a] = np.zeros(len(cv)); cb = tree(cv, cf)
    print("@@ skin", len(sf), "cover", len(cf), "box", sv.min(0).round(2), sv.max(0).round(2), flush=True)
    # Rims: thick wet lips where the skin is cut, curled strips around the chest.
    ring = []; t = np.linspace(0, W2, 200, endpoint=False)
    for q in t: k = 1 + .10 * S(5 * q + 1) + .07 * S(11 * q) + .05 * S(23 * q + 2); ring.append((cx + hw * k * C(q), cz + hh * k * S(q)))
    ring = np.array(ring); yy = np.array([(lambda s: s[:, 1].min() if len(s) else -.1)(V0[(np.abs(V0[:, 0] - x) < .006) & (np.abs(V0[:, 2] - z_) < .006) & front]) for x, z_ in ring]); R0 = np.array([trunk(A3(x, y, z_)[None])[0] for (x, z_), y in zip(ring, yy)]); R1, RN = snap(sb, R0); R1 = np.concatenate([R1, R1[:1]]); RN = np.concatenate([RN, RN[:1]])
    for _ in range(5): R1[1:-1] = R1[1:-1] * .5 + (R1[2:] + R1[:-2]) * .25
    mid = R1.mean(0); chestw = m.near(["spine", "chest"], 5); r = .055 + .02 * np.sin(np.arange(len(R1)) * .9) + .015 * np.sin(np.arange(len(R1)) * .37); m.t(R1 - RN * .02, r, FLESH, chestw, 10, wear=.7)
    for i in range(22):
        k = int(i / 22 * 200); p, n = R1[k], RN[k]; o = unit(p - mid); o = unit(o - n * o.dot(n)); x = np.cross(n, o); L = rng.uniform(.22, .50); wd = rng.uniform(.10, .19); TT = np.linspace(0, 1, 9); UU = np.linspace(-1, 1, 6); G_ = np.zeros((6, 9, 3))
        for a_, u in enumerate(UU): G_[a_] = p - o * .05 + o * (L * np.sin(TT * 1.7) * .75)[:, None] + n * (.03 + L * .55 * TT ** 1.6 + .02 * np.sin(u * 5 + TT * 6))[:, None] + x * (u * wd * (1 - TT ** 2 * .75))[:, None]
        m.grid(G_, SKIN if i % 3 else FLESH, chestw, thick=.022, inner=FLESH, wear=.6)
    # The cover of the chest is laced: long threads from one side of the wound to the other, over the light that leaks between them.
    vz = np.linspace(-.92, .92, 15); LP, LN = snap(cb, [trunk(A3(cx + .008 * S(q * 9), -.14, cz + hh * q)[None])[0] + A3(0, -.3, 0) for q in vz], .0); Lm = CubicSpline(np.arange(15), LP)(np.linspace(0, 14, 90)); Ln = unit(CubicSpline(np.arange(15), LN)(np.linspace(0, 14, 90))); Lm, Ln = snap(cb, Lm + Ln * .05, .004); m.t(Lm, .030, BLACK, "sew", 6); m.t(Lm + Ln * .012, .014, G["Core"], "sew", 6, glow=1.); staples(m, Lm, Ln, "sew", .19, .27, .024, cb, 4, .07)
    for k in range(0, 200, 7): staples(m, R1[[k, k + 1, k + 2, k + 3]], RN[[k, k + 1, k + 2, k + 3]], "sew", .10, .17, .022, None, k, .06)
    sw = sv, W_near(m, sv, P, W)
    for name, go in (("faces", lambda: faces(m, sb, sw)), ("veins", lambda: veins(m, sb, sw, rng)), ("chest", lambda: chest_inside(m, rng)), ("head", lambda: head(m, rng, sb, V0, P)), ("wounds", lambda: wounds(m, sb, rng)), ("spine", lambda: spine(m, sb, rng)), ("hands", lambda: hands(m, rng)), ("arms2", lambda: second_arms(m, d, rng, sb)), ("lower", lambda: lower(m, rng, sb)), ("wheel", lambda: wheel(m, rng)), ("towers", lambda: towers(m, sb, rng))):
        a = len(m.f); go(); print("@@ part", name, sum(len(f) - 2 for f in m.f[a:]), flush=True)
    return m, bones

def W_near(m, sv, P, W):
    kd = KDTree(len(P)); [kd.insert(c, i) for i, c in enumerate(P)]; kd.balance(); return W[[kd.find(c)[1] for c in sv]]
def like(sw):
    """Weights read from the skin below."""
    if not hasattr(like, "kd"): like.kd = KDTree(len(sw[0])); [like.kd.insert(c, i) for i, c in enumerate(sw[0])]; like.kd.balance()
    def f(v):
        o = []
        for p in v: q = like.kd.find_n(p, 4); k = np.array([1 / (x[2] + .01) for x in q]); o.append((sw[1][[x[1] for x in q]] * k[:, None]).sum(0) / k.sum())
        return np.array(o)
    return f
def faces(m, sb, sw):
    """Faces of the swallowed, pressed from the inside against the stretched skin."""
    g = 32; q = np.linspace(-1.25, 1.25, g); A_, B_ = np.meshgrid(q, q * 1.2, indexing="ij"); k = 1 / np.maximum(1, np.hypot(A_ / 1.25, B_ / 1.5) + 1e-6); A_, B_ = A_ * k, B_ * k; far = np.hypot(A_ / 1.25, B_ / 1.5)
    for c, r, tu in FACES:
        r = r * 1.12; o, n = snap(sb, [c]); o, n = o[0], unit(n[0] * (1, 1, .5)); x = unit(np.cross(Z3, n)); u = np.cross(n, x); x, u = x * C(tu) + u * S(tu), u * C(tu) - x * S(tu); G_ = np.zeros((g, g, 3)); hh = np.full((g, g), np.nan)
        for i in range(g):
            for j in range(g): h = sb.ray_cast(Vector(o + x * A_[i, j] * r + u * B_[i, j] * r + n * .5), Vector(-n), .95); hh[i, j] = np.nan if h[0] is None else (np.array(h[0]) - o) @ n
        bad = np.isnan(hh); hh[bad] = np.nanmin(hh) if not bad.all() else 0.; base = hh.copy()
        for _ in range(30): b = hh.copy(); b[1:-1, 1:-1] = (hh[:-2, 1:-1] + hh[2:, 1:-1] + hh[1:-1, :-2] + hh[1:-1, 2:]) / 4; hh = np.where(far < .8, b, hh)
        F_ = o + x * (A_ * r)[..., None] + u * (B_ * r)[..., None]; z = relief(o, n, r, "", F_.reshape(-1, 3), 1., 0., (x, u)).reshape(g, g); ring = np.sin(np.arctan2(B_, A_) * 11 + 3 * A_) * np.exp(-((far - .80) / .13) ** 2) * .035 * r
        P = F_ + n * (hh + z + ring - .035 * smooth(.88, 1., far))[..., None]; dk = np.clip(relief.D(A_, B_) * 1.1, 0, .85) * smooth(1., .7, far); m.clean.append((len(m.v), dk.ravel())); m.grid(P, SKIN, like(sw), thick=0, flip=True, wear=.7, dark=dk)
def veins(m, sb, sw, rng):
    """Swollen veins that run along the muscles."""
    lk = like(sw); starts = [(s * x, y, z, d) for s in (-1, 1) for x, y, z, d in ((1.5, -1, 4.6, (.5, 0, -1)), (1.2, -1, 4.4, (.9, 0, -.5)), (2.2, -.8, 4.0, (.3, 0, -1)), (2.9, -.2, 3.3, (0, -.4, -1)), (2.4, -1, 2.9, (0, -.5, -1)), (2.8, -.7, 2.3, (0, -.5, -1)), (2.2, -1.6, 1.3, (0, -.7, -1)), (.45, -1.3, 5.0, (.3, .3, -.4)), (.6, -.6, 5.3, (.3, .8, -.3)), (.8, 1.3, 4.5, (.3, .1, -1)), (.5, 1.4, 3.9, (.4, 0, -1)), (1.1, -.3, 3.2, (-.3, 0, -1)), (.9, -.7, 2.8, (-.2, 0, -1)))]
    for x, y, z, d in starts:
        for b in range(1 + (x > 1.4)):
            p, n = snap(sb, [(x + b * .12, y, z)]); p, n = p[0], n[0]; d_ = unit(d); P, N = [p], [n]
            for i in range(26): d_ = unit(d_ + rng.normal(size=3) * .42 + A3(*d) * .25); d_ = unit(d_ - n * d_.dot(n)); q, n = snap(sb, [p + d_ * .065]); p, n = q[0], n[0]; P.append(p); N.append(n)
            P, N = np.array(P), np.array(N)
            for _ in range(2): P[1:-1] = P[1:-1] * .5 + (P[2:] + P[:-2]) * .25
            m.t(P - N * .004, .024 * np.sin(np.linspace(.25, PI, 27)) ** .6 * rng.uniform(.6, 1.) + .002, SKIN, lk, 6, wear=.35, dark=.25)
def curl(P, n=30): P = np.asarray(P, float); return CubicSpline(np.arange(len(P)), P)(np.linspace(0, len(P) - 1, n))


def chest_inside(m, rng):
    """The hollow where the swallowed worlds burn: wet wall, real ribs that open like teeth, a small sun and what turns around it."""
    b = np.load(SCAN + "ouroth_bones.npz"); core = A3(0, -.42, 3.72); wall = m.near(["spine", "chest"], 4); u, v = np.linspace(0, W2, 49), np.linspace(.04, PI * .62, 30); UU, VV = np.meshgrid(u, v, indexing="ij"); D = np.stack([np.cos(UU) * np.sin(VV), np.cos(VV), -np.sin(UU) * np.sin(VV)], -1); q = D.reshape(-1, 3); rr = 1 + .07 * fbm(q, 2.2, 1, 3).reshape(49, 30) + .05 * np.sin(D[..., 2] * 17 + 2 * np.sin(UU * 3)); W_ = core + A3(0, .06, -.10) + D * A3(.84, .66, 1.02) * rr[..., None]
    m.grid(W_, FLESH, wall, thick=0, closed=True, flip=False, wear=.7, dark=.35 * (D[..., 1] > 0))
    V = b["V_ripcage"].astype(float); F = b["F_ripcage"]; V = (V - A3(-7.4105, 0, 1.327)) * .90 + A3(0, .004, 1.243); keep = ~((np.abs(V[:, 0]) < .030 + .012 * np.sin(V[:, 2] * 90) + .010 * np.sin(V[:, 2] * 37)) & (V[:, 1] < -.03)); V, F = take(V, F, keep); V[:, 0] *= .88; P = trunk(V); fr_ = smooth(.02, -.10, V[:, 1]); P[:, 1] -= .16 * fr_; P[:, 0] += np.sign(P[:, 0]) * .10 * fr_; P, F, _ = thin(P, F, np.ones((len(P), 1)), 12000 if QUICK else 9000); put(m, P, F, BONE, wall, .8, k=2.5)
    m.e(core, (.24, .24, .24), G["Core"], "core", 24, glow=1.); kinds = ("Ember", "Arc", "Time", "Void", "Leaf", "White", "Blood", "Ember")
    for i in range(8): a = i * 2.4; r = .36 + .045 * i; o = core + A3(C(a) * r, S(a) * r * .75, .22 * S(a * 1.7)); m.e(o, (.022 + .010 * (i % 3),) * 3, G[kinds[i]], "core", 12, glow=1.); m.ring(core, r, .006, GOLD, "core", "z", 40, .3 * S(i * 1.3))
    for i in range(16):  # Tendons between the wall and the sun, and gold threads that hold it.
        d = unit(rng.normal(size=3) * (1, .7, 1.2)); a, c = core + d * A3(.80, .55, 1.0), core + d * .20; mid = (a + c) / 2 + rng.normal(size=3) * .10; Q = CubicSpline(np.arange(3), [a, mid, c])(np.linspace(0, 2, 12)); m.t(Q, np.interp(np.linspace(0, 1, 12), [0, .5, 1], [.05, .014, .022]) if i % 2 else .009, FLESH if i % 2 else GOLD, {"chest": np.repeat([np.linspace(1, .3, 12)], 9, 0).ravel(), "core": np.repeat([np.linspace(0, .7, 12)], 9, 0).ravel()}, 8)

def head(m, rng, sb, V0, P):
    """A sleeping human face, sewn over a skull whose jaw hangs open; behind the teeth, rings of other teeth."""
    b = np.load(SCAN + "ouroth_bones.npz"); V, F = b["V_Skull"].astype(float), b["F_Skull"]; c = A3(2.3373, -.045, .36); V = (V - c) * A3(.965, .97, .985) + A3(0, -.049, 1.5935); lab = pieces(V, F); low = np.zeros(len(V), bool);
    mx = np.full(len(V), -9.); np.maximum.at(mx, lab, V[:, 2]); mn = np.full(len(V), 9.); np.minimum.at(mn, lab, V[:, 2]); low = mx[lab] < 1.514; low |= (mx[lab] < 1.560) & (mn[lab] < 1.47)
    for sel, w, dz in ((~low, "head", 0), (low, "jaw", 1)):
        v, f = take(V, F, sel); q = v.copy()
        if dz: q = (v - A3(0, -.045, 1.530)); q[:, 0] *= 1.10; q[:, 1] *= 1.16; q[:, 2] *= 1.22; q = q @ np.array(Matrix.Rotation(math.radians(17), 3, "X")).T; q += A3(0, -.045, 1.530)
        w_, h = headmap(q), 0; w_, f, _ = thin(w_, f, np.ones((len(w_), 1)), (9000 if QUICK else 13000) if not dz else 8000); put(m, w_, f, BONE, w, .8, k=2.8)
    H = lambda x, y, z: headmap(A3(x, y, z)[None])[0]
    # Throat: a wet funnel from the palate to the neck, with three rings of hooked teeth and the light of the furnace at the bottom.
    ax = [H(0, -.128, 1.500), H(0, -.095, 1.500), H(0, -.055, 1.497), H(0, -.015, 1.480), H(0, .005, 1.455)]; Q = CubicSpline(np.arange(5), ax)(np.linspace(0, 4, 26)); r = np.interp(np.linspace(0, 1, 26), [0, .3, .7, 1], [.30, .34, .27, .10]); T = unit(np.gradient(Q, axis=0)); X = np.tile([1., 0, 0], (26, 1)); Y = np.cross(T, X); th = np.linspace(0, W2, 33); Gd = np.stack([Q + (X * C(a) * 1.05 + Y * S(a) * .92) * (r * (1 + .06 * np.sin(np.arange(26) * 1.4) + .03 * S(5 * a)))[:, None] for a in th]); tw = lambda v: m.wt({"head": np.full(len(v), .55), "jaw": np.full(len(v), .45)}, v); m.grid(Gd, FLESH, tw, thick=0, closed=True, flip=True, wear=.8)
    for k, (i, n) in enumerate(((3, 22), (8, 18), (13, 14))):
        for j in range(n): a = W2 * (j + .5 * (k % 2)) / n; o = Q[i] + (X[i] * C(a) * 1.05 + Y[i] * S(a) * .92) * r[i]; inw = unit(Q[i] - o); m.t([o - inw * .03, o + inw * .11 - T[i] * .04, o + inw * .17 + T[i] * .07], [.030, .020, .002], BONE, "jaw" if o[2] < Q[i][2] else "head", 7, wear=.5)
    m.e(Q[23], (.10, .10, .10), G["Core"], "neck", 14, glow=1.); tg = CubicSpline(np.arange(4), [H(0, -.03, 1.478), H(.004, -.075, 1.482), H(.0, -.115, 1.470), H(-.006, -.150, 1.462)])(np.linspace(0, 3, 20)); m.t(tg, np.linspace(.13, .02, 20), FLESH, "jaw", 12, wear=.9)
    for s, n in ((1, "l"), (-1, "r")):
        # Cheeks: strips of skin that stretch between the face and the jaw.
        for i, (y0, z0, y1, z1, x0, x1) in enumerate(((-.062, 1.535, -.052, 1.488, .066, .058), (-.080, 1.530, -.072, 1.478, .061, .054), (-.098, 1.527, -.092, 1.470, .053, .047), (-.045, 1.520, -.028, 1.470, .064, .058))):
            a, c = H(s * x0, y0, z0), H(s * x1, y1, z1); o = A3(s, 0, 0); q = np.linspace(0, 1, 14); L = a + (c - a) * q[:, None] - o * (.09 * np.sin(q * PI))[:, None]; UU = np.linspace(-1, 1, 6); wd = .085 * (1 - .62 * np.sin(q * PI)) * (1 + .2 * (i % 2)); G_ = np.stack([L + A3(0, 1, 0) * (u * wd)[:, None] + o * (.02 * (1 - u * u)) for u in UU]); m.grid(G_, SKIN if i != 1 else FLESH, (lambda v, a=a, c=c: (lambda t: m.wt({"head": 1 - t, "jaw": t}, v))(smooth(.1, .9, (v - a) @ (c - a) / (c - a).dot(c - a)))), thick=.018, inner=FLESH, flip=s > 0, wear=.6)
        # Outer mandibles, folded along the jaw. They open like a flower when he roars.
        h = np.array(bones_()[f"mand_{n}"][1]); K = CubicSpline(np.arange(5), [h + A3(-s * .10, .12, .05), h + A3(s * .10, -.30, -.10), h + A3(s * .12, -.75, -.30), h + A3(-s * .02, -1.12, -.42), h + A3(-s * .30, -1.34, -.40)])(np.linspace(0, 4, 34)); rr = np.interp(np.linspace(0, 1, 34), [0, .25, .7, 1], [.13, .12, .075, .006]); m.t(K, rr, BONE, f"mand_{n}", 12, wear=.8); m.t(K[:16] + A3(s * .02, .02, .03), rr[:16] * 1.10 * np.linspace(1.1, .5, 16), FLESH, f"mand_{n}", 12, wear=.6); TT = unit(np.gradient(K, axis=0))
        for j in range(9): i = 9 + int(j * 2.6); spike(m, K[i], unit(A3(-s * .9, -.25, .45)), .24 - .012 * j, .036, f"mand_{n}", BONE, .1, 7)
        for j in (6, 13, 20): q = np.linspace(0, W2, 15); x = unit(np.cross(TT[j], Z3)); y = np.cross(x, TT[j]); m.t([K[j] + (x * C(a) + y * S(a)) * rr[j] * 1.15 for a in q], .018, GOLD, f"mand_{n}", 7, wear=.9)
        # Eyes: closed for ever by gold, and the light behind the lids.
        e = H(s * .0335, -.1205, 1.5735); m.e(e, (.105, .10, .10), SKIN, "head", 18, wear=.3); f_ = unit(A3(s * .16, -1, -.16)); x = unit(np.cross(Z3, f_)); y = np.cross(f_, x); q = np.linspace(-1, 1, 15); sl = [e + (f_ * C(a * .95) + x * S(a * .95)) * .104 - y * (.012 + .022 * (1 - a * a)) for a in q]; m.t(sl, .013, G["Blood"], "head", 6, glow=1.); m.t(np.array(sl) + y * .017, .012, SKIN, "head", 6); m.t(np.array(sl) - y * .017, .012, SKIN, "head", 6)
        for a in np.linspace(-.8, .8, 6): d = f_ * C(a * .95) + x * S(a * .95); c = e + d * .115 - y * .02; m.t([c + y * .085 - f_ * .035, c + y * .045 + f_ * .012, c - y * .045 + f_ * .012, c - y * .085 - f_ * .035], .0085, GOLD, "st_h", 6, wear=.9)
    # A crown of horns that broke through the skull, and the band of gold that holds the skin.
    bandP, bandN = snap(sb, [H(.13 * S(a), -.045 - .15 * C(a), 1.632 + .012 * C(a)) for a in np.linspace(0, W2, 70)], .012); m.t(bandP, .030, GOLD, "head", 8, wear=.9); staples(m, bandP, bandN, "head", .17, .10, .015, sb, 5, .03)
    for s in (-1, 1):
        for k, (x, y, z, l, out, up, bk) in enumerate(((.030, -.075, 1.672, 1.70, .42, 1.15, .32), (.058, -.040, 1.660, 1.95, .95, .95, .50), (.070, .000, 1.640, 1.45, 1.25, .35, .70), (.055, .035, 1.625, 1.05, .9, -.05, 1.0))):
            o, n = snap(sb, [H(s * x, y, z)]); o = o[0]; l *= 1 + .12 * S(k * 3 + s); d = unit(A3(s * out, bk, up)); Q = CubicSpline(np.arange(5), [o - d * .15, o + d * .30 * l, o + d * .58 * l + A3(s * .10, .04, .02) * l, o + d * .78 * l + A3(s * .06, -.05, .16) * l, o + d * .92 * l + A3(-s * .06, -.16, .32) * l])(np.linspace(0, 4, 36)); R_ = np.linspace(1, .05, 36) ** .8 * (.135 - .018 * k) * (1 + .05 * np.sin(np.arange(36) * 1.1)); m.t(Q, R_, BONE, "head", 12, wear=.8, dark=np.tile(np.linspace(.75, 0, 36) ** 1.5, (13, 1)))
            for j, (at, ln) in enumerate(((12, .42), (19, .36), (26, .24))[:3 - (k > 2)]): spike(m, Q[at], unit(A3(s * (.2 if j % 2 else .7), -.75, .75)), ln * l * .62, R_[at] * .78, "head", BONE, .3, 8)
            m.t([o + (unit(np.cross(d, (0, 1, .3))) * C(a) + np.cross(d, unit(np.cross(d, (0, 1, .3)))) * S(a)) * .155 + d * .02 for a in np.linspace(0, W2, 15)], .035, FLESH, "head", 8)

def wounds(m, sb, rng):
    """Old wounds closed with gold. Some carry their own bone: they snap when he comes undone."""
    def wound(w, pts, step=.22, size=.17, r=.022, glow="Core"):
        P = CubicSpline(np.arange(len(pts)), pts)(np.linspace(0, len(pts) - 1, 26 * len(pts))); P, N = snap(sb, P); cut = [0, *(np.where(np.linalg.norm(np.diff(P, axis=0), axis=1) > .13)[0] + 1), len(P)]; k = int(np.argmax(np.diff(cut))); P, N = P[cut[k]:cut[k + 1]], N[cut[k]:cut[k + 1]]
        for _ in range(3): P[1:-1] = P[1:-1] * .5 + (P[2:] + P[:-2]) * .25
        q = np.linspace(0, 1, len(P)); th = np.sin(q * PI) ** .5; ww = w if w not in ("st_l", "st_r", "st_n") else {"st_l": "upper_l", "st_r": "upper_r", "st_n": "neck"}[w]; wf = m.near([ww]) if ww in ("upper_l", "upper_r") else m.near(None, 6); m.t(P - N * .012, .055 * th + .004, FLESH, wf, 8, wear=.5); m.t(P + N * .022, .020 * th + .002, G[glow], wf, 6, glow=1.); staples(m, P, N, w, step, size, r, sb, int(abs(P[0][0] * 100)) + 3)
    wound("st_l", [(1.55, -1., 4.7), (2.0, -1., 4.2), (2.3, -.9, 3.7), (2.6, -.6, 3.3)]); wound("st_r", [(-1.35, -.9, 4.9), (-1.9, -.9, 4.5), (-2.0, -1., 3.9), (-2.7, -.5, 3.4)])
    wound("st_n", [(.55, -1.2, 5.0), (.15, -1.6, 4.85), (-.35, -1.4, 4.9), (-.75, -.9, 5.0)], .18, .14); wound("st_n", [(-.75, -.2, 5.2), (-.2, .3, 5.4), (.4, .2, 5.35), (.8, -.4, 5.1)], .18, .14)
    for n, s in SIDE: wound(f"fore_{n}", [(s * 2.9, -.1, 2.9), (s * 2.9, -.7, 2.3), (s * 2.4, -1.3, 1.9), (s * 2.7, -1.7, 1.3)], .20, .15)
    wound("chest", [(-.6, 1.4, 4.4), (-1.0, 1.4, 3.9), (-1.0, 1.4, 3.4), (-.5, 1.4, 3.0)]); wound("chest", [(1.3, 1.2, 4.3), (.9, 1.5, 3.8), (1.0, 1.4, 3.2)]); wound("spine", [(1.3, -.4, 3.0), (1.0, -.9, 2.7), (.6, -1.1, 2.55), (.0, -1.1, 2.62)])
    P, N = snap(m.torso, [(1.5 * S(a), .15 - 1.6 * C(a), 1.86 + .05 * S(a * 5)) for a in np.linspace(0, W2, 110)]); wf = m.near(["body", "spine"], 5); m.t(P - N * .01, .075, FLESH, wf, 9, wear=.6); staples(m, P, N, "body", .21, .20, .030, m.torso, 9, .06)  # The human part is sewn on the beast below.

def spine(m, sb, rng):
    """The vertebrae broke through the skin of the back."""
    b = np.load(SCAN + "ouroth_bones.npz"); names = [f"spine_lumbar_l{i}" for i in (4, 3, 2, 1)] + ["spine_thoracic_t12", "spine_thoracic_t11", *[f"spine_thoracic_{i}" for i in (10, 9, 8, 7, 6, 5, 4)], "spine_thoracic_t3", "spine_thoracic_2", "spine_thoracic_t1", "spine_cervical_c7", "spine_cervical_c6", "spine_cervical_c5"]; zs = np.linspace(1.985, 5.05, len(names)); wf = m.near(["body", "spine", "chest", "neck"], 6)
    for i, (n, z) in enumerate(zip(names, zs)):
        h = sb.ray_cast(Vector((0, 3, z)), Vector((0, -1, 0)))
        if h[0] is None: h = sb.find_nearest(Vector((0, 1.2, z)))
        V, F = b["V_" + n].astype(float), b["F_" + n]; c = V.mean(0); c[1] = V[:, 1].max(); n_ = unit(np.array(h[1]) * (0, 1, 1)); a = math.atan2(n_[2], n_[1]); k = 7.2 + 1.6 * S(PI * i / (len(names) - 1)); v = (V - c) * k * A3(1.05, 1.25, 1.) @ np.array(Matrix.Rotation(a, 3, "X")).T + np.array(h[0]) + n_ * .30; v, F, _ = thin(v, F, np.ones((len(v), 1)), 1100); put(m, v, F, BONE, wf, .9, k=2.2)
        if i % 2 == 0: spike(m, np.array(h[0]) + n_ * .22, unit(n_ + A3(0, 0, .55)), .42 + .30 * S(PI * i / 18), .075, wf, BONE, .2, 9)
        o = np.array(h[0]); m.t([o + A3(C(q) * .30, 0, 0) + np.cross(n_, (1, 0, 0)) * S(q) * .13 + n_ * .015 for q in np.linspace(0, W2, 17)], .045, FLESH, wf, 7)

def hands(m, rng):
    for n, s in SIDE:
        for j in range(5):
            a, b = FD[j][-2] * (s, 1, 1), FD[j][-1] * (s, 1, 1); d = unit((b - a) * (1, 1, .15)); w = f"f{j}{len(FD[j]) - 2}_{n}"; L = .62 if j else .46; o = b - d * .16 + A3(0, 0, .045); Q = CubicSpline(np.arange(4), [o, o + d * .22 * L + A3(0, 0, .05), o + d * .72 * L + A3(0, 0, .03), o + d * L * 1.15 - A3(0, 0, .11)])(np.linspace(0, 3, 20)); m.t(Q, np.interp(np.linspace(0, 1, 20), [0, .15, .6, 1], [.09, .105, .062, .004]), CHAR, w, 12, wear=1.); m.t([o + (unit(np.cross(d, Z3)) * C(q) + Z3 * S(q)) * .098 + d * .05 for q in np.linspace(0, W2, 13)], .026, FLESH, w, 7)
        for k in range(5): q = .22 + .15 * k; o = P_EL * (1 - q) + P_WR * q; o = o * (s, 1, 1); h = m.back.ray_cast(Vector(o + A3(s * 1.6, 1.2, .3)), Vector(unit(A3(-s * 1.6, -1.2, -.3)))); p = np.array(h[0]) if h[0] is not None else o; spike(m, p, unit(A3(s * .8, .75, .55)), .55 - .06 * k, .10 - .008 * k, f"fore_{n}", CHAR, .35, 9)

def second_arms(m, d, rng, sb):
    """Thinner arms, taken from someone else, sewn on the shoulder blades. They hold the wheel."""
    V, F = d["V"].astype(float), d["F"]; keep = ((V - A3(.150, 0, 1.30)) @ unit(A3(.95, 0, .25)) > 0) & (V[:, 2] > .69); V, F = take(V, F, keep); V, F = big(V, F); P, W, FW = limb(V, ARM2, FG, [6.6, 7.2, 6.8, 6.2], (.35, -1, .1)); E = edges(F); s1 = relax(P, E, 12); s2 = relax(P, E, 60); q = 1 - sum(FW.values()); P = P + ((P - s1) * .6 + (s1 - s2) * .9) * (q * .9)[:, None]; P += normals(P, F) * (fbm(P, 2., 8, 3) * .022 * q)[:, None]; cols = [W] + [x[:, None] for x in FW.values()]; X = np.concatenate(cols, 1); P, F, X = thin(P, F, X, 16000 if QUICK else 12500); el = unit(U_EL - ARM2.q[0])
    for n, s in SIDE:
        v = P * (s, 1, 1); f = F if s > 0 else F[:, ::-1]; w = {f"up2_{n}": X[:, 0], f"fo2_{n}": X[:, 1], f"ha2_{n}": X[:, 2]}; w.update({f"g{j}{i}_{n}": X[:, 3 + k] for k, (j, i) in enumerate(FW)}); t = smooth(.25, -.05, (P - ARM2.q[0]) @ el); w[f"up2_{n}"] = w[f"up2_{n}"] * (1 - t); w["chest"] = t; a = len(m.v); put(m, v, f, SKIN, bw(m, w), .5, k=3.); m.info[a] = smooth(6.2, 7.6, v[:, 2]) * .9
        o, el_ = ARM2.q[0] * (s, 1, 1), el * (s, 1, 1); x = unit(np.cross(el_, Z3)); y = np.cross(x, el_); bt = tree(v, f); R_ = [o + el_ * .42 + (x * C(q_) + y * S(q_)) * .8 for q_ in np.linspace(0, W2, 40)]; RP = [];
        for r in R_: h = bt.ray_cast(Vector(r), Vector(unit(o + el_ * .42 - r))); RP.append((np.array(h[0]), np.array(h[1])) if h[0] is not None else (r, unit(r - o)))
        RP, RN = np.array([r[0] for r in RP]), np.array([r[1] for r in RP]); m.t(RP, .05, FLESH, f"up2_{n}", 8); staples(m, RP, RN, f"up2_{n}", .15, .17, .024, bt, 3, .05)
        for j in range(5):
            a_, b = FG[j][-2] * (s, 1, 1), FG[j][-1] * (s, 1, 1); d_ = unit(b - a_); spike(m, b - d_ * .05, unit(d_ + A3(0, .1, -.4)), .36, .055, f"g{j}{len(FG[j]) - 2}_{n}", CHAR, -.2, 8)
        P2 = U_EL * (s, 1, 1); spike(m, P2 - A3(0, -.05, .05), unit(A3(s * .5, .9, -.3)), .55, .11, f"up2_{n}", BONE, .3, 9)

def lower(m, rng, sb):
    """The beast below: a mass of muscle that opens in ten arms, dark above, pale under the suckers."""
    def mass(t):
        for c, r in (((0, .12, 1.72), (1.02, .84, .44)), ((0, .12, 1.35), (1.12, .98, .52)), ((0, .14, .95), (1.02, .92, .50))): t.ellipsoid(c, r, "x", "root", 22)
        for i in range(TN): J = np.array(TJ[i]); Q = CubicSpline(np.arange(6), J)(np.linspace(0, 1.9, 14)); t.tube(Q, np.linspace(.50, .30, 14), "x", "root", n=16); t.ellipsoid(Q[-1], (.30,) * 3, "x", "root", 12)
    a = len(m.v); wf = m.near(["body"] + [f"t{i}{k}" for i in range(TN) for k in range(3)], 5); v = m.fuse(mass, TENT, wf, .075 if QUICK else .060, 4, (.10, .7), .5, None, .30); m.info[a] = np.zeros(len(v))
    for i in range(TN):
        J = np.array(TJ[i]); n = 58 if not QUICK else 44; q = np.linspace(1.0, 5, n); Q = CubicSpline(np.arange(6), J)(q); s = (q - 1) / 4; r = np.interp(s, [0, .25, .6, 1], [.40, .29, .17, .035]) * (1 + .035 * np.sin(q * 26 + i) + .02 * np.sin(q * 61)); Q[:, 2] = np.maximum(Q[:, 2], r * .92 + .01); T = unit(np.gradient(Q, axis=0)); X = unit(np.cross(T, Z3)); Y = np.cross(X, T); th = np.linspace(0, W2, 19); Gd = np.zeros((19, n, 3)); dk = np.zeros((19, n)); ph = rng.random(3) * 6
        for k, a in enumerate(th): bump = 1 + .05 * S(5 * a + ph[0]) + .035 * np.sin(9 * a + q * 7 + ph[1]) + .10 * max(0, S(a)) ** 6 * (1 + .6 * np.sin(q * 26)); flat = 1 - .16 * max(0, -S(a)); Gd[k] = Q + (X * C(a) + Y * S(a) * flat) * (r * bump)[:, None]; dk[k] = .35 * max(0, -S(a))
        wt = m.near([f"t{i}{k}" for k in range(5)] + ["body"], 6); a0 = len(m.v); m.grid(Gd, TENT, wt, thick=0, closed=True, wear=1., dark=dk, wearmap=.28 * np.maximum(0, np.sin(q * 26 + i))[None] * np.maximum(0, np.sin(th))[:, None])
        for j in range(8 if not QUICK else 4):  # Suckers along both sides, bone hooks on the back.
            k = int((.10 + .10 * j) * n)
            for sd in (-1, 1): o = Q[k] + (X[k] * sd * .88 - Y[k] * .42) * r[k]; dd = unit(X[k] * sd * .9 - Y[k] * .35); m.lathe([(r[k] * .30, -.02), (r[k] * .34, .05), (r[k] * .26, .075), (r[k] * .16, .03), (.001, .02)], FLESH, wt, 8, o, np.stack([T[k], np.cross(dd, T[k]), dd]), wear=.8)
        for j in range(7): k = int((.06 + .125 * j) * n); spike(m, Q[k] + Y[k] * r[k], unit(Y[k] * .8 - T[k] * -.65), r[k] * 1.5, r[k] * .26, wt, BONE, 0, 7)
        d = unit(Q[-1] - Q[-3]); spike(m, Q[-1], unit(d + A3(0, 0, .25)), .42, .05, f"t{i}4", BONE, -.3, 8)
        if i % 2 == 0:  # Rings of gold on five of them.
            for k in (int(.22 * n), int(.27 * n), int(.55 * n)): m.t([Q[k] + (X[k] * C(a) + Y[k] * S(a)) * r[k] * 1.13 for a in np.linspace(0, W2, 25)], .030, GOLD, wt, 8, wear=.9)
    wb = m.near(["body", "spine"], 5)
    for i in range(16): a = W2 * (i + .5) / 16; p, nn = snap(m.torso, [(1.5 * S(a), .15 - 1.4 * C(a), 1.90)], .05); ribbon(m, rng, p[0], (S(a), -C(a), 0), (CLOTH, CLOTH2, CLOTH)[i % 3], rng.uniform(.8, 1.5), rng.uniform(.30, .46), ["body", "spine"], .75)
    for i in range(9):  # Chains of the anchors it tore away.
        a = W2 * (i + .3) / 9; p, nn = snap(m.torso, [(1.5 * S(a), .15 - 1.4 * C(a), 2.0)], .04); o = p[0]; out = unit(nn[0] * (1, 1, 0))
        for j in range(int(rng.integers(8, 15))): c = o - Z3 * .125 * j + out * (.30 * (1 - math.exp(-j * .25))); y = np.cross(out, Z3); e = y if j % 2 else out; m.t([c + e * C(q) * .050 + Z3 * S(q) * .092 for q in np.linspace(0, W2, 10)], .020, STEEL, wb, 5, wear=.9)

def world(m, i, o, R, w):
    """One of the nine worlds, around o, radius R."""
    rng = np.random.default_rng(40 + i); e = lambda c, r, mat, n=18, **k: m.e(o + np.asarray(c) * R, tuple(np.broadcast_to(np.asarray(r, float) * R, 3)), mat, w, n, **k); pt = lambda d, r: o + unit(d) * R * r; dirs = lambda n: [unit(A3(math.cos(k * 2.4) * math.sqrt(1 - (1 - 2 * (k + .5) / n) ** 2), math.sin(k * 2.4) * math.sqrt(1 - (1 - 2 * (k + .5) / n) ** 2), 1 - 2 * (k + .5) / n)) for k in range(n)]
    def shell(mat, amp, f, r=1., glow=0., n=30, bands=0.):
        u, v = np.linspace(0, W2, n + 1), np.linspace(.02, PI - .02, n * 2 // 3); U_, V_ = np.meshgrid(u, v, indexing="ij"); D = np.stack([np.cos(U_) * np.sin(V_), np.sin(U_) * np.sin(V_), np.cos(V_)], -1); h = np.abs(fbm(D.reshape(-1, 3), f, i, 4)).reshape(U_.shape); m.grid(o + D * (R * r * (1 + amp * (h - .3) + bands * np.sin(V_ * 14)))[..., None], mat, w, thick=0, closed=True, flip=True, wear=.8, glow=glow, dark=np.clip(.5 - h * 1.5, 0, .7))
    if i in (0, 8): shell(STONE if i == 0 else FLESH, .34, 2.2); e((0, 0, 0), .93, G["Ember"] if i == 0 else G["Blood"], 22, glow=1.)
    if i == 8:
        e((0, -.62, 0), (.52, .50, .52), BONE, 20); e((0, -.98, 0), (.24, .16, .24), G["Blood"], 16, glow=1.); e((0, -1.10, 0), (.07, .06, .18), BLACK, 12)
        for k in range(9): a = W2 * k / 9; m.t([o + A3(C(a) * .55, -.75, S(a) * .55) * R, o + A3(C(a) * .85, -1.0, S(a) * .85) * R, o + A3(C(a) * 1.05, -.8, S(a) * 1.05) * R], [.05 * R, .03 * R, .004], BONE, w, 6)
    if i == 1:
        e((0, 0, 0), .55, GOLD, 22); e((0, 0, 0), .20, G["Time"], 10)
        for k, (ax, r) in enumerate((("x", .78), ("y", .95), ("z", 1.1))): m.ring(o, r * R, .055 * R, GOLD if k % 2 else STEEL, w, ax, 40, .3 * k); [m.box(o + ({"x": A3(0, C(a), S(a)), "y": A3(C(a), 0, S(a)), "z": A3(C(a), S(a), 0)}[ax]) * r * R * 1.07, (.13 * R,) * 3, GOLD, w, bevel=.2) for a in np.linspace(0, W2, 13)[:-1] if k < 2]
        for d in dirs(10): e(d * .56, .10, G["Time"], 8, glow=1.)
    if i == 2:
        u = np.linspace(0, W2, 15); m.lathe([(.02, -1.15), (.34, -.75), (.62, -.35), (.95, -.02), (.90, .08), (.02, .12)], STONE, w, 12, o, np.eye(3) * R, wear=.8)
        for x, y, h, r in ((0, 0, 1.15, .22), (.45, .1, .75, .15), (-.42, .18, .85, .16), (.12, -.48, .60, .14), (-.25, -.42, .45, .12)): m.lathe([(r, 0), (r * .92, h * .72), (r * 1.2, h * .76), (r * 1.2, h * .84), (r * .9, h * .84), (.01, h * 1.35)], STONE, w, 10, o + A3(x, y, .1) * R, np.eye(3) * R, wear=.8); e((x, y - r * .92, .1 + h * .5), (.05, .03, .09), G["Ember"], 6, glow=1.)
    if i == 3: shell("Ouroth_Sea", .10, 2.6, 1., 0., 34); m.ring(o, 1.28 * R, .05 * R, GOLD, w, "z", 48, .35); m.ring(o, 1.42 * R, .025 * R, G["Arc"], w, "z", 48, .35); [m.t([pt(d, .9), pt(d, 1.12), pt(d + A3(.3, .1, 0), 1.10)], [.16 * R, .09 * R, .01 * R], "Ouroth_Sea", w, 8) for d in dirs(16)]
    if i == 4: shell(BONE, .16, 3.2); [m.lathe([(.26 * k_, .02), (.24 * k_, .10), (.16 * k_, .06), (.01, -.02)], BONE, w, 12, pt(d, .95), np.stack([unit(np.cross(d, (.3, .5, .8))), np.cross(d, unit(np.cross(d, (.3, .5, .8)))), d]) * R, wear=.8) for d, k_ in zip(dirs(13), np.tile([1., .7, .5], 5))]; [e((q * .32, -.88, .15), (.17, .10, .20), G["White"], 10, glow=.7) for q in (-1, 1)]
    if i == 5:
        shell("Ouroth_Moss", .22, 2.4, .85)
        for d in dirs(18):
            x = unit(np.cross(d, (.2, .4, .9))); L = rng.uniform(.3, .75); m.t([pt(d, .75), o + d * R * (.95 + L * .5) + x * .1 * R, o + d * R * (1. + L) - x * .05 * R], [.07 * R, .045 * R, .01 * R], "Ouroth_Moss", w, 6)
            for q in (-1, 1): m.t([o + d * R * (1. + L * .5), o + d * R * (1.08 + L * .7) + x * q * .22 * R], [.03 * R, .004], "Ouroth_Moss", w, 5)
        [e(d * .92, .06, G["Leaf"], 7, glow=1.) for d in dirs(13)]
    if i == 6: shell(CHAR, .30, 2.8, 1., 0.); e((0, 0, 0), .90, G["Arc"], 20, glow=1.); [m.t([pt(d, .8), pt(d + A3(.1, .2, 0), 1.2), pt(d + A3(.35, 0, .2), 1.25), pt(d + A3(.4, .3, .1), 1.6)], [.05 * R, .03 * R, .025 * R, .003], G["Arc"], w, 5, glow=1.) for d in dirs(9)]
    if i == 7:
        for s in (-1, 1):
            u, v = np.linspace(0, W2, 25), np.linspace(.02, PI / 2, 12); U_, V_ = np.meshgrid(u, v, indexing="ij"); D = np.stack([np.cos(U_) * np.sin(V_), np.sin(U_) * np.sin(V_), np.cos(V_) * s], -1); h = fbm(D.reshape(-1, 3), 3., 7, 3).reshape(U_.shape); m.grid(o + A3(0, 0, .18 * s) * R + D * (R * (1 + .08 * h))[..., None], STONE, w, thick=.18 * R, inner=FLESH, closed=True, flip=s > 0, wear=.8)
        e((0, 0, 0), .50, G["Void"], 18, glow=1.); [m.t([o + A3(C(a), S(a), .30 + .1 * S(a * 5)) * R, o + A3(C(a) * 1.08, S(a) * 1.08, 0) * R, o + A3(C(a + .15), S(a + .15), -.30) * R], .030 * R, GOLD, w, 6) for a in np.linspace(0, W2, 12)[:-1]]
    if i not in (1, 3): m.ring(o, 1.30 * R, .030 * R, GOLD, w, "yz"[i % 2], 40, .25 * S(i * 2.))

def wheel(m, rng):
    """The wheel of the devoured worlds: read from afar as a crown of white light rimmed with gold."""
    c = HALO
    for r, w, mt in ((HR, .080, GOLD), (HR - .20, .034, G["White"]), (HR + .20, .034, GOLD), (HR - .62, .030, GOLD), (HR - .70, .016, G["Core"])): m.ring(c, r, w, mt, "halo", "y", 120, **(dict(glow=1.) if "Glow" in mt else {}))
    for i in range(72): a = W2 * i / 72; d = A3(C(a), 0, S(a)); L = .75 if i % 8 == 0 else .42 if i % 4 == 0 else .20; m.t([c + d * (HR + .18), c + d * (HR + .22 + L * .5), c + d * (HR + .22 + L)], [.050 if i % 4 == 0 else .022, .040 if i % 4 == 0 else .016, .004], GOLD, "halo", 7, wear=.9)
    for i in range(9):
        a = W2 * i / 9 + W2 / 4; d = A3(C(a), 0, S(a)); x = A3(-S(a), 0, C(a)); o = c + d * HR; world(m, i, o, .36, f"w{i}")
        for s in (-1, 1): m.t(curl([o + x * s * .50 - d * .14, o + x * s * .53 + d * .12, o + x * s * .34 + d * .46, o + d * .58], 14), np.interp(np.linspace(0, 3, 14), range(4), [.05, .06, .045, .03]), GOLD, "halo", 8, wear=.9)
        b = a + W2 / 18; d = A3(C(b), 0, S(b)); q = np.linspace(0, 1, 12); m.t([c + d * (.85 + (HR - 1.5) * t) + A3(0, .10 * S(t * 3), 0) for t in q], .035, GOLD, "halo", 8, wear=.9)
        for j in range(3): b = a + W2 * (j + 1) / 36; m.box(c + A3(C(b), 0, S(b)) * (HR - .41), (.10, .06, .17), GOLD, "halo", frame=np.stack([A3(-S(b), 0, C(b)), A3(0, 1, 0), A3(C(b), 0, S(b))]), bevel=.3)
    m.ring(c, .85, .05, GOLD, "halo", "y", 60); m.t([c + A3(0, 0, 0), A3(0, .95, 4.95), A3(0, .55, 4.6)], [.16, .13, .16], BONE, "chest", 12, wear=.8)
    for i in range(12): a = W2 * i / 12; m.t(curl([c + A3(C(a) * .85, 0, S(a) * .85), c + A3(C(a + .4) * .45, .04, S(a + .4) * .45), c + A3(C(a + .7) * .10, 0, S(a + .7) * .10)], 12), np.linspace(.025, .05, 12), GOLD, "halo", 7)

def towers(m, sb, rng):
    """Towers of the cities he ate: they come out of the back, still lit."""
    for x, y, z, tl, hh, rr, kind in TOWERS:
        q, n = snap(sb, [(x, y, z)]); up = unit(A3(S(tl), .30, C(tl))); X = unit(np.cross([0, 1, 0], up)); F = np.stack([X, np.cross(up, X), up]); o = q[0] - up * .25; hh += .25; w = "chest"; at = lambda a, r, h: o + (F[0] * C(a) + F[1] * S(a)) * r + up * h; bf = lambda a: np.stack([F[0] * -S(a) + F[1] * C(a), F[0] * C(a) + F[1] * S(a), up])
        m.lathe([(rr * 1.25, -.1), (rr * 1.22, .35), (rr * 1.05, .42), (rr, hh * .55), (rr * 1.06, hh * .56), (rr * 1.06, hh * .59), (rr * .97, hh * .60), (rr * .95, hh * .84), (rr * 1.22, hh * .90), (rr * 1.22, hh), (rr * .9, hh), (rr * .85, hh * .85), (.01, hh * .85)], STONE, w, 20, o, F, wear=.8)
        for j in range(8):
            a = W2 * j / 8
            if kind != 2 and j not in (3,): m.box(at(a, rr * 1.12, hh * 1.05), (rr * .52, rr * .26, hh * .11), STONE, w, frame=bf(a), bevel=.12)
            m.box(at(a + .2, rr * 1.10, hh * .895), (rr * .14, rr * .3, hh * .05), STONE, w, frame=bf(a + .2), bevel=.2)
        for j in range(9): a = W2 * j / 9 * 1.9 + .3; h = hh * (.38 + .055 * j) + .1; h = min(h, hh * .82); m.box(at(a, rr * .97, h), (rr * .30, rr * .12, hh * .10), STONE, w, frame=bf(a), bevel=.3); m.box(at(a, rr * 1.0, h), (rr * .17, rr * .12, hh * .07), G["Ember"], w, frame=bf(a), bevel=.3, glow=1.)
        if kind == 2: m.lathe([(rr * 1.35, hh * .98), (rr * 1.30, hh * 1.02), (rr * .75, hh * 1.18), (rr * .32, hh * 1.42), (.012, hh * 1.65)], STEEL, w, 8, o, F, wear=.9); m.t([o + up * hh * 1.62, o + up * hh * 1.78], [.02, .004], GOLD, w, 6)
        if kind == 1:
            for s in (-1, 1): m.t([at(0 if s > 0 else PI, rr * 1.9, .2), at(0 if s > 0 else PI, rr * 1.8, hh * .35), at(0 if s > 0 else PI, rr * 1.35, hh * .56), at(0 if s > 0 else PI, rr * .9, hh * .60)], [.09, .07, .06, .05], STONE, w, 8, wear=.8)
        c, nn = snap(sb, [at(a, rr * 1.25, .3) for a in np.linspace(0, W2, 26)], .01); m.t(c, .045, FLESH, w, 8, wear=.6); staples(m, c, nn, w, .17, .10, .016, None, 5, .03)
