"""Theodoric, the bronze king: every part of the scanned statue (boss_Theodoric_parts.py) laid again on the axes of the Manny skeleton, with forged crown, hands and feet.
Usage: boss_Theodoric.py [--draft] [--export] [--head --hand --feet --close]. Slots that the rules drive: Crack (core), CrackOpen (wide cracks of phase 2), Suture (gold staples of phase 1), Eye."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wardrobe import *
P_ = np.load(f"{SCANS}theodoric_parts.npz"); WORK = f"{ROOT}/Saved/Agents/Theodoric/work/"
wrap = lambda t: (np.asarray(t) + PI) % (2 * PI) - PI

def heal(R, bad=None, loop=True, n=900):
    """Fills what the statue hides (arms, sword, staff) by stretching the bronze around the hole."""
    R = R.copy(); bad = np.isnan(R) | (bad if bad is not None else False); pad = lambda X: np.pad(np.pad(X, ((1, 1), (0, 0)), mode="wrap" if loop else "edge"), ((0, 0), (1, 1)), mode="edge")
    X, W = np.where(bad, 0, R), (~bad).astype(float); Y, Z = X.copy(), W.copy()
    for _ in range(400):  # First guess: the mean of the neighbours, spreading inwards.
        if (Z > 1e-3).all(): break
        a, b = pad(Y), pad(Z); s4 = lambda q: q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] + q[1:-1, 1:-1]; Y, Z = np.where(bad, s4(a) / 5, Y), np.where(bad, s4(b) / 5, Z)
    X = np.where(bad, Y / np.maximum(Z, 1e-9), R)
    for _ in range(n): a = pad(X); X = np.where(bad, (a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]) / 4, X)
    return X
def blur(R, n, loop=True):
    for _ in range(n): a = np.pad(np.pad(R, ((1, 1), (0, 0)), mode="wrap" if loop else "edge"), ((0, 0), (1, 1)), mode="edge"); R = (a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]) / 8 + R / 2
    return R
def spikes(R, up=.010, n=25, loop=True): X = heal(R, loop=loop, n=60); return X - blur(X, n, loop) > up
def read(R, i, j, loop=True):
    """Smooth value of a field at fractional indices."""
    m, n = R.shape; i, j = np.asarray(i, float), np.clip(np.asarray(j, float), 0, n - 1.001); i = i if loop else np.clip(i, 0, m - 1.001); a, b = np.floor(i).astype(int), j.astype(int); x, y = i - a, j - b
    I_ = (lambda k: (a + k) % m) if loop else (lambda k: np.clip(a + k, 0, m - 1)); J = lambda k: np.clip(b + k, 0, n - 1); cr = lambda p, q, r, s, t: .5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3)
    return cr(*[cr(*[R[I_(k), J(l)] for l in (-1, 0, 1, 2)], y) for k in (-1, 0, 1, 2)], x)
class Field:
    """Radii around an axis, by angle (0 in front, positive towards the left of the wearer) and height q0..q1."""
    def __init__(s, R, q0, q1, turn=0.): s.R, s.q0, s.q1, s.turn, s.n, s.m = R, q0, q1, turn, *R.shape
    def __call__(s, th, q): return read(s.R, (np.asarray(th) + s.turn + PI) / (2 * PI) * s.n, (np.asarray(q) - s.q0) / (s.q1 - s.q0) * (s.m - 1))
def grid(R, q0, q1, turn=0.): n, m = R.shape; return wrap(np.linspace(-PI, PI, n + 1)[:-1, None] - turn), np.linspace(q0, q1, m)[None]

class King(Kit):
    def __init__(k):
        super().__init__("Theodoric"); k.lines = []
    def laid(k, S, mat, w, trim=None, keep=0, **o):
        """A sheet that reads a field; `trim(u, v, G)` marks what was gilded."""
        p = k.sheet(S, mat, w, **{**dict(roll=.0020, size=.0027, thick=.0022, dents=0., weark=1.1, probe=60), **o})
        if trim is not None: g = k.last; m = trim(g["u"][:, None], g["v"][None], g["G"]); m = np.broadcast_to(m, g["G"].shape[:2]).astype(float); q = (m[:-1, :-1] + m[1:, 1:] + m[1:, :-1] + m[:-1, 1:] * 1.) >= 3; M = np.asarray(p["M"]).copy(); M[:p["grid"]][q.ravel()] = k.slot("Trim"); p["M"] = M
        p["keep"] = keep; return p
    def crack(k, S, P, w, width=.0065, staples=True, seed=1):
        """A split in the bronze: thin and dark at first, with staples of old gold; the wide one waits in its own slots."""
        width *= 1.3; P = curve([S(np.array([u]), np.array([v]))[0, 0] for u, v in P], 60); rng = np.random.default_rng(seed); n = len(P); j = np.convolve(rng.normal(size=n + 6), [.25, .5, .25], "same")[3:-3, None] * .0050; T = unit(np.gradient(P, axis=0)); last = k.last; nn = np.array([last["N"].reshape(-1, 3)[np.linalg.norm(last["V"].reshape(-1, 3) - p, axis=1).argmin()] for p in P[::4]]); nn = np.repeat(nn, 4, 0)[:n]; P = P + np.cross(nn, T) * j * np.sin(np.linspace(0, PI, n))[:, None] ** .5; k.lines.append(P)
        k.gash(P[::2], width, "Metal", w, lip=.0007, deep=.0034, jag=.34, taper=.45, seed=seed, core="Crack", shine=.5, step=.004); k.gash(P[::2], width * 2.3, "CrackLip", w, lip=.0024, deep=.0010, jag=.42, taper=.5, seed=seed + 9, core="CrackOpen", shine=.7, step=.0045)
        if staples:
            g = k.last; V, N = g["V"].reshape(-1, 3), g["N"].reshape(-1, 3); Q = curve(P, max(3, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / .040)))[1:-1]; T = unit(np.gradient(Q, axis=0)) if len(Q) > 1 else np.array([UP])
            for p, t in zip(Q, T):
                i = np.linalg.norm(V - p, axis=1).argmin(); m = N[i]; c = V[i] + m * .0016; x = unit(np.cross(m, t) + t * rng.uniform(-.3, .3)); h = .0150 * rng.uniform(.85, 1.2)
                ends = [(lambda b: V[b] + N[b] * .0010)(np.linalg.norm(V - (c + x * h * e), axis=1).argmin()) for e in (-1, 1)]; k.tube(curve([ends[0] - m * .003, ends[0] + m * .0010, c + m * .0044, ends[1] + m * .0010, ends[1] - m * .003], 11), .0024 + .0014 * np.abs(np.linspace(-1, 1, 11)) ** 6, "Suture", w, 7)

def trunk(k):
    """Breastplate, pleated waist, belt and fauld in one casting."""
    R = P_["trunk"]; q0, q1 = .965, 1.62; th, z = grid(R, q0, q1); a = np.degrees(th); hole = lambda c, w, z0, z1: ((a - c) / w) ** 2 + ((z - (z0 + z1) / 2) / ((z1 - z0) / 2)) ** 2 < 1
    M = R[::-1]; M = np.roll(M, 1, 0); bad = hole(-101, 66, 1.27, 1.68) | hole(97, 63, 1.27, 1.68) | hole(72, 24, .95, 1.13) | (R > np.where(np.isnan(M), 9, M) + .030) | (z > 1.555)
    # Under the arms the statue shows nothing: an oval that passes through the chest and the back closes the trunk there.
    mid = lambda c: np.nanmedian(np.where((np.abs(wrap(th - c)) < .45) & ~bad, R, np.nan), axis=0); f_, b_ = (np.convolve(np.pad(mid(c), 20, mode="edge"), np.ones(41) / 41, "valid") for c in (0., PI)); f_, b_ = (np.where(np.isnan(q), np.nanmin(q), q) for q in (f_, b_)); sd = np.interp(z[0], [.96, 1.14, 1.26, 1.40, 1.50, 1.56], [.19, .15, .136, .156, .150, .112]); oval = (np.abs(np.sin(th) / sd) ** 2.4 + np.abs(np.cos(th) / np.where(np.cos(th) > 0, f_, b_)) ** 2.4) ** (-1 / 2.4)
    arm_ = hole(-100, 62, 1.26, 1.70) | hole(98, 60, 1.26, 1.70); bad |= (np.abs(R - oval) > .045) & (z > 1.24); wv = blur(np.where(arm_, 1., 0.), 60); R = heal(np.where(bad & (z > 1.30), oval, R), bad & (z <= 1.30), n=2500); R = R * (1 - wv) + oval * wv; ws = np.clip(blur((bad & (z > 1.28)) * 1., 14) * 2.2, 0, 1) * (1 - np.exp(-(wrap(th) / .5) ** 4)); R = blur(R * (1 - ws) + blur(R, 60) * ws, 1); X = R - blur(R, 90); D = Field(R, q0, q1); H = Field(X, q0, q1); k.trunk = D
    zc = A(1.02, 1.14, 1.26, 1.36, 1.44, 1.56); cy = A(-.018, -.016, -.014, -.012, -.002, .010); kx = A(1.13, 1.17, 1.20, 1.20, 1.18, 1.10); ky = A(1.16, 1.18, 1.20, 1.20, 1.17, 1.06)
    low = lambda t: 1.040 + .036 * np.exp(-(wrap(t) / .36) ** 4)
    def at(t, z, o=0.): r = D(t, z) + o; return np.stack(np.broadcast_arrays(np.sin(t) * r * np.interp(z, zc, kx), np.interp(z, zc, cy) - np.cos(t) * r * np.interp(z, zc, ky), (z - .19) * 1.1), -1)
    def S(u, v): t = lerp(-PI, PI, np.asarray(u, float))[:, None]; return at(t, lerp(low(t), 1.553, np.asarray(v, float)[None]))
    def w(V): z = V[:, 2]; c = [("pelvis", .93), ("pelvis", 1.045), ("spine_02", 1.10), ("spine_03", 1.155), ("spine_04", 1.22), ("spine_05", 1.36), ("spine_05", 1.6)]; W = np.zeros((len(V), len(k.gn))); [W.__setitem__((slice(None), k.gn.index(n)), W[:, k.gn.index(n)] + np.interp(z, [q for _, q in c], np.eye(len(c))[i])) for i, (n, _) in enumerate(c)]; return W
    k.tw = w; k.tat = at; uz = lambda u, v: (lerp(-PI, PI, u), lerp(low(lerp(-PI, PI, u)), 1.553, v))
    def gilt(u, v, G):
        t, z = uz(u, v); h = H(t, z); belt = (np.abs(z - (1.118 + .012 * np.sin(t + .4))) < .042) & (h > .0022); chain = (np.abs(z - np.interp(np.abs(t), [0, .5, 1.1, 2.0, 2.6, PI], [1.385, 1.455, 1.52, 1.535, 1.535, 1.525])) < .050) & (h > .0024); return belt | chain
    k.laid(S, "Metal", w, gilt, closed=True, edges="vV", size=.0015, back="lip", dirt=.15, keep=66000); net = k.last
    U = lambda P: [(t / 2 / PI + .5, (z - low(t)) / (1.553 - low(t))) for t, z in P]
    for i, (P, wd) in enumerate((([(.62, 1.50), (.42, 1.43), (.30, 1.36), (.02, 1.315), (-.10, 1.25), (-.35, 1.20)], .0064), ([(.30, 1.36), (.55, 1.32), (.80, 1.25)], .0046), ([(-.10, 1.25), (.12, 1.21), (.20, 1.17)], .0036), ([(-.75, 1.47), (-.62, 1.40), (-.80, 1.33)], .0040), ([(2.5, 1.50), (2.75, 1.42), (2.6, 1.34), (2.95, 1.27), (2.8, 1.19)], .0062), ([(-2.6, 1.46), (-2.85, 1.38), (-3.05, 1.33)], .0044), ([(-.62, 1.075), (-.72, 1.055), (-.60, 1.045)], .0036))): k.last = net; k.crack(S, U(P), w, wd, seed=i + 1)
def limbs(k):
    """Sleeve of bronze feathers, laminated forearm, leg with its frilled greave, mirrored to the other side."""
    n0 = len(k.P); b = k.b.j; R = P_["arm"]; q0, q1 = 0., 1.; th, v = grid(R, q0, q1); a = np.degrees(th); bad = (((a + 97) / 66) ** 2 + ((v - .02) / .37) ** 2 < 1) | spikes(R, .020); R = blur(heal(R, bad), 1); D = Field(R, 0, 1); k.armf = D
    s_, e_, h_ = b["upperarm_l"], b["lowerarm_l"], b["hand_l"]; d0, d1 = unit(e_ - s_), unit(h_ - e_); C = curve([s_ + d0 * .015, s_ + d0 * .12, e_ - d0 * .06, e_ + (d1 - d0) * .006, e_ + d1 * .06, h_ - d1 * .10, h_ - d1 * .045], 60); L = Loft(C, F_, np.ones((60, 4)), side=(1, 0, 0)); ln = np.linalg.norm(np.diff(C, axis=0), axis=1); ln = np.concatenate([[0], np.cumsum(ln)]); ve = np.interp(np.linalg.norm(e_ - C[0]), ln, L.t)
    def lay(L, D, vj, tj, kr, o=0.):
        """Field D on the axis L; the joint at vj of the scan falls on tj of the axis."""
        def S(u, v): t = lerp(-PI, PI, np.asarray(u, float))[:, None]; v = np.asarray(v, float); C, F, S_, *_ = L.at(np.interp(v, [0, vj, 1], [0, tj, 1])); r = (D(t, v[None]) + o) * np.interp(v, *kr)[None]; return C[None] + F[None] * (np.cos(t) * r)[..., None] + S_[None] * (np.sin(t) * r)[..., None]
        return S
    def aw(V): x = (V - e_) @ unit(d0 + d1); t = smooth(-.055, .055, x); return {"upperarm_l": 1 - t, "lowerarm_l": t}
    H = Field(R - blur(R, 30), 0, 1); S = lay(L, D, .538, ve, ([0, .5, 1], [1.12, 1.16, 1.20])); k.laid(S, "Metal", aw, closed=True, edges="vV", size=.0017, dirt=.1, keep=17000); net = k.last
    for i, (P, wd) in enumerate((([(.52, .20), (.57, .32), (.52, .42), (.60, .52)], .0046), ([(.50, .66), (.55, .75), (.50, .84), (.56, .92)], .0042))): k.last = net; k.crack(S, P, aw, wd, seed=20 + i)
    # Shoulder: rays from the joint, cut along the border of the plate.
    R = P_["cap"]; c0, po, X, Y = P_["capframe"]; m = R.shape[1]; pol = np.linspace(.02, 115, m); az = np.linspace(-180, 180, R.shape[0] + 1)[:-1]; edge = np.interp(az, [-180, -160, -135, -115, -88, -62, -43, -15, 14, 36, 65, 94, 130, 158, 180], [79, 72, 67, 71, 74, 101, 108, 109, 99, 78, 56, 50, 58, 72, 79]); edge = np.convolve(np.tile(edge, 3), np.ones(15) / 15, "same")[len(az):2 * len(az)] - 1.5
    R = heal(R, (pol[None] > edge[:, None] + 1) | (R > .118)); E = lambda t: np.interp(np.degrees(wrap(t)), np.r_[az, 180], np.r_[edge, edge[0]]); D2 = lambda t, p: read(R, (wrap(t) + PI) / (2 * PI) * len(az), (np.degrees(p) - .02) / (115 - .02) * (m - 1)); o = s_ + A(-.004, .004, .0)
    def dome(u, v): t = lerp(-PI, PI, np.asarray(u, float))[:, None]; p = np.radians(np.asarray(v, float)[None] * E(t) + .02); r = D2(t, p) * 1.20 + .003; return o + (r * np.sin(p) * np.cos(t))[..., None] * X + (r * np.sin(p) * np.sin(t))[..., None] * Y + (r * np.cos(p))[..., None] * po
    cw = {"clavicle_l": .50, "upperarm_l": .50}; Hc = heal(R) - blur(R, 25); k.laid(dome, "Metal", cw, lambda u, v, G: (v > .80) | (v < .14), closed=True, edges="V", roll=.0034, thick=.0040, size=.0017, keep=11000, back="full", out=o); net = k.last
    for i, (P, wd) in enumerate((([(.10, .55), (.16, .40), (.22, .62), (.24, .88)], .0050), ([(.62, .30), (.66, .55), (.60, .85)], .0044))): k.last = net; k.crack(dome, P, cw, wd, seed=30 + i)
    # Leg: the scan reaches from the middle of the thigh to the ankle.
    R = P_["leg"]; R = blur(heal(R, spikes(R, .020)), 1); D = Field(R, 0, 1, 19 * DEG); kn, an, hp = b["calf_l"], b["foot_l"], b["thigh_l"]; C = curve([kn + unit(hp - kn) * .20, kn + unit(hp - kn) * .10, kn + F_ * .004, kn + (an - kn) * .33, kn + (an - kn) * .66, kn + (an - kn) * .965], 60); L = Loft(C, F_, np.ones((60, 4)), side=(1, 0, 0)); ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); vk = np.interp(.20, ln, L.t)
    def lw(V): t = smooth(.055, -.055, V[:, 2] - kn[2]); return {"thigh_l": 1 - t, "calf_l": t}
    S = lay(L, D, .27, vk, ([0, .27, .5, 1], [1.17, 1.17, 1.17, 1.10])); k.laid(S, "Metal", lw, lambda u, v, G: np.abs(v - .425) < .003, closed=True, edges="vV", size=.0019, dirt=.2, keep=11500); net = k.last
    for i, (P, wd) in enumerate((([(.46, .56), (.52, .66), (.47, .78), (.53, .88)], .0046), ([(.60, .06), (.56, .14), (.62, .20)], .0040))): k.last = net; k.crack(S, P, lw, wd, seed=40 + i)
    T = k.thigh; k.sheet(T.patch(-PI, PI, .10, .70, .010), "Metal", k.soft(["thigh_l", "pelvis"]), closed=True, edges="V", size=.007, roll=.0024, relief=lambda u, v, e, G: .0016 * np.cos(v * 2 * PI * 7) * smooth(0, .1, v)); k.mirror(n0)
def skirt(k):
    """Mail under the fauld, with its dagged hem."""
    z = A(1.02, .96, .90, .84, .76, .64); R = np.stack([A(.146, .160, .168, .172, .176, .182), A(.158, .172, .178, .178, .176, .176), A(.186, .200, .208, .212, .216, .222), A(.186, .200, .208, .212, .216, .222)], 1); L = Loft(np.stack([z * 0, z * 0 - .012, z], 1), F_, R, sq=.92, side=(1, 0, 0)); n = 13; lo = lambda u: 1. - .22 * (1 - np.abs(((np.asarray(u) * n) % 1) * 2 - 1)) ** .8
    k.sheet(L.patch(-PI, PI, .06, lo, 0.), "Mail", k.skirtw(sway=.75, top=.95, low=.62), closed=True, edges="V", roll=.0024, size=.0055, thick=.0030, back="full", dents=.002, weark=.4, dirt=.2, relief=lambda u, v, e, G: .012 * v * np.sin(u * 2 * PI * 8) )
def head(k):
    """Onion helm with its jewelled band, crown, bearded face, eyes that will light."""
    R = P_["helm"]; t0, t1 = -.115, .196; th, t = grid(R, t0, t1); low = lambda a: lerp(-.037, -.080, smooth(52 * DEG, 98 * DEG, np.abs(wrap(a)))); vis = (np.abs(th) < 36 * DEG) & (t < .045); bad = vis | (t < low(th) + .003) | (t > .172)
    X = heal(R, bad | spikes(R, .02)); hi = X - blur(X, 40); s = int(round(74 / 360 * R.shape[0])); band = np.abs(t + .019) < .020; X = np.where(vis & band, X + np.roll(hi, s, 0) * smooth(38 * DEG, 30 * DEG, np.abs(th)), X); X = blur(X, 1); D = Field(X, t0, t1); HI = Field(X - blur(X, 40), t0, t1)
    ks = 1.13; M = A(0, -.016, 1.726); ax = unit(A(0, -.05, 1)); fr = unit(F_ - ax * (F_ @ ax)); sd = A(1, 0, 0); hw = "head"
    def at(a, q, o=0.): r = (D(a, q) + o) * ks; return M + (np.cos(a) * r)[..., None] * fr + (np.sin(a) * r)[..., None] * sd + (q * ks + 0 * a)[..., None] * ax
    def S(u, v): a = lerp(-PI, PI, np.asarray(u, float))[:, None]; return at(a, lerp(low(a), .171, np.asarray(v, float)[None]))
    k.laid(S, "Metal", hw, lambda u, v, G: (lambda a: np.abs(lerp(low(a), .171, v) + .019) < .0165)(lerp(-PI, PI, u)), closed=True, edges="v", roll=.0026, size=.0016, thick=.0040, back="full", lining="Black", keep=16000); net = k.last
    for i, (P, wd) in enumerate((([(.565, .95), (.60, .75), (.57, .58), (.62, .42)], .0050), ([(.30, .70), (.27, .52), (.31, .36), (.28, .15)], .0044))): k.last = net; k.crack(S, P, hw, wd, seed=50 + i)
    top = M + ax * .170 * ks; k.turned([(.0002, .034), (.010, .031), (.0165, .022), (.0175, .013), (.0135, .005), (.0150, .001), (.0265, -.003), (.0250, -.010)], "Trim", top, ax, hw, .003)
    # Crown over the band: a hoop and nine lilies that lean outwards.
    a = np.linspace(-PI, PI, 181)[:, None]; hoop = lambda u, v: at(lerp(-PI, PI, np.asarray(u, float))[:, None], np.interp(np.asarray(v, float), [0, 1], [.001, .021])[None], .0045); k.sheet(hoop, "Trim", hw, closed=True, edges="vV", roll=.0026, size=.0035, thick=.0045, back="full", dents=.0004, relief=lambda u, v, e, G: .0016 * np.abs(np.cos(u * PI * 36)) ** 3)
    out = [(-.0115, 0), (-.0085, .010), (-.0060, .021), (-.0135, .024), (-.0205, .031), (-.0215, .040), (-.0160, .046), (-.0105, .043), (-.0088, .037), (-.0060, .046), (-.0045, .056), (0, .070)]; out = out + [(-x, y) for x, y in out[-2::-1]]
    def lily(sc, pts): V, F = extrude([(x * sc, y * sc) for x, y in pts], -.0024, .0024); o = bevel(mesh_ob(np.array(V)[:, [0, 2, 1]] * [1, 1, 1], F), .0011, 2, 50); return bake(o)
    big, sm = lily(1.05, out), lily(1., [(-.006, 0), (-.004, .012), (-.0075, .019), (-.006, .027), (0, .031), (.006, .027), (.0075, .019), (.004, .012), (.006, 0)]); n = 9
    for i in range(2 * n):
        t_ = wrap(2 * PI * i / (2 * n)); p, q = at(np.array([[t_]]), np.array([[.017]]), .0065)[0, 0], at(np.array([[t_]]), np.array([[.030]]), .0065)[0, 0]; o_ = unit(p - M - ax * ((p - M) @ ax)); u_ = unit(ax + o_ * .20); f_ = unit(np.cross(o_, u_)); k.stamp(sm if i % 2 else big, p, u_, "Trim", hw, X=f_, sharp=40.); k.last = net
        if i % 2 == 0: k.gem(p + o_ * .0035 - ax * .006, o_, .0056 if i else .0085, w=hw)
    # Face, from the middle of the head outwards; the statue leans it, here it looks ahead.
    R = P_["face"]; m, n = R.shape; a = np.linspace(-85, 85, m)[:, None]; e = np.linspace(-75, 40, n)[None]; R = blur(heal(R, (e > 22) | (R > .088) | spikes(R, .012, loop=False), loop=False), 1, False); c = M - ax * .070 * ks + fr * .010; ro, ya = -8 * DEG, -5 * DEG
    def F(u, v):
        a = lerp(-82, 82, np.asarray(u, float))[:, None]; e = lerp(-66, 30, np.asarray(v, float))[None]; r = read(R, (a + 85) / 170 * (m - 1), (e + 75) / 115 * (n - 1), False) * ks * 1.13; a, e = a * DEG, e * DEG; x, y, z = np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e) + 0 * a
        x, y = x * math.cos(ya) - y * math.sin(ya), x * math.sin(ya) + y * math.cos(ya); y, z = y * math.cos(ro) + z * math.sin(ro) * -1, y * math.sin(ro) + z * math.cos(ro); return c + (x * r)[..., None] * fr + (y * r)[..., None] * sd + (z * r)[..., None] * ax
    k.sheet(F, "Metal", hw, edges="", roll=0, size=.0013, back=None, dents=0, probe=60, weark=1.2, out=c)["keep"] = 11000; net = k.last
    for a_, e_ in ((-24, 6), (32, 13)):
        u, v = (a_ + 82) / 164, (e_ + 66) / 96; q, nn = k.pick([u], [v]); p = q[0] - nn[0] * .0045; f = frame(nn[0], A(1, 0, 0)); V, L, T, U = PROP("stud"); k.turned([(math.sin(x) * .0092 + .0002, math.cos(x) * .0068) for x in np.linspace(0, PI / 2, 7)], "Eye", p, nn[0], hw, .002, sq=.62, X=A(1, 0, 0), glow=lambda u, v: 0 * u + 1.); k.last = net
    k.crack(F, [(.66, .80), (.70, .62), (.65, .48), (.72, .32)], hw, .0030, staples=False, seed=60)
def neck(k):
    """Mail between the breastplate and the chin."""
    k.coif([(1.690, .000, .050, .078, .072), (1.640, .004, .060, .088, .080), (1.590, .008, .074, .104, .094), (1.550, .010, .094, .124, .126), (1.510, .010, .124, .140, .160), (1.470, .006, .146, .150, .196), (1.440, .002, .158, .156, .212)], zig=.12, n=12, folds=.004)
    # Beard cast in one piece with the face: long locks, a gold ring near the tip.
    def B(u, v):
        a = lerp(-104, 104, np.asarray(u, float))[:, None] * DEG; q = np.asarray(v, float)[None]; w_ = np.interp(q, [0, .25, .6, .85, 1], [.058, .062, .047, .026, .006]); d_ = np.interp(q, [0, .3, .8, 1], [.034, .040, .026, .006]); z_ = lerp(1.606, 1.418, q) + .020 * (1 - np.cos(a)) * (1 - q); y_ = np.interp(q, [0, .3, .6, 1], [-.074, -.086, -.112, -.150]); sw = .006 * np.sin(q * 7) * q
        return np.stack(np.broadcast_arrays(np.sin(a) * w_ + sw, y_ - np.cos(a) * d_, z_), -1)
    k.sheet(B, "Metal", "head", edges="", roll=0, size=.0016, back=None, dents=0, out=A(0, -.05, 1.52), relief=lambda u, v, e, G: smooth(0, .12, v) * (.0046 * np.sin((u - .5) * PI * 15 + 1.3 * np.sin(v * 8.5) * np.tanh((u - .5) * 14)) + .0014 * np.sin((u - .5) * PI * 33 + 2.6 * np.sin(v * 8.5) * np.tanh((u - .5) * 14))))["keep"] = 7000
    a = np.linspace(0, 2 * PI, 33)[:-1]; k.tube(np.stack([np.cos(a) * .031 + .003, -.137 + np.sin(a) * .030, 1.462 + 0 * a - .006 * np.sin(a)], 1), .0050, "Trim", "head", 10, closed=True, flat=1.6, up=UP)
def hands(k):
    k.gloves("Metal2", .06); k.gauntlets(cuff=.018); n = len(k.P); k.sabatons(); 
def body(k):
    reg = lambda V: np.where((V[:, 2] > 1.50) | (np.abs(V[:, 0]) > .34) | (V[:, 2] < .62) | ((np.abs(V[:, 0]) < .15) & (V[:, 2] > 1.05)), -1, 0); k.undersuit((["Mail"], reg), .003)
def glow(k):
    """Vertices beside a crack take part in its light (blue channel of the vertex colour, power driven by the rules)."""
    Q = np.concatenate([np.concatenate([l, l * [-1, 1, 1]]) if abs(l[:, 0].mean()) > .10 and l[:, 2].max() < 1.62 and np.abs(l[:, 0]).min() > .05 else l for l in k.lines]); kd = KDTree(len(Q)); [kd.insert(q, i) for i, q in enumerate(Q)]; kd.balance(); ids = {k.slot(m) for m in ("Metal", "Trim", "CrackLip")}
    for p in k.P:
        if len(p["V"]) < 400 or not (set(np.unique(p["M"]).tolist()) & ids): continue
        d = np.array([kd.find(v)[2] for v in p["V"]]); p["a"][1] = np.maximum(p["a"][1], .75 * np.exp(-(d / .013) ** 1.4))
def thin(k, rates):
    """Collapses the edges that carry no detail: flat bronze keeps few triangles, chains and jewels keep theirs."""
    for p in k.P:
        n = int((np.asarray(p["T"]) - 2).sum()); goal = p.get("keep") or n * rates.get(p["by"], 1.)
        if n < 400 or goal > n * .95: continue
        V, inv = np.unique(np.round(p["V"], 6), axis=0, return_inverse=True); inv = inv.ravel(); me = bpy.data.meshes.new("t"); fill(me, V, inv[p["L"]], p["T"])
        for q in ("U", "U1", "U2"): me.uv_layers.new(name=q).data.foreach_set("uv", np.asarray(p[q], np.float32).ravel())
        [me.materials.append(None) for _ in k.mats]; me.polygons.foreach_set("material_index", np.asarray(p["M"], np.int32)); ob = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(ob); d = ob.modifiers.new("d", "DECIMATE"); d.ratio = goal / n; m = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); W, L, T, U, M = arrays(m)
        for q in ("U", "U1", "U2"): u = np.empty(len(L) * 2, np.float32); m.uv_layers[q].data.foreach_get("uv", u); p[q] = u.reshape(-1, 2).astype(float)
        kd = KDTree(len(p["V"])); [kd.insert(v, i) for i, v in enumerate(p["V"])]; kd.balance(); i = np.array([kd.find(v)[1] for v in W]); p.update(V=W, L=L, T=T, M=M, W=p["W"][i], a=[x[i] for x in p["a"]], nv=None, occ=None); bpy.data.objects.remove(ob); [bpy.data.meshes.remove(x) for x in (me, m)]
def make():
    k = King(); body(k); trunk(k); limbs(k); skirt(k); neck(k); hands(k); head(k); glow(k); return k
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; k = make(); k.cull(); thin(k, dict(gloves=.16, gauntlets=.19, sabatons=.26, sole=.3, undersuit=.3, skirt=.5, gorget=.5, gash=.5, limbs=.6)); ob = k.finish(ao="--draft" not in a)
    B = dict(Metal=(.16, .085, .038, 1, .36), Metal2=(.10, .055, .028, 1, .42), Trim=(.62, .38, .13, 1, .30), Mail=(.13, .085, .045, 1, .45), Crack=(.01, .006, .004, 0, .9), CrackOpen=(.9, .25, .03, 0, .6), CrackLip=(.2, .1, .05, 1, .4), Suture=(.9, .62, .2, 1, .25), Eye=(1, .5, .1, 0, .3), Gem=(.3, .02, .02, 0, .1), Leather2=(.09, .05, .025, 1, .5), Sole=(.08, .05, .03, 1, .5), Rivet=(.55, .33, .12, 1, .3))
    if "--phase1" in a or True: ob.data.update()
    hide = [i for i, m in enumerate(k.mats) if m.split("_")[-1] in ("CrackOpen", "CrackLip")]
    if "--export" in a: k.export()
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in hide], context="FACES"); bm.to_mesh(ob.data); bm.free()
    for f, v, s in (("full", FULL, (700, 1000)), ("head", HEAD, (700, 700)), ("close", CLOSE, (800, 800)), ("hand", HAND, (600, 600)), ("feet", FEET, (600, 600))):
        if f == "full" or "--" + f in a: look([ob], f"{WORK}m_{f}.jpg", v, colors=B, size=s); print("@@ look", f)
