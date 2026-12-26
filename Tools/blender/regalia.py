"""Objects that tell who the characters are: gears and dials, lanterns, death masks, horns, blindfold, ribbons. Works on bodies (Kit) and on weapons (Gear)."""
from wardrobe import *

def solid(k, G, mat, w, sharp=25., closed=(True, True), uv=None, **a):
    """Closed ring of sections G[i, j]: i around the piece, j around the section."""
    n, m = G.shape[:2]; I = np.arange(n * m).reshape(n, m); J, K = np.roll(I, -1, 0), np.roll(I, -1, 1); JK = np.roll(J, -1, 1); a_, b_ = (slice(None) if c else slice(None, -1) for c in closed); Q = np.stack([I[a_, b_], J[a_, b_], JK[a_, b_], K[a_, b_]], -1).reshape(-1, 4); V = G.reshape(-1, 3); q = V[Q]; c = np.repeat(G.mean(1)[:, None], m, 1)[a_, b_].reshape(-1, 3)
    if (np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * (q.mean(1) - c)).sum() < 0: Q = Q[:, ::-1]
    L = [Q.ravel()]; T = [np.full(len(Q), 4)]
    if not closed[0]:  # Flat ends.
        for i, s_ in ((0, 1), (-1, -1)):
            e = I[i]; v = V[e]; o = G.mean(1)[1 if i == 0 else -2] - G.mean(1)[i]; e = e if np.cross(v[1] - v[0], v[len(v) // 2] - v[0]).dot(o) < 0 else e[::-1]; L.append(e); T.append([m])
    al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G.mean(1) if closed[0] is False else G[:, 0], axis=0), axis=1))]); ac = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[0], axis=0), axis=1))]); UV = np.stack(np.broadcast_arrays(al[:, None], ac[None]), -1).reshape(-1, 2) if uv is None else uv; L = np.concatenate(L); return k.add(V, L, np.concatenate(T).astype(int), UV[L], mat, w, sharp=sharp, **a)

def place(c, n, X=None):
    f = frame(unit(A(*n)), X); c = A(*c); return lambda P: c + np.asarray(P, float) @ f

def gear(k, c, n, R, teeth, w, mat="Trim", th=.004, tooth=.10, rim=.74, hub=.22, spokes=5, X=None, spin=0., axle="Rivet", curl=.0):
    """Toothed wheel cut out of a plate: rim with teeth, curved or straight spokes, hub on its axle."""
    at = place(c, n, X); a = []; r = []; p = 2 * PI / teeth
    for i in range(teeth):
        for q, h in ((-.50, 0), (-.27, 0), (-.17, .78), (-.11, 1), (.11, 1), (.17, .78), (.27, 0)): a.append((i + q) * p + spin); r.append(R * (1 - tooth * (1 - h)))
    a, r = np.array(a), np.array(r); b = min(th * .30, R * .02); h = th / 2; ri = R * rim; pr = lambda ro: [(ri, -h + b), (ri + b, -h), (ro - b, -h), (ro, -h + b), (ro, h - b), (ro - b, h), (ri + b, h), (ri, h - b)]; G = np.array([[(math.cos(t) * x, math.sin(t) * x, z) for x, z in pr(ro)] for t, ro in zip(a, r)]); solid(k, at(G), mat, w, wear=np.tile(A(.2, .4, .5, .9, .9, .5, .4, .2), len(a)))["small"] = R < .02
    for i in range(spokes):
        t0 = i * 2 * PI / spokes + spin; q = np.linspace(R * hub * .8, ri + R * .02, 9); t = t0 + curl * np.maximum(q / R - hub, 0) ** 1.3; C = np.stack([np.cos(t) * q, np.sin(t) * q, 0 * q], 1); T_ = unit(np.gradient(C, axis=0)); N_ = np.cross([0, 0, 1], T_); wd = R * lerp(.085, .055, np.linspace(0, 1, 9)); hh = h * .72; G = np.stack([C + N_ * (x * wd)[:, None] + A(0, 0, z * hh) for x, z in ((-1, -.6), (-.8, -1), (.8, -1), (1, -.6), (1, .6), (.8, 1), (-.8, 1), (-1, .6))], 1); solid(k, at(G), mat, w, closed=(False, True))["small"] = R < .02
    f = unit(A(*n)); k.turned([(.0002, h * 1.9), (R * hub * .30, h * 1.9), (R * hub * .42, h * 1.4), (R * hub * .42, h * 1.15), (R * hub, h * 1.1), (R * hub * 1.06, h * .7), (R * hub * 1.06, -h * .7), (R * hub, -h), (.0002, -h)], mat, c, f, w, max(.0015, R * .05)) if hasattr(k, "col") else k.turned([(.0002, h * 1.9), (R * hub * .30, h * 1.9), (R * hub * .42, h * 1.4), (R * hub * .42, h * 1.15), (R * hub, h * 1.1), (R * hub * 1.06, h * .7), (R * hub * 1.06, -h * .7), (R * hub, -h), (.0002, -h)], mat, 24, c, f)
    if axle: k.stamp(PROP("rivet"), [A(*c) + f * h * 1.7], [f], axle, w, scale=max(R * hub * .26, .0012))

def ringed(k, c, n, r0, r1, z0, z1, mat, w, m=72, bevel=.0006, X=None, **a):
    """Flat ring with a rectangular section and chamfered corners."""
    at = place(c, n, X); t = np.linspace(0, 2 * PI, m + 1)[:-1]; b = min(bevel, (r1 - r0) * .3, (z1 - z0) * .3); pr = [(r0, z0 + b), (r0 + b, z0), (r1 - b, z0), (r1, z0 + b), (r1, z1 - b), (r1 - b, z1), (r0 + b, z1), (r0, z1 - b)]; return solid(k, at(np.array([[(math.cos(q) * x, math.sin(q) * x, z) for x, z in pr] for q in t])), mat, w, sharp=30., **a)

def strokes(k, at, S, mat, w, h=.0005, z=0., bow=0.):
    """Flat engraved or inlaid strokes: (x0, y0, x1, y1, width0, width1) in the plane of `at`."""
    V, L = [], []
    for x0, y0, x1, y1, a, b in S:
        d = unit(A(x1 - x0, y1 - y0, 0)); q = A(-d[1], d[0], 0); p0, p1 = A(x0, y0, z), A(x1, y1, z); o = len(V); V += [p0 - q * a / 2, p1 - q * b / 2, p1 + q * b / 2, p0 + q * a / 2, p0 - q * a / 2 + (0, 0, h), p1 - q * b / 2 + (0, 0, h), p1 + q * b / 2 + (0, 0, h), p0 + q * a / 2 + (0, 0, h)]; L += [o + i for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)) for i in f]
    V = np.array(V); V[:, 2] -= bow * (V[:, 0] ** 2 + V[:, 1] ** 2); P = at(V); P = P.reshape(-1, 3); g = k.add(P, np.array(L), np.full(len(L) // 4, 4), (V[:, :2])[L], mat, w, sharp=20.); g["small"] = True; return g

ROMAN = "XII I II III IIII V VI VII VIII IX X XI".split()
def numeral(s, h):
    """Strokes of a roman numeral centred on 0, height h."""
    t, u, o, x = h * .20, h * .075, [], 0.; W = dict(I=.30, V=.62, X=.62)
    for c in s:
        a = W[c] * h; m = x + a / 2; y = h / 2
        if c == "I": o += [(m, -y, m, y, t, t), (m - t * .9, -y, m + t * .9, -y, u, u), (m - t * .9, y, m + t * .9, y, u, u)]
        elif c == "V": o += [(m - a * .36, y, m, -y, t, t), (m + a * .36, y, m, -y, u, u), (m - a * .50, y, m - a * .18, y, u, u), (m + a * .20, y, m + a * .50, y, u, u)]
        else: o += [(m - a * .34, y, m + a * .34, -y, t, t), (m + a * .34, y, m - a * .34, -y, u, u), (m - a * .5, y, m - a * .16, y, u, u), (m + a * .16, y, m + a * .5, y, u, u), (m - a * .5, -y, m - a * .16, -y, u, u), (m + a * .16, -y, m + a * .5, -y, u, u)]
        x += a
    return [(a - x / 2, b, c - x / 2, d, e, f) for a, b, c, d, e, f in o]

def hand(k, at, a, L, wd, mat, w, z, tail=.22, hole=.62, th=.0010):
    """Hand of a clock, in the manner of old watches: thin body, a pierced round, a long point."""
    f = np.array([[math.sin(a), math.cos(a), 0], [math.cos(a), -math.sin(a), 0], [0, 0, 1]]); g = lambda P: at(np.asarray(P) @ f + A(0, 0, z)); t = np.array([-tail, -tail * .9, -tail * .3, 0, .10, hole - .085]); h = np.array([.25, .9, .55, 1.0, .62, .30]) * wd / 2
    sec = lambda x, y: [(x, -y, 0), (x, -y * .7, th), (x, y * .7, th), (x, y, 0)]; solid(k, g(np.array([sec(L * p, q) for p, q in zip(t, h)])), mat, w, closed=(False, True)); r = L * .085; b = np.linspace(0, 2 * PI, 33)[:-1]; solid(k, g(np.array([[(L * hole + math.cos(q) * r * x, math.sin(q) * r * x, y) for x, y in ((.62, 0), (.68, th), (1, th), (1.08, 0))] for q in b])), mat, w)
    t = np.array([hole + .075, hole + .11, .80, .90, 1.]); h = np.array([.30, .62, .42, .20, .02]) * wd / 2; solid(k, g(np.array([sec(L * p, q) for p, q in zip(t, h)])), mat, w, closed=(False, True))

def dial(k, c, n, R, w, face="Enamel", ink="Black", hands=(10, 9), blue="Metal2", X=(1, 0, 0), dome=.06, numerals=True, center=.0, inner=.0, rim="Trim", hw=1., hz=.0, second=False):
    """Clock face: enamel, minute track, roman numerals and two hands. inner opens the middle, to show the wheels behind."""
    f = frame(unit(A(*n)), X); f = np.stack([f[0], np.cross(f[2], f[0]), f[2]]); c = A(*c); at = lambda P: c + np.asarray(P, float) @ f; D = dome * R; bow = D / R ** 2; prof = [(max(r, .0002), D - bow * r * r) for r in np.linspace(inner, R, 7)]
    a = (np.arange(97)) / 96 * 2 * PI; G = np.array([[(math.cos(q) * r, math.sin(q) * r, z) for r, z in prof] for q in a]); m = len(prof); I = np.arange(97 * m).reshape(97, m); Q = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); V = at(G).reshape(-1, 3); q = V[Q[5]]; Q = Q if np.cross(q[2] - q[0], q[3] - q[1]).dot(f[2]) > 0 else Q[:, ::-1]; k.add(V, Q.ravel(), np.full(len(Q), 4), G.reshape(-1, 3)[Q.ravel(), :2], face, w, sharp=40.)
    z = D + .0001; S = []
    for i in range(60): t = i * PI / 30; s_, o = math.sin(t), math.cos(t); big = i % 5 == 0; S.append((s_ * R * .905, o * R * .905, s_ * R * .965, o * R * .965, R * (.020 if big else .007), R * (.020 if big else .007)))
    for r in (.905, .965): S += [(math.sin(t) * R * r, math.cos(t) * R * r, math.sin(t + PI / 36) * R * r, math.cos(t + PI / 36) * R * r, R * .006, R * .006) for t in np.arange(72) * PI / 36]
    if inner: S += [(math.sin(t) * R * (inner / R + .035), math.cos(t) * R * (inner / R + .035), math.sin(t + PI / 36) * R * (inner / R + .035), math.cos(t + PI / 36) * R * (inner / R + .035), R * .006, R * .006) for t in np.arange(72) * PI / 36]
    if numerals:
        h = R * .20; r = R * .775
        for i, s_ in enumerate(ROMAN):
            t = i * PI / 6; e, g = A(math.cos(t), -math.sin(t)), A(math.sin(t), math.cos(t))
            for x0, y0, x1, y1, a_, b_ in numeral(s_, h): p, q = e * x0 + g * (r + y0), e * x1 + g * (r + y1); S.append((*p, *q, a_, b_))
    strokes(k, at, S, ink, w, h=R * .004, z=z, bow=bow)
    if hands is not None:
        H, M = hands; hand(k, at, (H % 12 + M / 60) * PI / 6, R * .62, R * .085 * hw, blue, w, D + R * .030 + hz, th=R * .014); hand(k, at, M * PI / 30, R * .90, R * .070 * hw, blue, w, D + R * .055 + hz, th=R * .014); k.stamp(PROP("stud"), [at([0, 0, D + R * .06 + hz])], [f[2]], rim, w, scale=R * .040)
    return at

def turn(k, prof, mat, c, n, w, size=.004, **a):
    """Turned piece, the same call for a body and for a weapon."""
    return k.turned(prof, mat, c, n, w, size, **a) if hasattr(k, "col") else k.turned(prof, mat, 40, c, n, **a)

def watch(k, p, n, r, w, hands=(4, 40), chain_from=None, X=None, lid=False):
    """Pocket watch hung by its ring."""
    p, n = A(*p), unit(A(*n)); c = p - UP * (r * 1.35); X = np.cross(UP, n) if X is None else X
    turn(k, [(.0002, -r * .34), (r * .7, -r * .30), (r * .98, -r * .10), (r * 1.06, r * .02), (r * 1.06, r * .12), (r * .98, r * .20), (r * .90, r * .20), (r * .88, r * .12)], "Trim", c, n, w, max(.002, r * .12)); dial(k, c + n * r * .10, n, r * .90, w, hands=hands, X=X)
    k.tube(np.array([c + UP * r, c + UP * r * 1.22]), r * .16, "Trim", w, 10); t = np.linspace(0, 2 * PI, 25); x = np.cross(UP, n); k.tube(c + UP * r * 1.38 + (np.cos(t)[:, None] * x + np.sin(t)[:, None] * UP) * r * .24, r * .055, "Trim", w, 8, closed=True)
    if chain_from is not None: k.chain([A(*chain_from), lerp(A(*chain_from), p, .5) - UP * .012 + n * .004, p], .0026, "Trim", w)

def hourglass(k, c, d, h, r, w, sand=.5):
    """Hourglass between two brass plates held by four posts, sand of light inside."""
    c, d = A(*c), unit(A(*d)); f = frame(d); z = np.linspace(-1, 1, 25); g = r * (.10 + .74 * np.abs(np.sin(np.clip(np.abs(z), 0, 1) ** .8 * PI * .62)) ** 1.1); turn(k, [(float(q), float(x * h * .42)) for q, x in zip(g, z)][::-1], "Glow", c, d, w, .0022, glow=lambda u, v: .02 + .30 * np.where(v < .5, smooth(.18, .30, v) * smooth(.52, .44, v), smooth(.70, .78, v) * smooth(1., .96, v)) + 0 * u)
    for e in (-1, 1): turn(k, [(.0002, .0045), (r * .60, .0045), (r * .72, .0070), (r * 1.02, .0060), (r * 1.10, .0030), (r * 1.10, -.0025), (r * .98, -.0050), (r * .50, -.0040), (.0002, -.0040)], "Trim", c + d * e * h * .48, d * e, w, .0024)
    for i in range(4): t = i * PI / 2 + PI / 4; q = c + (f[0] * math.cos(t) + f[1] * math.sin(t)) * r * .92; k.tube(np.array([q + d * x * h * .47 for x in np.linspace(-1, 1, 13)]), r * .085 * (1 + .45 * np.exp(-(np.linspace(-1, 1, 13) / .18) ** 2)), "Rivet", w, 10)

def lantern(k, p, w, r=.034, h=.092, glow=1., mat="Metal2", sides=6, seed=1, face=(0, -1)):
    """Small iron lantern hung by its ring: pointed roof, bars, a soul burning inside."""
    p = A(*p); top = p - UP * .020; t = np.linspace(0, 2 * PI, 25); k.tube(p - UP * .010 + np.stack([np.cos(t) * .0100, 0 * t, np.sin(t) * .0100], 1), .0019, mat, w, 8, closed=True); sh = dict(sharp=20.)
    def cone(pr, m_, **a): V = np.array([[(math.cos(q) * x, math.sin(q) * x, z) for x, z in pr] for q in np.linspace(0, 2 * PI, sides + 1)[:-1]]); return solid(k, top + V, m_, w, closed=(True, False), sharp=20., **a)
    cone([(.0003, .002), (.0060, .001), (.0070, -.004), (r * .55, -.016), (r * 1.10, -.030), (r * 1.18, -.033), (r * 1.18, -.038), (r * 1.0, -.040), (.0003, -.040)], mat); cone([(.0003, -h + .010), (r * .95, -h + .010), (r * 1.08, -h + .006), (r * 1.08, -h - .001), (r * .7, -h - .010), (r * .25, -h - .016), (.0003, -h - .026)], mat)
    for i in range(sides):
        q = i * 2 * PI / sides; d = A(math.cos(q), math.sin(q), 0); k.tube(np.array([top + d * r * 1.0 - UP * .037, top + d * r * 1.03 - UP * (h - .008)]), .0024, mat, w, 6); q2 = q + PI / sides; e = A(math.cos(q2), math.sin(q2), 0) * math.cos(PI / sides); x = np.cross(e, UP); a_, b_ = top + e * r - UP * .038, top + e * r - UP * (h - .010); k.tube(curve([a_ - x * r * .42, lerp(a_, b_, .32), a_ + x * r * .42], 12), .0013, mat, w, 6); k.tube(curve([b_ - x * r * .42, lerp(b_, a_, .32), b_ + x * r * .42], 12), .0013, mat, w, 6)
    for i in range(sides): q = i * 2 * PI / sides; d = A(math.cos(q), math.sin(q), 0); k.tube(np.array([top + d * x_ + UP * z_ for x_, z_ in ((.0062, .0005), (r * .56, -.0145), (r * 1.11, -.0285), (r * 1.20, -.0330), (r * 1.26, -.0320))]), .0017, mat, w, 6)
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6, 6); H = h - .050; face_ = math.atan2(face[1], face[0]) / (2 * PI)  # The flame leans and turns like something alive; two eyes and a mouth open in it.
    def flame(u, v): a_, z = np.broadcast_arrays(np.asarray(u, float)[:, None] * 2 * PI, np.asarray(v, float)[None]); x = r * .80 * np.maximum(np.sin(np.clip(z, .004, .996) ** .72 * PI), 0) ** .75 * (1 - .30 * z); x = x * (1 + (.16 * np.sin(3 * a_ + z * 7 + ph[0]) + .08 * np.sin(5 * a_ - z * 9 + ph[1])) * smooth(.25, .8, z)) + .0002; return top + np.stack([np.cos(a_) * x + .20 * r * np.sin(z * 4 + ph[2]) * z ** 1.5, np.sin(a_) * x + .14 * r * np.sin(z * 5 + ph[3]) * z ** 1.5, -h + .011 + z * H], -1)
    def heat(u, v): du = lambda c: np.abs((u - face_ - c + .5) % 1 - .5); hole = np.exp(-((du(-.075) / .036) ** 2 + ((v - .56) / .055) ** 2) ** 2) + np.exp(-((du(.075) / .036) ** 2 + ((v - .56) / .055) ** 2) ** 2) + np.exp(-((du(0.) / .050) ** 2 + ((v - .33) / .095) ** 2) ** 2); return glow * (.30 + .80 * np.exp(-((v - .30) / .26) ** 2) + .22 * np.sin(u * 2 * PI * 5 + v * 11 + ph[4]) * smooth(.3, .9, v)).clip(.12, 1.) * (1 - .93 * np.clip(hole, 0, 1))
    k.sheet(flame, "Glow", w, closed=True, edges="", roll=0, back=None, size=max(.0016, r * .055), dents=0, sharp=80., glow=heat)
    if hasattr(k, "fires"): k.fires.append((tuple(top - UP * h * .55), r * 2.1, .55 * glow))
    return top - UP * h * .55

def deathmask(k, name, p, n, h, mat, w, front=.60, tris=7000, X=None, back=True):
    """Face of a dead man cast from a scan, h metres high, hung flat with its face along n."""
    key = f"mask_{name}_{tris}"
    if key not in PROPS:
        V, F = scan(name); lo, hi = V.min(0), V.max(0); cut = lerp(lo[1], hi[1], front); F = F[(V[F][..., 1] < cut).all(1)]; u, i = np.unique(F, return_inverse=True); o = mesh_ob(V[u], i.reshape(-1, 3).tolist(), key); m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1., tris / len(F)); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.calc_loop_triangles(); v = np.array([q.co for q in me.vertices]); f = np.array([q.vertices[:] for q in me.loop_triangles]); bpy.data.objects.remove(o); lo, hi = v.min(0), v.max(0); PROPS[key] = ((v - (lo + hi) / 2 * [1, 0, 1] - [0, hi[1], 0]) / (hi[2] - lo[2]), f)
    v, f = PROPS[key]; n = unit(A(*n)); x = unit(np.cross(UP, n)) * -1 if X is None else unit(A(*X)); u = np.cross(n, x) if np.cross(n, x)[2] > 0 else np.cross(x, n); M = np.stack([x if np.cross(x, -n).dot(u) > 0 else -x, -n, u]); P = A(*p) + (v * h) @ M; tri = P[f]; fl = (np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]) @ n).sum() < 0; f = f[:, ::-1] if fl else f; L = f.ravel(); k.add(P, L, np.full(len(f), 3), (v * h)[L][:, [0, 2]], mat, w, sharp=60., weark=1.2); return lambda x_, z_, o=0.: A(*p) + (A(x_, 0, z_) * h) @ M + n * o
PROPS = {}

def horn(k, P, r0, w, mat="Horn", ridges=40, n=26, tip=.06, seed=1, flat=.86, up=None, deep=.13):
    """Horn of a ram along a curve: growth rings of uneven width that cut off sharply, fibres along the length, a smooth worn point."""
    m = 420; P = curve(P, m); t = np.linspace(0, 1, m); rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 6); T = unit(np.gradient(P, axis=0)); X = np.zeros((m, 3)); x = unit(np.cross(T[0], [0, 0, 1] if abs(T[0][2]) < .9 else [1, 0, 0]))
    for i in range(m): x = x if up is None else np.cross(A(*up), T[i]); x = unit(x - T[i] * x.dot(T[i])); X[i] = x
    Y = np.cross(T, X); wd = rng.uniform(.45, 1.55, ridges) * np.linspace(1.25, .60, ridges); ed = np.concatenate([[0], np.cumsum(wd)]); ed /= ed[-1]; am = rng.uniform(.45, 1.25, ridges); base = r0 * ((1 - t) ** .72 * (1 - tip) + tip * (1 - t) ** .4) + .0004
    def ring(a, v): q = np.clip(v + (.0065 * np.sin(a + ph[0]) + .0040 * np.sin(2 * a + ph[1]) + .0020 * np.sin(5 * a + ph[2])), 0, .99999); i = np.clip(np.searchsorted(ed, q, side="right") - 1, 0, ridges - 1); x = (q - ed[i]) / (ed[i + 1] - ed[i]); return np.where(x < .80, (x / .80) ** 1.3, ((1 - x) / .20) ** .8) * am[i]
    def S(u, v):
        a, q = np.broadcast_arrays(np.asarray(u, float)[:, None] * 2 * PI, np.asarray(v, float)[None]); f = lambda M: np.stack([np.interp(q[0], t, M[:, c]) for c in range(3)], -1)[None]; r = np.interp(q, t, base); fade = smooth(.95, .72, q); r = r * (1 + deep * 1.35 * ring(a, q) * (.62 + .38 * np.cos(a - 1.2)) * fade + .020 * (np.abs(np.sin(a * 11 + 2.2 * np.sin(q * 9 + ph[3]) + ph[4])) ** .6 - .6) * fade); return f(P) + f(X) * (np.cos(a) * r)[..., None] + f(Y) * (np.sin(a) * r * flat)[..., None]
    k.sheet(S, mat, w, closed=True, edges="", roll=0, back=None, size=.0030, dents=0, sharp=60., relief=lambda u, v, e, G: (.0007 * fbm(G, .012, seed), np.clip(.80 * (ring(2 * PI * u, v) - .35) * smooth(1, .75, v) + .85 * smooth(.80, 1., v), 0, 1)))
    x = t * ridges; r = base * (1 + deep * .5 * smooth(.93, .70, t)); return P, r

def hull_ring(Q):
    """Convex hull of points in a plane, turning once around the middle."""
    P = sorted(map(tuple, Q)); f = lambda S: (lambda h: h)(_half(S)); return np.array(f(P)[:-1] + f(P[::-1])[:-1])
def _half(S):
    h = []
    for p in S:
        while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
        h.append(p)
    return h
def wound(tree, c, z0, z1, n=200, m=16, off=.0035, tilt=(0, 0), bulge=.004, stretch=1.):
    """Net of a cloth pulled tight around a head: it bridges the hollows. Returns points (angle from the front, height)."""
    c = A(*c); a = np.linspace(0, 2 * PI, n + 1); G = np.zeros((n + 1, m, 3)); v = np.linspace(0, 1, m)
    for j in range(m):
        Q = []
        for t in a[:-1]:
            d = A(math.sin(t), -math.cos(t), 0); z = lerp(z0, z1, v[j]) + tilt[0] * d[0] + tilt[1] * d[1]; o = A(c[0], c[1], z) + d * .30; h = tree.ray_cast(Vector(o), Vector(-d), .30); Q.append((.30 - h[3]) if h[0] is not None else .06)
        Q = np.array(Q); D = np.stack([np.sin(a[:-1]), -np.cos(a[:-1])], 1); H = hull_ring(D * Q[:, None]); H = np.concatenate([H, H[:1]]); R = np.zeros(n)
        for i, d in enumerate(D):
            e = H[1:] - H[:-1]; den = d[0] * e[:, 1] - d[1] * e[:, 0]; s_ = (H[:-1, 0] * e[:, 1] - H[:-1, 1] * e[:, 0]) / np.where(np.abs(den) < 1e-12, 1e-12, den); r_ = (H[:-1, 0] * d[1] - H[:-1, 1] * d[0]) / np.where(np.abs(den) < 1e-12, 1e-12, den); ok = (s_ > 0) & (r_ >= -1e-6) & (r_ <= 1 + 1e-6); R[i] = s_[ok].min() if ok.any() else Q[i]
        R = lerp(Q, R, stretch); K = np.pad(R, 3, mode="wrap"); R = np.convolve(K, A(1, 4, 8, 10, 8, 4, 1) / 36, "valid"); r = R + off + bulge * math.sin(v[j] * PI) ** .6
        for i, t in enumerate(a): d = A(math.sin(t), -math.cos(t), 0); G[i, j] = A(c[0], c[1], lerp(z0, z1, v[j]) + tilt[0] * d[0] + tilt[1] * d[1]) + d * r[i % n]
    for _ in range(2): G[:, 1:-1] = (G[:, 2:] + G[:, :-2] + G[:, 1:-1] * 2) / 4
    return G

def ribbon(k, P, width, mat, w, N=(0, 1, 0), seed=1, wave=.010, torn=.25, lining=None, twist=.5, **a):
    """Strip of cloth that hangs along a line, with slow twists and a torn end."""
    P = curve(P, 60); T = unit(np.gradient(P, axis=0)); rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 3); t = np.linspace(0, 1, 60); N0 = unit(np.cross(np.cross(T, np.broadcast_to(A(*N), P.shape)), T)); X0 = np.cross(T, N0); q = twist * np.sin(t * 5 + ph[0]) * t ** .6; X = X0 * np.cos(q)[:, None] + N0 * np.sin(q)[:, None]; N1 = np.cross(X, T); wd = width / 2 * (.45 + .55 * smooth(0, .18, t)) * (1 + .10 * np.sin(t * 9 + ph[1])); G = np.stack([P + X * (x * wd)[:, None] + N1 * (wave * np.sin(t * 8 + ph[2] + x * 1.4) * t ** .5 + .22 * width * math.cos(x * PI * .8) * (1 - .6 * t))[:, None] for x in np.linspace(-1, 1, 13)], 0)
    tl = tatters(seed, .10, .10, 3, torn, .10); return k.cloth(G, mat, w, edges="uU", hem=.004, size=.0055, torn=tl, lining=lining, wr=.0014, **a)
