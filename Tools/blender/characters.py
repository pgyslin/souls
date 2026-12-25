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
def Husk(k):
    under(k, "Flesh", "ClothRag", puff=0, gloves="Flesh", neck="Flesh"); k.skirt("ClothRag", 1.0, .52, (-180, 180), .05, 12, .010, .012, ragged=.6); k.torso(1.02, 1.40, (-60, 120), .010, "ClothRag", top=lambda d: -.12 * smooth(20, 100, abs(d)), shape=lambda A, T, Z: .004 * np.sin(A * 9 + T * 7)); k.mask("Rust", "plain", "GlowEmber"); k.shell(v=(.05, .96), r=(.092, .110, .132), mat="Flesh", thick=0); seams_husk(k)
    k.pauldron("r", "Rust", None, 1.0, 3); k.arm("l", "Rust", None, upper=False, hand=False); k.belt(pouches=0, buckle="Rust"); k.strap([(-.13, -.02, 1.46), (0, -.13, 1.26), (.14, -.06, 1.05)], .035, "LeatherDark", SP, .013); [k.boot(s, "Leather") for s in "lr"]
def seams_husk(k):
    for a, c in (((.10, -.10, 1.42), (-.06, -.13, 1.12)), ((-.10, .08, 1.40), (.08, .10, 1.10))):
        P = []
        for t in np.linspace(0, 1, 26): h = k.b.bvh.find_nearest(Vector(np.array(a) * (1 - t) + np.array(c) * t)); P.append(np.array(h[0]) + np.array(h[1]) * .002)
        k.m.tube(P, .003, "GlowEmber", SP, n=5); [k.m.tube([P[i] + np.array([-.018, 0, .008]), P[i] + (P[i] - np.array([0, 0, P[i][2]])) * .05, P[i] + np.array([.018, 0, -.004])], .0022, "Black", SP, n=5) for i in range(1, 26, 2)]
def Soldat(k):
    under(k, "ClothGrey", "ClothGrey", puff=.008); k.cuirass("Rust", None, "plain"); k.gorget("DarkSteel"); k.helm_visor("DarkSteel", "Brass", .055, eyes="GlowEmber"); k.skirt("ClothRed", 1.0, .50, (-180, 180), .06, 13, .010, .02, ragged=.35); k.tassets("DarkSteel", layers=3)
    for s in "lr": k.pauldron(s, "DarkSteel", None, 1.0, 3); k.arm(s, "DarkSteel", None, upper=False); k.leg(s, "DarkSteel", None, thigh=False)
    k.belt(pouches=1)
def Brute(k):
    under(k, "Flesh", "ClothBrown", puff=.012, gloves="LeatherDark", neck="Flesh"); k.torso(1.0, 1.40, (-180, 180), .035, "Leather", nu=60, top=lambda d: -.10 * abs(math.sin(D2(d))), bulge=0) if False else k.torso(1.0, 1.36, (-179, 180), .035, "Leather", nu=60)
    k.shell(v=(.05, .995), r=(.115, .135, .155), mat="Rust", shape=lambda A, V: .03 * (np.abs(np.sin(V * 20)) > .96)); k.shell((-40, 40), (.50, .60), (.119, .142, .158), "Black", nu=20, nv=5, thick=0); [k.m.ellipsoid((s * .038, -.155, 1.695), (.012, .006, .007), "GlowEmber", "head", n=8) for s in (-1, 1)]
    k.pauldron("r", "Rust", None, 1.55, 5, spike=True); k.pauldron("l", "Plate" if False else "DarkSteel", None, 1.2, 3); k.gorget("Rust", .09, .10); k.skirt("LeatherDark", .99, .48, (-180, 180), .07, 9, .006, .035, ragged=.2, wear=.4)
    for i in range(2): k.chain([(-.17, -.02, 1.40), (-.05, -.20, 1.30 - .08 * i), (.08, -.19, 1.18 - .06 * i), (.19, -.02, 1.08)], "Rust", "spine_03", .006, .04)
    k.belt(.98, "Leather", "Rust", off=.045, width=.08, pouches=2); [k.m.tube([(s * .10, .16, 1.10), (s * .16, .24, 1.25), (s * .14, .20, 1.42), (s * .08, .10, 1.50)], .022, "Rust", ["spine_03", "spine_05"], n=12) for s in (-1, 1)]; k.m.box((0, .22, 1.26), (.22, .13, .28), "Rust", "spine_04", bevel=.25); k.m.box((0, .29, 1.28), (.10, .02, .10), "GlowEmber", "spine_04", bevel=.3)
    for s in "lr": k.arm(s, "Rust", None, upper=False, elbow=s == "r"); k.leg(s, "Rust", None, thigh=False, foot=False); k.boot(s, "LeatherDark", cuff="Leather")
def Vharn(k):
    under(k, "ClothBlack", "ClothBlack", puff=.004); k.cuirass("DarkSteel", "Gold", "vharn", off=.024); k.gorget("DarkSteel", .10, .095); k.helm_visor("DarkSteel", "Gold", .085, eyes="GlowGold"); k.crown_anchor = None
    for s in (-1, 1): t = np.linspace(0, 1, 20); P = np.stack([s * (.07 + .17 * np.sin(t * 2.2)), -.02 + .0 * t, 1.79 + .20 * t - .10 * t ** 3], -1); k.m.tube(P, .016 * (1 - t * .5), "Gold", "head", n=10); e = P[-1]; k.cone(e, e + np.array([s * .035, 0, .09]), .018, "Gold", "head"); k.cone(e, e + np.array([-s * .055, 0, .02]), .014, "Gold", "head")
    k.m.tube([(0, -.03, 1.80), (0, -.02, 1.98)], [.014, .010], "Gold", "head"); k.m.tube([(math.cos(a) * .03, -.02, 2.01 + math.sin(a) * .03) for a in np.linspace(0, 2 * PI, 24)], .008, "Gold", "head")
    k.tassets("DarkSteel", layers=5); k.skirt("ClothRed", 1.0, .68, (-30, 30), .10, 4, .010, .040, ragged=.25, trim="Gold", nu=36); k.skirt("ClothBlack", 1.0, .74, (60, 300), .12, 13, .014, .026, ragged=.35, nu=80)
    for s in "lr":
        k.pauldron(s, "DarkSteel", "Gold", 1.42, 5, crest=.018); k.arm(s, "DarkSteel", "Gold"); k.leg(s, "DarkSteel", "Gold")
    k.cape("ClothRed", 1.12, .95, 7, .35, collar=False, clasp="Gold", amp=.03); k.belt(buckle="Gold", pouches=0, off=.03, width=.06)
    k.chain([(-.17, .02, 1.46), (-.09, -.20, 1.33), (.03, -.22, 1.20), (.17, -.10, 1.05)], "Gold", "spine_03", .007, .045); k.chain([(-.17, .02, 1.44), (-.07, -.21, 1.26), (.06, -.215, 1.13), (.17, -.08, 1.01)], "Rust", "spine_03", .007, .045)
    k.m.ellipsoid((0, -.185, 1.34), (.026, .016, .036), "GlowGold", "spine_04", n=16)
    P = np.stack([(math.cos(a) * .036, -.185, 1.34 + math.sin(a) * .047) for a in np.linspace(0, 2 * PI, 30)]); k.m.tube(P, .007, "Gold", "spine_04")
def Osric(k):
    under(k, "Flesh", "ClothBlack", puff=.004, gloves="Flesh", neck="Flesh"); robe(k, "ClothPurple", "Gold", .84, .35, 15); k.torso(1.12, 1.42, (-92, 92), .026, "Gold", top=lambda d: -.12 * smooth(35, 80, abs(d)), shape=lambda A, T, Z: .006 * np.abs(np.sin(A * 7)) * np.sin(PI * T)); seams_osric(k)
    k.mask("Gold", "plain", "GlowVoid"); k.shell(v=(.05, .97), r=(.095, .114, .136), mat="Flesh", thick=0); k.crown("Gold", 11, .13, .122); k.crown("Rust", 7, .07, .108)
    for i, (x, y, z, r, m) in enumerate(((.20, -.02, 1.56, .052, "Bone"), (-.21, .0, 1.55, .055, "Bone"), (.13, .12, 1.56, .046, "Flesh"), (-.12, .13, 1.55, .048, "Bone"))):
        c = np.array([x, y, z]); k.m.ellipsoid(c, (r * .82, r, r * 1.12), m, "clavicle_l" if x > 0 else "clavicle_r", n=16); [k.m.ellipsoid(c + [s * r * .36, -r * .86, r * .1], (r * .22, r * .16, r * .22), "GlowVoid", "clavicle_l" if x > 0 else "clavicle_r", n=8) for s in (-1, 1)]
        [k.cone(c + [math.cos(a) * r * .7, math.sin(a) * r * .8, r * .8], c + [math.cos(a) * r * .85, math.sin(a) * r * .95, r * 1.7], .008, "Gold", "clavicle_l" if x > 0 else "clavicle_r", 6) for a in np.linspace(0, 2 * PI, 7)[:-1]]
    fur(k, 1., "ClothWhite"); k.cape("ClothPurple", 1.15, 1.0, 9, .3, collar=False, clasp="Gold", amp=.03); k.belt(1.02, "Leather", "Gold", pouches=0, off=.040, width=.06)
    for s in "lr": k.arm(s, "Gold", None, upper=False, hand=s == "r"); k.boot(s, "Gold", plated=True)
def seams_osric(k): 
    for z in (1.08, 1.20, 1.31): P = [(math.sin(a) * .165, -.02 - math.cos(a) * .160, z + .02 * math.sin(a * 5)) for a in np.linspace(-1.5, 1.5, 40)]; k.m.tube([np.array(p) for p in P], .0045, "GlowVoid", SP, n=6)
RECIPES = {n: f for n, f in globals().items() if n in "Chevalier Guerrier Voleur Pisteur Sorcier Clerc Gunslinger TisseFaille ForgeAme Moissonneur Chronarque Husk Soldat Brute Vharn Osric".split()}
COL = dict(ClothBlue=(.03, .07, .22, 0, .9), ClothRed=(.28, .02, .02, 0, .9), ClothGreen=(.05, .09, .035, 0, .9), ClothGrey=(.1, .1, .11, 0, .9), ClothWhite=(.6, .55, .45, 0, .9), ClothBlack=(.02, .02, .024, 0, .9), ClothPurple=(.09, .03, .17, 0, .9), ClothBrown=(.12, .07, .04, 0, .9), ClothTeal=(.02, .13, .15, 0, .9), ClothRag=(.15, .12, .09, 0, .9), ClothOchre=(.3, .15, .03, 0, .9), LeatherDark=(.035, .027, .023, 0, .6),
    GlowEmber=(1, .3, .05), GlowArc=(.2, .5, 1), GlowVoid=(.5, .13, 1), GlowGold=(1, .6, .2), GlowBlood=(1, .04, .03), GlowTime=(.2, 1, .75))
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; view = "--view" in a; names = [x for x in a if not x.startswith("--")] or list(RECIPES)
    for n in names:
        t = time.time(); clear(); b = Body(quinn=False); k = Kit(b, sum(map(ord, n))); RECIPES[n](k); t1 = time.time(); k.m.cull(); k.m.occlude(10); ob = k.m.build("SK_" + n); k.m.skin(ob, b.arm)
        export_skeletal(ob, b.arm, f"{ROOT}/ArtSource/Export/SK_{n}.fbx"); print(f"@@ {n} tris {ob['tris']} slots {len(k.m.mats)} {t1 - t:.0f}+{time.time() - t1:.0f}s", flush=True)
        if view: preview([ob], f"{ROOT}/Saved/char_{n}.png", colors=COL)
