"""Weapons and shields. Authored with X forward (cutting side), Y left, Z up along the blade, grip at the origin;
then turned to match the hand bones they are attached to."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
class W(Model):
    def __init__(s): super().__init__(None, ["root"])
    def g(s, G, mat, **k): s.grid(G, mat, "root", **k)
    def t(s, P, r, mat, n=12, **k): s.tube(P, r, mat, "root", n=n, **k)
    def e(s, c, r, mat, n=16, **k): s.ellipsoid(c, r, mat, "root", n=n, **k)
    def bx(s, c, z, mat, bevel=.2, **k): s.box(c, z, mat, "root", bevel=bevel, **k)
    def blade(s, z0, z1, w, th, mat="Steel", taper=.35, tip=.12, curve=0., single=False, fuller=.35, notch=0., glow=None, n=44, wave=0.):
        """Diamond section with a fuller, tapering to a point."""
        T = np.linspace(0, 1, n); L = z1 - z0; hw = w * (1 - taper * T) * np.minimum(1, ((1 - T) / tip) ** .7 + .0); hw = np.maximum(hw, .0008); rng = np.random.default_rng(5); jag = notch * w * np.clip(rng.normal(size=n), -1, 1.4) * (T > .04)
        prof = [(1, 0), (.62, .72), (fuller, 1), (0, .55), (-fuller, 1), (-.62, .72), (-1, 0), (-.62, -.72), (-fuller, -1), (0, -.55), (fuller, -1), (.62, -.72), (1, 0)]
        if single: prof = [(1, 0), (.55, .7), (-.2, 1), (-.8, 1), (-1, .8), (-1, -.8), (-.8, -1), (-.2, -1), (.55, -.7), (1, 0)]
        off = curve * T ** 2 + wave * np.sin(T * 9); G = np.stack([np.stack([off + x * hw + (jag * (x > .9)), y * th * (1 - .55 * T), z0 + L * T], -1) for x, y in prof[::-1]], 0)
        wm = np.zeros(G.shape[:2]); wm[0] = wm[-1] = 1; wm[len(prof) // 2] = 0 if single else 1; s.g(G[::-1], mat, thick=0, closed=True, wear=.15, wearmap=wm[::-1] * .95)
        if glow: s.t([(o, 0, z0 + L * t) for o, t in zip(off[2:-6:2], T[2:-6:2])], np.maximum(.004, hw[2:-6:2] * .16), glow, 6); [s.t([(o, y * th * .62, z0 + L * t) for o, t in zip(off[2:-8:2], T[2:-8:2])], .0035, glow, 6) for y in (-1, 1)]
    def grip(s, z0, z1, r=.014, mat="LeatherDark", wraps=9):
        T = np.linspace(0, 1, 60); s.t([(0, 0, z0 + (z1 - z0) * t) for t in T], r * (1 + .10 * np.abs(np.sin(T * wraps * PI)) + .10 * np.sin(PI * T)), mat, 14, wear=.4)
    def guard(s, z, w, mat, droop=0., r=.010, knobs=True):
        t = np.linspace(-1, 1, 21); s.t([(x * w, 0, z + droop * x * x) for x in t], r * (1 - .25 * np.abs(t)), mat, 12, wear=.6); s.bx((0, 0, z), (.045, .032, .030), mat, .35)
        if knobs: [s.e((x * w, 0, z + droop), (r * 1.5,) * 3, mat, 12) for x in (-1, 1)]
    def shaft(s, z0, z1, r, mat="Wood", bands=("Brass",), n=5):
        T = np.linspace(0, 1, 40); s.t([(.002 * math.sin(t * 7), .002 * math.cos(t * 5), z0 + (z1 - z0) * t) for t in T], r * (1 + .05 * np.sin(T * 23)), mat, 14, wear=.35)
        for i in range(n): z = z0 + (z1 - z0) * (i + .5) / n; s.t([(0, 0, z - .012), (0, 0, z - .010), (0, 0, z + .010), (0, 0, z + .012)], [r * 1.05, r * 1.25, r * 1.25, r * 1.05], bands[i % len(bands)], 16, wear=.6)
def Longsword(w): w.blade(.10, .98, .027, .0055); w.guard(.088, .115, "Gold", .02); w.grip(-.07, .08); w.e((0, 0, -.092), (.026, .016, .026), "Gold"); w.e((0, .013, -.092), (.012, .008, .012), "GlowArc", 10)
def Greatsword(w):
    w.blade(.17, 1.55, .048, .010, "DarkSteel", .2, .13, notch=.05); w.bx((0, 0, .15), (.11, .05, .06), "Brass", .3); w.guard(.13, .19, "DarkSteel", -.05, .016); w.grip(-.32, .12, .017, wraps=17); w.e((0, 0, -.35), (.034, .026, .036), "Brass"); [w.g(np.array([[(x * (.048 + .05 * (1 - abs(v))) , y * .011, .30 + .06 * v) for v in np.linspace(-1, 1, 7)] for y in (-1, 1)]) if False else np.array([[(x * (.045 + .045 * (1 - abs(v)) * q), (1 - q) * .009, .32 + .07 * v) for v in np.linspace(-1, 1, 7)] for q in np.linspace(0, 1, 4)]), "DarkSteel", thick=.008) for x in (-1, 1)]
def Dagger(w): w.blade(.075, .42, .019, .004, "Steel", .3, .3, curve=.02); w.guard(.066, .045, "Brass", .012, .007); w.grip(-.055, .06, .012, wraps=6); w.e((0, 0, -.066), (.014,) * 3, "Brass")
DaggerL = Dagger
def Bow(w):
    t = np.linspace(-1, 1, 61); P = np.stack([.07 - .20 * np.abs(t) ** 2.2 + .10 * np.abs(t) ** 9, t * 0, t * .72], -1); w.t(P, .013 * (1 - .55 * np.abs(t)) + .004 * (np.abs(t) < .12), "Wood", 12, wear=.4); w.grip(-.06, .06, .017) if False else w.t([(.07, 0, z) for z in np.linspace(-.075, .075, 12)], .0185, "LeatherDark", 12)
    w.t([P[1], P[-2]], .0016, "Bone", 5); [w.t(P[a:b], .0165 * (1 - .4 * abs(t[a])), "Brass", 12, wear=.6) for a, b in ((14, 17), (22, 24), (37, 39), (44, 47))]; [w.t([P[i], P[i] + [.03, 0, .035 * s], P[i] + [.02, 0, .075 * s]], [.007, .005, .001], "Bone", 8) for i, s in ((1, -1), (-2, 1))]; [w.e(P[i] + [.012, 0, 0], (.006,) * 3, "GlowGold", 8) for i in (15, 45)]
def Staff(w):
    w.shaft(-.75, .78, .015, "Wood", ("Gold",), 6); a = np.linspace(-.35, 2 * PI - 1.2, 50); w.t([(math.cos(x) * .10, 0, .90 + math.sin(x) * .10) for x in a], .010 * (1 - .5 * np.linspace(0, 1, 50)) + .002, "Gold", 12, wear=.5)
    [w.t([(0, 0, .74), (.05 * math.cos(b), .05 * math.sin(b), .80), (.035 * math.cos(b), .035 * math.sin(b), .87)], [.009, .008, .002], "Gold", 8) for b in np.linspace(0, 2 * PI, 5)[:-1]]; w.e((0, 0, .905), (.040,) * 3, "GlowArc", 20); [w.t([(math.cos(x) * .062, math.sin(x) * .062 * math.cos(q), .905 + math.sin(x) * .062 * math.sin(q)) for x in np.linspace(0, 2 * PI, 40)], .0025, "Gold", 6) for q in (.5, 1.7)]; w.e((0, 0, -.77), (.02, .02, .035), "Gold")
def Mace(w):
    w.shaft(-.10, .52, .014, "DarkSteel", ("Gold",), 3); w.grip(-.09, .10, .016); w.e((0, 0, .58), (.045, .045, .075), "Brass", 20)
    for i in range(8): a = i * PI / 4; d = np.array([math.cos(a), math.sin(a), 0]); z = np.linspace(-1, 1, 9); G = np.array([[d * (.03 + q * (.062 * (1 - np.abs(v) ** 1.6) + .006)) + [0, 0, .58 + .085 * v] for v in z] for q in np.linspace(0, 1, 4)]); w.g(G, "Gold", thick=.010, wear=.9)
    w.e((0, 0, .675), (.018, .018, .03), "GlowGold", 12); w.e((0, 0, -.11), (.02,) * 3, "Gold")
def Revolver(w):  # Barrel along X, above the hand.
    z = .075; w.t([(.03, 0, z), (.30, 0, z)], .0125, "DarkSteel", 16, wear=.7); w.t([(.295, 0, z), (.31, 0, z), (.318, 0, z)], [.0125, .017, .015], "Brass", 16); w.t([(.31, 0, z), (.3185, 0, z)], .008, "Black", 12); w.t([(.05, 0, z - .024), (.24, 0, z - .024)], .007, "Brass", 12); w.bx((.02, 0, z - .004), (.14, .030, .055), "DarkSteel", .3)
    t = np.linspace(0, 1, 7); c = np.array([.012, 0, z - .002]); w.t([c + [x, 0, 0] for x in (-.034, -.030, .030, .034)], [.020, .029, .029, .020], "Brass", 24, wear=.7); [w.t([c + [-.036, math.cos(a) * .019, math.sin(a) * .019], c + [.0365, math.cos(a) * .019, math.sin(a) * .019]], .0065, "GlowEmber" if i % 2 else "Black", 10) for i, a in enumerate(np.linspace(0, 2 * PI, 7)[:-1])]
    a = np.linspace(0, 1, 14); G = [(-.030 - .045 * x - .012 * math.sin(x * PI), 0, z - .03 - .125 * x) for x in a]; w.t([(-.012 - .032 * x, 0, .035 - .115 * x) for x in a], .0165 + .004 * np.sin(a * PI) + .004 * a, "Wood", 14, wear=.5); w.t([(math.cos(q) * .025 + .030, 0, .022 + math.sin(q) * .024) for q in np.linspace(PI * .95, 2 * PI + .3, 20)], .003, "Brass", 8); w.t([(.028, 0, .040), (.022, 0, .026), (.026, 0, .014)], .0035, "Brass", 8); w.t([(-.05, 0, z + .01), (-.066, 0, z + .03), (-.074, 0, z + .032)], .006, "DarkSteel", 8)
    x = np.linspace(0, 2 * PI, 73); R = .020 * (1 + .15 * (np.sin(x * 9) > 0)); [w.g(np.stack([np.stack([.055 + np.cos(x) * R * q, np.full(73, y), z - .012 + np.sin(x) * R * q], -1) for y, q in ((s * .016, .2), (s * .020, .95), (s * .016, 1))], 1), "Brass", thick=0, closed=True, flip=s > 0, wear=.7) for s in (-1, 1)]; w.bx((.28, 0, z + .017), (.012, .004, .012), "Brass"); w.bx((-.03, 0, z + .025), (.012, .014, .010), "Brass")
def RiftBlade(w):
    w.blade(.12, .44, .026, .006, "DarkSteel", -.2, .04, single=True); w.blade(.50, 1.06, .031, .006, "DarkSteel", .3, .4, curve=.06, single=True)
    for i, z in enumerate((.455, .475, .49)): w.bx((.01 * (-1) ** i, .0, z), (.02, .008, .012), "DarkSteel", .4); 
    w.t([(-.004 + .012 * math.sin(q * 11), 0, .40 + .16 * q) for q in np.linspace(0, 1, 30)], .0055, "GlowVoid", 8); [w.t([(.006 + .045 * t * t, y, .56 + .40 * t) for t in np.linspace(0, 1, 16)], .0028, "GlowVoid", 6) for y in (-.0062, .0062)]; w.t([(math.cos(a) * .05, math.sin(a) * .03, .108 + .012 * math.cos(2 * a)) for a in np.linspace(0, 2 * PI, 40)], .0065, "Silver", 10); w.grip(-.12, .10, .014, "ClothPurple", 11); w.e((0, 0, -.135), (.016, .016, .022), "GlowVoid", 12)
def Gauntlet(w):  # Wraps the fist: fingers point along X, the thumb side is up.
    w.bx((-.02, 0, 0), (.15, .115, .125), "Copper", .5); w.bx((.062, 0, 0), (.045, .125, .135), "DarkSteel", .35); [w.t([(.080, 0 + 0 * i, -.045 + .030 * i), (.108, 0, -.045 + .030 * i)], [.017, .006], "DarkSteel", 10, wear=.9) for i in range(4)]; w.t([(-.20, 0, 0), (-.18, 0, 0), (-.09, 0, 0), (-.08, 0, 0)], [.068, .074, .066, .055], "Copper", 24, wear=.6); [w.t([(x, math.cos(a) * .073, math.sin(a) * .073) for a in np.linspace(0, 2 * PI, 40)], .006, "DarkSteel", 8) for x in (-.17, -.11)]
    for y in (-1, 1): w.t([(-.15, y * .05, .062), (-.17, y * .055, .10), (-.23, y * .06, .13), (-.28, y * .062, .135)], [.013, .014, .015, .019], "DarkSteel", 14); w.e((-.281, y * .062, .135), (.006, .015, .015), "GlowEmber", 12); w.bx((-.02, y * .058, 0), (.07, .008, .05), "GlowEmber", .3); [w.bx((-.045 + .017 * i, y * .062, 0), (.005, .008, .056), "DarkSteel", .3) for i in range(4)]
    w.t([(-.13, 0, .075), (-.13, 0, .10)], .024, "Brass", 20); w.e((-.13, 0, .101), (.02, .02, .004), "GlowEmber", 16)
def Scythe(w):
    T = np.linspace(0, 1, 50); w.t([(.05 * math.sin(t * 4.6), 0, -.62 + 1.65 * t) for t in T], .0155 * (1 + .06 * np.sin(T * 40)), "Wood", 12, wear=.4); top = np.array([.05 * math.sin(4.6), 0, 1.03]); t = np.linspace(0, 1, 40); C = np.stack([top[0] - .03 + .82 * t, t * 0, 1.03 + .11 * np.sin(t * 2.0) - .34 * t ** 2.2], -1); d = unit(np.gradient(C, axis=0)); nrm = np.stack([d[:, 2], d[:, 1], -d[:, 0]], -1); wd = .105 * (1 - t) ** .75 + .001
    prof = [(1, 0), (.35, .005), (-.05, .008), (-.12, .006), (-.12, -.006), (-.05, -.008), (.35, -.005), (1, 0)]; G = np.stack([C + nrm * (x * wd)[:, None] + np.stack([t * 0, y * (1 - .7 * t), t * 0], -1) for x, y in prof], 0); wm = np.zeros(G.shape[:2]); wm[0] = wm[-1] = 1; w.g(G[::-1], "DarkSteel", thick=0, closed=True, wear=.2, wearmap=wm[::-1]); w.t(C[3:30] + [0, .0085, 0] + nrm[3:30] * .012, .003, "GlowBlood", 6); w.t(C[3:30] + [0, -.0085, 0] + nrm[3:30] * .012, .003, "GlowBlood", 6)
    w.e(top + [0, 0, .015], (.05, .045, .058), "Bone"); [w.e(top + [.038, s * .018, .022], (.012, .010, .013), "GlowBlood", 8) for s in (-1, 1)]; w.t([(.02, 0, .30), (.09, 0, .31)], .011, "Bone", 10); w.t([(0, 0, -.62), (0, 0, -.72)], [.016, .002], "DarkSteel", 10); [w.t([top + [-.02 * i, 0, -.07 - .03 * i], top + [-.02 * i, 0, -.085 - .03 * i]], .021, "Rust", 14) for i in range(2)]
def ClockBlade(w):
    w.blade(.13, .98, .024, .006, "Silver", .3, .15, curve=0, glow="GlowTime"); a = np.linspace(0, 2 * PI, 97); 
    for y in (-1, 1): R = .055 * (1 + .10 * (np.sin(a * 14) > 0)); w.g(np.stack([np.stack([np.cos(a) * R * q, np.full(97, yy), .115 + np.sin(a) * R * q], -1) for yy, q in ((y * .010, .1), (y * .014, .9), (y * .009, 1))], 1), "Brass", thick=0, closed=True, flip=y > 0, wear=.7); [w.t([(0, y * .0155, .115), (math.cos(b) * l, y * .0155, .115 + math.sin(b) * l)], [.003, .0015], "GlowTime", 6) for b, l in ((1.2, .030), (2.9, .040))]; [w.e((math.cos(b) * .043, y * .0145, .115 + math.sin(b) * .043), (.003,) * 3, "GlowTime", 6) for b in np.linspace(0, 2 * PI, 13)]
    w.guard(.115, .10, "Brass", .03, .007); w.grip(-.085, .06, .0135, "LeatherDark", 9); w.e((0, 0, -.10), (.02, .014, .02), "Brass"); [w.t([(math.cos(b) * .031, 0, -.10 + math.sin(b) * .031) for b in np.linspace(0, 2 * PI, 30)], .0025, "Brass", 6)]
def RustSword(w): w.blade(.08, .80, .028, .005, "Rust", .15, .06, notch=.35); w.guard(.07, .075, "Rust", -.01, .009, False); w.grip(-.07, .06, .013, "ClothRag", 8)
def Maul(w): w.shaft(-.45, .72, .021, "Wood", ("Rust",), 4); w.bx((0, 0, .82), (.36, .20, .21), "Rust", .22); [w.bx((x * .165, 0, .82), (.05, .225, .235), "DarkSteel", .2) for x in (-1, 1)]; [w.t([(.19, y * .06, .82 + z * .06), (.25, y * .06, .82 + z * .06)], [.03, .002], "DarkSteel", 8, wear=.9) for y in (-1, 0, 1) for z in (-1, 0, 1)]; w.bx((-.20, 0, .82), (.02, .10, .10), "GlowEmber", .3); w.t([(0, 0, .92), (0, 0, .96)], .03, "Rust", 14)
def Anchorblade(w):  # A sword forged from a ship-sized anchor.
    w.blade(.20, 1.40, .070, .017, "DarkSteel", .12, .10, notch=.04); t = np.linspace(-1, 1, 41); w.t([(x * .30, 0, .22 + .20 * (abs(x) ** 2) ) for x in t], .030 * (1 - .35 * np.abs(t)), "DarkSteel", 14, wear=.8); [w.t([(s * .30, 0, .42), (s * (.33), 0, .50), (s * .27, 0, .53)], [.05, .035, .002], "DarkSteel", 4, wear=.9) for s in (-1, 1)]; w.t([(0, .019, z) for z in np.linspace(.32, 1.20, 10)], .007, "GlowGold", 6); w.t([(0, -.019, z) for z in np.linspace(.32, 1.20, 10)], .007, "GlowGold", 6); w.bx((0, 0, .18), (.13, .09, .08), "Gold", .3); w.grip(-.24, .15, .021, "LeatherDark", 14); w.t([(math.cos(a) * .055, 0, -.30 + math.sin(a) * .055) for a in np.linspace(0, 2 * PI, 30)], .013, "Gold", 10)
    for i in range(7): a = np.linspace(0, 2 * PI, 17); c = np.array([-.01 * i, .012 * (i % 2), -.375 - .043 * i]); f = np.array([1, 0, 0]) if i % 2 else np.array([0, 1, 0]); w.t(c + np.outer(np.sin(a), f) * .017 + np.outer(np.cos(a), [0, 0, 1]) * .028, .006, "Rust", 6)
def KingMaul(w):
    w.shaft(-.55, .95, .022, "DarkSteel", ("Gold",), 7); w.e((0, 0, 1.10), (.135, .115, .15), "Gold", 24, wear=.4); [w.e((math.cos(a) * .115, math.sin(a) * .10, 1.10 + .02 * (i % 2)), (.045, .045, .060), "Bone", 12) for i, a in enumerate(np.linspace(0, 2 * PI, 8)[:-1])]; [w.e((math.cos(a + s * .16) * .160, math.sin(a + s * .16) * .143, 1.115 + .02 * (i % 2)), (.009,) * 3, "GlowVoid", 6) for i, a in enumerate(np.linspace(0, 2 * PI, 8)[:-1]) for s in (-1, 1)]
    [w.t([(math.cos(a) * .09, math.sin(a) * .08, 1.21), (math.cos(a) * .115, math.sin(a) * .10, 1.36 + .04 * (i % 2))], [.018, .001], "Gold", 8, wear=.8) for i, a in enumerate(np.linspace(0, 2 * PI, 10)[:-1])]; w.t([(0, 0, .92), (0, 0, .96), (0, 0, 1.0)], [.03, .05, .06], "Gold", 18); w.e((0, 0, 1.27), (.045, .045, .06), "GlowVoid", 14); w.t([(0, 0, -.55), (0, 0, -.68)], [.03, .002], "Gold", 8)
def shield(w, outline, dish, mat, rim, boss, emblem, N=26):
    U = np.linspace(0, 2 * PI, 57); R = np.linspace(.02, 1, N); G = np.zeros((57, N, 3))
    for i, a in enumerate(U):
        ex, ez = outline(a)
        for k, r in enumerate(R): x, z = ex * r, ez * r; G[i, k] = (x, .062 + dish * (1 - (x / .26) ** 2 * .8 - (z / .5) ** 2 * .5) + .004 * math.exp(-((r - .86) / .02) ** 2), z)
    w.g(G, mat, thick=.010, closed=True, flip=True, wear=.6, inner="Wood"); w.t(G[:, -1] + [0, .000, 0], .011, rim, 10, wear=.7); w.e((0, .062 + dish, 0), (.055, .035, .055), boss, 20, wear=.5); w.t([(-.05, .015, z) for z in np.linspace(-.12, .12, 6)] if False else [(x, .025 + .02 * abs(x) / .12, 0) for x in np.linspace(-.12, .12, 8)], .012, "LeatherDark", 8); emblem(w, dish)
def KiteShield(w):
    def o(a): s, c = math.sin(a), math.cos(a); return (.235 * s * (1 if c > 0 else (1 - (-c) ** 1.6 * .97) + .0), .36 * min(c, .78) / .78 if c > 0 else .60 * c)
    def em(w, d): w.t([(0, .068 + d * (1 - (z / .5) ** 2 * .5), z) for z in np.linspace(-.45, .28, 20)], .009, "Gold", 8); w.t([(x, .067 + d * (1 - (x / .26) ** 2 * .8), .10) for x in np.linspace(-.19, .19, 14)], .009, "Gold", 8); [w.e((x, .066 + d * .9, z), (.012,) * 3, "GlowArc", 8) for x, z in ((-.10, .20), (.10, .20))]
    shield(w, o, .05, "ClothBlue", "Steel", "Gold", em)
def RoundShield(w): shield(w, lambda a: (.29 * math.sin(a), .29 * math.cos(a)), .045, "Wood", "Brass", "Brass", lambda w, d: [w.t([(math.cos(a) * r, .066 + d * (1 - (math.cos(a) * r / .26) ** 2 * .8 - (math.sin(a) * r / .5) ** 2 * .5), math.sin(a) * r) for r in np.linspace(.06, .28, 8)], .007, "Brass", 8) for a in np.linspace(0, 2 * PI, 7)[:-1]])
NAMES = "Longsword Greatsword Dagger DaggerL Bow Staff Mace Revolver RiftBlade Gauntlet Scythe ClockBlade RustSword Maul Anchorblade KingMaul KiteShield RoundShield".split()
if __name__ == "__main__":
    from characters import COL
    clear(); obs = []; meta = {}
    for i, n in enumerate(NAMES):
        w = W(); globals()[n](w); left = "Shield" in n or n == "DaggerL"; w.occlude(8, .05)
        for v in w.v: v[:] = v * ([1, -1, -1] if left else [-1, -1, 1]) + ([.085, .035, 0] if left else [-.085, -.035, 0])
        ob = w.build("SM_" + n, 34); export_static(ob, f"{ROOT}/ArtSource/Export/SM_{n}.fbx"); meta["SM_" + n] = dict(folder="/Game/Meshes/Weapons", nanite=False, collision="none"); print("@@", n, ob["tris"], np.round(ob.dimensions[:], 2)); ob.location = (((i % 9) - 4) * .62, 0, -1.9 * (i // 9)); ob.rotation_euler = (0, math.pi if left else 0, math.radians(35 if left else -55)); obs.append(ob)
    json.dump(meta, open(f"{ROOT}/ArtSource/Export/weapons.json", "w"), indent=1)
    preview(obs, f"{ROOT}/Saved/weapons.png", (1500, 1100), ((0, 3),), (0, 0, -.55), 5.6, COL)
