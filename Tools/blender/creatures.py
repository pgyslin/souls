"""Creatures with their own skeletons and animations: Drone, Matriarche (cable spider) and Ouroth.
Usage: creatures.py [--view] [name ...]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
from mathutils import Matrix, Euler
A3 = lambda *x: np.array(x, float)
S = math.sin; C = math.cos
EXP = f"{ROOT}/ArtSource/Export/"

class Creature(Model):
    def __init__(s, bones):
        super().__init__(None, list(bones)); s.bones = bones; s.names = list(bones)
    def near(s, only=None, power=5): return lambda v: bone_weights(s.bones, s.names, v, power, only)
    def t(s, P, r, mat, w, n=10, **k): s.tube(P, r, mat, w if isinstance(w, str) else s.near(w), n=n, **k)
    def e(s, c, r, mat, w, n=16, **k): s.ellipsoid(c, r, mat, w if isinstance(w, str) else s.near(w), n=n, **k)
    def ring(s, c, r, w_, mat, w, axis="y", n=48, tilt=0., sq=1.):
        a = np.linspace(0, 2 * PI, n); x, y = np.cos(a) * r, np.sin(a) * r * sq
        P = np.stack({"y": (x, y * S(tilt), y * C(tilt)), "z": (x, y * C(tilt), y * S(tilt)), "x": (x * S(tilt), x * C(tilt), y)}[axis], -1); s.t(P + np.asarray(c), w_, mat, w, 10)

class Rig:
    """Poses are world-space deltas from the rest pose, one matrix per bone."""
    def __init__(s, arm, bones):
        s.arm, s.bones = arm, bones; s.rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}; s.h = {n: Vector(b[1]) for n, b in bones.items()}; s.tl = {n: Vector(b[2]) for n, b in bones.items()}
        for p in arm.pose.bones: p.rotation_mode = "QUATERNION"
    def local(s, n, rot=(0, 0, 0), loc=(0, 0, 0)):
        return Matrix.Translation(s.h[n] + Vector(loc)) @ Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4() @ Matrix.Translation(-s.h[n])
    def solve(s, pose, ik=None):
        """pose: bone -> (rotation in degrees about the world axes, offset). ik(world) may return absolute deltas."""
        D = {}; ab = {}
        for n, (p, h, t) in s.bones.items():
            P = D[p] if p else Matrix.Identity(4)
            if n in ab: D[n] = ab[n]
            else: D[n] = P @ s.local(n, *pose[n]) if n in pose else P.copy()
            if ik: ab.update(ik(n, D) or {})
        return D
    def key(s, D, f):
        for n, (p, h, t) in s.bones.items():
            P = D[p] if p else Matrix.Identity(4); R = s.rest[n]; pb = s.arm.pose.bones[n]; B = R.inverted() @ P.inverted() @ D[n] @ R
            pb.location = B.to_translation(); q = B.to_quaternion()
            if f > 0 and q.dot(s.last[n]) < 0: q.negate()
            s.last[n] = q; pb.rotation_quaternion = q; pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)
    def bake(s, name, dur, fn, fps=30):
        s.last = {n: Vector((0, 0, 0, 0)) for n in s.bones}
        from mathutils import Quaternion
        s.last = {n: Quaternion() for n in s.bones}; s.arm.animation_data_clear(); N = int(round(dur * fps)); sc = bpy.context.scene; sc.render.fps = fps; sc.frame_start, sc.frame_end = 0, N
        for f in range(N + 1): s.key(fn(f / N), f)
        bpy.ops.object.select_all(action="DESELECT"); s.arm.select_set(True); bpy.context.view_layer.objects.active = s.arm
        bpy.ops.export_scene.fbx(filepath=f"{EXP}{name}.fbx", use_selection=True, object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0, bake_anim_step=1, axis_forward="-Y", axis_up="Z", use_armature_deform_only=False, primary_bone_axis="Y", secondary_bone_axis="X")
    def swing(s, n, a, b, twist=0.):
        """World delta that puts bone n from point a towards point b."""
        d0 = (s.tl[n] - s.h[n]).normalized(); d1 = (Vector(b) - Vector(a)).normalized(); return Matrix.Translation(Vector(a)) @ d0.rotation_difference(d1).to_matrix().to_4x4() @ Matrix.Translation(-s.h[n])
def bend(a, b, l1, l2, up):
    """Middle joint of a two-bone chain from a to b."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); L2 = min(L, (l1 + l2) * .999); u = d / max(L, 1e-6); x = (l1 * l1 - l2 * l2 + L2 * L2) / (2 * L2); h = math.sqrt(max(l1 * l1 - x * x, 0)); n = np.array(up, float); n -= u * n.dot(u); return a + u * x + unit(n) * h, a + u * L2
def env(t, *keys):
    """Smooth interpolation through (time, value) keys."""
    T = [k[0] for k in keys]; V = np.array([k[1] for k in keys], float)
    if t <= T[0]: return V[0]
    for i in range(len(T) - 1):
        if t <= T[i + 1]: u = (t - T[i]) / (T[i + 1] - T[i]); u = u * u * (3 - 2 * u); return V[i] + (V[i + 1] - V[i]) * u
    return V[-1]
W2 = 2 * PI

# ---------------------------------------------------------------- Drone
def Drone():
    z = 1.25; B = {"root": (None, (0, 0, 0), (0, 0, .2)), "body": ("root", (0, 0, z), (0, 0, z + .2)), "eye": ("body", (0, -.05, z), (0, -.35, z)), "ring": ("body", (0, 0, z), (0, .2, z))}
    ends = []
    for i in range(5):
        a = W2 * i / 5 + .3; x, y = S(a) * .15, C(a) * .15; p = "body"; q = A3(x, y, z - .24)
        for k in range(3): r = q + A3(x * .25, y * .25, -.22); B[f"t{i}{k}"] = (p, tuple(q), tuple(r)); p = f"t{i}{k}"; q = r
    m = Creature(B); m.e((0, 0, z), (.27, .27, .26), "Plate", "body", 28, wear=.5); m.e((0, .02, z + .05), (.285, .285, .25), "Brass", "body", 28, v1=.42, wear=.7)
    for i in range(10): a = W2 * i / 10; m.t([(S(q) * C(a) * .278, S(q) * S(a) * .278, z + C(q) * .27) for q in np.linspace(.5, 2.7, 14)], .009, "DarkSteel", "body", 8, wear=.8)
    m.lathe([(.05, 0), (.19, 0), (.205, .05), (.19, .12), (.165, .13), (.155, .06), (.02, .05)], "DarkSteel", "eye", 32, (0, -.21, z), np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]), wear=.7); m.e((0, -.235, z), (.15, .07, .15), "GlowArc", "eye", 24); m.ring((0, -.31, z), .075, .008, "Black", "eye"); m.ring((0, -.335, z), .175, .012, "Brass", "eye")
    for r, k in ((.42, .016), (.47, .010)): m.ring((0, 0, z), r, k, "Copper" if r < .45 else "Brass", "ring", "y", 64)
    for i in range(12): a = W2 * i / 12; m.box((C(a) * .445, 0, z + S(a) * .445), (.05, .05, .05), "GlowArc" if i % 3 == 0 else "DarkSteel", "ring", bevel=.3)
    m.t([(-.28, 0, z), (-.43, 0, z)], .02, "DarkSteel", "body"); m.t([(.28, 0, z), (.43, 0, z)], .02, "DarkSteel", "body"); m.lathe([(.10, 0), (.13, .02), (.13, .10), (.09, .13), (.07, .20), (.0, .21)], "RustPlate", "body", 24, (0, 0, z + .20)); m.t([(0, 0, z + .38), (.02, 0, z + .60)], [.008, .003], "Brass", "body"); m.e((.02, 0, z + .61), (.016,) * 3, "GlowArc", "body", 10)
    for i in range(5):
        P = [np.array(B[f"t{i}0"][1])] + [np.array(B[f"t{i}{k}"][2]) for k in range(3)]; Q = CubicSpline(np.arange(4), P)(np.linspace(0, 3, 24)); m.t(Q, .024 * (1 - np.linspace(0, .6, 24)) * (1 + .15 * np.sin(np.arange(24) * 2.4)), "Cable", [f"t{i}{k}" for k in range(3)], 10); d = unit(P[3] - P[2]); m.t([P[3] - d * .02, P[3] + d * .03, P[3] + d * .16], [.018, .016, .001], "Steel", f"t{i}2", 8, wear=.8)
    def rig(R):
        def pose(eye=(0, 0, 0), body=(0, 0, 0), loc=(0, 0, 0), ring=0., sway=6., ph=0., sweep=0.):
            p = {"body": (body, loc), "eye": (eye, (0, 0, 0)), "ring": ((0, ring, 0), (0, 0, 0))}
            for i in range(5):
                for k in range(3): p[f"t{i}{k}"] = ((sweep + sway * S(ph - k * .9 + i * 1.3), sway * C(ph - k * .9 + i), 0), (0, 0, 0))
            return R.solve(p)
        R.bake("A_Drone_Idle", 3, lambda t: pose((4 * S(W2 * t), 0, 14 * S(W2 * t)), (3 * S(W2 * t), 3 * C(W2 * t), 0), (0, 0, .06 * S(W2 * t)), 30 * t * 1, 6, W2 * t)); R.bake("A_Drone_Walk", 1.4, lambda t: pose((-10, 0, 0), (14, 3 * S(W2 * t), 0), (0, 0, .04 * S(W2 * t)), 90 * t, 7, W2 * t, -16))
        R.bake("A_Drone_Attack", 1.2, lambda t: pose((0, 0, 0), (env(t, (0, 0), (.38, -16), (.47, 12), (1, 0)), 0, 0), (0, env(t, (0, 0), (.38, .12), (.46, .35), (1, 0)), 0), env(t, (0, 0), (.44, 360), (1, 390)), 5, W2 * t, env(t, (0, 0), (.4, 34), (.5, -30), (1, 0))))
        R.bake("A_Drone_Stagger", .9, lambda t: pose((0, 30 * S(9 * t) * (1 - t), 0), (env(t, (0, 0), (.2, -35), (1, 0)), 25 * S(12 * t) * (1 - t), 0), (0, env(t, (0, 0), (.25, .3), (1, 0)), 0), 60 * t, 24 * (1 - t) + 5, 14 * t))
        R.bake("A_Drone_Death", 1.6, lambda t: pose((25 * t, 0, 0), (env(t, (0, 0), (.3, -20), (1, 65)), env(t, (0, 0), (1, 40)), 0), (0, 0, env(t, (0, 0), (.2, .12), (.55, -.92), (.68, -.84), (.8, -.97), (1, -.97))), env(t, (0, 0), (1, 240)), 14, 6 * t, env(t, (0, 0), (.5, 10), (1, 62))))
    return m, rig, (0, 0, 1.0), 2.4

# ---------------------------------------------------------------- Matriarche des Câbles
LEGS = [(s, a) for a in (35, 75, 112, 150) for s in (1, -1)]
def Matriarche():
    H = 1.95; B = {"root": (None, (0, 0, 0), (0, 0, .5)), "body": ("root", (0, .1, H), (0, .1, H + .5)), "abdomen": ("body", (0, .75, H + .05), (0, 2.1, H + .55)), "torso": ("body", (0, -.55, H + .15), (0, -.75, H + .85)), "chest": ("torso", (0, -.75, H + .85), (0, -.85, H + 1.35)), "head": ("chest", (0, -.90, H + 1.42), (0, -1.05, H + 1.85))}
    for s, n in ((1, "l"), (-1, "r")): B[f"arm_{n}"] = ("chest", (s * .28, -.82, H + 1.30), (s * .62, -1.05, H + .80)); B[f"fore_{n}"] = (f"arm_{n}", (s * .62, -1.05, H + .80), (s * .42, -1.62, H + .62)); B[f"needle_{n}"] = (f"fore_{n}", (s * .42, -1.62, H + .62), (s * .30, -2.2, H + .40))
    L = []
    for i, (s, a) in enumerate(LEGS):
        r = math.radians(a); d = A3(s * S(r), -C(r), 0); hip = A3(0, .1, H) + d * A3(.55, .75, 0); foot = A3(0, .1, 0) + d * (2.75 + .15 * (i // 2 in (0, 3))); foot[2] = 0; j2 = foot + A3(0, 0, .95) - d * .28; k, _ = bend(hip, j2, 1.30, 1.55, (0, 0, 1)); L.append((hip, k, j2, foot, d)); B[f"a{i}"] = ("body", tuple(hip), tuple(k)); B[f"b{i}"] = (f"a{i}", tuple(k), tuple(j2)); B[f"c{i}"] = (f"b{i}", tuple(j2), tuple(foot))
    m = Creature(B); rng = np.random.default_rng(3)
    m.fuse(lambda t: [t.ellipsoid(c, r, "x", "root", 20) for c, r in (((0, .05, H), (.62, .85, .42)), ((0, -.45, H + .18), (.36, .42, .40)), ((0, .7, H + .05), (.42, .5, .36)))], "Plate", m.near(["body"]), .045, 5, (.03, .5), .8)
    m.fuse(lambda t: [t.ellipsoid(c, r, "x", "root", 20) for c, r in (((0, 1.15, H + .22), (.62, .70, .58)), ((0, 1.85, H + .48), (.85, .95, .80)), ((0, 2.55, H + .75), (.50, .55, .48)))], "Meat", m.near(["abdomen", "body"]), .055, 4, (.10, .55), .6, lambda V, N, c: c.__setitem__((slice(None), 2), np.clip((np.sin(V[:, 0] * 7) * np.sin(V[:, 1] * 6 + V[:, 2] * 4) - .80) * 6, 0, 1)))
    for i in range(7):  # Ribs of an old machine that hold the abdomen.
        y = 1.15 + .24 * i; q = S(PI * (i + 1.3) / 8.4); m.t([(C(a) * (.90 * q + .10), y + .10 * S(a), H + .22 + .10 * i + S(a) * (.84 * q + .12)) for a in np.linspace(-.5, PI + .5, 30)], .035, "RustPlate", "abdomen", 10, wear=.8)
        if i < 6: [m.e((s * (.90 * q + .13), y, H + .28 + .10 * i), (.07, .07, .07), "GlowArc", "abdomen", 12) for s in (-1, 1)]
    m.t([(0, .4, H + .42), (0, .9, H + .88), (0, 1.6, H + 1.30), (0, 2.3, H + 1.32), (0, 2.95, H + 1.0)], [.09, .10, .10, .08, .03], "Cable", ["body", "abdomen"], 12); m.t([(0, 2.9, H + .85), (0, 3.2, H + .75), (0, 3.45, H + .45), (0, 3.5, H + .1)], [.16, .12, .07, .005], "Steel", "abdomen", 12, wear=.8)
    for i in range(26): a = rng.uniform(0, W2); y0 = rng.uniform(.9, 1.6); P = [A3(C(a) * .6, y0, H + .2 + S(a) * .55), A3(C(a) * .95, y0 + .5, H + .4 + S(a) * .88), A3(C(a + .2) * .92, y0 + 1.0, H + .55 + S(a + .2) * .85), A3(C(a + .3) * .4, y0 + 1.5, H + .75 + S(a + .3) * .4)]; m.t(CubicSpline(np.arange(4), P)(np.linspace(0, 3, 16)), rng.uniform(.018, .042), "Cable", "abdomen", 8)
    for s in (-1, 1):
        for i in range(4): m.t(CubicSpline(np.arange(4), [A3(s * .35, .55, H + .25 + .05 * i), A3(s * (.72 + .05 * i), .65, H + .32), A3(s * (.75 + .04 * i), 1.0, H - .02 + .1 * i), A3(s * .6, 1.45, H + .05 + .12 * i)])(np.linspace(0, 3, 16)), .04, "Cable", ["body", "abdomen"], 8)
    m.lathe([(.02, .06), (.20, .06), (.24, .10), (.34, .08), (.36, 0)], "Brass", "body", 32, (0, -.05, H + .38), wear=.8); m.e((0, -.05, H + .45), (.18, .18, .05), "GlowArc", "body", 20)
    # The stitched queen that grows out of the machine.
    m.fuse(lambda t: [t.ellipsoid(c, r, "x", "root", 18) for c, r in (((0, -.60, H + .35), (.24, .20, .30)), ((0, -.70, H + .70), (.18, .14, .26)), ((0, -.78, H + 1.08), (.27, .17, .27)), ((0, -.84, H + 1.28), (.26, .12, .10)), ((0, -.88, H + 1.45), (.075, .075, .18)), ((.09, -.92, H + 1.08), (.085, .07, .085)), ((-.09, -.92, H + 1.08), (.085, .07, .085)))], "Flesh", m.near(["body", "torso", "chest", "head"]), .022, 4, (.012, .2), 1.6)
    for i in range(5): z = .55 + .14 * i; y = -.655 - .035 * i; m.t([(S(a) * (.20 + .025 * i), y - C(a) * (.15 + .012 * i), H + z + .05 * abs(S(a))) for a in np.linspace(-1.9, 1.9, 24)], .016, "Brass", ["torso", "chest"], 8, wear=.8)
    m.e((0, -.925, H + 1.22), (.05, .03, .065), "GlowArc", "chest", 14); m.ring((0, -.94, H + 1.22), .065, .010, "Brass", "chest")
    hc = A3(0, -.99, H + 1.70); m.e(hc, (.125, .145, .175), "Flesh", "head", 24); 
    U, V = np.meshgrid(np.linspace(-1.15, 1.15, 34), np.linspace(-1.2, 1.25, 34), indexing="ij"); sock = sum(np.exp(-((U - s * .42) / .20) ** 2 - ((V - .16) / .16) ** 2) for s in (-1, 1)); nose = np.exp(-(U / .13) ** 2) * np.exp(-((V + .12) / .30) ** 2); r = 1 - .10 * sock + .10 * nose; G = hc + np.stack([np.sin(U) * np.cos(V) * .142 * r, -np.cos(U) * np.cos(V) * .168 * r, np.sin(V) * .200 * (1 + .06 * (V < 0))], -1); m.grid(G, "Bone", "head", thick=.008, flip=False, wear=.5)
    for s in (-1, 1): m.e(hc + A3(s * .058, -.148, .028), (.026, .012, .012), "GlowArc", "head", 12); m.t([hc + A3(s * .058, -.166, .0), hc + A3(s * .064, -.160, -.07), hc + A3(s * .055, -.135, -.15)], .0035, "Black", "head", 6)
    for i in range(3): m.t([hc + A3(-.10 + .02 * i, -.135, .14 - .05 * i), hc + A3(-.03 + .02 * i, -.170, .10 - .06 * i)], .003, "Brass", "head", 6)
    for i in range(46): a = rng.uniform(-2.2, 2.2) + PI; el = rng.uniform(.1, 1.2); o = hc + A3(S(a) * C(el) * .12, -C(a) * C(el) * .14, S(el) * .17); d = A3(S(a) * .6, abs(C(a)) * .9 + .3, .35 * S(el)); Lh = rng.uniform(.7, 1.5); P = [o, o + d * .22 + A3(0, 0, .06), o + d * .42 + A3(0, .05, -.35 * Lh), o + d * .45 + A3(rng.normal() * .08, .15, -.95 * Lh)]; m.t(CubicSpline(np.arange(4), P)(np.linspace(0, 3, 14)), np.linspace(1, .5, 14) * rng.uniform(.010, .020), "Cable", ["head", "chest", "torso"], 7); m.t([P[3], P[3] + A3(0, 0, -.05)], [.013, .004], "Brass" if i % 4 else "GlowArc", "torso", 6)
    for i in range(9): a = -1.2 + .3 * i; d = A3(S(a), .35, C(a)); m.t([hc + d * .15, hc + d * (.36 + .10 * (i % 2 == 0))], [.013, .002], "Brass", "head", 8, wear=.8)
    for s, n in ((1, "l"), (-1, "r")):
        a, b, c, d = [np.array(B[k][q]) for k, q in ((f"arm_{n}", 1), (f"fore_{n}", 1), (f"needle_{n}", 1), (f"needle_{n}", 2))]
        m.t([a, a * .6 + b * .4, b], [.075, .055, .045], "Flesh", f"arm_{n}", 14); m.t([b, b * .65 + c * .35, c], [.05, .055, .030], "Plate", f"fore_{n}", 14, wear=.7); m.e(b, (.06,) * 3, "Brass", f"fore_{n}", 14); m.e(a, (.10, .09, .09), "RustPlate", f"arm_{n}", 14); m.e(c, (.045,) * 3, "Brass", f"needle_{n}", 12); u = unit(d - c)
        for j in range(4): q = j * W2 / 4; o = A3(C(q) * .04, 0, S(q) * .04); m.t([c, c + o * 1.6 + u * .16, c + o + u * .32, c + u * (.52 + .08 * (j == 0)) + o * .3], [.014, .014, .010, .001], "Steel", f"needle_{n}", 8, wear=.9)
        m.t(CubicSpline(np.arange(3), [a + A3(0, .1, 0), (a + b) / 2 + A3(s * .12, .1, -.1), b])(np.linspace(0, 2, 10)), .014, "Cable", f"arm_{n}", 7)
    for i, (hip, k, j2, foot, d) in enumerate(L):
        a, b, c = f"a{i}", f"b{i}", f"c{i}"; side = A3(-d[1], d[0], 0); m.e(hip, (.19, .19, .19), "DarkSteel", a, 18, wear=.8); u = unit(k - hip)
        m.t([hip, hip + u * .15, (hip + k) / 2, k - u * .12, k], [.10, .135, .115, .09, .07], "RustPlate", a, 14, wear=.7); m.e(k, (.125,) * 3, "Brass", b, 16, wear=.8); [m.t([k - side * .14 * q, k + side * .14 * q], .05, "DarkSteel", b, 12) for q in (1,)]; v = unit(j2 - k)
        m.t([k, k + v * .14, k + v * .5, j2 - v * .1, j2], [.07, .10, .085, .065, .05], "Plate", b, 14, wear=.7); m.t([k + side * .10 + v * .1, j2 + side * .06 - v * .2], .022, "Steel", b, 10, wear=.9); m.t([k - side * .10 + v * .1, j2 - side * .06 - v * .2], .022, "Steel", b, 10, wear=.9); m.t([k + v * .32 + side * .0, k + v * .40], .108, "GlowArc", b, 14)
        w = unit(foot - j2); m.e(j2, (.085,) * 3, "Brass", c, 14); m.t([j2, j2 + w * .12, j2 + w * .45, foot], [.05, .075, .05, .004], "DarkSteel", c, 12, wear=.9)
        for q in (-1, 1): m.t(CubicSpline(np.arange(4), [hip + side * .12 * q + A3(0, 0, .1), (hip + k) / 2 + side * .19 * q + A3(0, 0, .12), k + side * .15 * q + A3(0, 0, .14), k + v * .45 + side * .13 * q])(np.linspace(0, 3, 16)), .021, "Cable", [a, b], 7)
        sp = unit(np.cross(side, u)); sp = sp if sp[2] > 0 else -sp
        for q in range(4): p = hip + u * (.3 + .22 * q) + sp * .09; m.t([p, p + sp * (.16 - .02 * q) + u * .05], [.028, .001], "DarkSteel", a, 7, wear=.9)
    def rig(R):
        def pose(body=(0, 0, 0), loc=(0, 0, 0), feet=None, torso=(0, 0, 0), head=(0, 0, 0), abd=(0, 0, 0), arms=((0, 0, 0), (0, 0, 0)), fore=((0, 0, 0), (0, 0, 0)), breathe=0.):
            f = feet or (lambda i: (0, 0, 0)); p = {"body": (body, loc), "torso": (torso, (0, 0, 0)), "chest": ((torso[0] * .5 + breathe, torso[1] * .5, torso[2] * .5), (0, 0, 0)), "head": (head, (0, 0, 0)), "abdomen": (abd, (0, 0, 0)), "arm_l": (arms[0], (0, 0, 0)), "arm_r": (arms[1], (0, 0, 0)), "fore_l": (fore[0], (0, 0, 0)), "fore_r": (fore[1], (0, 0, 0))}
            def ik(n, D):
                if n != "body": return None
                o = {}
                for i, (hip, k, j2, foot, d) in enumerate(L):
                    h = np.array(D["body"] @ Vector(hip)); q = np.array(f(i), float); F = foot + q; J = F + A3(0, 0, .95 - .15 * min(q[2], 1)) - d * .28 - d * .35 * min(q[2], 1); K, J = bend(h, J, 1.30, 1.55, (0, 0, 1)); o[f"a{i}"] = R.swing(f"a{i}", h, K); o[f"b{i}"] = R.swing(f"b{i}", K, J); o[f"c{i}"] = R.swing(f"c{i}", J, F)
                return o
            return R.solve(p, ik)
        def gait(t, stride, lift):
            def f(i):
                p = (t + (0 if (i // 2 + i % 2) % 2 else .5) + .06 * (i // 2)) % 1
                return (0, stride * (p / .6 - .5), 0) if p < .6 else (0, stride * (.5 - (p - .6) / .4), lift * S(PI * (p - .6) / .4))
            return f
        ph = lambda t, a, o=0.: a * S(W2 * t + o)
        R.bake("A_Spider_Idle", 3.2, lambda t: pose((ph(t, 1.5), 0, ph(t, 2, 1)), (0, 0, ph(t, .07)), None, (ph(t, 3, .5), 0, ph(t, 6, 1)), (ph(t, 4), ph(t, 7), ph(t, 10, 2)), (ph(t, 4, 2), 0, ph(t, 3)), ((ph(t, 8), 0, 0), (ph(t, 8, 2), 0, 0)), ((ph(t, 10, 1), 0, 0), (ph(t, 10, 3), 0, 0)), ph(t, 2)))
        R.bake("A_Spider_Walk", .9, lambda t: pose((3 + ph(2 * t, 1.5), ph(t, 3), 0), (0, 0, -.05 + ph(2 * t, .05)), gait(t, 1.05, .55), (8, 0, ph(t, 4)), (-6, 0, 0), (ph(2 * t, 4, 1), 0, ph(t, 5)), ((-10 + ph(t, 6), 0, 0), (-10 - ph(t, 6), 0, 0))))
        def strike(t):
            up = env(t, (0, 0), (.32, 1), (.38, 1), (.46, 0), (1, 0)); fw = env(t, (0, 0), (.36, -.2), (.46, 1), (.62, 1), (1, 0))
            return pose((env(t, (0, 0), (.36, -24), (.46, 13), (.62, 10), (1, 0)), 0, 0), (0, env(t, (0, 0), (.36, .55), (.46, -.75), (.62, -.7), (1, 0)), env(t, (0, 0), (.36, .35), (.46, -.35), (.62, -.32), (1, 0))), lambda i: (LEGS[i][0] * (-.55 * fw), -.9 * fw - .55 * up, 2.5 * up) if i < 2 else (0, 0, 0), (env(t, (0, 0), (.36, -22), (.46, 30), (.62, 26), (1, 0)), 0, 0), (env(t, (0, 0), (.36, 18), (.46, -16), (1, 0)), 0, 0), (env(t, (0, 0), (.4, 14), (.5, -14), (1, 0)), 0, 0), *[[(env(t, (0, 0), (.36, -85), (.46, 20), (.62, 15), (1, 0)), 0, 0)] * 2] * 2)
        R.bake("A_Spider_Strike", 1.4, strike)
        def slam(t):
            up = env(t, (0, 0), (.33, 1), (.39, 1), (.45, 0), (1, 0)); return pose((env(t, (0, 0), (.36, -34), (.45, 7), (.7, 5), (1, 0)), 0, 0), (0, env(t, (0, 0), (.36, .6), (.45, -.2), (1, 0)), env(t, (0, 0), (.14, -.4), (.36, .85), (.45, -.95), (.6, -.85), (1, 0))), lambda i: (LEGS[i][0] * .3 * up, -.3 * up, (2.7 if i < 2 else 1.6) * up) if i < 4 else (0, 0, 0), (env(t, (0, 0), (.36, -28), (.45, 34), (.7, 28), (1, 0)), 0, 0), (env(t, (0, 0), (.36, 25), (.45, -24), (1, 0)), 0, 0), (env(t, (0, 0), (.36, 20), (.47, -22), (1, 0)), 0, 0), [(env(t, (0, 0), (.36, -120), (.45, 5), (1, 0)), 0, s * env(t, (0, 0), (.36, 30), (.5, 0), (1, 0))) for s in (-1, 1)])
        R.bake("A_Spider_Slam", 1.7, slam)
        R.bake("A_Spider_Shoot", 1.4, lambda t: pose((env(t, (0, 0), (.36, 16), (.46, 6), (1, 0)), 0, 0), (0, env(t, (0, 0), (.38, .3), (.46, -.1), (1, 0)), env(t, (0, 0), (.36, -.35), (.46, .1), (1, 0))), None, (env(t, (0, 0), (.36, -26), (.46, 8), (1, 0)), 0, 0), (env(t, (0, 0), (.36, -20), (.46, 10), (1, 0)), 0, 0), (env(t, (0, 0), (.36, 38), (.46, 28), (.6, 32), (1, 0)), 0, 0), [(env(t, (0, 0), (.36, -60), (.46, -75), (.7, -70), (1, 0)), 0, s * env(t, (0, 0), (.36, -55), (.46, 0), (1, 0))) for s in (-1, 1)]))
        R.bake("A_Spider_Stagger", 1.6, lambda t: pose((env(t, (0, 0), (.15, -14), (.4, 10), (.75, 10), (1, 0)), 10 * S(9 * t) * (1 - t), 0), (0, env(t, (0, 0), (.15, .5), (1, 0)), env(t, (0, 0), (.15, .1), (.4, -1.05), (.75, -1.0), (1, 0))), None, (env(t, (0, 0), (.15, -30), (.45, 42), (.75, 38), (1, 0)), 0, 14 * S(8 * t) * (1 - t)), (env(t, (0, 0), (.15, 30), (.45, -25), (1, 0)), 0, 0), (env(t, (0, 0), (.4, -16), (1, 0)), 0, 0), [(env(t, (0, 0), (.2, -70), (.5, 30), (1, 0)), 0, 0)] * 2))
        def death(t):
            k = env(t, (0, 0), (.45, 0), (.9, 1), (1, 1)); return pose((env(t, (0, 0), (.15, -26), (.45, 8), (1, 6)), env(t, (0, 0), (.4, 0), (.6, 16), (1, 12)), 14 * S(14 * t) * (1 - t) ** 2), (0, env(t, (0, 0), (.15, .5), (1, .1)), env(t, (0, 0), (.15, .35), (.45, -1.25), (1, -1.42))), lambda i: tuple(-L[i][4] * (.9 + .25 * (i % 3)) * k + A3(0, 0, .55 * k * (i % 2) + .9 * env(t, (0, 0), (.12, 1), (.3, 0)) * (i < 2))), (env(t, (0, 0), (.15, -45), (.5, 50), (1, 78)), 0, env(t, (0, 0), (.5, 0), (1, 12))), (env(t, (0, 0), (.15, 40), (.6, 0), (1, 28)), 0, 0), (env(t, (0, 0), (.45, -12), (1, -20)), 0, 0), [(env(t, (0, 0), (.15, -110), (.6, 10), (1, -40)), 0, 0)] * 2)
        R.bake("A_Spider_Death", 2.6, death)
    return m, rig, (0, .3, 1.9), 7.2

# ---------------------------------------------------------------- Ouroth
def Ouroth():
    B = {"root": (None, (0, 0, 0), (0, 0, .8)), "body": ("root", (0, 0, 1.4), (0, 0, 2.2)), "spine": ("body", (0, 0, 2.2), (0, -.1, 3.4)), "chest": ("spine", (0, -.1, 3.4), (0, -.3, 4.9)), "neck": ("chest", (0, -.35, 4.9), (0, -.85, 5.5)), "head": ("neck", (0, -.85, 5.5), (0, -1.5, 6.0)), "jaw": ("head", (0, -.95, 5.35), (0, -1.6, 4.95)), "halo": ("chest", (0, .75, 5.0), (0, 1.3, 5.0))}
    for s, n in ((1, "l"), (-1, "r")):
        B[f"clav_{n}"] = ("chest", (s * .45, -.2, 4.6), (s * 1.25, -.15, 4.75)); B[f"upper_{n}"] = (f"clav_{n}", (s * 1.25, -.15, 4.75), (s * 2.05, -.05, 3.35)); B[f"fore_{n}"] = (f"upper_{n}", (s * 2.05, -.05, 3.35), (s * 2.15, -.95, 1.75)); B[f"hand_{n}"] = (f"fore_{n}", (s * 2.15, -.95, 1.75), (s * 2.1, -1.25, 1.2)); B[f"claw_{n}"] = (f"hand_{n}", (s * 2.1, -1.25, 1.2), (s * 2.0, -1.75, .55))
        B[f"up2_{n}"] = ("chest", (s * .75, .25, 4.5), (s * 1.75, .55, 5.35)); B[f"fo2_{n}"] = (f"up2_{n}", (s * 1.75, .55, 5.35), (s * 1.65, .05, 6.45))
    TN = 10
    for i in range(TN):
        a = W2 * (i + .5) / TN; d = A3(S(a), -C(a), 0); p = "body"; q = d * .55 + A3(0, 0, 1.35)
        for k, (r, z) in enumerate(((1.15, .75), (1.75, .28), (2.45, .10))): e = d * (r + .25 * (i % 3 == 0)) + A3(-d[1], d[0], 0) * .22 * k * (1 if i % 2 else -1) + A3(0, 0, z); B[f"t{i}{k}"] = (p, tuple(q), tuple(e)); p = f"t{i}{k}"; q = e
    m = Creature(B); rng = np.random.default_rng(9); P = lambda n, q=1: np.array(B[n][q])
    def chain(t, pts, rad): 
        Q = CubicSpline(np.arange(len(pts)), pts)(np.linspace(0, len(pts) - 1, 9 * len(pts))); t.tube(Q, np.interp(np.linspace(0, len(pts) - 1, len(Q)), np.arange(len(pts)), rad), "x", "root", n=14); t.ellipsoid(Q[0], (rad[0],) * 3, "x", "root", 12); t.ellipsoid(Q[-1], (rad[-1],) * 3, "x", "root", 12)
    def flesh(t):
        for c, r in (((0, 0, 1.5), (.85, .75, .75)), ((0, 0, 2.3), (.62, .50, .75)), ((0, -.08, 3.0), (.72, .52, .70)), ((0, .05, 4.05), (1.10, .62, .85)), ((.55, -.35, 4.25), (.55, .40, .50)), ((-.55, -.35, 4.25), (.55, .40, .50)), ((0, .2, 4.75), (1.05, .50, .42)), ((0, -1.05, 5.72), (.40, .55, .42)), ((0, -.75, 5.85), (.42, .48, .42))): t.ellipsoid(c, r, "x", "root", 22)
        chain(t, [P("chest"), P("neck"), P("head"), P("head") + A3(0, -.3, .1)], [.4, .42, .34, .3])
        for n in "lr":
            chain(t, [P(f"clav_{n}"), P(f"upper_{n}"), P(f"fore_{n}"), P(f"hand_{n}"), P(f"claw_{n}")], [.45, .50, .30, .24, .20]); chain(t, [(P(f"upper_{n}") * 2 + P(f"fore_{n}")) / 3 + A3(0, -.1, 0), (P(f"upper_{n}") + P(f"fore_{n}")) / 2 + A3(0, -.12, 0)], [.36, .32]); chain(t, [(P(f"fore_{n}") * 3 + P(f"hand_{n}")) / 4, (P(f"fore_{n}") + P(f"hand_{n}")) / 2], [.34, .32]); chain(t, [P(f"up2_{n}"), P(f"fo2_{n}"), P(f"fo2_{n}", 2)], [.28, .20, .12])
        for i in range(TN): chain(t, [P(f"t{i}0") * [.5, .5, 1], P(f"t{i}0"), P(f"t{i}1"), P(f"t{i}2"), P(f"t{i}2", 2)], [.5, .40, .28, .18, .05])
        # Hollow in the chest where the swallowed worlds burn.
    def crack(V, N, c):
        f = np.abs(np.sin(V[:, 0] * 2.3 + np.sin(V[:, 2] * 3.1) * 1.4) * np.sin(V[:, 1] * 2.7 + V[:, 2] * 1.9 + np.sin(V[:, 0] * 3.3))); c[:, 2] = np.clip(1 - f / .035, 0, 1) * (.35 + .65 * (V[:, 2] > 2))
    m.fuse(flesh, "Meat", m.near(None, 6), .062, 3, (.13, .9), .45, crack, .8)
    core = A3(0, -.50, 3.75); m.e(core + A3(0, .10, 0), (.52, .42, .70), "Black", "chest", 26); m.e(core + A3(0, -.10, 0), (.26, .26, .36), "GlowVoid", "chest", 24)
    for i in range(40): a = i * .52; r = .06 + .010 * i; m.e(core + A3(C(a) * r, -.30 - .05 * S(i), S(a) * r * 1.35), (.010 + .02 * rng.random() ** 3,) * 3, ("GlowWhite", "GlowEmber", "GlowArc", "GlowTime", "GlowVoid")[i % 5], "chest", 7)
    for s in (-1, 1):  # Open ribs, like teeth around the core.
        for i in range(6): z = 4.42 - .27 * i; w = 1.0 - .06 * abs(i - 1.5); m.t(CubicSpline(np.arange(4), [A3(s * .95 * w, .1, z + .05), A3(s * 1.02 * w, -.45, z - .04), A3(s * .72 * w, -.92, z - .12), A3(s * .30, -1.12 + .05 * i, z - .16)])(np.linspace(0, 3, 22)), np.linspace(1, .10, 22) ** .7 * .085, "Bone", ["spine", "chest"], 10, wear=.4)
    for i in range(15): t = i / 14; p = A3(0, .62 + .15 * S(t * 3) - .55 * max(0, t - .75) * 4 * .6, 1.6 + 4.0 * t); m.t([p, p + A3(0, .30, .12), p + A3(0, .55 - .2 * abs(t - .5), .42)], [.10, .07, .004], "Bone", ["body", "spine", "chest", "neck"], 8, wear=.5)
    # Head: a ring of jaws, seven eyes and a crown of antlers.
    h = A3(0, -1.35, 5.72); m.e(h + A3(0, .02, -.18), (.30, .34, .30), "Black", "head", 20); m.e(h + A3(0, .12, -.18), (.16, .30, .16), "GlowBlood", "head", 16)
    for i in range(18):
        a = W2 * i / 18; d = A3(C(a), 0, S(a)); w = "jaw" if S(a) < -.25 else "head"; o = h + A3(0, -.14, -.18) + d * .32; m.t([o - d * .02, o + A3(0, -.13, 0) + d * .02, o + A3(0, -.25, 0) - d * .10], [.055, .038, .003], "Bone", w, 8)
        if i % 2: o = h + A3(0, .0, -.18) + d * .23; m.t([o, o + A3(0, -.15, 0) - d * .06], [.035, .002], "Bone", w, 7)
    m.t([(C(a) * .40, -1.18 - .22 * S(a), 5.30 - .24 * S(a)) for a in np.linspace(-.15, PI + .15, 24)], .11, "Meat", "jaw", 12); m.t([(C(a) * .42, -1.22 - .24 * S(a), 5.27 - .25 * S(a)) for a in np.linspace(.0, PI, 24)], .05, "Bone", "jaw", 10)
    for i, (x, z, r) in enumerate(((.17, .16, .055), (-.17, .16, .055), (.29, .24, .040), (-.29, .24, .040), (.10, .30, .035), (-.10, .30, .035), (0, .42, .050))): m.e(h + A3(x, -.20 + .55 * abs(x) + .25 * max(0, z - .2), z), (r, r * .7, r), "GlowBlood", "head", 12); m.ring(h + A3(x, -.23 + .55 * abs(x) + .25 * max(0, z - .2), z), r * 1.15, .012, "Bone", "head", n=20)
    for s in (-1, 1):
        for k, (x, l, up) in enumerate(((.22, 1.55, 1.0), (.36, 1.15, .55), (.40, .80, .10))):
            o = A3(s * x, -.75, 6.05 - .14 * k); Q = CubicSpline(np.arange(4), [o, o + A3(s * .30 * l, .22, .38 * l * up), o + A3(s * .62 * l, .30, .80 * l * up + .05), o + A3(s * .58 * l, .02, 1.25 * l * up + .1)])(np.linspace(0, 3, 24)); m.t(Q, np.linspace(1, .06, 24) * .10 * (1 - .18 * k), "Bone", "head", 10, wear=.6)
            if k < 2: [m.t([Q[j], Q[j] + A3(s * .16, -.14, .20) * l], [.045, .003], "Bone", "head", 8) for j in (8, 13, 17)]
    # Halo of devoured worlds behind the shoulders.
    c = A3(0, 1.0, 5.0)
    for r, w, mt in ((1.95, .055, "Gold"), (1.75, .022, "GlowVoid"), (2.30, .028, "DarkSteel")): m.ring(c, r, w, mt, "halo", "y", 90)
    for i in range(24): a = W2 * i / 24; d = A3(C(a), 0, S(a)); m.t([c + d * 1.98, c + d * (2.55 if i % 4 == 0 else 2.26)], [.04, .006], "Gold", "halo", 8)
    for i in range(8):
        a = W2 * i / 8 + .2; o = c + A3(C(a), 0, S(a)) * 2.12; k = i % 4
        if k == 0: m.e(o, (.17,) * 3, ("GlowEmber", "GlowArc")[i // 4], "halo", 16); m.ring(o, .27, .012, "Brass", "halo", "z", 40, .5)
        elif k == 1: [m.box(o + A3(.09 * q, 0, .10 * abs(q)), (.10, .16, .42 - .1 * abs(q)), "Stone", "halo", bevel=.12) for q in (-1, 0, 1)]
        elif k == 2: m.ring(o, .20, .035, "Brass", "halo"); [m.box(o + A3(C(b) * .245, 0, S(b) * .245), (.06, .06, .06), "Brass", "halo", bevel=.2) for b in np.linspace(0, W2, 9)[:-1]]; m.e(o, (.05,) * 3, "GlowTime", "halo", 10)
        else: m.e(o, (.20, .16, .20), "Bone", "halo", 14); [m.e(o + A3(.07 * q, -.14, .03), (.045, .04, .05), "GlowVoid", "halo", 8) for q in (-1, 1)]
    for s, n in ((1, "l"), (-1, "r")):
        w, e = P(f"claw_{n}"), P(f"claw_{n}", 2)
        for j in range(4): x = (j - 1.5) * .15; b = w + A3(x * 1.2, -.05 - .04 * (1.5 - abs(j - 1.5)), 0); m.t(CubicSpline(np.arange(4), [b, b + A3(x * .8, -.38, -.12), b + A3(x * 1.1, -.58, -.42), b + A3(x * .9, -.50, -.86)])(np.linspace(0, 3, 16)), np.linspace(1, .04, 16) ** .8 * .095, "Bone", f"claw_{n}", 9, wear=.5)
        b = w + A3(-s * .22, .12, .1); m.t([b, b + A3(-s * .28, -.22, -.18), b + A3(-s * .22, -.42, -.55)], [.09, .07, .004], "Bone", f"claw_{n}", 9)
        for j in range(4): q = (j + .5) / 4; o = P(f"fore_{n}") * (1 - q) + P(f"hand_{n}") * q; m.t([o + A3(s * .18, .10, 0), o + A3(s * .30, .34, .10), o + A3(s * .32, .62, .34)], [.09, .06, .003], "Bone", f"fore_{n}", 8)
        for q in (.25, .5, .78): m.ring(P(f"upper_{n}") * (1 - q) + P(f"fore_{n}") * q, .50 - .16 * q, .035, "Gold", f"upper_{n}", "z", 40, -.45 * 1)
        o = P(f"clav_{n}", 2) + A3(s * .05, .05, .28); [m.t([o + A3(s * .12 * j - s * .1, 0, .05), o + A3(s * (.26 * j + .0), .10, .60 - .13 * j)], [.12, .004], "Bone", f"clav_{n}", 8) for j in range(4)]
        o = P(f"fo2_{n}", 2); m.e(o + A3(0, -.05, .32), (.24,) * 3, "GlowVoid" if s > 0 else "GlowEmber", f"fo2_{n}", 18); [m.ring(o + A3(0, -.05, .32), .33 + .05 * q, .016, "Gold", f"fo2_{n}", "z", 44, .4 + q) for q in (0, 1)]
        for j in range(5): b = W2 * j / 5; m.t(CubicSpline(np.arange(3), [o, o + A3(C(b) * .26, S(b) * .26 - .05, .12), o + A3(C(b) * .22, S(b) * .22 - .05, .50)])(np.linspace(0, 2, 9)), np.linspace(1, .1, 9) * .05, "Bone", f"fo2_{n}", 7)
    for i in range(TN):
        for k in range(3): a, b = P(f"t{i}{k}"), P(f"t{i}{k}", 2); [m.t([a * (1 - q) + b * q + A3(0, 0, .26 - .08 * k), a * (1 - q) + b * q + A3(0, 0, .52 - .12 * k) + unit(a * [1, 1, 0]) * .12], [.06, .003], "Bone", f"t{i}{k}", 7) for q in (.25, .7)]
    for i in range(14):  # Chains of the anchors it tore away.
        a = rng.uniform(-1.6, 1.6) + (PI if i % 3 == 0 else 0); r = .80; o = A3(S(a) * r, -C(a) * r * .8, 2.6 + rng.uniform(0, 1.2)); [m.t([o + A3(0, 0, -.13 * j) + (A3(C(q), 0, 0) * .045 if j % 2 else A3(0, C(q), 0) * .045) + A3(0, 0, S(q) * .085) for q in np.linspace(0, W2, 13)], .017, "Rust", "spine", 5) for j in range(int(rng.integers(5, 11)))]
    def rig(R):
        def pose(loc=(0, 0, 0), body=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), jaw=0., up=((0, 0, 0),) * 2, fore=((0, 0, 0),) * 2, hand=((0, 0, 0),) * 2, up2=((0, 0, 0),) * 2, fo2=((0, 0, 0),) * 2, halo=0., ph=0., sw=7., curl=0., clav=((0, 0, 0),) * 2):
            z = (0, 0, 0); p = {"body": (body, loc), "spine": (spine, z), "chest": (chest, z), "neck": (neck, z), "head": (head, z), "jaw": ((jaw, 0, 0), z), "halo": ((0, halo, 0), z)}
            for j, n in enumerate("lr"): p.update({f"clav_{n}": (clav[j], z), f"upper_{n}": (up[j], z), f"fore_{n}": (fore[j], z), f"hand_{n}": (hand[j], z), f"claw_{n}": (hand[j], z), f"up2_{n}": (up2[j], z), f"fo2_{n}": (fo2[j], z)})
            for i in range(TN):
                a = W2 * (i + .5) / TN; ax = A3(-C(a), -S(a), 0)
                for k in range(3): v = curl * (.5 if k == 0 else 1) + sw * (.4 + .5 * k) * S(ph - k * 1.1 + i * 2.1) - (loc[2] * 24 if k == 0 else -loc[2] * 24 if k == 1 else 0); p[f"t{i}{k}"] = ((-ax[0] * v, -ax[1] * v, sw * .8 * C(ph - k + i * 1.7)), z)
            return R.solve(p)
        w = lambda t, a, o=0.: a * S(W2 * t + o); two = lambda x, y, z: ((x, y, z), (x, -y, -z)); BO = two
        R.bake("A_Ouroth_Idle", 5, lambda t: pose((0, 0, w(t, .08)), (0, w(t, 1.2), 0), (w(t, 2.5, .5), 0, w(t, 2)), (w(t, 2.5), 0, w(t, 3, .6)), (w(t, 5, 1), 0, w(t, 7)), (w(t, 5, 2), w(t, 5), 0), 6 + w(t, 6), BO(w(t, 4), w(t, 3), 0), BO(w(t, 5, 1), 0, 0), BO(w(t, 8, 2), 0, 0), BO(w(t, 5, 2), w(t, 4), 0), BO(w(t, 6), 0, w(t, 6)), 45 * t, W2 * t, 8))
        R.bake("A_Ouroth_Walk", 1.8, lambda t: pose((w(t, .10), 0, w(2 * t, .08)), (5, w(t, 3), w(t, 5)), (6, 0, w(t, 5, .4)), (4, 0, w(t, 6, .8)), (-6, 0, -w(t, 6)), (-6, 0, 0), 8, ((-12 + w(t, 26), 0, 0), (-12 - w(t, 26), 0, 0)), ((-8 + w(t, 12, 1), 0, 0), (-8 - w(t, 12, 1), 0, 0)), ((w(t, 12, 2), 0, 0), (-w(t, 12, 2), 0, 0)), BO(w(2 * t, 4), 0, 0), BO(0, 0, w(t, 5)), 45 * t, W2 * t, 17))
        def claw(t):
            k = env(t, (0, 0), (.36, -1), (.46, 1), (.62, 1.05), (1, 0)); b = env(t, (0, 0), (.36, 1), (.46, 0), (1, 0)); return pose((0, env(t, (0, 0), (.36, .5), (.46, -.7), (.65, -.6), (1, 0)), env(t, (0, 0), (.36, .15), (.46, -.35), (1, 0))), (0, 0, -10 * k), (10 * k, 0, -22 * k), (12 * k, 0, -26 * k), (-8 * k, 0, 30 * k), (-10 * k, 0, 12 * k), env(t, (0, 5), (.4, 30), (.6, 12), (1, 5)), ((-20 * abs(k), 0, 0), (env(t, (0, 0), (.36, -55), (.46, -95), (.62, -80), (1, 0)), env(t, (0, 0), (.36, 62), (.46, -10), (1, 0)), env(t, (0, 0), (.36, -35), (.46, 65), (.62, 70), (1, 0)))), ((-15 * abs(k), 0, 0), (env(t, (0, 0), (.36, -45), (.46, 5), (1, 0)), 0, 0)), ((0, 0, 0), (env(t, (0, 0), (.36, -35), (.46, 20), (1, 0)), 0, 0)), BO(-10 * k, 0, 0), BO(0, 0, 0), 70 * t, W2 * t, 9)
        R.bake("A_Ouroth_Claw", 1.9, claw)
        R.bake("A_Ouroth_Slam", 2.4, lambda t: pose((0, env(t, (0, 0), (.36, .4), (.45, -.4), (1, 0)), env(t, (0, 0), (.36, .55), (.45, -.55), (.65, -.5), (1, 0))), (env(t, (0, 0), (.36, -10), (.45, 14), (.65, 12), (1, 0)), 0, 0), (env(t, (0, 0), (.36, -20), (.45, 30), (.65, 27), (1, 0)), 0, 0), (env(t, (0, 0), (.36, -22), (.45, 28), (.65, 25), (1, 0)), 0, 0), (env(t, (0, 0), (.36, 12), (.45, -30), (1, 0)), 0, 0), (env(t, (0, 0), (.36, 10), (.45, -28), (1, 0)), 0, 0), env(t, (0, 5), (.36, 42), (.55, 20), (1, 5)), BO(env(t, (0, 0), (.36, -165), (.45, -62), (.65, -58), (1, 0)), env(t, (0, 0), (.36, 12), (1, 0)), 0), BO(env(t, (0, 0), (.36, -20), (.45, 22), (1, 0)), 0, 0), BO(env(t, (0, 0), (.36, -25), (.45, 10), (1, 0)), 0, 0), BO(env(t, (0, 0), (.36, 20), (.45, -30), (1, 0)), 0, 0), BO(0, 0, 0), 120 * t, W2 * t, 9, env(t, (0, 0), (.36, -9), (.47, 12), (1, 0))))
        R.bake("A_Ouroth_Roar", 2.6, lambda t: pose((0, env(t, (0, 0), (.3, .25), (.45, -.2), (1, 0)), env(t, (0, 0), (.3, -.25), (.45, .35), (.7, .3), (1, 0))), (0, 0, 0), (env(t, (0, 0), (.3, 16), (.45, -16), (.72, -14), (1, 0)), 0, 0), (env(t, (0, 0), (.3, 18), (.45, -20), (.72, -18), (1, 0)), 0, 1.2 * S(60 * t) * (.4 < t < .8)), (env(t, (0, 0), (.3, 15), (.45, -12), (.72, -10), (1, 0)), 0, 0), (env(t, (0, 0), (.3, 22), (.45, -18), (.72, -15), (1, 0)), 0, 3 * S(70 * t) * (.4 < t < .8)), env(t, (0, 5), (.3, -4), (.44, 52), (.75, 48), (1, 5)), BO(env(t, (0, 0), (.3, -40), (.45, -30), (.72, -30), (1, 0)), env(t, (0, 0), (.3, -5), (.45, -70), (.72, -65), (1, 0)), 0), BO(env(t, (0, 0), (.3, -45), (.45, -15), (1, 0)), 0, 0), BO(env(t, (0, 0), (.3, 30), (.45, -30), (1, 0)), 0, 0), BO(env(t, (0, 0), (.3, 30), (.45, -15), (1, 0)), env(t, (0, 0), (.45, -20), (1, 0)), 0), BO(0, 0, 0), env(t, (0, 0), (1, 360)), W2 * t, 12, env(t, (0, 0), (.3, 5), (.45, -14), (.75, -12), (1, 0))))
        R.bake("A_Ouroth_Stagger", 2.0, lambda t: pose((0, env(t, (0, 0), (.15, .5), (1, 0)), env(t, (0, 0), (.4, -.6), (.75, -.55), (1, 0))), (0, 5 * S(9 * t) * (1 - t), 0), (env(t, (0, 0), (.15, -18), (.45, 26), (.75, 24), (1, 0)), 0, 0), (env(t, (0, 0), (.15, -20), (.45, 24), (1, 0)), 0, 0), (env(t, (0, 0), (.15, -20), (.5, 20), (1, 0)), 0, 0), (env(t, (0, 0), (.15, -20), (.5, 18), (1, 0)), 0, 14 * S(11 * t) * (1 - t)), env(t, (0, 5), (.15, 45), (.5, 15), (1, 5)), BO(env(t, (0, 0), (.15, -50), (.45, -30), (1, 0)), env(t, (0, 0), (.15, -40), (.45, 0), (1, 0)), 0), BO(env(t, (0, 0), (.45, -20), (1, 0)), 0, 0), BO(0, 0, 0), BO(env(t, (0, 0), (.3, 40), (1, 0)), 0, 0), BO(0, 0, 0), -60 * S(PI * t), 2 * W2 * t, 14))
        R.bake("A_Ouroth_Death", 5.0, lambda t: pose((0, env(t, (0, 0), (.1, .4), (.5, 0), (1, -.4)), env(t, (0, 0), (.1, .3), (.45, -.4), (.8, -1.25), (1, -1.3))), (env(t, (0, 0), (.45, 4), (1, 14)), 6 * S(12 * t) * (1 - t), 0), (env(t, (0, 0), (.1, -25), (.35, -15), (.6, 20), (1, 44)), 0, 0), (env(t, (0, 0), (.1, -25), (.35, -22), (.6, 16), (1, 40)), 0, env(t, (0, 0), (.6, 0), (1, 12))), (env(t, (0, 0), (.1, -25), (.4, -28), (.7, 10), (1, 25)), 0, 0), (env(t, (0, 0), (.1, -25), (.4, -25), (.7, 5), (1, 30)), 0, 12 * S(20 * t) * (1 - t) ** 2), env(t, (0, 5), (.1, 55), (.45, 50), (1, 25)), BO(env(t, (0, 0), (.1, -70), (.4, -110), (.65, -45), (1, -85)), env(t, (0, 0), (.1, -45), (.4, -55), (.7, 0), (1, -20)), 0), BO(env(t, (0, 0), (.4, -30), (1, 12)), 0, 0), BO(env(t, (0, 0), (.4, -40), (1, 20)), 0, 0), BO(env(t, (0, 0), (.4, 30), (1, -70)), env(t, (0, 0), (1, 25)), 0), BO(env(t, (0, 0), (1, -40)), 0, 0), env(t, (0, 0), (.5, 400), (1, 430)), 3 * W2 * t, env(t, (0, 14), (.6, 14), (1, 2)), env(t, (0, 0), (.4, -12), (1, 8))))
    return m, rig, (0, 0, 3.6), 9.2

POSES = dict(Drone=[("Idle", .3), ("Attack", .4), ("Death", 1)], Matriarche=[("Walk", .3), ("Strike", .35), ("Slam", .46), ("Death", 1)], Ouroth=[("Walk", .3), ("Claw", .36), ("Slam", .36), ("Roar", .5), ("Death", 1)])
if __name__ == "__main__":
    from characters import COL
    import time; a = sys.argv[sys.argv.index("--") + 1:]; view = "--view" in a
    COL.update(Plate=(.12, .12, .13, .9, .5), RustPlate=(.18, .10, .06, .4, .7), Cable=(.02, .02, .022, 0, .5), Meat=(.10, .035, .045, 0, .45), GlowWhite=(1, .9, .8), Stone=(.25, .24, .23, 0, .9))
    for n in [x for x in a if not x.startswith("--")] or ["Drone", "Matriarche", "Ouroth"]:
        t = time.time(); clear(); m, rig, c, span = globals()[n](); m.occlude(8, .25 if n == "Drone" else .6); ob = m.build("SK_" + n); arm = make_armature(m.bones); m.skin(ob, arm); export_skeletal(ob, arm, f"{EXP}SK_{n}.fbx"); print(f"@@ {n} tris {ob['tris']} bones {len(m.bones)} {time.time() - t:.0f}s", flush=True)
        if view: preview([ob], f"{ROOT}/Saved/cr_{n}.png", (1600, 900), ((-30, 6), (150, 10)), c, span, COL)
        R = Rig(arm, m.bones); keep = {}
        if view:
            bake0 = R.bake
            def bake(name, dur, fn):
                bake0(name, dur, fn)
                for k, (p, f) in enumerate(POSES[n]):
                    if name.endswith("_" + p):
                        bpy.context.scene.frame_set(int(round(f * bpy.context.scene.frame_end))); sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 700, 600; cam = sc.camera; cam.data.ortho_scale = span; y, q = math.radians(-50), math.radians(8); d = Vector((S(y) * C(q), -C(y) * C(q), S(q))); cam.location = Vector(c) + d * 14; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = f"{ROOT}/Saved/crp_{n}_{k}.png"; bpy.ops.render.render(write_still=True)
            R.bake = bake
        rig(R); print(f"@@ {n} animated {time.time() - t:.0f}s", flush=True)
