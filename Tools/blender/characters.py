"""Builds the playable classes and the humanoid enemies. Usage: characters.py [--view] name ..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import *
import time
HAND = lambda P: np.abs(P[:, 0]) > .455
FOOT = lambda P: P[:, 2] < .30
LEG = lambda P: (P[:, 2] < .95) & (np.abs(P[:, 0]) < .33)
ARM = lambda P: (np.abs(P[:, 0]) > .19 + .0 * P[:, 2]) & (P[:, 2] > .95)
FOREARM = lambda P: (np.abs(P[:, 0]) > .37) & (P[:, 2] > .95)
HEAD = lambda P: P[:, 2] > 1.545
ALL = lambda P: np.ones(len(P), bool)
def under(k, top="ClothBlack", legs="ClothBlack", arms=None, gloves="LeatherDark", puff=.006, neck="Black", fore=None):
    r = [(neck, HEAD, 0), (gloves, HAND, .001), ("LeatherDark", FOOT, 0)]
    if fore: r.append((fore, FOREARM, .004))
    k.skin_cloth(r + [(legs, LEG, puff), (arms or top, ARM, puff), (top, ALL, puff)])

def Chevalier(k):
    under(k); k.cuirass("Steel", "Gold", "fluted"); k.gorget(); k.helm_great("Steel", "Gold", crest="ClothBlue"); k.tassets("Steel")
    k.skirt("ClothBlue", 1.0, .42, (-34, 34), .05, 5, .008, .028, trim="Gold", nu=34); k.skirt("ClothBlue", 1.0, .46, (146, 214), .06, 5, .01, .024, trim="Gold", nu=34)
    for s in "lr": k.pauldron(s, "Steel", "Gold", 1.02); k.arm(s, "Steel", "Gold"); k.leg(s, "Steel", "Gold")
    k.belt(buckle="Gold", pouches=1); k.cape("ClothBlue", 1.02, .8, ragged=.05, collar=False)
def Guerrier(k):
    under(k, "ClothBrown", "ClothBrown", puff=.009); k.cuirass("DarkSteel", None, "plain", back=True); k.pauldron("l", "DarkSteel", "Brass", 1.25, 5, spike=True); k.pauldron("r", "Leather", None, .95, 3)
    for s in "lr": k.arm(s, "DarkSteel" if s == "l" else "Leather", None, upper=s == "l", elbow=s == "l"); k.leg(s, "DarkSteel", None, thigh=False, foot=False); k.boot(s, "Leather", cuff="LeatherDark")
    k.helm_visor("DarkSteel", "Brass", .03, horns="Bone"); k.gorget("DarkSteel"); k.skirt("LeatherDark", .99, .34, (-180, 180), .07, 11, .004, .024, stiff=.4, wear=.4); k.skirt("ClothRed", .985, .56, (-26, 26), .05, 4, .008, .04, ragged=.15, nu=30); k.belt(pouches=2, buckle="Brass")
    fur(k, 1.0)
def fur(k, amt, mat="ClothBrown"):
    """Thick ragged fur over the shoulders, made of overlapping tufts."""
    for r in range(9):
        for a in np.linspace(-PI, PI, 74 - r * 2, endpoint=False):
            a += k.rng.normal() * .07; R = .085 + .018 * r; x, y, z = math.sin(a) * R * 1.42, .02 - math.cos(a) * R * .95, 1.552 - .013 * r - .06 * abs(math.sin(a)) * (r / 8); d = unit(np.array([math.sin(a) * .9, -math.cos(a) * .7, -.55 + k.rng.normal() * .12]) + k.rng.normal(size=3) * .16); L = .055 + .03 * k.rng.random(); t = np.linspace(0, 1, 4); P = np.array([x, y, z]) + np.outer(t, d) * L + np.outer(t * t, [0, 0, -.03]); k.m.tube(P, .0085 * (1 - t) ** .7 + .0004, mat, ["spine_05", "clavicle_l", "clavicle_r"], n=4, wear=.25 * k.rng.random(), sway=.1, dark=.35 * k.rng.random())
def Voleur(k):
    under(k, "ClothGrey", "ClothBlack", puff=.007); k.torso(1.05, 1.44, (-100, 100), .013, "LeatherDark", top=lambda d: -.12 * smooth(35, 80, abs(d)), shape=lambda A, T, Z: .003 * (np.abs(np.sin(T * 14)) > .93)); k.torso(1.05, 1.44, (100, 260), .012, "LeatherDark", top=lambda d: -.10 * smooth(35, 80, abs(d - 180)))
    k.hood("ClothGreen", .03, eyes=None); k.shell((-70, 70), (.12, .50), (.10, .122, .142), "ClothBlack", nu=30, nv=14, shape=lambda A, V: .05 * np.exp(-(A / .2) ** 2))
    k.cape("ClothGreen", .78, .85, 7, .3, collar=False, clasp=None); k.skirt("ClothGreen", 1.0, .40, (-180, 180), .06, 13, .009, .02, ragged=.3); k.belt(pouches=4)
    for s in "lr": k.boot(s, "LeatherDark", cuff="Leather"); k.arm(s, "Leather", None, upper=False, elbow=False, hand=False); k.pauldron(s, "LeatherDark", None, .86, 3); k.leg(s, "Leather", None, thigh=False, shin=False, foot=False)
    k.strap([(-.14, -.03, 1.46), (-.03, -.13, 1.30), (.13, -.07, 1.06)], .04, "Leather", SP, .022)
    for i in range(4): p = np.array([-.075 + .042 * i, -.155 + .004 * i, 1.35 - .062 * i]); knife(k, p)
def knife(k, p):
    d = unit([-.45, 0, .9]); k.m.box(p, (.018, .008, .09), "Steel", "spine_03", frame=np.stack([np.cross([0, -1, 0], d), [0, 1, 0], d]), bevel=.4); k.m.tube([p + d * .04, p + d * .10], .008, "LeatherDark", "spine_03")
def Pisteur(k):
    under(k, "ClothBrown", "ClothGreen", puff=.009); k.torso(1.04, 1.44, (-100, 100), .014, "Leather", top=lambda d: -.12 * smooth(35, 80, abs(d))); k.torso(1.04, 1.44, (100, 260), .013, "Leather", top=lambda d: -.10 * smooth(35, 80, abs(d - 180)))
    k.hood("ClothBrown", .045); k.mask("Bone", "beak", "GlowGold"); k.cape("ClothBrown", .62, 1.0, 6, .35, collar=False, clasp="Bone"); k.skirt("ClothGreen", 1.0, .44, (-180, 180), .07, 11, .010, .02, ragged=.25); k.belt(pouches=3, buckle="Bone")
    k.pauldron("l", "Leather", None, 1.05, 4)
    for s in "lr": k.boot(s, "Leather", cuff="ClothBrown"); k.arm(s, "Leather", None, upper=False, elbow=False, hand=s == "l")
    q = np.array([.10, .155, 1.30]); d = unit([.42, .10, .95]); k.m.tube([q - d * .26, q - d * .1, q + d * .2, q + d * .22], [.040, .044, .050, .054], "LeatherDark", "spine_04", n=16)
    for i in range(8): a = i * .785; o = np.array([math.cos(a) * .026, math.sin(a) * .026, 0]); e = q + d * (.34 + .02 * (i % 3)) + o; k.m.tube([q + o, e], .004, "Wood", "spine_04", n=6); [k.m.grid(np.array([[e - d * .09 + np.array([math.cos(b), math.sin(b), 0]) * r * w for r in (0, 1)] for w in (.004, .016, .016, .004)]) - 0 * d + np.array([d * .02 * j for j in range(4)])[:, None], "ClothRed", "spine_04", thick=.001) for b in (0, 2.1, 4.2)]
def robe(k, c, trim, length=.93, ragged=0., folds=18):
    k.skirt(c, 1.03, length, (-180, 180), .17, folds, .017, .02, ragged=ragged, trim=trim, nv=30, nu=120); k.torso(1.0, 1.50, (-179, 180), .016, c, nu=64, nv=26, top=lambda d: -.05 * abs(math.sin(D2(d))) ** 2, shape=lambda A, T, Z: .003 * np.sin(A * 13 + T * 6), w=SP, lip=0)
def sleeves(k, c, trim=None, wide=.07):
    for s in "lr":
        k.limb(f"upperarm_{s}", f"lowerarm_{s}", .05, 1.0, (-180, 180), .016, c, nv=16, w=[f"clavicle_{s}", f"upperarm_{s}", f"lowerarm_{s}"], lip=0, front=(0, 0, 1), shape=lambda A, T: .003 * np.sin(T * 30 + 2 * np.sin(A)))
        k.limb(f"lowerarm_{s}", f"hand_{s}", -.02, 1.0, (-180, 180), .016, c, nv=18, flare=(0, wide), lip=0, front=(0, 0, 1), shape=lambda A, T: .005 * np.sin(A * 7) * T, w=f"lowerarm_{s}")
        if trim: k.limb(f"lowerarm_{s}", f"hand_{s}", .93, 1.01, (-180, 180), .019, trim, nv=4, flare=(wide * .75, wide), lip=0, front=(0, 0, 1), w=f"lowerarm_{s}")
def Sorcier(k):
    under(k, "ClothBlack", "ClothBlack", gloves="LeatherDark"); robe(k, "ClothPurple", "Gold"); sleeves(k, "ClothPurple", "Gold"); k.hood("ClothBlue", .05, eyes="GlowArc", peak=.05); k.cape("ClothBlue", 1.1, .9, 8, .15, collar=False, clasp="Gold"); k.belt(1.02, "Leather", "Gold", pouches=2, off=.035)
    halo(k, "Gold", "GlowArc", .155, 1.70, .13)
    for s in "lr": k.boot(s, "LeatherDark")
    k.strap([(-.10, -.05, 1.47), (0, -.13, 1.33), (.10, -.05, 1.47)], .03, "Gold", SP, .024); k.m.ellipsoid((0, -.17, 1.325), (.024, .014, .032), "GlowArc", "spine_04", n=16); k.m.tube([(math.cos(a) * .034, -.166, 1.325 + math.sin(a) * .042) for a in np.linspace(0, 2 * PI, 30)], .005, "Gold", "spine_04")
def halo(k, mat, glow, r, z, y, teeth=12, w="head"):
    t = np.linspace(0, 2 * PI, 60); k.m.tube([(math.cos(a) * r, y, z + math.sin(a) * r) for a in t], .0065, mat, w, n=8); k.m.tube([(math.cos(a) * r * .78, y, z + math.sin(a) * r * .78) for a in t], .0035, mat, w, n=6)
    for i in range(teeth): a = 2 * PI * i / teeth; c = np.array([math.cos(a), 0, math.sin(a)]); k.cone(np.array([0, y, z]) + c * r, np.array([0, y, z]) + c * r * (1.32 if i % 3 == 0 else 1.14), .008, mat, w, 6); k.m.ellipsoid(np.array([0, y, z]) + c * r * .89, (.008,) * 3, glow, w, n=8)
    k.m.tube([(0, y - .03, z - r), (0, y - .05, z - r - .02), (0, .06, 1.50)], .006, mat, w)
def Clerc(k):
    under(k, "ClothWhite", "ClothBrown", puff=.007); k.skirt("ClothWhite", 1.02, .74, (-180, 180), .10, 14, .012, .018, trim="ClothOchre", nv=28, nu=100); k.cuirass("Brass", "Gold", "plain"); k.gorget("Brass"); k.helm_visor("Brass", "Gold", .02)
    k.skirt("ClothOchre", 1.0, .66, (-24, 24), .10, 4, .006, .042, trim="Gold", nu=30)
    for s in "lr": k.pauldron(s, "Brass", "Gold", .98, 3); k.arm(s, "Brass", "Gold", upper=False); k.leg(s, "Brass", None, thigh=False)
    k.belt(buckle="Gold", pouches=2); k.cape("ClothWhite", .98, .8, 7, .04, collar=False); halo(k, "Gold", "GlowGold", .16, 1.72, .15, 8)
    k.m.tube([(math.cos(a) * .040, -.178, 1.32 + math.sin(a) * .040) for a in np.linspace(0, 2 * PI, 30)], .006, "Gold", "spine_04"); k.m.tube([(0, -.178, 1.25), (0, -.178, 1.40)], .006, "Gold", "spine_04"); k.m.tube([(-.06, -.172, 1.32), (.06, -.172, 1.32)], .006, "Gold", "spine_04")
def Gunslinger(k):
    under(k, "ClothWhite", "ClothBrown", puff=.007); k.torso(1.02, 1.42, (-100, 100), .014, "LeatherDark", top=lambda d: -.11 * smooth(35, 80, abs(d)) - .10 * (1 - smooth(4, 26, abs(d))), shape=lambda A, T, Z: .004 * (np.abs(A) < .03)); k.torso(1.02, 1.42, (100, 260), .013, "LeatherDark", top=lambda d: -.1 * smooth(35, 80, abs(d - 180)))
    for i in range(5): k.m.ellipsoid((.022, -.158 + .003 * i, 1.08 + .045 * i), (.007, .004, .007), "Brass", SP, n=10)
    k.skirt("Leather", 1.02, .82, (28, 332), .15, 9, .012, .030, ragged=.10, nv=28, nu=90, wear=.3); k.torso(1.0, 1.50, (62, 298), .024, "Leather", nu=50, top=lambda d: -.05 * abs(math.sin(D2(d))) ** 2, lip=.003); sleeves(k, "Leather", None, .018)
    k.hat("LeatherDark", "ClothRed"); k.void_face(None, "Flesh"); k.shell((-85, 85), (.10, .54), (.100, .122, .142), "ClothRed", nu=36, nv=16, shape=lambda A, V: .05 * np.exp(-(A / .25) ** 2) + .012 * np.sin(V * 50 + A * 3))
    for s in (-1, 1): k.m.tube([(s * .040 + math.cos(a) * .026, -.140, 1.700 + math.sin(a) * .024) for a in np.linspace(0, 2 * PI, 24)], .005, "Brass", "head"); k.m.ellipsoid((s * .040, -.133, 1.700), (.024, .008, .022), "GlowEmber" if s < 0 else "Black", "head", n=14)
    k.shell((-100, 100), (.60, .66), (.108, .130, .15), "Leather", nu=30, nv=4)
    k.pauldron("l", "Brass", None, .92, 3); gears(k, (.262, -.03, 1.40), "Brass", "upperarm_l"); k.belt(pouches=3, buckle="Brass"); k.strap([(.15, -.02, 1.05), (0, -.14, .99), (-.16, -.04, .91)], .045, "Leather", ["pelvis"], .034)
    k.m.box((-.185, -.03, .83), (.045, .09, .20), "LeatherDark", "thigh_r", bevel=.35); k.m.tube([(-.195, -.03, .93), (-.20, -.07, .97)], .015, "Wood", "thigh_r")
    k.strap([(-.13, -.02, 1.47), (0, -.13, 1.28), (.14, -.06, 1.05)], .05, "LeatherDark", SP, .026)
    for i in range(9): t = i / 8; p = np.array([-.10 + .20 * t, -.160 - .012 * math.sin(PI * t), 1.42 - .31 * t]); k.m.tube([p, p + np.array([.012, -.002, .032])], .0062, "Brass", "spine_03", n=8)
    for s in "lr": k.boot(s, "LeatherDark", cuff="Leather")
    k.arm("l", "Brass", None, upper=False, full=True)
def gears(k, c, mat, w, r=.04):
    a = np.linspace(0, 2 * PI, 97); R = r * (1 + .13 * (np.sin(a * 12) > 0)); G = np.stack([np.stack([np.full(97, c[0] + x), c[1] + np.cos(a) * R * q, c[2] + np.sin(a) * R * q], -1) for x, q in ((0, .3), (.004, .9), (.004, 1), (-.006, 1))], 1); k.m.grid(G, mat, w, thick=0, closed=True, wear=.6)
def TisseFaille(k):
    under(k, "ClothBlack", "ClothBlack", puff=.004); k.torso(1.03, 1.46, (-100, 100), .012, "DarkSteel", top=lambda d: -.12 * smooth(35, 80, abs(d)), shape=lambda A, T, Z: .005 * np.maximum(0, np.sin(T * 22 - np.abs(A) * 5)) ** 4); k.torso(1.03, 1.46, (100, 260), .012, "DarkSteel", top=lambda d: -.1 * smooth(35, 80, abs(d - 180)))
    k.shell(v=(.08, .995), r=(.104, .128, .150), mat="DarkSteel", shape=lambda A, V: .10 * np.exp(-(A / .35) ** 2) * np.exp(-((V - .4) / .22) ** 2)); 
    for i in range(5): P = [(math.sin(a) * (.106 + .002 * i), -.024 - math.cos(a) * (.140 - .004 * abs(i - 2)), 1.60 + .034 * i + .05 * abs(math.sin(a))) for a in np.linspace(-1.0 + .1 * i, 1.0 - .1 * i, 20)]; k.m.tube(P, .0032, "GlowVoid", "head", n=6)
    seams(k, "GlowVoid"); k.gorget("DarkSteel", .06); k.skirt("ClothPurple", 1.0, .72, (30, 180), .10, 9, .013, .022, ragged=.35, nu=60); k.skirt("ClothPurple", 1.0, .40, (-60, 30), .05, 6, .008, .022, ragged=.3, nu=40); k.belt(pouches=0, buckle="Silver")
    k.pauldron("r", "DarkSteel", "Silver", 1.15, 5, crest=.012); k.cape("ClothPurple", .85, .55, 6, .4, collar=False, clasp=None, asym=.45)
    for s in "lr": k.arm(s, "DarkSteel", None, upper=s == "r"); k.leg(s, "DarkSteel", None)
def seams(k, g):
    for pts in ([(-.10, -.10, 1.40), (-.02, -.16, 1.30), (-.06, -.15, 1.18), (.03, -.15, 1.08)], [(-.02, -.16, 1.30), (.06, -.14, 1.24), (.11, -.10, 1.28)]):
        P = []; 
        for p in np.array([np.array(pts[0]) * (1 - t) + np.array(pts[-1]) * t if len(pts) == 2 else np.array([np.interp(t, np.linspace(0, 1, len(pts)), [q[i] for q in pts]) for i in range(3)]) for t in np.linspace(0, 1, 24)]): h = k.b.bvh.find_nearest(Vector(p)); P.append(np.array(h[0]) + np.array(h[1]) * .0155)
        k.m.tube(P, .0036, g, SP, n=6)
        for i in range(2, 23, 3): d = unit(np.gradient(np.array(P), axis=0)[i]); x = np.cross(d, [0, -1, 0]); k.m.tube([P[i] - x * .016, P[i] + np.array([0, -.004, 0]), P[i] + x * .016], .0022, "Silver", SP, n=5)
def ForgeAme(k):
    under(k, "ClothBrown", "ClothBlack", puff=.010); k.cuirass("Copper", None, "plain", off=.03); k.gorget("DarkSteel", .09, .10); k.skirt("Leather", 1.0, .52, (-52, 52), .05, 4, .004, .035, nu=50, stiff=.3, wear=.5); k.skirt("LeatherDark", 1.0, .40, (60, 300), .05, 8, .005, .025, nu=60, stiff=.3, wear=.4)
    k.void_face(); k.lathe_helm = k.shell(v=(.06, .995), r=(.125, .142, .160), mat="DarkSteel", shape=lambda A, V: .03 * (np.abs(np.sin(A * 3)) > .985)); 
    for s, z in ((-1, 0), (1, 0)): k.m.tube([(s * .048 + math.cos(a) * .032, -.166, 1.690 + math.sin(a) * .032) for a in np.linspace(0, 2 * PI, 24)], .009, "Copper", "head"); k.m.ellipsoid((s * .048, -.155, 1.690), (.030, .012, .030), "GlowEmber", "head", n=16)
    for i in range(4): k.m.box((-.045 + .03 * i, -.158, 1.605), (.014, .016, .045), "GlowEmber" if i % 2 else "Black", "head", bevel=.4)
    k.shell((-45, 45), (.12, .40), (.130, .155, .162), "Copper", nu=30, nv=14, lip=.012, shape=lambda A, V: .05 * np.exp(-(A / .3) ** 2))
    k.m.tube([(0, .235, 1.08), (0, .235, 1.10), (0, .235, 1.42), (0, .235, 1.45)], [.05, .10, .10, .05], "Copper", "spine_04", n=28, wear=.5); [k.m.tube([(math.cos(a) * .104, .235 + math.sin(a) * .104, z) for a in np.linspace(0, 2 * PI, 30)], .008, "DarkSteel", "spine_04") for z in (1.13, 1.27, 1.40)]
    for s in (-1, 1): k.m.tube([(s * .06, .25, 1.42), (s * .09, .27, 1.55), (s * .10, .28, 1.70), (s * .105, .285, 1.76)], [.02, .022, .024, .03], "DarkSteel", "spine_05", n=14); k.m.ellipsoid((s * .105, .285, 1.758), (.024, .024, .008), "GlowEmber", "spine_05", n=12)
    k.m.box((0, .335, 1.27), (.10, .02, .12), "GlowEmber", "spine_04", bevel=.3); [k.m.box((-.042 + .021 * i, .345, 1.27), (.008, .02, .13), "DarkSteel", "spine_04", bevel=.3) for i in range(5)]
    for i in range(3): k.m.tube([(-.08, .21, 1.15 + .1 * i), (-.17, .13, 1.22 + .08 * i), (-.215, .05, 1.38 + .02 * i), (-.265 - .01 * i, .0, 1.33)], .012, "Rust", ["spine_04", "clavicle_r", "upperarm_r"], n=10)
    k.pauldron("r", "Copper", "DarkSteel", 1.35, 4); k.pauldron("l", "DarkSteel", None, 1.0, 3); k.belt(pouches=3, buckle="Copper")
    for s in "lr": k.arm(s, "Copper" if s == "r" else "Leather", None, upper=s == "r", elbow=s == "r"); k.leg(s, "DarkSteel", None, thigh=False, foot=False); k.boot(s, "LeatherDark", cuff="DarkSteel")
def Moissonneur(k):
    under(k, "ClothBlack", "ClothBlack"); robe(k, "ClothBlack", None, .90, .25); sleeves(k, "ClothBlack", None, .075); k.hood("ClothBlack", .055, peak=.06); k.mask("Bone", "skull", "GlowBlood"); k.cape("ClothRed", 1.05, 1.0, 9, .45, collar=False, clasp="Bone"); k.belt(1.0, "LeatherDark", "Bone", pouches=0, off=.036)
    for i in range(6): s = 1 if i % 2 else -1; t = i // 2; P = [(s * .012, -.165, 1.40 - .06 * t), (s * .07, -.16, 1.415 - .06 * t), (s * .125, -.09, 1.39 - .06 * t), (s * .14, -.01, 1.36 - .06 * t)]; k.m.tube(P, [.008, .0085, .008, .005], "Bone", SP, n=8)
    k.m.tube([(0, -.172, 1.44), (0, -.176, 1.25)], [.012, .007], "Bone", "spine_04", n=8); k.chain([(-.14, -.13, .98), (-.05, -.21, .90), (.05, -.21, .90), (.14, -.13, .98)], "Rust"); k.chain([(-.14, -.13, .98), (-.03, -.215, .84), (.08, -.20, .86), (.15, -.11, .98)], "Rust")
    k.m.ellipsoid((.02, -.225, .845), (.032, .038, .042), "Bone", "pelvis", n=16); [k.m.ellipsoid((.02 + s * .013, -.256, .85), (.009, .008, .010), "GlowBlood", "pelvis", n=8) for s in (-1, 1)]
    for s in "lr": k.boot(s, "LeatherDark"); k.pauldron(s, "Bone", None, .92, 3, spike=True)
def Chronarque(k):
    under(k, "ClothTeal", "ClothBlack", puff=.006); k.skirt("ClothTeal", 1.02, .78, (24, 336), .13, 12, .013, .024, trim="Silver", nv=28, nu=100); k.cuirass("Silver", "Brass", "fluted"); k.gorget("Silver", .085)
    k.shell(v=(.08, .995), r=(.106, .128, .150), mat="Silver"); 
    c = np.array([0, -.152, 1.668]); [k.m.tube([c + np.array([math.cos(a) * r, .002, math.sin(a) * r]) for a in np.linspace(0, 2 * PI, 40)], w_, m_, "head") for r, w_, m_ in ((.088, .008, "Brass"), (.060, .003, "Brass"))]; k.m.ellipsoid(c + [0, .012, 0], (.084, .012, .084), "ClothBlack", "head", n=30)
    for i in range(12): a = i * PI / 6; d = np.array([math.cos(a), 0, math.sin(a)]); k.m.tube([c + d * .068 + [0, -.004, 0], c + d * .080 + [0, -.004, 0]], .0035, "GlowTime", "head", n=6)
    for a, l in ((1.9, .05), (.5, .066)): d = np.array([math.cos(a), 0, math.sin(a)]); k.m.tube([c - d * .01 + [0, -.008, 0], c + d * l + [0, -.008, 0]], [.005, .002], "GlowTime", "head", n=6)
    k.m.ellipsoid(c + [0, -.008, 0], (.009, .006, .009), "Brass", "head", n=10)
    for r, y, tl in ((.27, .20, .15), (.20, .225, -.25)):
        t = np.linspace(0, 2 * PI, 90); k.m.tube([(math.cos(a) * r, y + math.sin(a) * r * tl, 1.42 + math.sin(a) * r) for a in t], .008, "Brass", "spine_04", n=8)
        for i in range(24): a = 2 * PI * i / 24; k.m.box((math.cos(a) * r * 1.03, y + math.sin(a) * r * tl, 1.42 + math.sin(a) * r * 1.03), (.014, .012, .014), "Brass" if i % 6 else "GlowTime", "spine_04", bevel=.3)
    k.m.tube([(0, .10, 1.42), (0, .23, 1.42)], .018, "Brass", "spine_04"); [k.m.tube([(0, .22, 1.42), (math.cos(a) * .26, .20, 1.42 + math.sin(a) * .26)], .0045, "Brass", "spine_04") for a in (.4, 1.45, 2.5, 3.5, 4.6, 5.6)]
    for s in "lr": k.pauldron(s, "Silver", "Brass", .96, 4); k.arm(s, "Silver", "Brass", upper=False); k.leg(s, "Silver", None, thigh=False)
    k.belt(pouches=2, buckle="Brass")
# --- Enemies ---
RARM = lambda P: (P[:, 0] < -.175) & (P[:, 2] > .95)
def Husk(k):
    """A dead man sewn back together: one arm comes from somebody else, the head is a sack."""
    def body(P):
        x, y, z = P.T; trunk = (np.abs(x) < .185) * smooth(1.00, 1.10, z) * (1 - smooth(1.40, 1.48, z)); ribs = np.sin((z + np.abs(x) * .35) * 2 * PI / .050) * smooth(1.10, 1.16, z) * (1 - smooth(1.34, 1.40, z)) * smooth(.02, .06, np.abs(x))
        return trunk * (-.016 * (1 - smooth(1.16, 1.30, z)) - .004 + .0055 * ribs) + RARM(P) * .013 * smooth(.175, .25, -x) - .007 * ((x > .20) & (z > .95)) - .010 * (z < .95) * (z > .15)
    k.mold(body); k.skin_cloth([("ClothRag", HEAD, 0), ("Meat", RARM, 0), ("Flesh", FOOT, 0), ("ClothRag", lambda P: LEG(P) & (P[:, 2] > .42), .006), ("Flesh", ALL, 0)])
    k.skirt("ClothRag", 1.0, .56, (-180, 180), .05, 12, .010, .012, ragged=.75); k.skirt("ClothBrown", 1.005, .40, (20, 200), .06, 8, .010, .020, ragged=.8, nu=50)
    k.torso(1.02, 1.44, (-70, 60), .010, "ClothRag", top=lambda d: -.26 * smooth(-40, 60, d) - .06 * abs(math.sin(d * .3)), shape=lambda A, T, Z: .004 * np.sin(A * 9 + T * 7))
    # The sack: one burning eye, one eye crossed out, a sewn mouth.
    k.shell(v=(.02, .995), r=(.108, .126, .152), mat="ClothRag", thick=0, nu=60, nv=36, wear=.1, shape=lambda A, V: .035 * np.sin(A * 7 + V * 9) * smooth(.75, .1, V) + .02 * np.sin(A * 3 + V * 14) - .10 * np.exp(-((np.abs(A) - .33) / .15) ** 2 - ((V - .56) / .06) ** 2))
    k.m.ellipsoid((.042, -.129, 1.700), (.020, .010, .017), "Black", "head", n=14); k.m.ellipsoid((.042, -.136, 1.700), (.011, .007, .010), "GlowEmber", "head", n=10)
    for q in (-1, 1): k.m.tube([(-.064, -.128, 1.700 - .020 * q), (-.042, -.142, 1.700), (-.020, -.140, 1.700 + .020 * q)], .0035, "Black", "head", n=6)
    P = [(math.sin(a) * .100, -.026 - math.cos(a) * .118, 1.622 + .012 * math.cos(a * 2.4)) for a in np.linspace(-.75, .75, 20)]; k.m.tube(P, .0045, "GlowEmber", "head", n=6); [k.m.tube([np.array(P[i]) + [-.003, .004, .017], np.array(P[i]) + [0, -.007, 0], np.array(P[i]) + [.003, .004, -.017]], .0026, "Black", "head", n=5) for i in range(1, 20, 2)]
    k.m.tube([(math.sin(a) * .084, -.012 - math.cos(a) * .086, 1.553 + .008 * math.sin(a * 2)) for a in np.linspace(0, 2 * PI, 30)], .013, "ClothOchre", ["neck_01", "neck_02"], n=8); k.m.tube([(.03, -.098, 1.553), (.05, -.150, 1.50), (.045, -.160, 1.38), (.06, -.165, 1.26)], [.011, .011, .010, .013], "ClothOchre", ["spine_05", "spine_04"], n=8)
    # Where the pieces meet.
    k.ring_seam("upperarm_r", "lowerarm_r", .10, glow="GlowEmber", staple="Rust", r=.006, wide=.030, sr=.0042, lift=.005); k.ring_seam("lowerarm_l", "hand_l", .55, r=.004, staple="Rust"); k.ring_seam("calf_r", "foot_r", .35, r=.004, staple="Rust")
    k.seam([(.10, -.10, 1.42), (.02, -.13, 1.27), (.07, -.13, 1.08)], staple="Rust", r=.005, wide=.026, sr=.0035); k.seam([(-.12, .08, 1.42), (.02, .10, 1.28), (-.06, .10, 1.08)], staple="Rust", r=.005, wide=.026, sr=.0035)
    for x, z, dx in ((.07, 1.38, .2), (-.03, 1.24, -.1), (.10, 1.18, .5)): p, n = k.on((x, .14, z)); k.m.tube([p - n * .02, p + n * .10 + [dx * .05, 0, .03]], [.006, .006], "Rust", SP, n=6); k.m.ellipsoid(p + n * .10 + [dx * .05, 0, .03], (.013, .013, .006), "Rust", SP, n=8)
    k.stuck((-.07, .10, 1.36), (-.35, .8, .55), "spine_04", .46); k.pauldron("l", "Rust", None, .95, 3); k.belt(pouches=1, buckle="Rust"); k.strips([((s * .15, -.02, 1.40), (s, -.3, 0)) for s in (-1, 1)] + [((-.10, -.12, 1.0), (-.5, -1, 0)), ((.13, -.09, .99), (1, -.7, 0))], "ClothRag", .30, .05, "spine_03")
    f = k.j["foot_l"]; k.m.tube([f + [math.cos(a) * .062, math.sin(a) * .066, .10] for a in np.linspace(0, 2 * PI, 24)], .014, "Rust", "calf_l", n=8); k.chain([f + [.06, .02, .09], f + [.10, .06, .03], f + [.13, .13, .02]], "Rust", "calf_l", .005, .032)
def Soldat(k):
    """Rank and file of the Anchor: drowned armour, tabard and half a cape."""
    under(k, "ClothGrey", "ClothGrey", puff=.008); k.cuirass("DarkSteel", None, "knight", off=.018); k.gorget("Rust", .085); k.helm_visor("DarkSteel", "Brass", .085, eyes="GlowEmber")
    k.shell((-180, 180), (.60, .66), (.122, .142, .158), "Rust", nu=44, nv=6, lip=.02); [k.m.tube([(math.sin(a) * .118, -.022 - math.cos(a) * .138, 1.715), (math.sin(a) * .150, -.022 - math.cos(a) * .176, 1.700)], [.020, .012], "Rust", "head", n=8) for a in np.linspace(-2.3, 2.3, 9)]
    k.m.tube([(0, -.135, 1.79), (0, -.06, 1.875), (0, .05, 1.875), (0, .125, 1.80)], [.006, .016, .018, .008], "Brass", "head", n=8)
    k.skirt("ClothRed", 1.0, .60, (-26, 26), .07, 4, .010, .042, ragged=.35, nu=36, trim="Brass"); k.skirt("ClothRed", 1.0, .52, (-180, 180), .06, 13, .010, .02, ragged=.45); k.tassets("DarkSteel", layers=4); k.torso(1.04, 1.40, (-32, 32), .040, "ClothRed", nu=40, w=SP, lip=0, thick=.003, bottom=lambda d: -.05 + .035 * math.sin(d * .9) * math.sin(d * .37), shape=lambda A, T, Z: .004 * np.sin(A * 22 + T * 3) * (1 - T)); k.anchor((0, -.200, 1.245), .20, "Brass", "spine_03", r=.009)
    k.pauldron("l", "Rust", "Brass", 1.28, 5, spike=True); k.pauldron("r", "DarkSteel", None, 1.0, 3)
    for s in "lr": k.arm(s, "DarkSteel", "Rust" if s == "l" else None, upper=s == "l"); k.leg(s, "DarkSteel", "Rust", thigh=s == "l"); q = k.j[f"calf_{s}"] + [0, -.07, 0]; k.cone(q, q + [0, -.065, .035], .018, "Rust", f"calf_{s}")
    k.belt(pouches=2, buckle="Brass"); k.cape("ClothRed", .80, .62, 7, .5, collar=False, clasp="Brass", asym=.35)
    for r in range(3): k.m.tube([(.185 + math.cos(a) * .018, -.02 + math.cos(a) * (.075 + .012 * r), .90 + math.sin(a) * (.075 + .012 * r)) for a in np.linspace(0, 2 * PI, 26)], .010, "ClothOchre", "pelvis", n=7)
    for a in np.linspace(.5, 5.8, 13): c = np.array([.17 + .05 * math.cos(a * 2.1), .04 * math.sin(a * 3.3) - .02, 1.50 + .03 * math.sin(a * 1.7)]); k.m.lathe([(.016, 0), (.012, .014), (.006, .018), (.004, .010)], "Bone", "clavicle_l", 8, c, np.stack([[0, 1, 0], unit([-.4, 0, .9]), unit([.9, 0, .4])]))
def Arbaletrier(k):
    """Clockwork marksman: one great lens, a long coat and an ammunition drum on the back."""
    under(k, "LeatherDark", "ClothBrown", puff=.008); k.torso(1.0, 1.47, (14, 346), .020, "Leather", nu=70, top=lambda d: -.06 * abs(math.sin(D2(d))) ** 2, lip=.004); k.skirt("Leather", 1.03, .80, (16, 344), .13, 9, .010, .026, ragged=.18, nu=90, stiff=.2, wear=.4); k.torso(1.05, 1.40, (-40, 40), .016, "Copper", top=lambda d: -.05 * abs(d) / 40, shape=lambda A, T, Z: .004 * (np.abs(np.sin(T * 14)) > .93))
    k.hood("ClothBrown", .035, peak=.03); k.mask("Copper", "plain", "GlowEmber"); c = np.array([.036, -.150, 1.700]); F = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    k.m.lathe([(.030, 0), (.046, 0), (.048, .030), (.042, .036), (.044, .070), (.036, .074), (.034, .030)], "Brass", "head", 28, c, F, wear=.7); k.m.ellipsoid(c + [0, -.050, 0], (.035, .012, .035), "GlowEmber", "head", n=20); k.gear(c + [.050, -.022, .018], .022, (1, 0, 0), "Brass", "head", 9, .010, 3)
    for i in range(3): k.m.box((-.036, -.158, 1.690 + .016 * i), (.048, .012, .007), "Black", "head", bevel=.4)
    k.m.tube([(0, -.150, 1.60), (.05, -.170, 1.54), (.12, -.10, 1.46), (.13, .06, 1.44), (.08, .19, 1.36)], .014, "Rust", ["head", "neck_01", "spine_05", "spine_04"], n=10)
    k.m.lathe([(0, -.085), (.125, -.085), (.135, -.07), (.135, .07), (.125, .085), (0, .085)], "DarkSteel", "spine_04", 36, (0, .255, 1.27), np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]]), wear=.8); [k.gear((s * .10, .255, 1.27), .105, (1, 0, 0), "Brass", "spine_04", 14, .018, 5) for s in (-1, 1)]; k.m.tube([(0, .255 + math.cos(a) * .137, 1.27 + math.sin(a) * .137) for a in np.linspace(0, 2 * PI, 36)], .009, "GlowEmber", "spine_04", n=8)
    P = CubicSpline(np.arange(5), [(-.12, -.05, 1.47), (-.04, -.165, 1.33), (.07, -.170, 1.16), (.16, -.06, 1.04), (.13, .13, 1.12)])(np.linspace(0, 4, 26)); k.strap([(-.12, -.04, 1.47), (.01, -.14, 1.26), (.15, -.06, 1.05)], .05, "LeatherDark", SP, .034)
    for i, q in enumerate(P[:20]): p, n = k.on(q, .040); d = unit(P[min(i + 1, 25)] - P[max(i - 1, 0)]); u = np.cross(n, d); k.m.tube([p - u * .026, p + u * .014, p + u * .030], [.0085, .0085, .002], "Brass" if i % 4 else "GlowEmber", SP, n=8)
    k.pauldron("l", "Copper", "Brass", 1.15, 4); k.belt(pouches=4, buckle="Brass"); k.gorget("LeatherDark", .07)
    for s in "lr": k.arm(s, "Copper" if s == "l" else "Leather", "Brass" if s == "l" else None, upper=False, elbow=s == "l", hand=s == "l"); k.boot(s, "Leather", cuff="Copper"); k.leg(s, "Copper", None, thigh=False, shin=False, foot=False)
    k.stuck((.12, .16, 1.02), (.35, .25, .9), "spine_03", .62, "Wood", "DarkSteel")
def Brute(k):
    """Shipyard brute: a furnace on the back feeds the great piston arm."""
    def body(P):
        x, y, z = P.T; belly = np.exp(-((z - 1.12) / .16) ** 2) * (np.abs(x) < .30) * (.045 + .05 * smooth(.02, -.12, y)); chest = np.exp(-((z - 1.38) / .13) ** 2) * (np.abs(x) < .32) * .030; arms = (np.abs(x) > .17) * (z > .95) * .024 * smooth(.17, .26, np.abs(x)); legs = (z < .95) * .022 * smooth(.10, .30, z)
        return np.maximum.reduce([belly, chest, arms, legs]) * (z < 1.50)
    k.mold(body, 1.42); under(k, "Flesh", "ClothBrown", puff=.004, gloves="LeatherDark", neck="Flesh"); k.torso(1.0, 1.30, (-179, 180), .018, "LeatherDark", nu=70, top=lambda d: .06 * math.cos(D2(d)))
    # Belly plate riveted over the wound.
    k.torso(1.02, 1.28, (-58, 58), .034, "Rust", nu=44, top=lambda d: -.05 * (d / 58) ** 2, bottom=lambda d: .05 * (d / 58) ** 2, shape=lambda A, T, Z: .010 * (np.abs(T - .5) < .05)); [k.m.ellipsoid(k.on((math.sin(a) * .3, -math.cos(a) * .3, z), .046)[0], (.012,) * 3, "DarkSteel", SP, n=8) for a in np.linspace(-.8, .8, 7) for z in (1.065, 1.235)]
    k.shell(v=(.02, .995), r=(.118, .138, .158), mat="Rust", nu=56, nv=34, shape=lambda A, V: .03 * (np.abs(np.sin(V * 20)) > .96) + .10 * np.exp(-(A / .5) ** 2) * smooth(.5, .2, V)); k.shell((-48, 48), (.50, .60), (.123, .146, .160), "Black", nu=20, nv=5, thick=0); [k.m.ellipsoid((s * .040, -.160, 1.695), (.018, .007, .009), "GlowEmber", "head", n=10) for s in (-1, 1)]
    for i in range(6): k.m.box((-.055 + .022 * i, -.168 + .5 * abs(-.055 + .022 * i) ** 1.5, 1.605), (.010, .014, .062), "GlowEmber" if i % 2 else "Black", "head", bevel=.4)
    for s in (-1, 1): k.m.tube([(s * .10, -.02, 1.76), (s * .19, -.05, 1.80), (s * .23, -.11, 1.90), (s * .20, -.16, 1.98)], [.030, .028, .018, .002], "Bone", "head", n=12, wear=.4); k.m.tube([(s * .108 + math.cos(a) * .0, -.022 + math.cos(a) * .036, 1.76 + math.sin(a) * .036) for a in np.linspace(0, 2 * PI, 16)], .010, "DarkSteel", "head", n=8)
    # Furnace.
    k.m.lathe([(.10, -.20), (.16, -.19), (.185, -.10), (.185, .12), (.15, .19), (.06, .21)], "Rust", "spine_04", 32, (0, .31, 1.28), wear=.8); [k.m.tube([(math.cos(a) * .190, .31 + math.sin(a) * .190, z) for a in np.linspace(0, 2 * PI, 40)], .012, "DarkSteel", "spine_04", n=8) for z in (1.17, 1.30, 1.41)]
    k.m.lathe([(.0, 0), (.085, 0), (.095, .02), (.075, .03)], "DarkSteel", "spine_04", 24, (0, .485, 1.24), np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]])); k.m.ellipsoid((0, .505, 1.24), (.068, .014, .068), "GlowEmber", "spine_04", n=20); [k.m.box((-.045 + .030 * i, .522, 1.24), (.009, .012, .13), "DarkSteel", "spine_04", bevel=.3) for i in range(4)]
    for s, h in ((-1, 2.02), (1, 1.86)): k.m.tube([(s * .08, .33, 1.44), (s * .13, .36, 1.60), (s * .15, .38, h - .07), (s * .15, .38, h - .06), (s * .15, .38, h)], [.040, .040, .042, .056, .056], "DarkSteel", "spine_04", n=16, wear=.8); k.m.ellipsoid((s * .15, .38, h - .002), (.046, .046, .010), "GlowEmber", "spine_04", n=16)
    for i in range(4): k.m.tube([(-.10, .28, 1.20 + .06 * i), (-.24, .20, 1.30 + .05 * i), (-.32, .06, 1.46 + .01 * i), (-.36 - .012 * i, -.01 + .03 * i, 1.30)], .017, "Copper" if i % 2 else "Rust", ["spine_04", "clavicle_r", "upperarm_r"], n=10)
    k.pauldron("r", "Rust", "DarkSteel", 1.85, 6, spike=True); k.pauldron("l", "DarkSteel", None, 1.35, 3); k.gorget("Rust", .09, .11); k.limb("upperarm_r", "lowerarm_r", .35, .95, (-180, 180), .020, "DarkSteel", nv=12, shape=lambda A, T: .010 * (np.abs(np.sin(T * 9)) > .8)); k.limb("lowerarm_r", "hand_r", .02, .98, (-180, 180), .030, "Rust", nv=20, flare=(.012, .020), shape=lambda A, T: .010 * (np.abs(np.sin(T * 9)) > .85) + .006 * (np.abs(np.sin(A * 3)) > .95))
    e, h = k.j["lowerarm_r"], k.j["hand_r"]; z = unit(h - e); x = unit(np.cross(z, [0, 1, 0]))
    for s in (-1, 1): k.m.tube([e + x * s * .098 + z * .02, e + x * s * .098 + z * .20], .017, "Silver", "lowerarm_r", n=10); k.m.tube([e + x * s * .098 + z * .09, h + x * s * .100 - z * .02], .026, "DarkSteel", "lowerarm_r", n=12, wear=.8)
    k.m.ellipsoid(e + [-.02, .03, .01], (.085, .085, .085), "Rust", "lowerarm_r", n=20, wear=.8)
    k.skirt("LeatherDark", .99, .52, (-180, 180), .07, 9, .006, .030, ragged=.3, wear=.4); k.skirt("Rust", 1.0, .34, (30, 78), .05, 1, .0, .050, nu=16, stiff=.6, wear=.8); k.skirt("Rust", 1.0, .34, (-78, -30), .05, 1, .0, .050, nu=16, stiff=.6, wear=.8)
    k.torso(.955, 1.035, (-179, 180), .036, "Leather", nv=6, nu=60, lip=.002, w=["pelvis"], c=(0, -.01)); k.m.ellipsoid(k.on((0, -.4, .995), .052)[0], (.055, .018, .048), "Rust", "pelvis", n=18)
    y = lambda x_, z_, l=.050: k.on((x_, -.40, z_), l)[0]
    for i in range(2): k.chain([y(-.20, 1.40 - .03 * i), y(-.06, 1.33 - .08 * i, .06), y(.09, 1.22 - .07 * i, .06), y(.21, 1.10)], "Rust", "spine_03", .008, .052)
    k.chain([y(.16, .97), y(.17, .85, .07), y(.18, .74, .09)], "Rust", "thigh_l", .008, .05); q = y(.18, .72, .09); k.m.tube([q + [math.cos(a) * .06, 0, -.06 + math.sin(a) * .07] for a in np.linspace(1.6, 5.9, 20)], np.linspace(.013, .003, 20), "DarkSteel", "thigh_l", n=8, wear=.8)
    k.seam([(-.12, -.2, 1.43), (.02, -.2, 1.38), (.13, -.2, 1.43)], staple="Rust", r=.007, wide=.03, sr=.004); k.ring_seam("upperarm_l", "lowerarm_l", .55, staple="Rust", r=.006, wide=.03, sr=.004)
    for s in "lr": k.leg(s, "Rust", None, thigh=False, foot=False); k.boot(s, "LeatherDark", cuff="Leather")
    k.arm("l", "Rust", None, upper=False, elbow=False)
def Veteran(k):
    """Old guard of the threshold: polished steel, white tabard, the standard of a lost company."""
    under(k, "ClothBlack", "ClothGrey", puff=.007); k.cuirass("Steel", "Gold", "fluted", off=.016); k.gorget("Steel", .085); k.helm_visor("Steel", "Gold", .11, eyes="GlowGold"); k.plume("ClothWhite", .12)
    k.torso(1.04, 1.40, (-32, 32), .040, "ClothWhite", nu=40, lip=0, thick=.003, shape=lambda A, T, Z: .004 * np.sin(A * 22 + T * 3) * (1 - T)); k.skirt("ClothWhite", 1.0, .66, (-26, 26), .08, 4, .010, .044, ragged=.12, nu=36, trim="Gold"); k.skirt("ClothGrey", 1.0, .50, (-180, 180), .07, 13, .010, .022, ragged=.12, trim="Gold"); k.tassets("Steel", layers=4)
    for a in np.linspace(0, 2 * PI, 9)[:-1]: c = np.array([0, -.205, 1.25]); k.m.tube([c + [math.cos(a) * .026, 0, math.sin(a) * .026], c + [math.cos(a) * .075, .004, math.sin(a) * .075]], [.009, .001], "Gold", "spine_03", n=6)
    k.m.ellipsoid((0, -.205, 1.25), (.022, .010, .022), "GlowGold", "spine_03", n=14)
    for s in "lr": k.pauldron(s, "Steel", "Gold", 1.18 if s == "l" else 1.02, 5, crest=.012); k.arm(s, "Steel", "Gold"); k.leg(s, "Steel", "Gold")
    k.belt(buckle="Gold", pouches=2); k.banner("ClothWhite", -.10, 2.34, .42, .92, "Wood", "Gold", "Gold")
def Aldric(k):
    """The oath-breaker: black plate, a cut crown, and his own oaths nailed to the armour."""
    k.mold(lambda P: .014 * smooth(1.05, 1.25, P[:, 2]) * (P[:, 2] < 1.5) * smooth(1.52, 1.42, P[:, 2]), 1.12); under(k, "ClothBlack", "ClothBlack", puff=.006); k.cuirass("DarkSteel", "Rust", "vharn", off=.022); k.gorget("DarkSteel", .10, .092); k.helm_visor("DarkSteel", "Rust", .12, eyes="GlowBlood")
    for s, l in ((-1, 1.), (1, .45)):  # Horns: the left one is broken.
        t = np.linspace(0, l, 18); P = np.stack([s * (.10 + .20 * np.sin(t * 1.9)), -.02 - .10 * t ** 2, 1.76 + .30 * t ** 1.6], -1); k.m.tube(P, .034 * (1 - t) ** .7 + .002 + .0025 * np.sin(t * 60) * (1 - t), "Bone", "head", n=12, wear=.5)
    k.m.lathe([(.120, 0), (.124, .012), (.120, .030)], "Gold", "head", 40, (0, -.022, 1.742), thick=.004); [k.cone((math.sin(a) * .121, -.022 - math.cos(a) * .121, 1.765), (math.sin(a) * .138, -.022 - math.cos(a) * .138, 1.765 + h), .012, "Gold", "head", 8) for a, h in ((-1.1, .07), (-.55, .10), (0, .035), (.55, .02), (2.3, .08), (2.9, .09), (3.6, .03))]
    fur(k, 1.15, "ClothBlack"); k.cape("ClothRed", 1.14, 1.0, 9, .45, collar=False, clasp="Rust", amp=.03, asym=.25); k.skirt("ClothBlack", 1.0, .72, (-180, 180), .10, 14, .012, .022, ragged=.5); k.skirt("ClothRed", 1.0, .74, (-24, 24), .10, 4, .010, .044, ragged=.5, nu=36); k.tassets("DarkSteel", layers=5); k.belt(buckle="Rust", pouches=1, off=.032, width=.06)
    k.pauldron("r", "DarkSteel", "Rust", 1.62, 6, spike=True, crest=.02); k.pauldron("l", "DarkSteel", "Rust", 1.20, 4)
    for s in "lr": k.arm(s, "DarkSteel", "Rust"); k.leg(s, "DarkSteel", "Rust"); q = k.j[f"calf_{s}"] + [0, -.07, .01]; k.cone(q, q + [0, -.10, .06], .024, "Rust", f"calf_{s}")
    # Torn oaths: parchment under wax seals.
    for x, z, w in ((-.085, 1.37, "spine_04"), (.10, 1.30, "spine_04"), (.02, 1.17, "spine_02")): p, n = k.on((x, -.30, z), .048); k.strips([(p, n)], "ClothWhite", .20, .058, w, .02); k.m.ellipsoid(p + n * .008, (.022, .009, .022), "ClothRed", w, n=14)
    k.chain([(-.17, .0, 1.46), (-.06, -.215, 1.30), (.07, -.215, 1.18), (.18, -.08, 1.04)], "Rust", "spine_03", .008, .05); k.seam([(.03, -.3, 1.43), (-.03, -.3, 1.33), (.04, -.3, 1.22), (.0, -.3, 1.10)], glow="GlowBlood", staple="Rust", r=.007, lift=.040, wide=.028, sr=.004)
    k.stuck((.07, .13, 1.40), (.30, .65, .70), "spine_04", .60); k.stuck((-.05, .14, 1.26), (-.45, .85, .25), "spine_04", .52, "LeatherDark", "DarkSteel")
def Vharn(k):
    """Knight of the Anchor. He carries the harbour on his shoulders: flukes, mooring chains and gold in the cracks."""
    k.mold(lambda P: .022 * smooth(1.05, 1.28, P[:, 2]) * smooth(1.52, 1.42, P[:, 2]) + .010 * (P[:, 2] < .95) * smooth(.2, .4, P[:, 2]), 1.18); under(k, "ClothBlack", "ClothBlack", puff=.004); k.cuirass("DarkSteel", "Gold", "vharn", off=.024); k.gorget("DarkSteel", .115, .098); k.helm_visor("DarkSteel", "Gold", .13, eyes="GlowGold")
    # The helmet is an anchor.
    k.m.tube([(0, -.150, 1.78), (0, -.10, 1.86), (0, -.03, 1.90), (0, .07, 1.86), (0, .125, 1.76)], [.014, .022, .026, .022, .012], "Gold", "head", n=10, wear=.7); k.m.tube([(0, -.03, 1.86), (0, -.02, 2.13)], [.024, .015], "Gold", "head", n=12); k.m.tube([(math.cos(a) * .050, -.02, 2.175 + math.sin(a) * .050) for a in np.linspace(0, 2 * PI, 28)], .013, "Gold", "head", n=10); k.m.tube([(-.10, -.02, 2.06), (.10, -.02, 2.06)], .013, "Gold", "head", n=10)
    for s in (-1, 1):
        t = np.linspace(0, 1, 24); P = np.stack([s * (.06 + .20 * np.sin(t * 1.9)), -.03 - .03 * t, 1.80 + .30 * t ** 1.8], -1); k.m.tube(P, .034 * (1 - t * .5), "Gold", "head", n=12, wear=.6); e = P[-1]; k.cone(e - [0, 0, .02], e + np.array([s * .035, 0, .17]), .034, "Gold", "head", 6); k.cone(e, e + np.array([-s * .12, 0, .04]), .026, "Gold", "head", 6)
    k.tassets("DarkSteel", layers=6); k.skirt("ClothRed", 1.0, .74, (-30, 30), .12, 4, .010, .044, ragged=.3, trim="Gold", nu=36); k.skirt("ClothBlack", 1.0, .80, (60, 300), .15, 13, .014, .028, ragged=.5, nu=80); k.skirt("ClothRed", 1.0, .62, (95, 265), .16, 9, .014, .045, ragged=.6, nu=70)
    for s in "lr":
        g = side(s); k.pauldron(s, "DarkSteel", "Gold", 1.75, 6, crest=.024); k.arm(s, "DarkSteel", "Gold"); k.leg(s, "DarkSteel", "Gold"); q = k.j[f"calf_{s}"] + [0, -.07, .02]; k.cone(q, q + [0, -.09, .08], .026, "Gold", f"calf_{s}")
        # A fluke rises from each shoulder.
        c = k.j[f"upperarm_{s}"] + [g * .06, .02, .11]; t = np.linspace(0, 1, 20); P = c + np.stack([g * (.02 + .22 * np.sin(t * 1.9)), .06 * t, .22 * t ** 1.5], -1); k.m.tube(P, .042 * (1 - .55 * t), "DarkSteel", f"clavicle_{s}", n=12, wear=.9); e = P[-1]; k.cone(e - [0, 0, .03], e + [g * .02, .02, .19], .046, "Gold", f"clavicle_{s}", 6); k.cone(e, e + [-g * .15, .0, .02], .034, "Gold", f"clavicle_{s}", 6)
        a, b = k.j[f"lowerarm_{s}"], k.j[f"hand_{s}"]; z = unit(b - a); x = unit(np.cross(z, [0, 1, 0])); y = np.cross(z, x); k.chain([a + z * .24 * u / 9 + (x * math.cos(u * 1.75) + y * math.sin(u * 1.75)) * .072 for u in np.linspace(0, 9, 28)], "Rust", f"lowerarm_{s}", .0065, .040)
    k.cape("ClothRed", 1.16, 1.0, 9, .5, collar=False, clasp="Gold", amp=.035); k.belt(buckle="Gold", pouches=0, off=.036, width=.07); k.anchor((0, -.245, .98), .16, "Gold", "pelvis", r=.010)
    k.chain([(-.19, .02, 1.48), (-.10, -.235, 1.36), (.04, -.250, 1.22), (.20, -.12, 1.05)], "Gold", "spine_03", .009, .056); k.chain([(-.19, .02, 1.46), (-.08, -.245, 1.28), (.07, -.250, 1.14), (.20, -.10, 1.00)], "Rust", "spine_03", .009, .056); k.chain([(.19, .02, 1.46), (.12, -.225, 1.34), (.03, -.255, 1.24), (-.05, -.245, 1.13)], "Rust", "spine_03", .008, .050)
    # Gold poured into the broken breastplate.
    H = (.0, -.30, 1.35)
    for E in (((-.05, -.3, 1.42), (-.11, -.3, 1.44)), ((.06, -.3, 1.40), (.13, -.3, 1.42)), ((.05, -.3, 1.28), (.12, -.3, 1.20)), ((-.04, -.3, 1.26), (-.07, -.3, 1.14))): k.seam([H, *E], glow="GlowGold", staple="Gold", r=.0075, lift=.042, step=5, n=18, wide=.016)
    p, n = k.on(H, .040); k.m.ellipsoid(p, (.036, .022, .048), "GlowGold", "spine_04", n=18); k.m.tube([p + [math.cos(a) * .046, -.004, math.sin(a) * .060] for a in np.linspace(0, 2 * PI, 30)], .010, "Gold", "spine_04")
    # What the sea left on him.
    rng = k.rng
    for i in range(34): a = rng.uniform(-.2, 2.6); r = rng.uniform(.10, .155); c = k.j["upperarm_l"] + [.02 + r * math.cos(a) * .9, rng.uniform(-.09, .08), .02 + r * math.sin(a) * .9]; d = unit(c - k.j["upperarm_l"]); x = unit(np.cross(d, [0, 1, .1])); h = rng.uniform(.6, 1.4); k.m.lathe([(.020 * h, -.01), (.015 * h, .016 * h), (.008 * h, .022 * h), (.005 * h, .010 * h)], "Bone" if i % 3 else "ClothTeal", "clavicle_l", 8, c, np.stack([x, np.cross(d, x), d]))
    k.strips([((.20 + .05 * i, -.05 + .05 * i, 1.42), (1, -.2 + .3 * i, 0)) for i in range(3)], "ClothGreen", .42, .045, "clavicle_l", .06)
    c = np.array([-.235, -.10, .80]); k.chain([(-.19, -.10, .96), (-.22, -.10, .90), c + [0, 0, .075]], "Gold", "pelvis", .005, .032); k.m.ellipsoid(c, (.040, .040, .055), "GlowGold", "pelvis", n=16); [k.m.tube([c + [math.cos(a) * .050, math.sin(a) * .050, z] for a in np.linspace(0, 2 * PI, 22)], .008, "Gold", "pelvis") for z in (-.065, .0, .065)]; [k.m.tube([c + [math.cos(a) * .050, math.sin(a) * .050, -.065], c + [math.cos(a) * .050, math.sin(a) * .050, .065]], .005, "Gold", "pelvis", n=6) for a in np.linspace(0, 2 * PI, 7)[:-1]]
def king(k, c, r, m, w, tilt=0., crown="Gold", spikes=7):
    """A small dead king: skull, sockets, jaw and crown."""
    c = np.array(c, float); R = np.array([[math.cos(tilt), 0, math.sin(tilt)], [0, 1, 0], [-math.sin(tilt), 0, math.cos(tilt)]]); P = lambda x, y, z: c + np.array([x, y, z]) * r @ R; k.m.ellipsoid(c, (r * .82, r, r * 1.05), m, w, n=20, frame=R); k.m.ellipsoid(P(0, -.30, -.78), (r * .52, r * .62, r * .42), m, w, n=14, frame=R)
    for s in (-1, 1): k.m.ellipsoid(P(s * .34, -.86, .02), (r * .25, r * .16, r * .25), "Black", w, n=10, frame=R); k.m.ellipsoid(P(s * .34, -.99, .02), (r * .11,) * 3, "GlowVoid", w, n=8); k.m.ellipsoid(P(s * .55, -.62, -.28), (r * .22, r * .30, r * .13), m, w, n=10, frame=R)
    k.m.ellipsoid(P(0, -1.0, -.28), (r * .09, r * .07, r * .14), "Black", w, n=8, frame=R); [k.m.box(P(-.30 + .12 * i, -.90 + .5 * abs(-.30 + .12 * i) ** 2, -.60), (r * .09, r * .10, r * .20), "Bone", w, frame=R, bevel=.4) for i in range(6)]
    k.m.tube([P(math.sin(a) * .84, -math.cos(a) * .96, .48) for a in np.linspace(0, 2 * PI, 24)], r * .10, crown, w, n=8, wear=.7); [k.cone(P(math.sin(a) * .84, -math.cos(a) * .96, .52), P(math.sin(a) * 1.05, -math.cos(a) * 1.15, 1.28 if i % 2 else 1.02), r * .13, crown, w, 6) for i, a in enumerate(np.linspace(0, 2 * PI, spikes + 1)[:-1])]
def sewn_arm(k, P, r, w, hand, fingers=1.):
    """An arm taken from another body. P: shoulder, elbow, wrist; hand: direction of the fingers."""
    P = [np.array(p, float) for p in P]; h = unit(hand); x = unit(np.cross(h, [0, 0, 1] if abs(h[2]) < .9 else [1, 0, 0])); palm = P[2] + h * .055
    k.m.fuse(lambda t: (t.tube([P[0], P[0] * .6 + P[1] * .4, P[1]], [r * 1.15, r * 1.05, r * .72], "x", "pelvis", n=14), t.tube([P[1], P[1] * .7 + P[2] * .3, P[2]], [r * .72, r * .85, r * .48], "x", "pelvis", n=14), [t.ellipsoid(p, (q,) * 3, "x", "pelvis", 12) for p, q in ((P[0], r * 1.15), (P[1], r * .75), (P[2], r * .50))], t.ellipsoid(palm, (.036, .036, .036), "x", "pelvis", 12)), "Flesh", w, .011, 3, (.006, .05))
    for i in range(4): a = palm + x * (i - 1.5) * .019 + h * .02; c = np.cross(x, h); k.m.tube([a, a + h * .045 * fingers, a + h * .070 * fingers + c * .025, a + h * .062 * fingers + c * .052], [.011, .010, .008, .004], "Flesh", w, n=8)
def Osric(k):
    """Seven kings in one crown. Two more arms carry what the hammer hand can not."""
    k.mold(lambda P: .020 * smooth(1.10, 1.30, P[:, 2]) * smooth(1.53, 1.42, P[:, 2]), 1.14); under(k, "Flesh", "ClothBlack", puff=.004, gloves="Flesh", neck="Flesh"); robe(k, "ClothPurple", "Gold", .88, .40, 15); k.skirt("ClothRed", 1.02, .70, (-34, 34), .13, 5, .012, .050, ragged=.4, trim="Gold", nu=40)
    k.torso(1.10, 1.43, (-92, 92), .030, "Gold", nu=60, nv=40, top=lambda d: -.12 * smooth(35, 80, abs(d)), shape=lambda A, T, Z: .010 * np.abs(np.sin(A * 7)) * np.sin(PI * T) + .008 * np.exp(-(A / .08) ** 2)); k.torso(1.04, 1.12, (-179, 180), .034, "Rust", nv=8, nu=60, w=["spine_01", "spine_02"])
    for a in (-.62, .62): k.seam([(math.sin(a) * .3, -.3, 1.42), (math.sin(a) * .2, -.3, 1.28), (math.sin(a) * .34, -.3, 1.12)], glow="GlowVoid", staple="Rust", r=.008, lift=.048, wide=.030, sr=.0045)
    k.seam([(-.16, -.3, 1.21), (0, -.3, 1.25), (.16, -.3, 1.20)], glow="GlowVoid", staple="Rust", r=.008, lift=.050, wide=.030, sr=.0045)
    # The face: half gold, half skull.
    k.shell(v=(.04, .97), r=(.098, .116, .138), mat="Flesh", thick=0); k.mask("Gold", "plain", "GlowVoid"); k.shell((2, 74), (.13, .82), (.110, .138, .152), "Bone", nu=40, nv=40, lip=.014, shape=lambda A, V: -.24 * np.exp(-((A - .36) / .15) ** 2 - ((V - .56) / .07) ** 2) + .06 * np.exp(-((A - .66) / .2) ** 2 - ((V - .46) / .05) ** 2) - .05 * (np.abs(np.sin(A * 14)) > .8) * np.exp(-((V - .30) / .05) ** 2)); k.m.ellipsoid((.044, -.128, 1.700), (.015, .010, .012), "GlowVoid", "head", n=12)
    k.crown("Gold", 13, .20, .126); k.crown("Rust", 9, .12, .112); k.crown("Silver", 7, .27, .098)
    for i in range(11): a = -1.25 + .25 * i; d = np.array([math.sin(a), 0, math.cos(a)]); o = np.array([0, .13, 1.62]); L = .42 + .12 * (i % 2 == 0); k.m.tube([o + d * .16, o + d * L * .7 + [0, .03, 0], o + d * L + [0, .04, 0]], [.014, .012, .002], "Gold", "spine_05", n=8, wear=.7)  # Sun of the throne.
    k.m.tube([(math.sin(a) * .30, .150, 1.62 + math.cos(a) * .30) for a in np.linspace(-1.45, 1.45, 40)], .014, "Gold", "spine_05", n=10); k.m.tube([(math.sin(a) * .37, .160, 1.62 + math.cos(a) * .37) for a in np.linspace(-1.35, 1.35, 40)], .006, "GlowVoid", "spine_05", n=8)
    for c, r, m, t, w, cr in (((.225, -.055, 1.565), .068, "Bone", -.35, "clavicle_l", "Gold"), ((-.230, -.04, 1.56), .072, "Bone", .35, "clavicle_r", "Rust"), ((.315, .03, 1.49), .056, "Flesh", -.8, "clavicle_l", "Silver"), ((-.310, .05, 1.48), .058, "Flesh", .8, "clavicle_r", "Gold"), ((.075, -.225, 1.435), .050, "Bone", -.25, "spine_05", "Rust"), ((-.085, -.222, 1.40), .046, "Flesh", .3, "spine_05", "Gold")): king(k, c, r, m, w, t, cr)
    fur(k, 1., "ClothWhite"); k.cape("ClothPurple", 1.18, 1.0, 9, .45, collar=False, clasp="Gold", amp=.035); k.belt(1.02, "Leather", "Gold", pouches=0, off=.045, width=.07)
    # The borrowed arms.
    sewn_arm(k, [(.12, .13, 1.42), (.44, .20, 1.60), (.50, -.06, 1.86)], .050, "spine_05", (.05, -.25, 1.)); sewn_arm(k, [(-.12, .13, 1.40), (-.46, .22, 1.52), (-.56, -.04, 1.74)], .050, "spine_05", (-.05, -.35, 1.))
    k.m.tube([(.505, -.075, 1.62), (.515, -.085, 2.16)], .012, "Gold", "spine_05", n=10); k.m.ellipsoid((.517, -.087, 2.22), (.045,) * 3, "GlowVoid", "spine_05", n=16); [k.m.tube([(.515, -.085, 2.14), (.515 + math.cos(a) * .062, -.086 + math.sin(a) * .062, 2.20), (.517 + math.cos(a) * .045, -.087 + math.sin(a) * .045, 2.29), (.518, -.088, 2.33)], [.010, .009, .007, .002], "Gold", "spine_05", n=7) for a in np.linspace(0, 2 * PI, 6)[:-1]]
    k.m.ellipsoid((-.575, -.075, 1.86), (.062,) * 3, "Gold", "spine_05", n=20, wear=.5); k.m.tube([(-.575 + math.cos(a) * .064, -.075 + math.sin(a) * .064, 1.86) for a in np.linspace(0, 2 * PI, 24)], .008, "GlowVoid", "spine_05", n=8); k.m.tube([(-.575, -.075, 1.92), (-.575, -.075, 2.02)], .008, "Gold", "spine_05", n=8); k.m.tube([(-.605, -.075, 1.985), (-.545, -.075, 1.985)], .008, "Gold", "spine_05", n=8)
    for s, q in ((1, .30), (-1, .32)): c = np.array([s * (.12 + .32 * q), .13 + .07 * q, 1.42 + .16 * q]); k.m.tube([c + [math.cos(a) * .02, math.cos(a) * .055, math.sin(a) * .060] for a in np.linspace(0, 2 * PI, 22)], .008, "GlowVoid", "spine_05", n=8)
    for s in "lr": k.arm(s, "Gold", "Rust", upper=False, hand=s == "r"); k.ring_seam(f"upperarm_{s}", f"lowerarm_{s}", .55, glow="GlowVoid", staple="Rust", r=.007, wide=.030, sr=.0045); k.boot(s, "Gold", plated=True)
    y = lambda x_, z_, l: k.on((x_, -.4, z_), l)[0]; k.chain([(-.17, -.17, 1.00), (-.06, -.30, .90), (.07, -.30, .88), (.18, -.17, 1.00)], "Gold", "pelvis", .008, .05); king(k, (.01, -.315, .855), .042, "Bone", "pelvis", .1, "Rust", 5)
# --- Villagers ---
def Passeuse(k):
    """Ferrywoman between the worlds: long ochre cloak and a lantern at the belt."""
    under(k, "ClothBrown", "ClothBlack", puff=.006); robe(k, "ClothBrown", None, .80, .15); sleeves(k, "ClothOchre", None, .03); k.hood("ClothOchre", .045); k.mask("Bone", "plain", "GlowGold"); k.cape("ClothOchre", 1.0, .95, 8, .25, collar=False, clasp="Brass"); k.belt(1.02, "Leather", "Brass", pouches=2, off=.036)
    k.strap([(-.12, -.04, 1.47), (0, -.135, 1.28), (.14, -.07, 1.05)], .04, "Leather", SP, .026); [k.boot(s, "Leather", cuff="ClothBrown") for s in "lr"]
    c = np.array([-.20, -.09, .84]); k.m.ellipsoid(c, (.032, .032, .045), "GlowGold", "pelvis", n=14); [k.m.tube([(c[0] + math.cos(a) * .04, c[1] + math.sin(a) * .04, c[2] + z) for a in np.linspace(0, 2 * PI, 20)], .006, "Brass", "pelvis") for z in (-.055, .055)]
    for a in np.linspace(0, 2 * PI, 5)[:-1]: o = np.array([math.cos(a) * .04, math.sin(a) * .04, 0]); k.m.tube([c + o - [0, 0, .055], c + o + [0, 0, .055], c + [0, 0, .09]], .004, "Brass", "pelvis", n=6)
def Forgeron(k):
    """Smith: heavy apron, bare arms, welding goggles."""
    under(k, "Flesh", "ClothBrown", puff=.010, gloves="LeatherDark", neck="Flesh"); k.torso(1.0, 1.40, (-105, 105), .020, "LeatherDark", top=lambda d: -.11 * smooth(30, 80, abs(d)))
    k.skirt("LeatherDark", 1.01, .55, (-75, 75), .05, 4, .004, .032, nu=50, stiff=.3, wear=.6); k.shell(v=(.40, .995), r=(.098, .118, .140), mat="ClothRed"); k.shell((-75, 75), (.02, .34), (.104, .126, .145), "ClothBrown", nu=30, nv=12, shape=lambda A, V: .07 * np.exp(-(A / .5) ** 2) + .010 * np.sin(A * 22))
    for s in (-1, 1): k.m.tube([(s * .040 + math.cos(a) * .028, -.142, 1.700 + math.sin(a) * .026) for a in np.linspace(0, 2 * PI, 24)], .007, "Copper", "head"); k.m.ellipsoid((s * .040, -.136, 1.700), (.026, .008, .024), "GlowEmber", "head", n=14)
    for s in "lr": k.arm(s, "Leather", None, upper=False, elbow=False, hand=False); k.boot(s, "LeatherDark", cuff="Leather")
    k.belt(.99, "Leather", "Copper", off=.042, width=.07, pouches=3)
def Paysan(k):
    """Farmhand of the moor: straw hat and patched clothes."""
    under(k, "ClothGrey", "ClothBrown", puff=.010); k.torso(1.03, 1.42, (28, 332), .016, "ClothGreen", nu=60, top=lambda d: -.06 * abs(math.sin(D2(d))) ** 2, lip=.003); k.skirt("ClothGreen", 1.03, .84, (26, 334), .09, 9, .010, .022, ragged=.3, nu=70); k.hat("ClothOchre", "ClothRag"); k.void_face(None, "Flesh")
    k.shell((-85, 85), (.06, .50), (.100, .122, .142), "ClothRed", nu=36, nv=16, shape=lambda A, V: .05 * np.exp(-(A / .25) ** 2) + .010 * np.sin(V * 40 + A * 3)); [k.m.ellipsoid((s * .036, -.128, 1.700), (.010, .005, .007), "GlowGold", "head", n=10) for s in (-1, 1)]
    k.belt(pouches=3, buckle="Bone"); k.strap([(.13, -.03, 1.46), (0, -.13, 1.27), (-.14, -.06, 1.05)], .035, "Leather", SP, .022)
    for s in "lr": k.boot(s, "Leather", cuff="ClothRag"); k.arm(s, "ClothRag", None, upper=False, elbow=False, hand=False)
def Tavernier(k):
    """Innkeeper: round belly, white apron, rolled sleeves and a big moustache."""
    belly = lambda A, T, Z: .085 * np.exp(-(A / 1.0) ** 2) * np.sin(np.clip(T, 0, 1) * PI) ** .8
    k.room = 1.35; under(k, "ClothWhite", "ClothBrown", puff=.012, gloves="Flesh", neck="Flesh", fore="Flesh"); k.torso(.98, 1.38, (-179, 180), .022, "ClothWhite", nu=60, shape=belly, lip=.002)
    k.torso(1.0, 1.42, (38, 322), .034, "ClothGreen", nu=60, top=lambda d: -.05 * abs(math.sin(D2(d))) ** 2, lip=.003, shape=lambda A, T, Z: .045 * np.exp(-((np.abs(A) - .75) / .6) ** 2) * np.sin(np.clip(T, 0, 1) * PI))
    k.skirt("ClothWhite", 1.03, .50, (-72, 72), .03, 6, .010, .050, ragged=.12, nu=60); k.belt(1.03, "Leather", "Brass", off=.062, width=.05, pouches=1)
    k.shell(v=(.03, .995), r=(.094, .110, .132), mat="Flesh", shape=lambda A, V: .16 * np.exp(-(A / .13) ** 2 - ((V - .46) / .07) ** 2) + .03 * np.exp(-((np.abs(A) - .62) / .3) ** 2 - ((V - .40) / .1) ** 2) - .06 * np.exp(-((np.abs(A) - .36) / .14) ** 2 - ((V - .57) / .05) ** 2)); k.shell((95, 265), (.30, .86), (.099, .117, .138), "ClothBrown", nu=36, nv=16, shape=lambda A, V: .02 * np.sin(A * 26))
    for s in (-1, 1):
        k.m.ellipsoid((s * .036, -.106, 1.702), (.011, .006, .008), "GlowGold", "head", n=10); k.m.tube([(s * .018, -.106, 1.716), (s * .038, -.116, 1.726), (s * .062, -.098, 1.714)], [.006, .009, .003], "ClothBrown", "head", n=7)
        k.m.tube([(0, -.128, 1.650), (s * .035, -.136, 1.642), (s * .072, -.112, 1.628), (s * .098, -.090, 1.652)], [.014, .017, .012, .002], "ClothBrown", "head", n=9)
    k.shell((-80, 80), (.02, .20), (.100, .122, .140), "ClothBrown", nu=30, nv=10, shape=lambda A, V: .10 * np.exp(-(A / .5) ** 2) + .015 * np.sin(A * 24))
    k.m.tube([(math.sin(a) * .112, .012 - math.cos(a) * .118, 1.512 - .034 * math.cos(a)) for a in np.linspace(0, 2 * PI, 30)], .026, "ClothRed", "neck_01", n=10); k.m.ellipsoid((.02, -.135, 1.440), (.034, .022, .050), "ClothRed", "spine_05", n=12)
    k.shell(v=(.70, .998), r=(.108, .126, .150), mat="ClothBrown", nu=50, nv=14, shape=lambda A, V: .16 * np.sin(np.clip((V - .70) / .3, 0, 1) * PI) + .02 * np.sin(A * 8)); k.shell(v=(.68, .74), r=(.110, .128, .150), mat="Leather", nu=50, nv=6)
    for s in "lr": k.boot(s, "Leather", cuff="ClothRag")
def Fossoyeuse(k):
    """Gravedigger: black robe, beak mask, and the bells of the dead."""
    under(k, "ClothBlack", "ClothBlack"); robe(k, "ClothBlack", "Silver", .90, .18); sleeves(k, "ClothBlack", "Silver", .05); k.hood("ClothPurple", .05, peak=.03); k.mask("Bone", "beak", "GlowVoid"); k.cape("ClothPurple", 1.0, .9, 9, .35, collar=False, clasp="Silver"); k.belt(1.0, "LeatherDark", "Silver", pouches=1, off=.036)
    k.chain([(-.14, -.13, .98), (-.05, -.21, .90), (.05, -.21, .90), (.14, -.13, .98)], "Silver"); [k.boot(s, "LeatherDark") for s in "lr"]
    for i in range(5): x = -.10 + .05 * i; c = np.array([x, -.20 + abs(x) * .4, .87 + abs(x) * .5]); k.m.ellipsoid(c, (.014, .014, .018), "Silver", "pelvis", n=10); k.m.tube([c + [0, 0, .016], c + [0, 0, .045]], .003, "Silver", "pelvis", n=5)
def Veilleur(k):
    """Keeper of the beacons: an old soldier in a grey cloak."""
    under(k, "ClothGrey", "ClothGrey", puff=.007); k.cuirass("Rust", "Brass", "plain"); k.gorget("DarkSteel"); k.hood("ClothGrey", .05); k.void_face(None, "Flesh"); k.shell((-85, 85), (.02, .42), (.106, .130, .150), "ClothWhite", nu=36, nv=16, shape=lambda A, V: .09 * np.exp(-(A / .5) ** 2) + .014 * np.sin(A * 26)); [k.m.ellipsoid((s * .036, -.128, 1.705), (.010, .005, .007), "GlowEmber", "head", n=10) for s in (-1, 1)]
    k.skirt("ClothGrey", 1.0, .52, (-180, 180), .10, 13, .011, .022, ragged=.3); k.cape("ClothGrey", 1.08, 1.0, 8, .35, collar=False, clasp="Brass"); k.belt(pouches=2, buckle="Brass"); k.pauldron("l", "DarkSteel", "Brass", 1.1, 4)
    for s in "lr": k.boot(s, "Leather", cuff="LeatherDark"); k.arm(s, "Leather", None, upper=False, elbow=False)
def Pantin(k):
    """Training dummy: straw stuffed into sackcloth on a post."""
    under(k, "ClothOchre", "ClothOchre", puff=.022, gloves="ClothOchre", neck="ClothRag"); k.shell(v=(.02, .995), r=(.112, .125, .150), mat="ClothRag", shape=lambda A, V: .02 * np.sin(A * 9 + V * 8)); k.torso(1.02, 1.42, (-179, 180), .030, "ClothRag", nu=60, shape=lambda A, T, Z: .008 * np.sin(A * 7 + T * 9)); k.belt(1.0, "Leather", "Rust", off=.05, pouches=0)
    for s in (-1, 1):
        for q in (-1, 1): c = np.array([s * .042, -.150, 1.70]); k.m.tube([c + [-.018, 0, -.018 * q], c + [.018, 0, .018 * q]], .004, "Black", "head", n=6)
    k.m.tube([(-.05, -.148, 1.62), (-.02, -.158, 1.61), (.02, -.158, 1.615), (.05, -.148, 1.62)], .004, "Black", "head", n=6); [k.m.tube([(math.cos(a) * r, -.185, 1.27 + math.sin(a) * r) for a in np.linspace(0, 2 * PI, 30)], .006, "ClothRed", "spine_03", n=6) for r in (.10, .055)]; k.m.ellipsoid((0, -.180, 1.27), (.022, .012, .022), "ClothRed", "spine_03", n=12)
    k.m.tube([(0, .19, .02), (0, .19, 1.0), (0, .19, 1.62)], .045, "Wood", "pelvis", n=10)
    for s, w in ((1, "hand_l"), (-1, "hand_r")):
        h = np.mean([v for v in [np.array(k.b.bvh.find_nearest(Vector((s * .55, y, .95)))[0]) for y in (-.1, .1)]], axis=0)
        for i in range(16): a = 2 * PI * i / 16; d = unit(np.array([s * .55, math.cos(a) * .35, -.75 + math.sin(a) * .35])); k.m.tube([h, h + d * .07, h + d * (.12 + .04 * k.rng.random())], [.007, .006, .001], "ClothOchre", w, n=4)
RECIPES = {n: f for n, f in globals().items() if n in "Chevalier Guerrier Voleur Pisteur Sorcier Clerc Gunslinger TisseFaille ForgeAme Moissonneur Chronarque Husk Soldat Arbaletrier Brute Veteran Aldric Vharn Osric Passeuse Forgeron Paysan Tavernier Fossoyeuse Veilleur Pantin".split()}
COL = dict(ClothBlue=(.03, .07, .22, 0, .9), ClothRed=(.28, .02, .02, 0, .9), ClothGreen=(.05, .09, .035, 0, .9), ClothGrey=(.1, .1, .11, 0, .9), ClothWhite=(.6, .55, .45, 0, .9), ClothBlack=(.02, .02, .024, 0, .9), ClothPurple=(.09, .03, .17, 0, .9), ClothBrown=(.12, .07, .04, 0, .9), ClothTeal=(.02, .13, .15, 0, .9), ClothRag=(.15, .12, .09, 0, .9), ClothOchre=(.3, .15, .03, 0, .9), LeatherDark=(.035, .027, .023, 0, .6),
    GlowEmber=(1, .3, .05), GlowArc=(.2, .5, 1), GlowVoid=(.5, .13, 1), GlowGold=(1, .6, .2), GlowBlood=(1, .04, .03), GlowTime=(.2, 1, .75), Meat=(.16, .045, .045, 0, .45))
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; view = "--view" in a; names = [x for x in a if not x.startswith("--")] or list(RECIPES)
    for n in names:
        t = time.time(); clear(); b = Body(quinn=False); k = Kit(b, sum(map(ord, n))); RECIPES[n](k); t1 = time.time(); k.m.cull(); k.m.occlude(10); ob = k.m.build("SK_" + n); k.m.skin(ob, b.arm)
        export_skeletal(ob, b.arm, f"{ROOT}/ArtSource/Export/SK_{n}.fbx"); print(f"@@ {n} tris {ob['tris']} slots {len(k.m.mats)} {t1 - t:.0f}+{time.time() - t1:.0f}s", flush=True)
        if view: preview([ob], f"{ROOT}/Saved/char_{n}.png", colors=COL, **(dict(center=(0, 0, 1.22), span=2.75) if n in "Brute Veteran Aldric Vharn Osric" else {}))
