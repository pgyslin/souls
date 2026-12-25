"""Authors the humanoid combat animations with a small keyframe + IK rig.

Everything is computed in Unreal component space (X left, Y forward, Z up), from the reference
pose dumped by ue_dump_pose.py. Poses are written with character axes: (right, forward, up), in cm.
Output: ArtSource/Anims/human.json, imported by ue_import_anims.py.
Run with --preview to also draw stick figures into Saved/anim_preview.png.
"""
import json, os, sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as Rot, RotationSpline, Slerp
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D = json.load(open(f"{ROOT}/ArtSource/Reference/poses.json"))
REF, IDLE, PISTOL = D["ref"], D["idle"], D["pistol"]
NAMES = list(REF)
W0 = {b: (np.array(REF[b]["w"][:3]), Rot.from_quat(REF[b]["w"][3:])) for b in NAMES}
L0 = {b: (np.array(REF[b]["l"][:3]), Rot.from_quat(REF[b]["l"][3:])) for b in NAMES}

def parent_of(b):
    p, q = L0[b]
    best = min((x for x in NAMES if x != b), key=lambda x: np.linalg.norm(W0[x][0] + W0[x][1].apply(p) - W0[b][0]) + (W0[x][1] * q * W0[b][1].inv()).magnitude() * 20)
    return best
CH = {}
def chain(*names):
    for a, b in zip(names, names[1:]): CH[b] = a
chain("root", "pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head")
for s in "lr":
    chain("spine_05", f"clavicle_{s}", f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}")
    chain("pelvis", f"thigh_{s}", f"calf_{s}", f"foot_{s}", f"ball_{s}")
FINGERS = [b for b in NAMES if any(b.startswith(f) for f in ("thumb", "index", "middle", "ring", "pinky"))]
TWIST = ["lowerarm_twist_01", "lowerarm_twist_02"]
C = lambda v: np.array([-v[0], v[1], v[2]], float)      # character axes to component axes
norm = lambda v: v / max(np.linalg.norm(v), 1e-6)

BASE = dict(p=(0, 0, -5), pr=(0, 0, 0), s=(0, 0, 0), h=(0, 0, 0),
            R=(24, 26, -34), RB=(-.15, .75, .65), RE=(-.35, .55, -.75),
            L=(-26, 22, -36), LB=(.3, .5, .75), LE=(.5, .8, -.3),
            fr=(15, -16, 0, 28, 0), fl=(-13, 14, 0, -8, 0), er=(.7, -.55, -.75), el=(-.7, -.55, -.75), air=0, two=0, grip=26)

def ortho(b, e, side):
    b = norm(C(b)); e = C(e); e = norm(e - b * e.dot(b))
    x, z = (-e, b) if side == "r" else (e, -b)
    return Rot.from_matrix(np.column_stack([x, np.cross(z, x), z]))

class Clip:
    """keys: list of (time 0..1, partial pose). Missing values carry over from the previous key."""
    def __init__(self, keys, length=1.0, loop=False, fingers=("fist", "fist"), base=None):
        self.len, self.loop, self.fingers = length, loop, fingers
        cur = dict(BASE, **(base or {})); ks = []
        for t, k in keys: cur = dict(cur, **k); ks.append((t, cur))
        self.t = np.array([k[0] for k in ks], float); self.k = [k[1] for k in ks]
        self.f = {n: self.curve([np.atleast_1d(np.array(k[n], float)) for k in self.k]) for n in ("p", "pr", "s", "h", "R", "L", "fr", "fl", "er", "el", "air", "two", "grip")}
        self.q = {s: self.rots([ortho(k[s.upper() + "B"], k[s.upper() + "E"], s) for k in self.k]) for s in "rl"}
    def curve(self, v):
        v = np.array(v)
        return PchipInterpolator(self.t, v) if len(self.t) > 1 else (lambda t: v[0])
    def rots(self, r):
        if len(r) == 1: return lambda t: r[0]
        s = Slerp(self.t, Rot.concatenate(r)); e = PchipInterpolator(self.t, self.t)
        if len(r) > 2:
            sp = RotationSpline(self.t, Rot.concatenate(r))
            return lambda t: Rot.concatenate([s(t), sp(t)]).mean([.35, .65])
        return s
    def at(self, t): return {n: f(t) for n, f in self.f.items()} | {"q" + s: q(t) for s, q in self.q.items()}

def limb(root, target, pole, l1, l2):
    d = target - root; n = np.linalg.norm(d); reach = min(n, (l1 + l2) * .995); d = norm(d); target = root + d * reach
    a = (l1 * l1 - l2 * l2 + reach * reach) / (2 * reach); h = np.sqrt(max(l1 * l1 - a * a, 0))
    side = norm(pole - d * pole.dot(d))
    return root + d * a + side * h, target, d, side

def solve(clip, t):
    k = clip.at(t); W = {}
    W["root"] = W0["root"]
    def turn(yaw, lean, roll): return Rot.from_euler("ZXY", [yaw, -lean, roll], degrees=True)
    pel = turn(*k["pr"]); W["pelvis"] = (W0["pelvis"][0] + C(k["p"]), pel * W0["pelvis"][1])
    s = k["s"]; prev = "pelvis"
    spine = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
    for i, b in enumerate(spine):
        r = pel * turn(*(np.array(s) * (i + 1) / 5)); q = r * W0[b][1]
        W[b] = (W[prev][0] + W[prev][1].apply(L0[b][0]), q); prev = b
    torso = pel * turn(*s)
    look = Rot.from_euler("ZX", [k["h"][0], -k["h"][1]], degrees=True)
    # The head mostly keeps facing forward while the torso twists.
    level = Slerp([0, 1], Rot.concatenate([torso, Rot.identity() if k["air"][0] < .5 else torso]))
    for b, a in (("neck_01", .3), ("neck_02", .55), ("head", .8)):
        W[b] = (W[prev][0] + W[prev][1].apply(L0[b][0]), level(a) * look ** a * W0[b][1]) if False else (W[prev][0] + W[prev][1].apply(L0[b][0]), level(a) * Rot.from_rotvec(look.as_rotvec() * a) * W0[b][1]); prev = b
    chest = W["spine_05"][0] + torso.apply(np.array([0, -2.5, 2.5]))
    hands = {}
    rq, lq = k["qr"], k["ql"]; rp = chest + C(k["R"]); lp = chest + C(k["L"])
    two = float(k["two"][0])
    if two > 0:  # The left hand joins the right one on the same shaft.
        shaft = rq.apply([0, 0, 1]); g = rp - shaft * float(k["grip"][0])
        lq2 = Rot.from_matrix(np.column_stack([-rq.apply([1, 0, 0]), rq.apply([0, 1, 0]), -shaft]))
        lp = lp + (g - lp) * two; lq = Slerp([0, 1], Rot.concatenate([lq, lq2]))(two)
    for s_, target, q in (("r", rp, rq), ("l", lp, lq)):
        sg = -1 if s_ == "r" else 1
        reach = target - chest
        raise_ = np.clip(reach[2] / 60, -.2, .8) * 22; fwd = np.clip(reach[1] / 60, -.3, 1) * 12
        cl = f"clavicle_{s_}"
        shrug = Rot.from_euler("YZ", [-sg * raise_, sg * fwd], degrees=True)
        W[cl] = (W["spine_05"][0] + W["spine_05"][1].apply(L0[cl][0]), torso * shrug * W0[cl][1])
        ua, la, ha = f"upperarm_{s_}", f"lowerarm_{s_}", f"hand_{s_}"
        sh = W[cl][0] + W[cl][1].apply(L0[ua][0])
        l1, l2 = np.linalg.norm(L0[la][0]), np.linalg.norm(L0[ha][0])
        el, tg, _, _ = limb(sh, target, torso.apply(C(k["er" if s_ == "r" else "el"])), l1, l2)
        d1, d2 = norm(el - sh), norm(tg - el); z = np.cross(d1, d2)
        z = norm(z) if np.linalg.norm(z) > 1e-3 else W[cl][1].apply([0, 0, 1])
        for b, at_, d in ((ua, sh, d1), (la, el, d2)):
            x = d * sg; W[b] = (at_, Rot.from_matrix(np.column_stack([x, np.cross(z, x), z])))
        W[ha] = (tg, q)
        rel = (L0[ha][1].inv() * W[la][1].inv() * W[ha][1])
        tw = rel.as_quat(); ang = 2 * np.arctan2(tw[0], tw[3]); ang = (ang + np.pi) % (2 * np.pi) - np.pi
        hands[s_] = ang
    for s_ in "rl":
        x, y, z, yaw, heel = k["f" + s_]
        fb, cb, tb = f"foot_{s_}", f"calf_{s_}", f"thigh_{s_}"
        hip = W["pelvis"][0] + W["pelvis"][1].apply(L0[tb][0])
        fr = turn(yaw, heel, 0)
        ground = C((x, y, W0[fb][0][2] + z)) + fr.apply([0, 0, 0]) + np.array([0, 0, 13 * np.sin(np.radians(max(heel, 0)))])
        air = float(k["air"][0])
        # In the air the foot target follows the pelvis.
        loc = W["pelvis"][0] + pel.apply(C((x, y, z - 78)))
        target = ground * (1 - air) + loc * air
        fq = Slerp([0, 1], Rot.concatenate([fr, pel * fr]))(air)
        l1, l2 = np.linalg.norm(L0[cb][0]), np.linalg.norm(L0[fb][0])
        pole = fq.apply([0, 1, .15]) + pel.apply([(-.12 if s_ == "r" else .12), .5, 0])
        kn, tg, _, _ = limb(hip, target, pole, l1, l2)
        d1, d2 = norm(kn - hip), norm(tg - kn); sg = 1 if s_ == "r" else -1
        zref = W0[tb][1].apply([0, 0, 1]); z = np.cross(d1, d2); z = norm(z) if np.linalg.norm(z) > 1e-3 else zref
        for b, at_, d in ((tb, hip, d1), (cb, kn, d2)):
            x_ = d * sg; W[b] = (at_, Rot.from_matrix(np.column_stack([x_, np.cross(z, x_), z])))
        W[fb] = (tg, fq * W0[fb][1])
        bb = f"ball_{s_}"; W[bb] = (tg + W[fb][1].apply(L0[bb][0]), W[fb][1] * L0[bb][1] if air > .5 else turn(yaw, min(heel, 0), 0) * W0[bb][1])
    out = {}
    for b, p in CH.items():
        q = W[p][1].inv() * W[b][1]; pos = L0[b][0] if b != "pelvis" else W[p][1].inv().apply(W[b][0] - W[p][0])
        out[b] = (pos, q)
    for s_ in "rl":
        for b, a in ((f"lowerarm_twist_01_{s_}", .75), (f"lowerarm_twist_02_{s_}", .35)):
            if b in L0: out[b] = (L0[b][0], Rot.from_rotvec([hands[s_] * a, 0, 0]) * L0[b][1])
        src = clip.fingers[0 if s_ == "r" else 1]
        for b in FINGERS:
            if not b.endswith("_" + s_): continue
            pose = IDLE if src == "open" else PISTOL
            use = b.replace("index", "middle") if src == "fist" and "metacarpal" not in b else b
            out[b] = (L0[b][0], Rot.from_quat(pose[use]["l"][3:]))
    return out, W

# --- Clips -------------------------------------------------------------------
# Blows land at 0.45 unless noted. Two-handed clips use two=1.
V = lambda *a: a
FEET = dict(fr=(15, -16, 0, 28, 0), fl=(-13, 14, 0, -8, 0))
STEP = dict(fr=(16, -26, 0, 30, 12), fl=(-12, 34, 0, -5, 0))
def swing(sign, two=0, low=0, big=1.0):
    """Horizontal sweep. sign +1 goes from right to left, -1 the other way."""
    g = sign; reach = 46 if two else 50
    R1 = (34, -2, 6) if g > 0 else (-26, 16, 8)
    R3 = (-30, 26, -22) if g > 0 else (46, 6, -14)
    y = 46 * big
    return [(0, dict(two=two)),
        (.24, dict(p=(3 * g, -6, -9), pr=(y * .45 * g, 2, 0), s=(y * .75 * g, 2, -4 * g), R=R1, RB=(.75 * g, -.55, .5), RE=(.3, .8, .2) if g > 0 else (-.3, .8, .2), L=(-22, 28, -22) if g > 0 else (-34, 6, -26), **FEET)),
        (.36, dict(p=(2 * g, 0, -10), pr=(y * .2 * g, 6, 0), s=(y * .5 * g, 6, 0), R=(36 * g, 24, -2), RB=(.95 * g, .2, .25), RE=(-.2 * g, .95, 0))),
        (.45, dict(p=(-1 * g, 9, -13), pr=(-y * .15 * g, 8, 0), s=(-y * .2 * g, 10, 0), R=(4 * g, reach, -12 - low), RB=(.12 * g, 1, 0), RE=(-g, .1, -.1), **STEP)),
        (.56, dict(p=(-3 * g, 11, -14), pr=(-y * .4 * g, 8, 0), s=(-y * .7 * g, 10, 3 * g), R=R3, RB=(-.95 * g, .25, -.15), RE=(-.35 * g, -.9, -.1), L=(-38, 0, -30) if g > 0 else (-28, 24, -28))),
        (.72, dict(p=(-2 * g, 8, -11), pr=(-y * .3 * g, 5, 0), s=(-y * .5 * g, 6, 2 * g), RB=(-.85 * g, -.35, .1), RE=(-.1 * g, -.8, -.4))),
        (1, dict(BASE, two=two))]
def chop(two, low=0):
    return [(0, dict(two=two)),
        (.27, dict(p=(1, -7, -4), pr=(12, -6, 0), s=(20, -12, -4), h=(0, 4, 0), R=(12, -4, 38), RB=(.15, -.75, .55), RE=(0, .5, .8), er=(.8, .3, -.3), el=(-.8, .4, -.2), L=(-24, 28, -10), **FEET)),
        (.37, dict(p=(0, 2, -7), pr=(6, 6, 0), s=(8, 4, 0), R=(9, 26, 30), RB=(.08, .2, 1), RE=(0, 1, -.2))),
        (.45, dict(p=(0, 13, -18 - low), pr=(-6, 16, 0), s=(-10, 20, 0), R=(4, 44, -16 - low), RB=(0, .95, -.15), RE=(0, -.2, -1), L=(-32, 4, -28), **STEP)),
        (.55, dict(p=(0, 15, -22 - low), s=(-14, 26, 0), R=(-2, 34, -34 - low), RB=(-.1, .8, -.6), RE=(0, -.6, -.8))),
        (.72, dict(p=(0, 12, -18), s=(-10, 18, 0))),
        (1, dict(BASE, two=two))]
HOLD2 = dict(R=(12, 28, -32), RB=(-.35, .35, .85), RE=(-.2, .9, -.3), two=1, grip=20)
SPINKEYS = [(0, {}), (.2, dict(pr=(40, 4, 0), s=(40, 4, 0), p=(0, 0, -12), R=(36, 0, -10), RB=(.9, -.4, .1), RE=(.3, .9, 0), L=(-30, 10, -20)))]
for i, a in enumerate(np.linspace(20, -330, 8)):
    c = np.radians(a); d = lambda r, f: (r * np.cos(c) + f * np.sin(c), -r * np.sin(c) + f * np.cos(c))
    hx, hy = d(16, 46); bx, by = d(.15, 1); ex, ey = d(-1, .1); lx, ly = d(-40, -8)
    SPINKEYS.append((.3 + i * .065, dict(pr=(a, 6, 0), s=(-14, 6, 0), p=(0, 4, -14), R=(hx, hy, -16), RB=(bx, by, .02), RE=(ex, ey, 0), L=(lx, ly, -14), er=(.7, -.4, -.5),
        fr=(*d(17, -18), 0, a + 20, 18), fl=(*d(-15, 16), 0, a - 8, 6))))
SPINKEYS.append((1, dict(BASE, pr=(-360, 0, 0), fr=(15, -16, 0, -332, 0), fl=(-13, 14, 0, -368, 0))))

CLIPS = {
 "Slash_R": Clip(swing(1)), "Slash_L": Clip(swing(-1)), "Slash_Down": Clip(chop(0)),
 "Heavy_Down": Clip(chop(1, 6), base=HOLD2), "Heavy_R": Clip(swing(1, 1, 4, 1.25), base=HOLD2), "Heavy_L": Clip(swing(-1, 1, 4, 1.25), base=HOLD2),
 "Stab": Clip([(0, {}), (.27, dict(p=(2, -9, -10), pr=(26, 2, 0), s=(34, 4, 0), R=(28, -6, -16), RB=(-.1, 1, .05), RE=(-.1, .05, -1), L=(-14, 40, -8), er=(.6, -1, .1))),
    (.45, dict(p=(-1, 20, -18), pr=(-14, 10, 0), s=(-30, 12, 0), R=(4, 60, -6), RB=(0, 1, 0), L=(-36, -8, -26), fr=(17, -34, 0, 32, 22), fl=(-11, 44, 0, -4, 0))),
    (.58, dict(p=(-1, 21, -18))), (1, dict(BASE))]),
 "Bash": Clip([(0, {}), (.26, dict(p=(0, -7, -12), pr=(-18, 6, 0), s=(-30, 8, 0), L=(-20, 14, -14), LB=(.05, .1, 1), LE=(1, .1, 0), el=(-1, -.3, -.4), R=(30, 8, -30))),
    (.45, dict(p=(0, 20, -14), pr=(18, 12, 0), s=(30, 12, 0), L=(-4, 50, -6), LB=(.1, .05, 1), LE=(1, .2, 0), R=(36, -10, -24), fr=(17, -32, 0, 30, 20), fl=(-11, 40, 0, -5, 0))),
    (.6, {}), (1, dict(BASE))]),
 "Cast_Up": Clip([(0, {}), (.3, dict(p=(0, -4, -2), pr=(4, -6, 0), s=(6, -12, 0), h=(0, -10, 0), R=(14, 24, 40), RB=(0, .1, 1), RE=(0, 1, 0), er=(1, .2, -.4), L=(-30, 26, 22), LB=(.3, .2, .9), LE=(0, .3, 1), el=(-1, .1, -.4))),
    (.45, dict(p=(0, 6, -14), s=(0, 14, 0), h=(0, 6, 0), R=(10, 42, -8), RB=(0, .12, 1), L=(-22, 46, -4), LE=(0, 1, .2))), (.64, {}), (1, dict(BASE))], fingers=("fist", "open")),
 "Cast_Fwd": Clip([(0, {}), (.27, dict(p=(2, -7, -8), pr=(22, 0, 0), s=(28, -2, 0), R=(26, 4, 2), RB=(.1, .15, 1), RE=(0, 1, 0), L=(-12, 30, -10), LB=(.6, 0, .8), LE=(.2, 1, .2))),
    (.45, dict(p=(-1, 13, -13), pr=(-10, 7, 0), s=(-16, 9, 0), R=(8, 54, 2), RB=(0, .55, .85), RE=(0, 1, -.5), L=(-32, 20, -18), **STEP)), (.62, {}), (1, dict(BASE))], fingers=("fist", "open")),
 "Spin": Clip(SPINKEYS),
 "Throw": Clip([(0, {}), (.28, dict(p=(3, -8, -7), pr=(30, -2, 0), s=(38, -6, -6), R=(26, -14, 22), RB=(.2, -.7, .7), RE=(0, .6, .7), er=(1, .1, -.1), L=(-14, 44, 2))),
    (.45, dict(p=(-1, 14, -13), pr=(-16, 10, 0), s=(-34, 16, 0), R=(8, 54, 4), RB=(0, .9, .3), RE=(0, .3, -.9), L=(-34, -4, -24), **STEP)), (.58, dict(R=(-8, 40, -26))), (1, dict(BASE))]),
 "Bow": Clip([(0, dict(pr=(-50, 0, 0), s=(-26, 0, 0), R=(16, 46, -14), RB=(0, .2, 1), RE=(0, 1, -.2), L=(-6, 34, -22), LB=(0, 0, 1), LE=(.4, .9, 0))),
    (.2, dict(R=(8, 54, 2), RB=(-.08, 0, 1), RE=(0, 1, 0), er=(1, -.1, -.3), L=(2, 38, 2), LB=(.1, 0, 1), LE=(0, 1, 0), el=(-1, -.1, .2))),
    (.54, dict(p=(0, -3, -7), L=(-12, -2, 6), s=(-32, -2, 0))), (.6, dict(L=(-14, -3, 6))), (.66, dict(L=(-26, -12, 4), R=(8, 55, 1))),
    (1, dict(BASE, pr=(-50, 0, 0), s=(-26, 0, 0), R=(16, 46, -14), RB=(0, .2, 1), RE=(0, 1, -.2), L=(-6, 34, -22), LB=(0, 0, 1), LE=(.4, .9, 0)))], fingers=("fist", "fist")),
 "Pistol": Clip([(0, dict(R=(3, 50, -3), RB=(0, .05, 1), RE=(0, 1, 0), L=(-2, 47, -8), LB=(.2, .1, 1), LE=(.45, .9, 0))), (.18, {}),
    (.27, dict(p=(0, -3, -5), s=(4, -5, 0), R=(5, 40, 7), RB=(0, -.55, .85), RE=(0, .85, .55), L=(-3, 40, 0))), (.45, dict(R=(3, 48, 0), RB=(0, -.1, 1), RE=(0, 1, .1))), (1, dict(p=(0, 0, -5), s=(0, 0, 0), R=(3, 50, -3), RB=(0, .05, 1), RE=(0, 1, 0), L=(-2, 47, -8)))], fingers=("trigger", "fist")),
 "Punch_R": Clip([(0, dict(R=(14, 26, -14), RB=(-.3, .1, 1), RE=(0, 1, .3), L=(-14, 32, -10), LB=(.3, .1, 1), LE=(0, 1, .3))), (.27, dict(p=(3, -6, -10), pr=(32, 3, 0), s=(36, 4, 0), R=(24, -6, -10), er=(.6, -1, -.2))),
    (.45, dict(p=(-1, 16, -14), pr=(-16, 10, 0), s=(-40, 10, 0), R=(2, 58, -2), RB=(-1, 0, .15), RE=(0, 1, 0), er=(1, -.2, -.3), L=(-18, 12, -12), **STEP)), (.56, {}), (1, dict(BASE, R=(14, 26, -14), RB=(-.3, .1, 1), RE=(0, 1, .3), L=(-14, 32, -10), LB=(.3, .1, 1), LE=(0, 1, .3)))]),
 "Punch_L": Clip([(0, dict(R=(14, 26, -14), RB=(-.3, .1, 1), RE=(0, 1, .3), L=(-14, 32, -10), LB=(.3, .1, 1), LE=(0, 1, .3))), (.27, dict(p=(-3, -5, -12), pr=(-28, 4, 0), s=(-32, 6, 0), L=(-26, 0, -26), el=(-.6, -1, -.4))),
    (.45, dict(p=(1, 14, -9), pr=(20, 4, 0), s=(38, 2, 0), L=(-2, 50, 12), LB=(1, 0, .3), LE=(0, .75, .7), el=(-1, 0, -.6), R=(18, 14, -10), fr=(15, -20, 0, 28, 14))), (.56, {}), (1, dict(BASE, R=(14, 26, -14), RB=(-.3, .1, 1), RE=(0, 1, .3), L=(-14, 32, -10), LB=(.3, .1, 1), LE=(0, 1, .3)))]),
 "GuardBreak": Clip([(0, {}), (.12, dict(p=(0, -14, -8), pr=(6, -8, 0), s=(14, -20, 0), h=(0, -14, 0), R=(48, -6, 10), RB=(.8, -.4, .4), RE=(.3, .6, .5), L=(-48, 0, 4), LB=(-.7, -.2, .6), LE=(-.3, .7, .5), fr=(17, -36, 0, 30, 0), fl=(-15, -2, 0, -10, -14))),
    (.4, dict(p=(2, -12, -24), pr=(8, 14, 0), s=(10, 26, 6), h=(0, 22, 0), R=(30, 18, -46), RB=(.3, .7, -.5), RE=(0, -.6, -.8), L=(-20, 26, -48), LB=(.2, .2, 1), LE=(.3, .6, -.7))), (.72, dict(p=(1, -10, -26), s=(6, 30, 4))), (1, dict(BASE))], length=1.5),
 "Death": Clip([(0, {}), (.10, dict(p=(1, -8, -6), pr=(8, -8, 0), s=(12, -18, 6), h=(0, -16, 0), R=(34, 6, -20), L=(-30, 12, -22))),
    (.34, dict(p=(2, -6, -50), pr=(6, 4, 0), s=(8, 22, 4), h=(0, 30, 0), fr=(13, -44, 2, 10, 62), fl=(-13, -38, 2, -10, 60), R=(24, 16, -46), RB=(.2, .9, -.1), RE=(-.2, .1, -1), L=(-20, 18, -48), LB=(.3, .2, .9), LE=(.2, .6, -.6))),
    (.50, dict(p=(2, -4, -52), pr=(8, 12, 0), s=(10, 30, 5), h=(0, 34, 0))),
    (.68, dict(p=(2, 14, -72), pr=(10, 66, 4), s=(8, 12, 2), h=(10, 0, 0), air=1, fr=(12, -8, 4, 14, 40), fl=(-13, -4, 6, -14, 40), R=(34, 24, -16), RB=(.9, .4, 0), RE=(0, 0, -1), L=(-28, 30, -14), LB=(.2, .9, 0), LE=(0, 0, -1), er=(1, -.2, .3), el=(-1, -.2, .3))),
    (.78, dict(p=(2, 18, -82), pr=(10, 88, 4), s=(6, -2, 0), h=(24, -4, 0), R=(38, 30, -8), L=(-32, 26, -8), fr=(13, -2, 0, 16, 50), fl=(-15, 0, 4, -20, 50))),
    (.84, dict(p=(2, 18, -80.5))), (.90, dict(p=(2, 18, -82))), (1, dict(p=(2, 18, -82)))], length=2.0, fingers=("fist", "open")),
 "Drink": Clip([(0, {}), (.22, dict(L=(-20, 24, -40), LB=(0, 0, 1), LE=(.4, .9, 0))), (.45, dict(p=(0, -2, -4), s=(4, -8, 0), h=(0, -22, 0), L=(-5, 17, 9), LB=(.35, -.75, .5), LE=(.8, .4, .2), el=(-1, .3, -.3))), (.72, {}), (1, dict(BASE))], length=1.15),
 "Rest": Clip([(0, {}), (.45, dict(p=(2, -8, -52), pr=(8, 6, 0), s=(0, 16, 0), h=(0, 16, 0), fr=(13, -46, 2, 12, 62), fl=(-15, 26, 0, -8, 0), R=(20, 32, -36), RB=(0, .1, 1), RE=(0, 1, 0), L=(-13, 34, -44), LB=(.8, 0, .4), LE=(.4, .7, -.4))), (1, dict(p=(2, -8, -53), s=(0, 18, 0)))], length=1.2, fingers=("fist", "open")),
 "Roll": Clip([(0, dict(p=(0, 0, -8))), (.12, dict(p=(0, 8, -40), pr=(0, 48, 0), s=(0, 34, 0), R=(18, 34, -34), L=(-18, 34, -34), air=.25, fr=(11, 2, 24, 0, 10), fl=(-11, 6, 24, 0, 10))),
    (.32, dict(p=(0, 6, -36), pr=(0, 150, 0), s=(0, 62, 0), h=(0, 30, 0), air=1, R=(16, 8, -30), L=(-16, 8, -30), fr=(10, 26, 38, 0, 10), fl=(-10, 30, 38, 0, 10))),
    (.55, dict(p=(0, 0, -70), pr=(0, 262, 0), s=(0, 58, 0), fr=(10, 30, 34, 0, 0), fl=(-10, 34, 30, 0, 0))), (.72, dict(p=(0, 0, -52), pr=(0, 338, 0), s=(0, 34, 0), h=(0, 0, 0), air=.35, fr=(13, -14, 0, 14, 16), fl=(-12, 16, 0, -4, 0))),
    (.86, dict(p=(0, 2, -26), pr=(0, 366, 0), s=(0, 16, 0), air=0, fr=(15, -18, 0, 26, 12))), (1, dict(BASE, pr=(0, 360, 0)))], length=.62),
}
def breathe(base, n=5, a=1.0, length=3.2, **k):
    ks = []
    for i in range(n):
        w = 1 - np.cos(2 * np.pi * i / (n - 1)); b = dict(BASE, **base)
        ks.append((i / (n - 1), dict(base, p=(b["p"][0] + .4 * a * np.sin(2 * np.pi * i / (n - 1)), b["p"][1], b["p"][2] - .5 * a * w), s=(b["s"][0], b["s"][1] - 1.0 * a * w, b["s"][2]), R=(b["R"][0], b["R"][1], b["R"][2] + .8 * a * w), L=(b["L"][0], b["L"][1], b["L"][2] + .8 * a * w))))
    return Clip(ks, length, True, **k)
CLIPS["Idle_Knight"] = breathe(dict(p=(0, 0, -7), pr=(10, 2, 0), s=(8, 4, 0), R=(24, 24, -36), RB=(-.2, .8, .45), RE=(-.2, .4, -.8), L=(-22, 28, -26), LB=(.15, .1, 1), LE=(.9, .4, 0), el=(-1, -.4, -.5)))
CLIPS["Block"] = breathe(dict(p=(0, -3, -14), pr=(22, 6, 0), s=(16, 8, 0), R=(18, 30, -14), RB=(-.75, .25, .6), RE=(.1, 1, .1), L=(-4, 36, -4), LB=(.05, .05, 1), LE=(1, .25, 0), el=(-1, .1, -.5), fr=(16, -22, 0, 34, 0), fl=(-12, 20, 0, -6, 0)), length=2.4)

def bake():
    out = {}
    for name, c in CLIPS.items():
        n = max(2, int(round(c.len * 30)) + 1); tr = {}
        for i in range(n):
            pose, _ = solve(c, i / (n - 1))
            for b, (p, q) in pose.items(): tr.setdefault(b, dict(p=[], q=[])); tr[b]["p"].append([round(float(v), 3) for v in p]); tr[b]["q"].append([round(float(v), 5) for v in q.as_quat()])
        for b in tr.values():  # Keep quaternions on the same side, for clean interpolation.
            for i in range(1, n):
                if np.dot(b["q"][i], b["q"][i - 1]) < 0: b["q"][i] = [-v for v in b["q"][i]]
        out["A_" + name] = dict(frames=n, fps=30, bones=tr)
    os.makedirs(f"{ROOT}/ArtSource/Anims", exist_ok=True); json.dump(out, open(f"{ROOT}/ArtSource/Anims/human.json", "w")); print("clips", len(out))

def preview(names, times=(0, .15, .27, .36, .45, .56, .75), path="Saved/anim_preview.png"):
    from PIL import Image, ImageDraw
    cw, ch = 210, 230; im = Image.new("RGB", (cw * len(times), ch * len(names)), "white"); dr = ImageDraw.Draw(im)
    view = Rot.from_euler("z", 35, degrees=True)
    for r, n in enumerate(names):
        for c, t in enumerate(times):
            _, W = solve(CLIPS[n], t)
            def pr(v): v = view.apply(v); return (c * cw + cw / 2 - v[0] * .95, r * ch + ch - 25 - (v[2] - .25 * v[1]) * .95)
            for b, p in CH.items():
                if b == "pelvis": continue
                dr.line([pr(W[p][0]), pr(W[b][0])], fill="red" if b.endswith("_r") else "blue" if b.endswith("_l") else "black", width=4)
            x, y = pr(W["head"][0] + W["head"][1].apply([8, 0, 0])); dr.ellipse([x - 10, y - 12, x + 10, y + 12], outline="black", width=2)
            h, q = W["hand_r"]; g = h + q.apply([-8, 3, 0]); dr.line([pr(g - q.apply([0, 0, 14])), pr(g + q.apply([0, 0, 85]))], fill="orange", width=3)
            h, q = W["hand_l"]; g = h + q.apply([8, -3, 0]); dr.line([pr(g), pr(g - q.apply([0, 0, 25]))], fill="green", width=3)
            dr.text((c * cw + 5, r * ch + 3), f"{n} {t}", fill="black")
    im.save(f"{ROOT}/{path}")
if __name__ == "__main__":
    if "--check" in sys.argv:
        for b, p in CH.items():  # The rig's limb convention must rebuild the reference pose.
            q = W0[p][1].inv() * W0[b][1]
            if (q * L0[b][1].inv()).magnitude() > .02: print("parent mismatch", b, p)
        for s in "lr":
            for a, b, c in ((f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"), (f"thigh_{s}", f"calf_{s}", f"foot_{s}")):
                d1, d2 = norm(W0[b][0] - W0[a][0]), norm(W0[c][0] - W0[b][0]); print(a, "x", np.round(W0[a][1].apply([1, 0, 0]).dot(d1), 2), "z", np.round(W0[a][1].apply([0, 0, 1]).dot(norm(np.cross(d1, d2))), 2))
        h, q = W0["hand_r"]; print("hand_r x,y,z", [np.round(q.apply(v), 2) for v in np.eye(3)])
        ph = PISTOL["hand_r"]["w"]; pq = Rot.from_quat(ph[3:]); print("pistol: fingers dir, thumb dir, y", [np.round(pq.apply(v), 2) for v in ([-1, 0, 0], [0, 0, 1], [0, 1, 0])], [np.round(pq.inv().apply(np.array(PISTOL[b]["w"][:3]) - ph[:3]), 1) for b in ("middle_02_r", "middle_03_r", "thumb_03_r")])
        print("twist", L0["lowerarm_twist_01_r"][0], L0["lowerarm_twist_02_r"][0])
    bake()
    if "--preview" in sys.argv: i = sys.argv.index("--preview"); preview(sys.argv[i + 1:] or ["Slash_R", "Slash_L", "Heavy_Down", "Stab"])
