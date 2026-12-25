"""Armour, cloth and helmets. Every part is a grid shaped on the mannequin's skin."""
from rig import *
D2 = math.radians
SP = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
def side(s): return 1 if s == "l" else -1

class Kit:
    def __init__(self, body, rng=3):
        self.b, self.m, self.j = body, Model(body), body.j; self.rng = np.random.default_rng(rng); self.room = 1.
    # --- frames ---
    def frame(self, a, c, front=(0, -1, 0)):
        p, q = self.j[a], self.j[c]; z = unit(q - p); x = unit(np.asarray(front, float) - z * np.dot(front, z)); return p, q, x, np.cross(z, x), z
    def skin_cloth(self, regions):
        """The smoothed body, cut by material. regions: list of (material, test(points) -> bool, inflate)."""
        b = self.b; V, F = b.sv, b.sf; N = np.zeros_like(V); Fa = np.array([f if len(f) == 4 else (*f, f[-1]) for f in F])
        n = np.cross(V[Fa[:, 1]] - V[Fa[:, 0]], V[Fa[:, 2]] - V[Fa[:, 0]]); [np.add.at(N, Fa[:, i], n) for i in range(4)]; N = unit(N)
        W = getattr(b, "_sw", None)
        if W is None: W = b._sw = b.weights(V)
        C = V[Fa].mean(1); left = np.ones(len(F), bool)
        for mat, test, inf in regions:
            sel = left & test(C); left &= ~sel; ids = np.unique(Fa[sel]); mp = np.full(len(V), -1); mp[ids] = np.arange(len(ids))
            P = V[ids] + N[ids] * inf
            # Creases across the limb keep plain cloth from looking inflated.
            cr = np.sin(P[:, 2] * 95 + 3 * np.sin(P[:, 0] * 40) + 2 * np.sin(P[:, 1] * 31)) * np.sin(P[:, 2] * 41 + P[:, 0] * 60); P = P + N[ids] * (cr * (.0022 if inf > .001 else .0006))[:, None]
            uv = np.stack([np.arctan2(P[:, 0] - np.sign(P[:, 0]) * .1 * (P[:, 2] < .9), -P[:, 1]) * .1, P[:, 2]], 1); uv[:, 0] += P[:, 0] * .5
            c = np.tile([0., 1., 0., 0.], (len(ids), 1)); c[:, 1] = 1 - np.clip(-cr, 0, 1) * .5
            f0 = len(self.m.f); self.m.raw(P, [tuple(mp[i] for i in dict.fromkeys(f)) for f in Fa[sel]], uv, mat, W[ids], c); self.m.skins.append((f0, len(self.m.f)))
    # --- shape of the body, scars and things that hang or stick out ---
    def mold(self, amount, room=1.):
        """Moves the skin along its normals by amount(points), so that every later part follows. room raises the size limits of the plates."""
        b = self.b; F = np.array([f if len(f) == 4 else (*f, f[-1]) for f in b.sf]); N = np.zeros_like(b.sv); n = np.cross(b.sv[F[:, 1]] - b.sv[F[:, 0]], b.sv[F[:, 2]] - b.sv[F[:, 0]]); [np.add.at(N, F[:, i], n) for i in range(4)]
        b._sw = b.weights(b.sv); b.sv = b.sv + unit(N) * np.asarray(amount(b.sv))[:, None]; b.bvh = BVHTree.FromPolygons([Vector(c) for c in b.sv], b.sf); self.room = room
    def on(self, p, lift=0.):
        h = self.b.bvh.find_nearest(Vector(p)); return np.array(h[0]) + np.array(h[1]) * lift, np.array(h[1])
    def seam(self, pts, w=SP, glow="GlowEmber", staple="Black", r=.003, lift=.002, step=2, wide=.018, n=30, sr=.0024):
        """A glowing wound along the skin, held by staples."""
        P = np.array(pts, float); Q = CubicSpline(np.linspace(0, 1, len(P)), P)(np.linspace(0, 1, n)) if len(P) > 2 else P[0] + np.linspace(0, 1, n)[:, None] * (P[-1] - P[0]); H = [self.on(q, lift) for q in Q]; Q = np.array([h[0] for h in H]); D = unit(np.gradient(Q, axis=0)); self.m.tube(Q, r * (.55 + .45 * np.sin(np.linspace(.2, PI - .2, n))), glow, w, n=6)
        for i in range(1, n - 1, step): x = unit(np.cross(D[i], H[i][1])); j = (.7 + .6 * self.rng.random()) * wide; t = D[i] * self.rng.normal() * .006; self.m.tube([Q[i] - x * j - H[i][1] * .004 - t, Q[i] - x * j * .8 + H[i][1] * .005 - t, Q[i] + x * j * .8 + H[i][1] * .005 + t, Q[i] + x * j - H[i][1] * .004 + t], sr, staple, w, n=5)
    def ring_seam(self, a, c, t, lift=.003, **k):
        """The same wound all around a limb."""
        p, q, x, y, z = self.frame(a, c); o = p + (q - p) * t; k.setdefault("w", [a, c]); self.seam([o + (x * math.cos(u) + y * math.sin(u)) * self.b.radius(o, x * math.cos(u) + y * math.sin(u), .16, .05) + z * .008 * math.sin(3 * u) for u in np.linspace(0, 2 * PI, 14)], lift=lift, **k)
    def strips(self, tops, mat, length=.4, width=.05, w="pelvis", out=.05, trim=None):
        """Torn ribbons of cloth. tops: list of (point, outward direction)."""
        for p, d in tops:
            p = np.array(p, float); d = unit(d); x = unit(np.cross([0, 0, 1], d)); L = length * self.rng.uniform(.65, 1.15); W = width * self.rng.uniform(.7, 1.2); ph = self.rng.random(3) * 6; T = np.linspace(0, 1, 14); U = np.linspace(-1, 1, 7); G = np.zeros((7, 14, 3)); q = min(1, (L / .4) ** 2)
            for i, u in enumerate(U):
                e = 1 - .22 * abs(math.sin(u * 4 + ph[0])); G[i] = p + x * (u * W / 2 * (1 - .35 * T ** 2))[:, None] + d * (out * T + q * .014 * np.sin(T * 7 + ph[1]) * T + q * .006 * math.cos(u * 3) + q * .012 * np.sin(u * 3 + T * 5) * T)[:, None] - np.array([0, 0, 1]) * (L * e * T)[:, None] + x * (q * .03 * np.sin(T * 4 + ph[2]) * T)[:, None]
            self.m.grid(G, mat, w, thick=.0025, sway=smooth(.1, 1, T)[None], wear=.2, dark=.25 * np.abs(U)[:, None] * np.ones((1, 14)))
            if trim: self.m.grid(G[:, -3:] + d * .003, trim, w, thick=.002, sway=smooth(.1, 1, T)[None, -3:], wear=.4)
    def stuck(self, p, d, w, L=.55, hilt="Leather", mat="Rust"):
        """A broken weapon that was never pulled out. p: wound, d: direction of the hilt."""
        p = np.array(p, float); d = unit(d); x = unit(np.cross(d, [.3, 1, .2])); y = np.cross(d, x); q = p + d * L * .68; f = np.stack([x, y, d]); self.m.box(p + d * L * .3, (.040, .010, L * .8), mat, w, frame=f, bevel=.5); self.m.tube([q - x * .075 - d * .006, q, q + x * .075 - d * .006], [.006, .010, .006], mat, w, n=8, wear=.7); self.m.tube([q, q + d * L * .28], .012, hilt, w, n=8); self.m.ellipsoid(q + d * L * .31, (.018,) * 3, mat, w, n=10)
    def gear(self, c, r, axis, mat, w, teeth=12, thick=.02, spokes=4):
        axis = unit(axis); x = unit(np.cross(axis, [0, 0, 1] if abs(axis[2]) < .9 else [1, 0, 0])); f = np.stack([x, np.cross(axis, x), axis]); c = np.array(c, float); h = thick / 2
        self.m.lathe([(r * .74, -h), (r, -h), (r, h), (r * .74, h), (r * .74, -h)], mat, w, 32, c, f, wear=.7); self.m.lathe([(0, -h * 1.3), (r * .24, -h * 1.3), (r * .24, h * 1.3), (0, h * 1.3)], mat, w, 16, c, f, wear=.7)
        for i in range(teeth): a = 2 * PI * i / teeth; d = f[0] * math.cos(a) + f[1] * math.sin(a); self.m.box(c + d * r * 1.06, (r * .26, r * .22, thick), mat, w, frame=np.stack([d, np.cross(axis, d), axis]), bevel=.25)
        for i in range(spokes): a = 2 * PI * i / spokes; d = f[0] * math.cos(a) + f[1] * math.sin(a); self.m.tube([c + d * r * .2, c + d * r * .8], r * .07, mat, w, n=6)
    def banner(self, mat, x=0., top=2.30, width=.44, length=.95, pole="Wood", trim=None, emblem=None, y=.21):
        """Battle standard fixed to the back."""
        w = "spine_04"; self.m.tube([(x * .6, y - .02, 1.02), (x, y + .02, top)], .013, pole, w, n=10); self.m.tube([(x - width / 2 - .03, y + .02, top - .07), (x + width / 2 + .03, y + .02, top - .07)], .009, pole, w, n=8); self.cone((x, y + .02, top), (x, y + .02, top + .13), .022, "Rust", w, 6)
        U = np.linspace(-1, 1, 26); T = np.linspace(0, 1, 26); ph = self.rng.random(3) * 6; G = np.zeros((26, 26, 3)); L = length * (1 - .30 * (.5 + .5 * np.sin(U * 6 + ph[0])) * self.rng.uniform(.5, 1, 26))
        for i, u in enumerate(U): G[i] = np.stack([x + u * width / 2 * (1 - .10 * T), y + .035 + .10 * T ** 1.5 + .022 * np.sin(u * 5 + T * 6 + ph[1]) * smooth(0, .5, T), top - .075 - L[i] * T], -1)
        self.m.grid(G, mat, w, thick=.003, flip=True, sway=smooth(.05, 1, T)[None], wear=.1, dark=.2 * (np.sin(U * 9)[:, None] > .5) * T[None])
        if trim: self.m.grid(G[:3] + [0, .004, 0], trim, w, thick=.002, flip=True, sway=smooth(.05, 1, T)[None], wear=.4); self.m.grid(G[-3:] + [0, .004, 0], trim, w, thick=.002, flip=True, sway=smooth(.05, 1, T)[None], wear=.4)
        if emblem:
            for side_ in (-1, 1): self.m.tube([(x + math.cos(a) * width * .22, y + .062 + side_ * .006, top - .34 + math.sin(a) * width * .22) for a in np.linspace(0, 2 * PI, 30)], .008, emblem, w, n=6, sway=.35); self.m.tube([(x, y + .058 + side_ * .006, top - .20), (x, y + .075 + side_ * .006, top - .52)], .008, emblem, w, n=6, sway=.35)
    def growth(self, blobs, mat, w, voxel=.013, noise=(.012, .07), smooth_it=3):
        """Lumps melted together: blobs is a list of (centre, radii)."""
        self.m.fuse(lambda t: [t.ellipsoid(c, r if np.ndim(r) else (r,) * 3, "x", "pelvis", 14) for c, r in blobs], mat, w, voxel, smooth_it, noise)
    def anchor(self, c, size, mat, w, front=(0, -1, 0), up=(0, 0, 1), r=.012):
        """Emblem of the Anchor: ring, stem, stock and two flukes."""
        c = np.array(c, float); up = unit(up); x = unit(np.cross(up, front)); P = lambda a, b: c + x * a * size + up * b * size
        self.m.tube([P(.13 * math.cos(a), .52 + .13 * math.sin(a)) for a in np.linspace(0, 2 * PI, 20)], r * .8, mat, w, n=8); self.m.tube([P(0, .40), P(0, -.5)], r, mat, w, n=8); self.m.tube([P(-.26, .26), P(.26, .26)], r * .8, mat, w, n=8)
        self.m.tube([P(.44 * math.sin(a), -.08 - .42 * math.cos(a)) for a in np.linspace(-1.35, 1.35, 22)], r * (1.25 - .5 * np.abs(np.linspace(-1, 1, 22))), mat, w, n=8)
        for s in (-1, 1): e = P(s * .43, -.17); self.cone(e - x * s * .06 * size, e + x * s * .02 * size + up * .22 * size, r * 2., mat, w, 6); self.cone(e, e - x * s * .20 * size + up * .03 * size, r * 1.5, mat, w, 6)
    # --- plates around a limb ---
    def limb(self, a, c, t0, t1, th=(-180, 180), off=.008, mat="Steel", w=None, nu=22, nv=14, thick=.0035, ridge=0., lip=.002, flare=(0, 0), bulge=0., front=(0, -1, 0), shape=None, smoothing=2.2, **k):
        p, q, x, y, z = self.frame(a, c, front); L = np.linalg.norm(q - p); u = np.radians(np.linspace(*th, nu)); t = np.linspace(t0, t1, nv); R = np.zeros((nu, nv))
        for i, a_ in enumerate(u):
            d = x * math.cos(a_) + y * math.sin(a_)
            for jv, tt in enumerate(t): R[i, jv] = min(self.b.radius(p + z * L * np.clip(tt, .04, .97), d, .16 * self.room, .05), .14 * self.room)
        full = th[1] - th[0] > 350
        for _ in range(int(smoothing * 3)):
            Q = np.pad(R, 1, mode="edge"); 
            if full: Q[0, 1:-1] = R[-2]; Q[-1, 1:-1] = R[1]
            R = (Q[1:-1, 1:-1] * 2 + Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:]) / 6
        U, Tn = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij"); A = np.radians(np.linspace(*th, nu))[:, None]
        R = R + off + bulge * np.sin(PI * Tn) + ridge * np.exp(-(A / .12) ** 2) + flare[0] * (1 - Tn) ** 3 + flare[1] * Tn ** 3
        ev = np.minimum(Tn, 1 - Tn) * L * abs(t1 - t0); eu = 9. if full else np.minimum(U, 1 - U) * np.radians(th[1] - th[0]) * R; R = R + lip * (1 - smooth(.004, .009, np.minimum(ev, eu)))
        if shape is not None: R = R + shape(A, Tn)
        G = p + (z * L)[None, None] * (t[None, :, None]) + R[..., None] * (np.cos(A)[..., None] * x + np.sin(A)[..., None] * y)
        self.m.grid(G, mat, w or a, thick=thick, closed=full, **k); return G
    # --- torso ---
    def torso(self, z0, z1, th=(-90, 90), off=.012, mat="Steel", nu=36, nv=26, top=None, shape=None, lip=.0025, thick=.004, w=SP, flare=(0, 0), c=(0, .0), smoothing=4, bottom=None, **k):
        """Plate around the trunk. top(angle) and bottom(angle) lower or raise the edges."""
        A = np.radians(np.linspace(*th, nu)); full = th[1] - th[0] > 350; Tn = np.linspace(0, 1, nv); Z = np.zeros((nu, nv)); R = np.zeros((nu, nv))
        for i, a in enumerate(A):
            deg = np.degrees(a); a1 = z1 + (top(deg) if top else 0); a0 = z0 + (bottom(deg) if bottom else 0); d = np.array([math.sin(a), -math.cos(a), 0])
            for q, t in enumerate(Tn): Z[i, q] = a0 + (a1 - a0) * t; R[i, q] = min(self.b.radius((c[0], c[1], Z[i, q]), d, .3 * self.room, .13), (.165 + .03 * abs(math.sin(a))) * self.room)
        for _ in range(int(smoothing * 3)):
            Q = np.pad(R, 1, mode="edge")
            if full: Q[0, 1:-1] = R[-2]; Q[-1, 1:-1] = R[1]
            R = (Q[1:-1, 1:-1] * 2 + Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:]) / 6
        T_ = np.broadcast_to(Tn, R.shape); AA = np.broadcast_to(A[:, None], R.shape); U = np.linspace(0, 1, nu)[:, None]
        R = R + off + flare[0] * (1 - T_) ** 3 + flare[1] * T_ ** 3
        ev = np.minimum(T_, 1 - T_) * np.abs(z1 - z0); eu = 9. if full else np.minimum(U, 1 - U) * np.radians(th[1] - th[0]) * R; R = R + lip * (1 - smooth(.006, .013, np.minimum(ev, eu)))
        if shape is not None: R = R + shape(AA, T_, Z)
        G = np.stack([c[0] + R * np.sin(AA), c[1] - R * np.cos(AA), Z], -1); self.m.grid(G, mat, w, thick=thick, closed=full, **k); return G
    def cuirass(self, mat="Steel", trim="Gold", style="knight", back=True, off=.014):
        arm = lambda d: -.115 * smooth(38, 80, abs(d)) - .055 * (1 - smooth(8, 30, abs(d)))
        def chest(A, T, Z):
            keel = np.exp(-(A / .10) ** 2) * .010 * smooth(0, .3, T) if style in ("knight", "vharn") else 0; pec = .016 * np.exp(-((T - .62) / .25) ** 2) * np.exp(-((np.abs(A) - .45) / .4) ** 2)
            waist = -.004 * np.exp(-((T - .05) / .15) ** 2); fl = 0
            if style == "fluted": fl = .0035 * np.abs(np.sin(A * 9)) * smooth(.1, .3, T) * (1 - smooth(.8, .95, T))
            return keel + pec + waist + fl
        self.torso(1.09, 1.47, (-92, 92), off, mat, top=arm, shape=chest)
        if back: self.torso(1.09, 1.485, (92, 268), off - .002, mat, top=lambda d: -.12 * smooth(35, 75, abs(d - 180)), shape=lambda A, T, Z: .006 * np.exp(-((np.abs(A - PI) - .45) / .35) ** 2) * T)
        for i in range(3): self.torso(.985 + i * .034, 1.03 + i * .034, (-179, 180), off + .001 + .003 * (2 - i), mat, nv=6, nu=48, lip=.0015, thick=.003, w=["pelvis", "spine_01", "spine_02"], c=(0, -.005))
        if trim:
            for s in (-1, 1): self.strap([(s * .115, -.10, 1.40), (s * .125, -.02, 1.485), (s * .115, .10, 1.44)], .032, "Leather", SP)
            self.torso(1.088, 1.106, (-179, 180), off + .0045, trim, nv=5, nu=48, lip=.001, thick=.002, w=["spine_01", "spine_02", "spine_03"])
    def strap(self, pts, width, mat, w, lift=.012, n=22, thick=.003, press=True):
        P = np.array(pts, float); t = np.linspace(0, 1, len(P)); T = np.linspace(0, 1, n)
        Q = CubicSpline(t, P)(T) if len(P) > 2 else np.stack([np.interp(T, t, P[:, i]) for i in range(3)], 1); N = []
        for i, q in enumerate(Q):
            if press:
                h = self.b.bvh.find_nearest(Vector(q)); Q[i] = np.array(h[0]) + np.array(h[1]) * lift; N.append(np.array(h[1]))
            else: N.append(unit(q - np.array([0, 0, q[2]])))
        for _ in range(3): Q[1:-1] = (Q[:-2] + Q[1:-1] * 2 + Q[2:]) / 4
        N = np.array(N); 
        for _ in range(4): N[1:-1] = unit(N[:-2] + N[1:-1] * 2 + N[2:])
        D = unit(np.gradient(Q, axis=0)); S = unit(np.cross(D, N)); v = np.linspace(-.5, .5, 5); G = Q[:, None] + S[:, None] * (v[None, :, None] * width) + N[:, None] * (.002 * (1 - (2 * np.abs(v)) ** 4))[None, :, None]
        self.m.grid(G, mat, w, thick=thick, flip=False)
    def belt(self, z=.985, mat="Leather", buckle="Brass", off=.022, width=.045, pouches=2):
        self.torso(z - width / 2, z + width / 2, (-179, 180), off, mat, nv=6, nu=48, lip=.0015, w=["pelvis"], c=(0, -.01))
        self.m.box((0, -.155 - off * .5, z), (.055, .012, .05), buckle, "pelvis", bevel=.25)
        for i in range(pouches):
            s = 1 if i % 2 else -1; a = D2(52 + 22 * (i // 2)); r = .155 + off * .4; c = np.array([s * math.sin(a) * r * 1.05, -math.cos(a) * r - .01, z - .045]); f = np.array([[math.cos(a), s * math.sin(a), 0], [-s * math.sin(a), math.cos(a), 0], [0, 0, 1]])
            self.m.box(c, (.07, .042, .085), mat, "pelvis", frame=f, bevel=.35); self.m.box(c + np.array([0, 0, .018]) + f[1] * -.004, (.074, .048, .05), mat, "pelvis", frame=f, bevel=.35); self.m.ellipsoid(c + f[1] * -.027 + np.array([0, 0, .002]), (.006, .004, .006), buckle, "pelvis", n=8)
    # --- limbs ---
    def pauldron(self, s, mat="Steel", trim=None, size=1., layers=4, spike=False, w=None, crest=0.):
        p, q = self.j[f"upperarm_{s}"], self.j[f"lowerarm_{s}"]; d = unit(q - p); g = side(s); out = unit(np.array([g, 0, .55])); z = unit(d * .75 + np.array([0, 0, -.35])); x = unit(out - z * out.dot(z)); y = np.cross(z, x)
        c = p + np.array([g * .002, -.008, .008])
        for i in range(layers):
            lo = i / layers; th = np.radians(np.linspace(-105, 105, 26)); v = np.linspace(0, 1, 10); r = (.092 + .006 * i) * size
            if i == 0: a0, a1 = .12, 1.45
            G = np.zeros((26, 10, 3))
            for k, vv in enumerate(v):
                if i == 0: a = .25 + 1.35 * vv; rr = r * math.sin(a); h = r * (math.cos(a)) * .95; base = c - z * h + z * .028
                else: rr = r * (1.0 - .035 * i + .05 * vv); base = c + z * (.028 + .030 * size * (i - 1) + .046 * size * vv)
                lip_ = .003 * (vv > .85); cr = crest * np.exp(-(th / .1) ** 2)
                G[:, k] = base + (rr + lip_)[..., None] * (np.cos(th)[:, None] * x + np.sin(th)[:, None] * y * 1.02) if False else base + ((rr + lip_ + cr)[:, None]) * (np.cos(th)[:, None] * x + np.sin(th)[:, None] * y * 1.02)
            ww = {f"clavicle_{s}": .55 - .5 * lo, f"upperarm_{s}": .45 + .5 * lo}; self.m.grid(G, mat, {k: np.full(260, u) for k, u in ww.items()}, thick=.004)
            if trim and i in (0, layers - 1): self.m.tube(G[:, -1], .0042, trim, {k: np.full(9 * 26, u) for k, u in ww.items()}, n=8)
        if spike:
            for k in range(3):
                a = c + x * .09 * size + z * (.01 + .035 * k) ; self.cone(a, a + unit(x + np.array([0, 0, .5])) * (.10 - .02 * k) * size, .013, mat, f"clavicle_{s}")
    def cone(self, a, b, r, mat, w, n=10):
        t = np.linspace(0, 1, 7); self.m.tube(np.array(a) + np.outer(t, np.array(b) - np.array(a)), r * (1 - t) ** .8 + .0006, mat, w, n=n, wear=.6)
    def arm(self, s, mat="Steel", trim=None, upper=True, elbow=True, fore=True, hand=True, full=True, ridge=.004):
        u, l, h = f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"; g = side(s); fr = (g * .5, -.4, .8)
        if upper: self.limb(u, l, .42, .84, (-180, 180), .009, mat, front=fr, nv=10)
        if elbow:
            e = self.j[l]; self.m.ellipsoid(e + np.array([g * .006, .02, .004]), (.050, .050, .056), mat, l, n=20, wear=.6); self.limb(l, h, -.02, .16, (-180, 180), .013, mat, front=fr, nv=6, flare=(.008, 0))
        if fore:
            self.limb(l, h, .2, .93, (-180, 180) if full else (-110, 110), .008, mat, front=fr, nv=16, ridge=ridge, flare=(.006, .004))
            if trim: self.limb(l, h, .86, .93, (-180, 180), .0125, trim, front=fr, nv=5, lip=.001)
        if hand:
            p, k = self.j[h], self.j[f"middle_01_{s}"]; self.limb(h, f"middle_01_{s}", -.35, .28, (-180, 180), .009, mat, w=h, front=fr, nv=8, flare=(.016, 0))
            z = unit(k - p); up = unit(np.cross(z, self.j[f"index_01_{s}"] - self.j[f"pinky_01_{s}"])) * -g; up = up if up.dot([g, 0, .5]) > 0 else -up; x = np.cross(up, z)
            U = np.linspace(-1, 1, 12); T = np.linspace(.0, 1.08, 10); G = np.array([[p + z * t * np.linalg.norm(k - p) + x * a * .046 + up * (.024 - .010 * a * a + .003 * (t > .95)) for t in T] for a in U]); self.m.grid(G, mat, h, flip=g < 0)
            for f in ("index", "middle", "ring", "pinky"):
                for i in (1, 2): a, b_ = self.j[f"{f}_0{i}_{s}"], self.j[f"{f}_0{i + 1}_{s}"]; c = (a + b_) / 2 + up * .0055; self.m.ellipsoid(c, (.0098, .0098, np.linalg.norm(b_ - a) * .6), mat, f"{f}_0{i}_{s}", n=10, frame=np.stack([x, up, unit(b_ - a)]))
    def leg(self, s, mat="Steel", trim=None, thigh=True, knee=True, shin=True, foot=True, full=True, ridge=.007):
        t, c, f, b_ = f"thigh_{s}", f"calf_{s}", f"foot_{s}", f"ball_{s}"; g = side(s)
        if thigh: self.limb(t, c, .28, .86, (-115, 115) if not full else (-150, 150), .012, mat, nv=16, ridge=ridge * .6, flare=(.004, .004), front=(g * .25, -1, 0))
        if knee:
            k = self.j[c] + np.array([0, -.018, .0]); self.m.ellipsoid(k, (.058, .056, .066), mat, c, n=22, wear=.6); self.m.box(k + np.array([g * .056, .012, 0]), (.012, .075, .07), mat, c, bevel=.7)
            self.limb(c, f, .02, .17, (-120, 120), .017, mat, nv=6, flare=(.004, 0)); self.limb(t, c, .84, .97, (-120, 120), .016, mat, nv=6)
        if shin:
            self.limb(c, f, .16, .93, (-180, 180) if full else (-120, 120), .010, mat, nv=18, ridge=ridge, flare=(0, .006))
            if trim: self.limb(c, f, .15, .20, (-180, 180) if full else (-120, 120), .0145, trim, nv=5, lip=.001)
        if foot: self.boot(s, mat, plated=True)
    def boot(self, s, mat="Leather", plated=False, cuff=None):
        f, b_ = f"foot_{s}", f"ball_{s}"; p, q = self.j[f], self.j[b_]; d = unit((q - p) * [1, 1, 0]); x = np.array([-d[1], d[0], 0]); L = .29; h = p * [1, 1, 0] - d * .075
        n = 30 if plated else 22; G = np.zeros((21, n, 3)); th = np.linspace(0, 2 * PI, 21); wts = []
        for i, t in enumerate(np.linspace(0, 1, n)):
            wd = .047 * (np.sin(PI * np.clip(t * .82 + .14, 0, 1)) ** .5) * (1 + .12 * math.sin(PI * t)); hh = .115 * (1 - smooth(.25, .75, t)) + .056 * smooth(.25, .75, t); hh *= min(1, (1.02 - t) * 6) ** .5; wd *= min(1, (1.02 - t) * 7) ** .5; st = .0025 * ((t * 9) % 1) if plated and t > .25 else 0
            G[:, i] = h + d * L * t + np.cos(th)[:, None] * x * (wd + st) + np.array([0, 0, 1]) * (np.maximum(np.sin(th), -.55)[:, None] * (hh / 1.55 + st) + hh / 1.55 * .55 + .002)
        tt = np.repeat(np.linspace(0, 1, n)[None], 21, 0).ravel(); wb = smooth(.62, .78, tt); self.m.grid(G, mat, {f: 1 - wb, b_: wb}, thick=0, closed=True, flip=True, wear=.5)
        if not plated: self.limb(f"calf_{s}", f, .45, 1.02, (-180, 180), .012, mat, nv=16, flare=(.006, 0), shape=lambda A, T: .002 * np.sin(T * 40) * smooth(.4, .8, T), lip=.002)
        if cuff: self.limb(f"calf_{s}", f, .43, .55, (-180, 180), .019, cuff, nv=6, flare=(.006, 0))
    # --- cloth ---
    def skirt(self, mat, z=1.0, length=.5, th=(-180, 180), flare=.10, folds=16, amp=.014, off=.02, ragged=0., nv=22, nu=90, split=None, trim=None, wear=0., c=(0, -.01), stiff=0.):
        full = th[1] - th[0] > 350; A = np.radians(np.linspace(*th, nu)); T = np.linspace(0, 1, nv); r = np.array([min(self.b.radius((c[0], c[1], z), (math.sin(a), -math.cos(a), 0), .3 * self.room, .14), .19 * self.room) for a in A]); 
        for _ in range(8): r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4 if full else np.concatenate([[r[0]], (r[:-2] + 2 * r[1:-1] + r[2:]) / 4, [r[-1]]])
        ph = self.rng.random(4) * 6; n = np.sin(A * folds + ph[0] + .8 * np.sin(A * 3 + ph[1])) + .5 * np.sin(A * folds * 1.7 + ph[2]); 
        if full: n = np.sin(A * folds + .8 * np.sin(A * 3)) + .4 * np.sin(A * (folds * 2 - 1))
        L = length * (1 - ragged * (.5 + .5 * np.sin(A * 7 + ph[3])) * self.rng.uniform(.6, 1, nu)); G = np.zeros((nu, nv, 3)); R = r[:, None] + off + flare * T ** 1.05 + amp * n[:, None] * smooth(0, .6, T)
        hip = .012 * np.exp(-((T - .22) / .2) ** 2); R = R + hip * (.5 + .5 * np.abs(np.sin(A)))[:, None]; Z = z - L[:, None] * T
        G[..., 0], G[..., 1], G[..., 2] = c[0] + R * np.sin(A)[:, None], c[1] - R * np.cos(A)[:, None], Z
        X = G[..., 0].ravel(); tt = np.broadcast_to(T, (nu, nv)).ravel(); lw = smooth(.12, .75, tt) * (.72 - .5 * stiff); sl = smooth(-.10, .10, X)
        low = smooth(.55, .30, G[..., 2].ravel()) * .0
        w = {"pelvis": 1 - lw, "thigh_l": lw * sl, "thigh_r": lw * (1 - sl)}; self.m.grid(G, mat, w, thick=.003, closed=full, sway=smooth(.25, 1, T)[None], wear=wear, dark=np.clip(-n[:, None] * .22, 0, .5) * smooth(0, .4, T))
        if trim: self.m.grid((G[:, -4:] + unit(np.stack([np.sin(A), -np.cos(A), A * 0], 1))[:, None] * .003), trim, {k: v.reshape(nu, nv)[:, -4:].ravel() for k, v in w.items()}, thick=.002, closed=full, sway=smooth(.25, 1, T)[None, -4:], wear=.4)
        return G
    def cape(self, mat, length=1.05, width=1., folds=6, ragged=.12, top=1.50, clasp="Gold", nu=70, nv=34, amp=.022, collar=True, asym=0.):
        U = np.linspace(-1, 1, nu); T = np.linspace(0, 1, nv); ph = self.rng.random(4) * 6; n = np.sin(U * folds * 1.6 + ph[0] + .7 * np.sin(U * 4 + ph[1])) + .45 * np.sin(U * folds * 3.1 + ph[2]); G = np.zeros((nu, nv, 3))
        L = length * (1 - ragged * (.5 + .5 * np.sin(U * 9 + ph[3])) * self.rng.uniform(.4, 1, nu)) * (1 - asym * (U + 1) / 2)
        for i, u in enumerate(U):
            a = u * D2(82) * width; sh = .118 + .072 * abs(math.sin(a)) ** 2
            for k, t in enumerate(T):
                drop = L[i] * t; r = sh + .055 + .085 * t + .05 * math.exp(-((t - .13) / .1) ** 2) * (1 - .3 * abs(u)); spread = 1 + .25 * t
                z = top - .055 * abs(u) ** 2 - drop * (1 - .22 * math.exp(-t * 9)); y = math.cos(a) * r + .012 + .05 * t; x = math.sin(a) * r * spread
                f = amp * n[i] * smooth(.03, .5, t); G[i, k] = (x + f * math.sin(a), y + f * math.cos(a), z)
        tt = np.broadcast_to(T, (nu, nv)).ravel(); X = G[..., 0].ravel(); a, b_ = smooth(.0, .35, tt), smooth(.3, .6, tt); lg = smooth(.55, 1, tt) * .35; sl = smooth(-.15, .15, X)
        w = {"spine_05": 1 - a, "spine_03": a * (1 - b_), "pelvis": b_ * (1 - lg), "thigh_l": b_ * lg * sl, "thigh_r": b_ * lg * (1 - sl)}
        self.m.grid(G, mat, w, thick=.003, flip=True, sway=smooth(.15, 1, T)[None] * 1.0, wear=0, dark=np.clip(-n[:, None] * .25, 0, .5) * smooth(0, .4, T))
        if collar:
            A = np.radians(np.linspace(-150, 150, 40)); Tn = np.linspace(0, 1, 8); C = np.zeros((40, 8, 3))
            for i, a in enumerate(A): 
                for k, t in enumerate(Tn): r = .085 + .10 * t ** .7 + .006 * math.sin(a * 9) * t; C[i, k] = (math.sin(a) * r * 1.12, .02 + math.cos(a) * r * .95, 1.535 - .085 * t ** 1.4 + .02 * math.cos(a))
            self.m.grid(C, mat, ["spine_05", "clavicle_l", "clavicle_r"], thick=.004, flip=True, wear=0)
        if clasp:
            for s in (-1, 1): self.m.ellipsoid((s * .105, -.088, 1.455), (.021, .012, .021), clasp, "spine_05", n=14)
            self.m.tube([(-.1, -.098, 1.452), (-.05, -.118, 1.432), (0, -.124, 1.425), (.05, -.118, 1.432), (.1, -.098, 1.452)], .0045, clasp, "spine_05")
    # --- heads. The head is centred on (0, -.027, 1.68), about 21 x 23 x 26 cm ---
    HC = np.array([0, -.022, 1.672])
    def shell(self, th=(-180, 180), v=(0, 1), r=(.108, .128, .148), mat="Steel", shape=None, nu=44, nv=26, thick=.004, w="head", c=None, lip=.0, **k):
        """Part of a head-sized ellipsoid. v runs from the chin (0) to the crown (1)."""
        full = th[1] - th[0] > 350; A = np.radians(np.linspace(*th, nu)); V = np.linspace(*v, nv); AA, VV = np.meshgrid(A, V, indexing="ij"); ph = VV * PI; s = np.sin(ph) ** .72
        S = 1 + (shape(AA, VV) if shape else 0); c = self.HC if c is None else np.asarray(c); U = np.linspace(0, 1, nu)[:, None]; Tn = np.linspace(0, 1, nv)[None]
        e = np.minimum(Tn, 1 - Tn) * .3 if full else np.minimum(np.minimum(Tn, 1 - Tn) * .3 * (v[1] - v[0]) / .8, np.minimum(U, 1 - U) * .6 * (th[1] - th[0]) / 360)
        S = S + lip * (1 - smooth(.012, .03, e)); G = np.stack([c[0] + r[0] * s * np.sin(AA) * S, c[1] - r[1] * s * np.cos(AA) * S, c[2] - r[2] * np.cos(ph) * (1 + (S - 1) * .4)], -1)
        self.m.grid(G, mat, w, thick=thick, closed=full, **k); return G
    def void_face(self, eyes=None, mat="Black"):
        self.shell(v=(.04, .96), r=(.09, .105, .125), mat=mat, thick=0, wear=0)
        if eyes:
            for s in (-1, 1): self.m.ellipsoid((s * .034, -.118, 1.692), (.012, .008, .0055), eyes, "head", n=10)
    def helm_great(self, mat="Steel", trim="Gold", slit="Black", crest=None, eyes=None):
        flat = lambda A, V: .04 * np.exp(-(A / .22) ** 2) * smooth(.2, .45, V) * (1 - smooth(.75, .95, V))
        self.shell(v=(.10, .47), r=(.112, .134, .155), mat=mat, shape=lambda A, V: .06 * np.exp(-(A / .30) ** 2) + .02 * smooth(.3, .1, V), lip=.012); self.shell(v=(.56, .995), r=(.113, .134, .155), mat=mat, shape=lambda A, V: .05 * np.exp(-(A / .3) ** 2) * (1 - smooth(.6, .85, V)) + .035 * np.exp(-(np.sin(A) / .12) ** 2) * smooth(.6, .7, V), lip=.012)
        self.void_face(eyes); self.shell((-4.5, 4.5), (.40, .72), (.121, .152, .16), trim or mat, nu=8, nv=12, shape=lambda A, V: .03 * np.exp(-(A / .06) ** 2)); self.shell((60, 300), (.44, .60), (.1125, .1335, .155), mat, nu=30, nv=6)
        for s in (-1, 1):
            for i in range(3):
                for k in range(4): a = D2(s * (22 + 10 * k)); q = .30 + .055 * i; r = np.array([.119, .14, .155]); sn = math.sin(q * PI) ** .72; self.m.ellipsoid(self.HC + [r[0] * sn * math.sin(a), -r[1] * sn * math.cos(a), -r[2] * math.cos(q * PI)], (.0042,) * 3, "Black", "head", n=6)
        if trim: self.m.tube([(math.sin(a) * .1165, -.022 - math.cos(a) * .139, 1.647) for a in np.linspace(0, 2 * PI, 40)], .0035, trim, "head", n=6)
        if crest: self.plume(crest)
    def plume(self, mat, h=.10):
        for i in range(7):
            x = (i - 3) * .004; T = np.linspace(0, 1, 16); P = np.stack([x + .006 * np.sin(T * 5 + i), -.10 + .26 * T + .04 * T * T, 1.80 + .07 * np.sin(T * PI * .8) * (1 + .12 * (i % 3)) - .16 * T ** 3], -1); G = np.stack([P + [0, 0, 0], P + np.stack([T * 0, .02 * T, h * .55 * np.sin(PI * np.clip(T * .9 + .08, 0, 1))], -1)], 1)
            G = np.stack([G[:, 0] * (1 - t) + G[:, 1] * t for t in np.linspace(0, 1, 4)], 1); self.m.grid(G, mat, "head", thick=.004, wear=.2, sway=np.linspace(0, .4, 16)[:, None])
    def helm_visor(self, mat="Steel", trim=None, snout=.10, eyes=None, horns=None, wings=False):
        self.void_face(eyes); self.shell((-180, 180), (.42, .995), (.111, .131, .152), mat, shape=lambda A, V: .05 * np.exp(-(np.sin(A) / .10) ** 2) * smooth(.55, .7, V) * (1 - smooth(.95, 1, V)) + .03 * np.exp(-((np.abs(A) - PI) / .7) ** 2) * (1 - smooth(.45, .7, V)))
        beak = lambda A, V: snout * 2.2 * np.exp(-(A / .42) ** 2) * np.exp(-((V - .36) / .13) ** 2)
        self.shell((-78, 78), (.10, .485), (.114, .134, .154), mat, shape=beak, lip=.015, nu=48); self.shell((-78, 78), (.525, .60), (.117, .139, .154), mat, shape=lambda A, V: .05 * np.exp(-(A / .3) ** 2), nu=36, nv=6, lip=.01)
        for s in (-1, 1): self.m.ellipsoid(self.HC + [s * .118, -.012, .0], (.012, .024, .024), trim or mat, "head", n=14)
        self.shell((78, 282), (.12, .47), (.112, .13, .154), mat, nu=30, nv=12, shape=lambda A, V: .16 * smooth(.35, .12, V))
        if horns: self.horns(horns)
    def horns(self, mat, L=.26, curve=1.):
        for s in (-1, 1):
            t = np.linspace(0, 1, 18); P = np.stack([s * (.09 + .12 * np.sin(t * 1.7)), -.02 + .05 * t * curve, 1.745 + L * t ** 1.5], -1); self.m.tube(P, .024 * (1 - t) ** .75 + .0015 + .0015 * np.sin(t * 60) * (1 - t), mat, "head", n=12, wear=.35)
    def hood(self, mat, depth=.035, face="Black", eyes=None, peak=.02):
        self.void_face(eyes, face); A = np.radians(np.linspace(-180 + 42, 180 - 42, 50)); 
        G = np.zeros((50, 26, 3)); T = np.linspace(0, 1, 26)
        for i, a in enumerate(A):  # The rim circles the face; rows run over the skull to the nape.
            c = np.array([math.sin(a), 0, math.cos(a)])
            for k, t in enumerate(T):
                ph = t * D2(172); rim = np.array([c[0] * .098, -.128 - depth + .03 * (1 - c[2]), c[2] * .132 + .004]); q = math.sin(ph) if ph > PI / 2 else .93 + .07 * math.sin(ph)
                r = np.array([c[0] * .122 * q, -.132 * math.cos(ph) - depth * (1 - t) ** 3 + .012, c[2] * (.156 if c[2] > 0 else .150) * q + peak * math.exp(-(a / .5) ** 2) * math.sin(ph)]); f = .004 * math.sin(a * 9 + t * 7) * math.sin(PI * t)
                G[i, k] = self.HC + rim * (1 - smooth(0, .18, t)) + r * smooth(0, .18, t) + np.array([c[0] * f, f, 0])
        self.m.grid(G, mat, {"head": np.ones(1300)}, thick=.005, flip=True, wear=0)
        A = np.radians(np.linspace(-180, 180, 60)); T = np.linspace(0, 1, 16); M_ = np.zeros((60, 16, 3))
        for i, a in enumerate(A):
            for k, t in enumerate(T): r = .100 + .015 * math.sin(t * 3) + .125 * smooth(.3, 1, t) * (.75 + .5 * abs(math.sin(a))) + .007 * math.sin(a * 11 + math.sin(a * 3)) * t; M_[i, k] = (math.sin(a) * r, .004 - math.cos(a) * r * (.95 - .1 * t), 1.60 - .155 * t - .03 * t * math.cos(a * 2) * 0)
        zz = np.broadcast_to(T, (60, 16)).ravel(); h = 1 - smooth(.0, .4, zz); M2 = self.m.wt(["spine_05", "clavicle_l", "clavicle_r"], M_.reshape(-1, 3)); M2 *= (1 - h)[:, None]; M2[:, self.m.gn.index("neck_02")] += h; self.m.grid(M_, mat, M2, thick=.005, closed=True, wear=0)
    def hat(self, mat="Leather", band="ClothRed", brim=.21):
        T = np.linspace(0, 1, 14); A = np.linspace(0, 2 * PI, 49); G = np.zeros((49, 14, 3))
        for i, a in enumerate(A):
            for k, t in enumerate(T): r = .112 + (brim - .112) * t; G[i, k] = (math.sin(a) * r * .97, -.022 - math.cos(a) * r * 1.05, 1.742 + .045 * t * t * abs(math.sin(a)) ** 3 - .028 * t * abs(math.cos(a)) + .004 * math.sin(a * 5))
        self.m.grid(G, mat, "head", thick=.005, closed=True, wear=.5)
        pr = [(.114, 0), (.112, .03), (.105, .07), (.098, .10), (.088, .118), (.06, .122), (.03, .112), (.001, .108)]; self.m.lathe(pr, mat, "head", 40, (0, -.022, 1.738), sx=.9, wear=.5); self.m.lathe([(.1165, .004), (.1165, .034)], band, "head", 40, (0, -.022, 1.738), sx=.9, thick=.003)
    def mask(self, mat="Bone", style="skull", eyes="GlowEmber"):
        ey = lambda A, V: -.22 * np.exp(-((np.abs(A) - .33) / .15) ** 2 - ((V - .56) / .06) ** 2)
        nose = lambda A, V: .10 * np.exp(-(A / .10) ** 2) * np.exp(-((V - .47) / .07) ** 2)
        if style == "skull": sh = lambda A, V: ey(A, V) - .16 * np.exp(-(A / .08) ** 2 - ((V - .45) / .04) ** 2) + .05 * np.exp(-((np.abs(A) - .62) / .2) ** 2 - ((V - .47) / .05) ** 2) - .035 * (np.abs(np.sin(A * 14)) > .85) * np.exp(-((V - .30) / .05) ** 2)
        elif style == "beak": sh = lambda A, V: ey(A, V) + 1.05 * np.exp(-(np.abs(A) / .17) ** 1.4) * np.exp(-((V - .42) / .10) ** 2)
        else: sh = lambda A, V: ey(A, V) * .5 + nose(A, V)
        self.shell((-72, 72), (.13, .80), (.106, .134, .148), mat, shape=sh, nu=64, nv=48, lip=.012, wear=.7)
        for s in (-1, 1): self.m.ellipsoid(self.HC + [s * .040, -.109, .026], (.010, .008, .006), eyes, "head", n=10)
    def crown(self, mat="Gold", spikes=9, h=.09, r=.118):
        self.m.lathe([(r, 0), (r + .003, .012), (r, .028), (r + .004, .036)], mat, "head", 40, (0, -.022, 1.735), thick=.004)
        for i in range(spikes): a = 2 * PI * i / spikes; p = np.array([math.sin(a) * r, -.022 - math.cos(a) * r, 1.765]); self.cone(p, p + np.array([math.sin(a) * .025, -math.cos(a) * .025, h * (1.35 if i == 0 else 1 if i % 2 else .65)]), .011, mat, "head", 8)
    def gorget(self, mat="Steel", h=.075, r=.082):
        A = np.radians(np.linspace(-180, 180, 48)); T = np.linspace(0, 1, 12); G = np.array([[(math.sin(a) * (r + .075 * (1 - t) ** 2.2 * (1 + .5 * abs(math.sin(a))) + .006 * t ** 6), .004 - math.cos(a) * (r + .055 * (1 - t) ** 2.2 + .006 * t ** 6), 1.485 + h * t + .01 * (1 - math.cos(a)) * (1 - t)) for t in T] for a in A]); self.m.grid(G, mat, ["spine_05", "neck_01"], thick=.004, closed=True)
    def tassets(self, mat="Steel", n=2, layers=4, z=.99, trim=None):
        for s in ("l", "r"):
            g = side(s)
            for i in range(layers):
                A = np.radians(np.linspace(8, 88, 16)) * g; T = np.linspace(0, 1, 6); r0 = .190 + .012 * i; G = np.array([[(math.sin(a) * (r0 + .012 * t) * 1.05, -.012 - math.cos(a) * (r0 + .010 * t) * .98, z - .012 - .046 * i - .062 * t) for t in T] for a in A]); lw = min(.85, .15 + .22 * i)
                self.m.grid(G, mat, {"pelvis": np.full(96, 1 - lw), f"thigh_{s}": np.full(96, lw)}, thick=.0035, flip=g < 0)
    def chain(self, pts, mat="Rust", w="pelvis", r=.0045, link=.028):
        P = np.array(pts, float); C = CubicSpline(np.linspace(0, 1, len(P)), P); Q = C(np.linspace(0, 1, 200)); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); n = int(d[-1] / (link * .72))
        for i in range(n):
            t = np.interp((i + .5) * d[-1] / n, d, np.linspace(0, 1, 200)); c = C(t); z = unit(C(t, 1)); x = unit(np.cross(z, [0, 0, 1] if abs(z[2]) < .9 else [1, 0, 0])); y = np.cross(z, x); s = x if i % 2 else y; a = np.linspace(0, 2 * PI, 15); self.m.tube(c + np.outer(np.cos(a), z) * link * .5 + np.outer(np.sin(a), s) * link * .3, r, mat, w, n=6)
