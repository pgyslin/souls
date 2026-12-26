"""Authors the humanoid combat animations with a small keyframe + IK rig.

Everything is computed in Unreal component space (X left, Y forward, Z up), from the reference
pose dumped by ue_dump_pose.py. Poses are written with character axes: (right, forward, up), in cm.
Output: ArtSource/Anims/human.json and attacks.json, imported by ue_import_anims.py.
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
    def __init__(self, keys, length=1.0, loop=False, fingers=("fist", "fist"), base=None, turn=None, hop=None):
        # turn and hop move the whole body: degrees around the vertical axis, and cm of height, as (time, value) keys.
        self.turn, self.hop = [PchipInterpolator(*np.array(k, float).T) if k else None for k in (turn, hop)]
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
    two = float(np.clip(k["two"][0], 0, 1))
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
        air = float(np.clip(k["air"][0], 0, 1))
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
    if clip.turn is not None or clip.hop is not None:
        z = Rot.from_euler("z", float(clip.turn(t)) if clip.turn is not None else 0, degrees=True); up = np.array([0, 0, float(clip.hop(t)) if clip.hop is not None else 0])
        W = {b: v if b == "root" else (z.apply(v[0]) + up, z * v[1]) for b, v in W.items()}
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
            if src == "fist": use = use[:-1] + "r"  # Both hands close in the same way.
            curl = GRIP.get(b[-4:-2], 0) if src == "fist" and not b.startswith("thumb") and "metacarpal" not in b else 0
            out[b] = (L0[b][0], Rot.from_quat(pose[use]["l"][3:]) * Rot.from_rotvec([0, 0, -np.radians(curl)]))
    return out, W

GRIP = {"01": 16, "02": 12, "03": 22}  # Degrees added to the borrowed fist, which was loose.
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
# One stance per class. The weapon hangs beside the body and leaves the silhouette clear.
CLIPS["Idle_Chevalier"] = breathe(dict(p=(1, 0, -1.3), pr=(-6, 1, 0), s=(-6, 0, 0), h=(6, 0, 0), R=(35, 4, -45), RB=(.52, .66, -.55), RE=(-.25, .15, -.95), L=(-25, 24, -25), LB=(-.06, 0, 1), LE=(.36, .93, 0), er=(.9, -.6, -.2), el=(-.6, -.4, -1), fr=(14, -9, 0, 26, 0), fl=(-12, 10, 0, -14, 0)), length=4.2)
CLIPS["Idle_Clerc"] = breathe(dict(p=(-1, 0, -.8), pr=(3, -1, 0), s=(4, 0, 0), h=(-4, 3, 0), R=(27, 25, -26), RB=(.22, .12, .97), RE=(-.10, .98, -.10), L=(-29, 14, -38), LB=(-.08, .10, 1), LE=(.36, .92, -.12), er=(.9, -.5, -.6), el=(-.8, -.4, -.8), fr=(11, -2, 0, 20, 0), fl=(-10, 4, 0, -14, 0)), length=4.8)
CLIPS["Idle_ForgeAme"] = breathe(dict(p=(0, 1, -2.2), pr=(7, 1, 0), s=(8, 0, 0), h=(-9, 0, 0), R=(31, 26, -30), RB=(-.35, .12, .93), RE=(-.22, .95, .20), L=(-33, 10, -42), LB=(.35, .60, .70), LE=(.62, .30, -.72), er=(1, -.4, -.5), el=(-1, -.6, -.2), fr=(17, -2, 0, 28, 0), fl=(-16, 5, 0, -22, 0)), length=4.4)
CLIPS["Idle_Sorcier"] = breathe(dict(p=(1, 0, -.8), pr=(-4, 2, 0), s=(-5, 2, 0), h=(6, 6, 0), R=(36, 28, -40), RB=(-.04, .05, 1), RE=(.10, .99, 0), L=(-26, 24, -30), LB=(.55, .65, .52), LE=(-.55, .10, -.83), er=(.9, -.5, -.6), el=(-.8, -.5, -.7), fr=(10, -3, 0, 20, 0), fl=(-10, 6, 0, -16, 0)), length=5.0)
CLIPS["Idle_Moissonneur"] = breathe(dict(p=(0, 0, -1.4), pr=(5, 3, 0), s=(10, -4, 0), h=(4, -8, 0), R=(31, 17, -43), RB=(.09, .04, .99), RE=(.80, .60, 0), L=(-27, 24, -34), LB=(.70, .55, .30), LE=(-.30, .70, -.62), er=(1, -.4, -.5), el=(-1, -.5, -.6), fr=(12, -4, 0, 22, 0), fl=(-12, 7, 0, -18, 0)), length=5.2)
CLIPS["Idle_Chronarque"] = breathe(dict(p=(-1, 0, -.9), pr=(-5, 0, 0), s=(-8, 2, 0), h=(7, 2, 0), R=(33, 22, -36), RB=(.34, .30, .89), RE=(.05, .95, -.30), L=(-27, 34, -16), LB=(.92, -.10, .38), LE=(-.36, .20, .91), er=(.9, -.6, -.5), el=(-.9, -.4, -.8), fr=(9, -4, 0, 24, 0), fl=(-10, 8, 0, -16, 0)), length=4.0)
CLIPS["Idle_TisseFaille"] = breathe(dict(p=(1, 0, -1.0), pr=(6, 0, 0), s=(8, -2, 0), h=(-6, 5, 0), R=(31, 14, -44), RB=(.30, .52, -.80), RE=(.55, .66, .52), L=(-23, 36, -8), LB=(.62, -.25, .74), LE=(-.40, .55, .73), er=(1, -.5, -.4), el=(-.95, -.3, -.75), fr=(11, -5, 0, 22, 0), fl=(-10, 7, 0, -20, 0)), length=4.8)
CLIPS["Idle_Voleur"] = breathe(dict(p=(0, 1, -5.0), pr=(13, 3, 0), s=(9, 6, 0), h=(-14, -8, 0), R=(27, 27, -33), RB=(-.34, .74, .58), RE=(-.30, .52, -.80), L=(-27, 24, -30), LB=(.30, .86, -.40), LE=(.10, -.45, -.88), er=(1, -.5, -.3), el=(-1, -.5, -.3), fr=(13, -14, 0, 30, 0), fl=(-15, 13, 0, -18, 0)), length=3.6)
CLIPS["Idle_Gunslinger"] = breathe(dict(p=(2, 0, -1.6), pr=(12, 1, 0), s=(8, -2, 0), h=(-16, 6, 0), R=(29, 25, -30), RB=(-.04, .34, .94), RE=(-.10, .93, -.34), L=(-25, 17, -39), LB=(.35, .80, .30), LE=(.55, .15, -.80), er=(1, -.6, -.3), el=(-1, -.6, -.1), fr=(12, -9, 0, 26, 0), fl=(-13, 9, 0, -18, 0)), length=4.6, fingers=("trigger", "fist"))
CLIPS["Idle_Pisteur"] = breathe(dict(p=(1, 0, -1.6), pr=(5, 2, 0), s=(7, 3, 0), h=(-8, -7, 0), R=(35, 20, -33), RB=(-.06, .10, .99), RE=(.45, .88, -.06), L=(-28, 9, -41), LB=(.40, .62, .60), LE=(.60, .30, -.72), er=(1, -.5, -.4), el=(-1, -.6, -.2), fr=(12, -8, 0, 26, 0), fl=(-12, 9, 0, -16, 0)), length=4.4)
CLIPS["Idle_Guerrier"] = breathe(dict(p=(0, 1, -1.6), pr=(8, 0, 0), s=(6, 0, 0), h=(-10, 2, 0), R=(23, 26, -4), RB=(-.05, -.87, .49), RE=(-.20, .52, .83), L=(-28, 6, -39), LB=(.45, .55, .70), LE=(.72, .30, -.62), er=(.9, -.3, -.9), el=(-1, -.8, .1), fr=(17, -8, 0, 30, 0), fl=(-15, 9, 0, -20, 0)), length=4.6)
CLIPS["Block"] = breathe(dict(p=(0, -3, -14), pr=(22, 6, 0), s=(16, 8, 0), R=(18, 30, -14), RB=(-.75, .25, .6), RE=(.1, 1, .1), L=(-4, 36, -4), LB=(.05, .05, 1), LE=(1, .25, 0), el=(-1, .1, -.5), fr=(16, -22, 0, 34, 0), fl=(-12, 20, 0, -6, 0)), length=2.4)

# --- Entrances of the bosses. Two hands on a weapon planted in the ground: the blade points down and the left hand rests on the right one.
KNEEL = dict(p=(2, -6, -50), pr=(4, 6, 0), s=(0, 26, 0), h=(0, 30, 0), fr=(14, -42, 2, 12, 62), fl=(-15, 26, 0, -10, 0), R=(5, 36, -8), RB=(0, .06, -1), RE=(1, 0, 0), L=(-3, 37, 0), LB=(-.3, 0, -1), LE=(-1, .2, 0), er=(.8, -.2, -.4), el=(-.8, -.2, -.4), two=0, grip=20)
CLIPS["Intro_Vharn"] = Clip([(0, KNEEL), (.10, dict(s=(0, 28, 0), h=(0, 32, 0))), (.22, dict(s=(0, 18, 0), h=(0, 2, 0))),
    (.42, dict(p=(1, -2, -16), pr=(3, 6, 0), s=(0, 12, 0), h=(0, 4, 0), fr=(16, -24, 0, 24, 22), R=(6, 38, -20), L=(-2, 39, -12))),
    (.50, dict(p=(0, 0, -4), pr=(2, 0, 0), s=(0, -4, 0), h=(0, -8, 0), fr=(17, -14, 0, 28, 0), fl=(-15, 14, 0, -10, 0), R=(6, 36, -26), L=(-2, 37, -18))),
    (.62, dict(pr=(8, 0, 0), s=(10, -2, 0), h=(-6, 0, 0), R=(24, 30, -20), RB=(.5, .5, -.35), RE=(.5, .1, .8), L=(-24, 20, -34), LB=(.3, .5, .75), LE=(.5, .8, -.3), er=(.7, -.55, -.75), el=(-.7, -.55, -.75))),
    (.74, dict(p=(0, 2, -6), pr=(-4, 2, 0), s=(-8, -4, 0), h=(4, -4, 0), R=(34, 22, 14), RB=(.35, .3, .9), RE=(.2, .9, -.2), er=(1, -.2, -.3))),
    (.86, dict(p=(1, -2, -8), pr=(10, 4, 0), s=(14, 4, 0), h=(0, 4, 0), R=(30, 18, -2), RB=(.1, -.55, .8), RE=(.1, .8, .5), er=(.9, -.4, -.4))),
    (1, dict(p=(0, 0, -7), pr=(10, 2, 0), s=(8, 4, 0), R=(24, 24, -30), RB=(-.2, .8, .45), RE=(-.2, .4, -.8), L=(-22, 28, -26), LB=(.15, .1, 1), LE=(.9, .4, 0), el=(-1, -.4, -.5)))], length=4.6)
SLUMP = dict(p=(0, -4, -20), pr=(-6, 16, 3), s=(-6, 40, 6), h=(0, 40, 0), R=(20, 18, -54), RB=(.25, .5, -.75), RE=(0, .8, .5), L=(-24, 16, -56), LB=(.1, .3, .9), LE=(.6, .7, -.2), fr=(19, -12, 0, 32, 0), fl=(-18, 12, 0, -18, 0))
CLIPS["Intro_Osric"] = Clip([(0, SLUMP), (.08, dict(s=(-4, 38, 4))), (.13, dict(h=(22, 26, 0), s=(-2, 36, -5))), (.18, dict(h=(-16, 24, 0), s=(-6, 34, 5))), (.24, dict(h=(0, 6, 0), s=(0, 30, 0))),
    (.38, dict(p=(0, -2, -8), pr=(0, 2, 0), s=(0, -4, 0), h=(0, -12, 0), R=(28, 20, -40), RB=(.35, .85, -.1), RE=(0, .1, 1), L=(-34, 10, -40))),
    (.50, dict(p=(1, -6, -3), pr=(10, -8, 0), s=(14, -14, -3), h=(0, -4, 0), R=(12, -2, 40), RB=(.15, -.7, .6), RE=(0, .5, .8), er=(.8, .3, -.3), el=(-.8, .4, -.2), two=1)), (.56, dict(p=(1, -7, -2), s=(16, -17, -3))),
    (.62, dict(p=(0, 13, -24), pr=(-6, 18, 0), s=(-8, 24, 0), h=(0, 8, 0), R=(4, 42, -26), RB=(0, .9, -.4), RE=(0, -.4, -.9), fr=(17, -26, 0, 32, 14), fl=(-15, 34, 0, -8, 0))), (.72, dict(p=(0, 13, -26), s=(-8, 27, 0), h=(0, -6, 0))),
    (.84, dict(p=(0, 6, -12), pr=(0, 6, 0), s=(0, 2, 0), h=(0, -16, 0), two=0, R=(38, 12, -20), RB=(.6, .6, .3), RE=(.3, .2, -.9), er=(.8, -.5, -.4), L=(-44, 14, -14), LB=(-.4, .5, .7), LE=(-.3, .8, -.4), el=(-1, -.3, -.4))), (.91, dict(h=(0, -18, 0))),
    (1, dict(BASE))], length=5.0)
# --- Villagers
SIT = dict(p=(0, -6, -44), pr=(0, -4, 0), s=(0, 22, 0), h=(0, 12, 0), fr=(16, 30, 0, 12, 0), fl=(-14, 36, 0, -10, 0), R=(12, 30, -40), RB=(-.3, .3, .9), RE=(0, 1, -.2), L=(-12, 32, -42), LB=(.4, .3, .8), LE=(.3, .8, -.3))
CLIPS["Npc_Sit"] = breathe(SIT, length=4.0, fingers=("open", "open"))
CLIPS["Npc_Stand"] = breathe(dict(p=(0, 0, -3), pr=(6, 0, 1), s=(4, 6, -2), h=(0, 4, 0), R=(8, 24, -30), RB=(-.7, .2, .5), RE=(.2, 1, -.1), L=(-6, 27, -33), LB=(.7, .1, .5), LE=(.2, .9, -.3), fr=(12, -6, 0, 24, 0), fl=(-12, 6, 0, -14, 0)), length=4.4, fingers=("open", "open"))
CLIPS["Npc_Staff"] = breathe(dict(p=(1, 0, -4), pr=(-6, 2, 1), s=(-4, 8, -2), h=(0, 2, 0), R=(24, 32, -4), RB=(0, .06, 1), RE=(0, 1, 0), L=(-26, 8, -48), LB=(.1, .2, 1), LE=(.5, .8, -.1), fr=(13, -8, 0, 22, 0), fl=(-12, 8, 0, -14, 0)), length=4.2, fingers=("fist", "open"))
CLIPS["Npc_Pray"] = breathe(dict(KNEEL, s=(0, 20, 0), h=(0, 26, 0), R=(4, 24, -14), RB=(-.25, .3, 1), RE=(0, 1, -.3), L=(-4, 24, -14), LB=(.25, .3, 1), LE=(0, 1, -.3), er=(1, -.2, -.6), el=(-1, -.2, -.6)), length=4.6, fingers=("open", "open"))
CLIPS["Npc_Dummy"] = breathe(dict(p=(0, 0, 0), pr=(0, 0, 0), s=(0, 2, 0), h=(0, 14, 0), R=(68, 2, -2), RB=(0, 1, 0), RE=(0, 0, -1), L=(-68, 2, -2), LB=(0, 1, 0), LE=(0, 0, -1), er=(0, -1, -.2), el=(0, -1, -.2), fr=(9, 0, 0, 6, 0), fl=(-9, 0, 0, -6, 0)), a=.25, length=5.0, fingers=("open", "open"))
HAM = dict(p=(0, 0, -10), pr=(8, 8, 0), s=(6, 20, 0), h=(0, 16, 0), R=(12, 40, -34), RB=(-.1, .85, -.1), RE=(0, -.1, -1), L=(-14, 40, -38), LB=(.7, .5, .1), LE=(.1, .1, -1), fr=(16, -16, 0, 30, 0), fl=(-14, 16, 0, -8, 0))
CLIPS["Npc_Hammer"] = Clip([(0, HAM), (.12, dict(s=(12, 14, 0), R=(20, 24, 6), RB=(.05, .2, 1), RE=(0, 1, -.1))), (.20, dict(R=(20, 22, 10))), (.27, HAM), (.31, dict(R=(12, 40, -31), s=(6, 21, 0))), (.36, HAM),
    (.47, dict(s=(12, 14, 0), R=(20, 24, 6), RB=(.05, .2, 1), RE=(0, 1, -.1))), (.55, dict(R=(20, 22, 10))), (.62, HAM), (.66, dict(R=(12, 40, -31))), (.71, HAM), (.84, dict(s=(4, 17, 0), h=(8, 20, 0), L=(-12, 38, -34))), (1, HAM)], length=3.4, loop=True, fingers=("fist", "fist"))

# --- Attacks of the players: one set for each class -----------------------------------------------
def sph(az, el): a, e = np.radians(az), np.radians(el); return np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])
def cut(a, b, two=0, reach=1.0, lean=0, low=0, step=1, off=None, back=0, t=(.25, .36, .45, .56, .72), left=False, lead=1.0, end=None):
    """A cut on an arc around the chest, from the direction a to the direction b, both (degrees to the right, degrees up).
    The weapon trails behind the hand, lines up with the arm at the blow, then runs ahead of it."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; mid = a + d * .55; arc = [(a, 34, -55, 0), (a + d * .22, 40, -50, 0), (mid, 52, -4, 1), (b, 44, 30, 1), (b + d * .04, 36, 40, 1)]; ks = [(0, dict(two=two))]
    c = np.array([-6 if left else 6, 4, -10.]); n = np.hypot(*d)
    for (h, rad, lag, hit), T in zip(arc, t):
        p = c + sph(*h) * rad * (reach if hit else 1); w = h + d / n * lag * lead; bl = sph(*w); e = sph(*(w + d / n * 8)) - bl; yaw = np.clip(h[0], -80, 80) * (.55 if two else .45); el = h[1]
        k = {("L" if left else "R"): tuple(p), ("LB" if left else "RB"): tuple(bl), ("LE" if left else "RE"): tuple(e / np.linalg.norm(e)), "s": (yaw * .9, lean + (14 if hit else -4) - el * .12, -yaw * .06), "pr": (yaw * .35, 7 if hit else 1, 0), "p": (yaw * .03, 11 if hit else -6 - back, (-14 if hit else -8) - low * (1 if hit else .6)), "h": (0, el * -.05, 0)}
        if T == t[0]: k.update(FEET)
        if T == t[2] and step: k.update(STEP if step > 0 else dict(fr=(14, 32, 0, 6, 0), fl=(-15, -26, 0, -30, 12)))
        if off and T in off: k.update(off[T])
        ks.append((T, k))
    ks.append((1, dict(BASE, two=two, **(end or {})))); return ks
def join(x, y):
    """Adds the hand of one list of keys to another list with the same times."""
    return [(t, dict(k, **{n: v for n, v in m.items() if n in ("L", "LB", "LE", "el")})) for (t, k), (_, m) in zip(x, y)]
SH = {.25: dict(L=(-22, 26, -16), LB=(.05, .1, 1), LE=(1, .2, 0), el=(-1, -.3, -.4)), .45: dict(L=(-30, 12, -14), LB=(.1, .05, 1), LE=(.9, .5, 0))}   # Shield kept close, then opened.
def low_end(**k): return dict(BASE, **k)
A = {}
# Knight: measured cuts behind the shield, a thrust to finish.
A["Chev_L1"] = Clip(cut((78, 38), (-62, -30), off=SH)); A["Chev_L2"] = Clip(cut((-70, -34), (74, 26), off={.25: dict(L=(-32, 6, -16), LB=(.05, .1, 1), LE=(1, .2, 0)), .45: dict(L=(-36, -8, -18))}, step=-1))
A["Chev_L3"] = Clip([(0, {}), (.24, dict(p=(2, -9, -14), pr=(30, 4, 0), s=(34, 6, 0), R=(30, -8, 2), RB=(-.1, 1, -.08), RE=(0, -.1, -1), L=(-10, 40, -4), LB=(.05, .1, 1), LE=(1, .2, 0), el=(-1, -.2, -.4), er=(.8, -.8, .1))), (.36, dict(p=(1, 2, -15), R=(24, 10, 0))), (.45, dict(p=(-1, 24, -20), pr=(-18, 12, 0), s=(-34, 14, 0), R=(4, 62, -2), RB=(0, 1, -.03), L=(-36, 4, -14), fr=(17, -38, 0, 34, 24), fl=(-11, 48, 0, -4, 0))), (.58, dict(p=(-1, 25, -20))), (1, dict(BASE))])
A["Chev_H"] = Clip(cut((22, 96), (-6, -58), lean=4, low=12, back=5, off={.25: dict(L=(-14, 40, 14), LB=(.05, .1, 1), LE=(1, .2, 0), el=(-1, -.1, -.3)), .45: dict(L=(-38, -4, -20))}), hop=[(0, 0), (.24, 0), (.36, 15), (.45, 0), (1, 0)])
A["Chev_A"] = Clip([(0, {}), (.24, dict(p=(0, -10, -20), pr=(-26, 14, 0), s=(-34, 14, 0), L=(-22, 16, -6), LB=(.05, .1, 1), LE=(1, .1, 0), el=(-1, -.3, -.4), R=(34, 0, -34), RB=(.4, -.6, -.6))), (.38, dict(p=(0, 10, -22), L=(-16, 34, -4), fr=(14, 26, 0, 10, 0), fl=(-14, -24, 0, -20, 20))), (.45, dict(p=(0, 28, -18), pr=(20, 20, 0), s=(28, 16, 0), L=(-2, 54, 2), LB=(.08, -.1, 1), R=(42, -20, -26), fr=(17, -36, 0, 30, 24), fl=(-11, 46, 0, -5, 0))), (.62, dict(p=(0, 29, -19))), (1, dict(BASE))])
A["Chev_B"] = Clip([(0, {}), (.22, dict(p=(0, -2, -2), s=(0, -14, 0), h=(0, -16, 0), R=(10, 26, 44), RB=(0, .05, 1), RE=(1, 0, 0), L=(-30, 18, 30), LB=(.2, .1, 1), LE=(.9, .3, 0), er=(1, .2, -.3), el=(-1, .2, -.3))), (.33, dict(R=(8, 34, 30), RB=(0, .1, -1), RE=(1, 0, 0))), (.45, dict(KNEEL)), (.74, dict(s=(0, 20, 0), h=(0, 8, 0))), (1, dict(BASE))])
# Warrior: the whole body throws the greatsword.
W2 = dict(base=HOLD2)
A["Guer_L1"] = Clip(cut((104, 14), (-92, -10), 1, 1.05, lean=2, low=5), **W2); A["Guer_L2"] = Clip(cut((-88, -38), (84, 34), 1, 1.05, step=-1, low=3), **W2); A["Guer_L3"] = Clip(cut((16, 104), (-8, -56), 1, 1, low=12, back=5), hop=[(0, 0), (.25, 0), (.36, 18), (.45, 0), (1, 0)], **W2)
A["Guer_H"] = Clip(cut((40, 98), (-14, -60), 1, 1, low=16, back=4), turn=[(0, 0), (.12, 0), (.38, 330), (.45, 360), (1, 360)], hop=[(0, 0), (.16, 0), (.32, 34), (.45, 0), (1, 0)], **W2)
A["Guer_A"] = Clip(cut((96, 4), (-40, -6), 1, 1.1, low=8, t=(.18, .30, .45, .62, .74)), turn=[(0, 0), (.16, 20), (.30, -60), (.62, -680), (.76, -720), (1, -720)], **W2)
A["Guer_B"] = Clip([(0, {}), (.20, dict(p=(0, -4, -20), s=(0, 20, 0), R=(8, 30, -30), RB=(.1, .6, -.6), RE=(0, .7, .7))), (.33, dict(p=(0, -6, 0), pr=(0, -10, 0), s=(0, -20, 0), h=(0, -14, 0), R=(8, 2, 46), RB=(0, -.55, .85), RE=(0, .8, .5), er=(.8, .3, -.3), el=(-.8, .4, -.2))), (.45, dict(p=(0, 16, -44), pr=(0, 24, 0), s=(0, 30, 0), h=(0, -4, 0), R=(4, 40, -34), RB=(0, .85, -.5), RE=(0, -.5, -.85), fr=(17, -34, 2, 20, 50), fl=(-15, 34, 0, -8, 0))), (.66, dict(p=(0, 16, -46), s=(0, 33, 0))), (1, dict(BASE, two=1, **HOLD2) if False else dict(BASE, two=1))], hop=[(0, 0), (.2, 0), (.34, 42), (.45, 0), (1, 0)], **W2)
# Thief: both daggers work at once, low and close.
LOW = dict(p=(0, 2, -18), pr=(14, 8, 0), s=(8, 12, 0), R=(20, 30, -24), RB=(-.4, .9, .1), RE=(-.8, -.3, -.3), L=(-20, 34, -20), LB=(.4, .9, .1), LE=(.8, -.3, -.3))
def dual(a, b, c, d, **k): return Clip(join(cut(a, b, **{n: v for n, v in k.items() if n not in ("turn", "hop")}), cut(c, d, left=True, **{n: v for n, v in k.items() if n not in ("turn", "hop")})), base=LOW, turn=k.get("turn"), hop=k.get("hop"))
A["Vole_L1"] = dual((74, 30), (-56, -24), (-74, 30), (56, -20), low=8); A["Vole_L2"] = dual((-50, -26), (82, 20), (50, -26), (-82, 20), low=6, step=-1)
A["Vole_L3"] = dual((84, 6), (-50, 0), (30, 10), (-90, 0), low=10, turn=[(0, 0), (.14, 0), (.42, -350), (.47, -360), (1, -360)])
A["Vole_H"] = Clip([(0, {}), (.27, dict(p=(0, -12, -30), pr=(0, 18, 0), s=(0, 18, 0), h=(0, -20, 0), R=(30, -12, -10), RB=(-.1, 1, .1), RE=(-1, 0, 0), L=(-30, -12, -10), LB=(.1, 1, .1), LE=(1, 0, 0), er=(.9, -.6, .2), el=(-.9, -.6, .2))), (.45, dict(p=(0, 30, -26), pr=(0, 26, 0), s=(0, 14, 0), h=(0, -26, 0), R=(7, 60, 2), RB=(-.05, 1, .05), L=(-7, 60, -6), LB=(.05, 1, 0), fr=(16, -44, 2, 20, 40), fl=(-12, 46, 0, -5, 0))), (.56, dict(R=(40, 36, 0), RB=(.7, .7, 0), L=(-40, 36, -6), LB=(-.7, .7, 0))), (1, dict(BASE))], base=LOW)
A["Vole_A"] = Clip([(0, {}), (.26, dict(p=(4, -8, -34), pr=(40, 20, 0), s=(38, 16, 0), h=(-10, -16, 0), R=(20, -10, 20), RB=(-.2, .5, -.8), RE=(0, .8, .5), er=(1, -.2, .2), L=(-16, 34, -10), LB=(.9, .3, .1), LE=(.2, .9, 0))), (.45, dict(p=(-2, 22, -20), pr=(-24, 14, 0), s=(-36, 20, 0), R=(-4, 50, -4), RB=(-.2, .55, -.8), RE=(0, -.8, -.6), L=(-34, 4, -6), LB=(-.6, .6, .4), **STEP)), (.58, dict(R=(-14, 38, -30))), (1, dict(BASE))], base=LOW)
A["Vole_B"] = Clip([(0, {}), (.26, dict(p=(0, -8, -16), pr=(0, 4, 0), s=(20, 0, 0), R=(-14, 26, 8), RB=(-.8, .2, .5), RE=(0, .8, .5), L=(16, 28, -4), LB=(.8, .2, .5), LE=(0, .8, .5), er=(1, .2, 0), el=(-1, .2, 0))), (.45, dict(p=(0, 12, -14), s=(-6, 14, 0), R=(44, 40, 8), RB=(.6, .8, 0), RE=(.4, -.4, .8), L=(-44, 40, 4), LB=(-.6, .8, 0), LE=(-.4, -.4, .8), **STEP)), (.60, dict(R=(50, 24, 0), L=(-50, 24, -4))), (1, dict(BASE))], base=LOW)
# Tracker: the bow is drawn standing, kneeling, and in the air.
AIM = dict(pr=(-50, 0, 0), s=(-26, 0, 0), R=(16, 46, -14), RB=(0, .2, 1), RE=(0, 1, -.2), L=(-6, 34, -22), LB=(0, 0, 1), LE=(.4, .9, 0))
def shot(draw=.54, tilt=0, el=0, k=None, pull=-3, end=None, **m):
    c, s_ = np.cos(np.radians(el)), np.sin(np.radians(el)); f = lambda x, r, z=2: (x, r * c - z * s_ * .3, r * s_ + z); up = (np.sin(np.radians(tilt)) - .08, -s_, np.cos(np.radians(tilt)) * c + .02); k = k or {}
    return Clip([(0, dict(AIM)), (.2, dict(R=f(8, 54), RB=up, RE=(0, c, s_), er=(1, -.1, -.3), L=f(2, 38), LB=up, LE=(0, c, s_), el=(-1, -.1, .2), h=(0, -el * .5, 0), **k)), (draw, dict(p=(0, -3, k.get("p", (0, 0, -7))[2]), L=f(-12, pull, 6), s=(-32, -2 - el * .35, 0))), (.6, dict(L=f(-14, pull - 1, 6))), (.66, dict(L=(-34, -16, 2), R=f(8, 56, 1))), (1, dict(BASE, **dict(AIM, **(end or {}))))], base=AIM, **m)
A["Pist_L1"] = shot(tilt=8); A["Pist_L2"] = shot(tilt=42, k=dict(p=(0, 4, -20), fl=(-14, 34, 0, -8, 0), fr=(17, -26, 0, 40, 10))); A["Pist_L3"] = shot(tilt=-14, k=dict(p=(0, -6, -8)), hop=[(0, 0), (.3, 0), (.5, 30), (.6, 30), (.76, 0), (1, 0)])
A["Pist_H"] = shot(draw=.42, tilt=4, pull=-9, k=dict(p=(0, 0, -46), pr=(-44, 4, 0), fr=(15, -34, 2, 40, 58), fl=(-14, 30, 0, -10, 0)))
A["Pist_A"] = shot(tilt=84, el=-14, k=dict(p=(0, 6, -28), fl=(-20, 34, 0, -14, 0), fr=(20, -26, 0, 44, 14))); A["Pist_B"] = shot(tilt=6, el=58, k=dict(p=(0, 2, -14), fl=(-16, 20, 0, -8, 0), fr=(17, -22, 0, 40, 0)))
# Sorcerer: the staff writes in the air, the free hand gives the order.
OPEN = ("fist", "open"); PALM = dict(LB=(0, .1, 1), LE=(0, 1, .2))
A["Sorc_L1"] = Clip([(0, {}), (.26, dict(p=(2, -6, -8), pr=(24, 0, 0), s=(28, -4, 0), R=(32, 6, 8), RB=(.25, -.35, .9), RE=(0, .9, .3), L=(-8, 38, 0), **PALM)), (.45, dict(p=(-1, 14, -13), pr=(-12, 8, 0), s=(-20, 10, 0), R=(10, 54, 6), RB=(-.05, .75, .65), RE=(0, .6, -.8), L=(-34, 6, -14), **STEP)), (.6, {}), (1, dict(BASE))], fingers=OPEN)
A["Sorc_L2"] = Clip([(0, {}), (.26, dict(p=(-3, -5, -10), pr=(-26, 2, 0), s=(-34, 2, 0), R=(-12, 30, -10), RB=(-.8, .1, .6), RE=(.2, .9, 0), L=(-32, 0, -10), LB=(-.2, .1, 1), LE=(0, 1, 0), el=(-1, -.6, 0))), (.45, dict(p=(1, 13, -13), pr=(16, 6, 0), s=(30, 8, 0), R=(44, 18, -4), RB=(.7, .1, .7), RE=(.6, .7, 0), L=(-2, 56, 4), fr=(14, 32, 0, 6, 0), fl=(-15, -26, 0, -30, 12), **PALM)), (.6, {}), (1, dict(BASE))], fingers=OPEN)
A["Sorc_L3"] = Clip([(0, {}), (.16, dict(R=(26, 24, 10), RB=(.8, .1, .5))), (.24, dict(p=(0, -6, -3), s=(8, -14, 0), h=(0, -12, 0), R=(8, 14, 46), RB=(0, -.8, .5), RE=(0, .5, .8), er=(1, .2, -.3))), (.32, dict(R=(2, 18, 46), RB=(-.8, 0, .5))), (.38, dict(R=(8, 34, 36), RB=(0, .5, .85), RE=(0, .9, -.4))), (.45, dict(p=(0, 15, -16), pr=(0, 12, 0), s=(-8, 18, 0), R=(6, 54, -4), RB=(0, .95, .25), RE=(0, .2, -1), L=(-32, 30, 10), LB=(-.2, .2, 1), LE=(0, 1, .3), **STEP)), (.62, {}), (1, dict(BASE))], fingers=OPEN)
A["Sorc_H"] = Clip([(0, {}), (.30, dict(p=(4, -12, -18), pr=(44, 2, 0), s=(36, 0, 0), R=(34, -10, -4), RB=(-.1, .95, .25), RE=(0, .2, -1), L=(-4, 36, -4), LB=(.7, .3, .5), LE=(.2, .9, 0))), (.45, dict(p=(-1, 24, -20), pr=(-14, 12, 0), s=(-26, 12, 0), R=(8, 58, 0), RB=(0, .97, .2), RE=(0, .2, -1), L=(-14, 48, 12), LB=(-.3, .1, 1), LE=(0, 1, .1), fr=(17, -36, 0, 34, 22), fl=(-11, 44, 0, -4, 0))), (.66, dict(p=(-1, 20, -20), s=(-22, 6, 0))), (1, dict(BASE))], fingers=OPEN)
A["Sorc_A"] = Clip([(0, {}), (.2, dict(p=(0, 0, -14), s=(0, 16, 0), h=(0, 14, 0), R=(20, 34, -20), RB=(.5, .2, .8), L=(-20, 34, -20), LB=(-.5, .2, .8), LE=(0, .8, .5))), (.38, dict(p=(0, 0, 0), s=(0, -14, 0), h=(0, -14, 0), R=(40, 14, 34), RB=(.35, 0, .95), RE=(0, 1, 0), L=(-44, 14, 34), LB=(-.35, 0, .95), LE=(0, .9, .4), er=(1, -.1, -.3), el=(-1, -.1, -.3))), (.45, dict(p=(0, 6, -10), s=(0, 12, 0), h=(0, 0, 0), R=(30, 46, 6), RB=(.2, .5, .85), L=(-30, 48, 8), LB=(-.2, .1, 1), LE=(0, 1, 0))), (.66, {}), (1, dict(BASE))], fingers=OPEN, hop=[(0, 0), (.2, 0), (.38, 22), (.5, 16), (.66, 0), (1, 0)])
A["Sorc_B"] = Clip([(0, {}), (.18, dict(p=(0, -2, -2), s=(0, -12, 0), h=(0, -24, 0), R=(22, 14, 44), RB=(0, 0, 1), RE=(0, 1, 0), L=(-30, 10, 46), LB=(-.2, 0, 1), LE=(0, .5, .8), er=(1, .1, -.3), el=(-1, .1, -.3))), (.36, dict(s=(0, -18, 0), R=(24, 12, 48), L=(-32, 8, 50), LE=(0, 0, 1))), (.45, dict(p=(0, 10, -24), pr=(0, 14, 0), s=(0, 26, 0), h=(0, 10, 0), R=(20, 40, -26), RB=(0, .1, 1), RE=(0, 1, 0), L=(-20, 48, -30), LB=(0, .9, .3), LE=(0, -.3, -.9), fr=(17, -28, 0, 30, 16), fl=(-15, 26, 0, -8, 0))), (.68, {}), (1, dict(BASE))], fingers=OPEN, hop=[(0, 0), (.14, 0), (.32, 30), (.38, 30), (.45, 0), (1, 0)])
# Cleric: heavy arm, upright back, open hand to the sky.
A["Cler_L1"] = Clip(cut((36, 78), (-34, -40), low=3, off=SH)); A["Cler_L2"] = Clip(cut((-76, 24), (70, -24), step=-1, off={.25: dict(L=(-30, 2, -20)), .45: dict(L=(-24, 26, -10), LB=(.05, .1, 1), LE=(1, .2, 0))}))
A["Cler_L3"] = Clip(cut((48, -66), (-20, 64), low=-2, lean=4, off={.25: dict(p=(3, -4, -28)), .45: dict(p=(0, 14, -4))}), hop=[(0, 0), (.36, 0), (.5, 9), (.62, 0), (1, 0)]); A["Cler_H"] = Clip(cut((14, 108), (0, -62), 1, .98, low=16, back=4), hop=[(0, 0), (.24, 0), (.36, 24), (.45, 0), (1, 0)], base=HOLD2)
A["Cler_A"] = Clip([(0, {}), (.22, dict(KNEEL, R=(24, 26, -40), RB=(.2, .9, -.3), RE=(0, -.3, -.9), L=(-4, 26, -8), LB=(.1, .2, 1), LE=(.9, .3, 0), h=(0, 26, 0))), (.45, dict(p=(1, 0, -10), pr=(0, -2, 0), s=(0, -16, 0), h=(0, -26, 0), fr=(15, -16, 0, 28, 0), fl=(-13, 14, 0, -8, 0), R=(40, 14, 26), RB=(.3, 0, .95), RE=(0, 1, 0), L=(-40, 18, 30), LB=(-.3, .1, .95), LE=(.6, .6, .3), er=(1, 0, -.4), el=(-1, 0, -.4))), (.7, {}), (1, dict(BASE))])
A["Cler_B"] = Clip([(0, {}), (.26, dict(p=(1, -6, 0), pr=(10, -4, 0), s=(12, -16, 0), h=(0, -26, 0), R=(12, 12, 50), RB=(0, .05, 1), RE=(0, 1, 0), er=(1, .2, -.2), L=(-26, 24, -20), LB=(.05, .1, 1), LE=(1, .2, 0))), (.36, {}), (.45, dict(p=(0, 15, -15), pr=(-8, 12, 0), s=(-14, 14, 0), h=(0, 0, 0), R=(8, 56, 6), RB=(0, .98, .1), RE=(0, .1, -1), L=(-38, 6, -16), **STEP)), (.68, {}), (1, dict(BASE))])
# Gunslinger: from the hip, over the arm, in a spin.
GUN = dict(R=(3, 50, -3), RB=(0, .05, 1), RE=(0, 1, 0), L=(-2, 47, -8), LB=(.2, .1, 1), LE=(.45, .9, 0)); TR = dict(fingers=("trigger", "fist"))
def fire(aim, kick, pre=None, end=None, **m):
    """Weapon ready at 0.18, shot at 0.2, recoil right after."""
    return Clip([(0, dict(GUN)), (.10, dict(pre or {})), (.18, dict(aim)), (.27, dict(kick)), (.48, dict(aim)), (1, dict(BASE, **GUN))], base=GUN, **TR, **m)
A["Guns_L1"] = fire(dict(pr=(-34, 0, 0), s=(-24, 0, 0), R=(10, 58, 2), L=(-34, -4, -22)), dict(s=(-18, -6, 0), R=(14, 46, 16), RB=(0, -.6, .8), RE=(0, .8, .6)))
A["Guns_L2"] = fire(dict(p=(0, 4, -18), pr=(16, 6, 0), s=(10, 8, 0), R=(26, 36, -26), L=(16, 36, -16), LB=(.8, .2, .4), LE=(.2, 1, 0), fl=(-16, 24, 0, -10, 0)), dict(s=(14, 0, 0), R=(27, 26, -20), RB=(0, -.45, .9), RE=(0, .9, .45), L=(20, 18, -8)))
A["Guns_L3"] = fire(dict(p=(0, 6, -14), s=(-10, 8, 0), R=(0, 58, 4), RB=(-1, 0, .1), RE=(0, 1, 0), L=(-38, 6, 0), **STEP), dict(s=(-2, -10, 0), R=(6, 42, 22), RB=(-.9, -.4, .2), RE=(0, .7, .7)), dict(R=(16, 34, -6)), turn=[(0, 0), (.17, -360), (1, -360)])
A["Guns_H"] = fire(dict(p=(0, 6, -26), pr=(0, 12, 0), s=(0, 12, 0), R=(2, 52, 4), fr=(18, -34, 0, 34, 0), fl=(-16, 32, 0, -8, 0)), dict(p=(0, -14, -14), pr=(0, -10, 0), s=(0, -20, 0), h=(0, 8, 0), R=(6, 26, 40), RB=(0, -.95, .25), RE=(0, .25, .95), L=(-24, 26, 26), LB=(-.3, 0, 1)))
A["Guns_A"] = Clip([(0, dict(GUN)), (.18, dict(p=(0, 2, -22), pr=(24, 6, 0), s=(14, 8, 0), R=(24, 38, -22), L=(18, 34, -8), LB=(.9, .1, .3), LE=(.2, 1, 0), fl=(-16, 26, 0, -10, 0)))] + [(.22 + i * .045, dict(R=(24, 33 if i % 2 else 38, -16 if i % 2 else -22), RB=(0, -.25 if i % 2 else 0, 1), RE=(0, 1, .25 if i % 2 else 0), L=(21, 22 if i % 2 else 38, -4 if i % 2 else -10))) for i in range(9)] + [(1, dict(BASE, **GUN))], base=GUN, **TR)
A["Guns_B"] = Clip([(0, dict(GUN)), (.26, dict(p=(-2, -6, -18), pr=(-24, 4, 0), s=(-26, 8, 0), R=(26, 34, -4), L=(-26, -22, -30), LB=(0, .8, -.3), LE=(1, 0, 0), el=(-.7, -.8, .1))), (.45, dict(p=(1, 14, -10), pr=(16, -2, 0), s=(24, -6, 0), h=(0, -10, 0), L=(-8, 50, 22), LB=(0, .4, .9), LE=(1, 0, 0), R=(34, 8, -14), fr=(14, 30, 0, 6, 0), fl=(-15, -24, 0, -30, 12))), (.6, dict(L=(-6, 38, 36))), (1, dict(BASE, **GUN))], base=GUN, fingers=("trigger", "open"))
# Rift weaver: the blade opens the air, never twice in the same place.
A["Tiss_L1"] = Clip(cut((66, -58), (-46, 52), low=6, off={.25: dict(L=(-30, 16, -6)), .45: dict(L=(-40, -10, -10))})); A["Tiss_L2"] = Clip(cut((-60, 48), (66, -46), step=-1, low=6), hop=[(0, 0), (.25, 0), (.36, 10), (.46, 0), (1, 0)])
A["Tiss_L3"] = Clip(cut((90, 0), (-36, 6), reach=1.12, low=10), turn=[(0, 0), (.12, 0), (.40, -348), (.46, -360), (1, -360)], hop=[(0, 0), (.14, 0), (.28, 14), (.42, 0), (1, 0)])
A["Tiss_H"] = Clip(cut((-86, 6), (92, 0), low=20, reach=1.1, step=-1, off={.25: dict(L=(-6, 30, -8), LB=(.9, .2, 0), LE=(0, .6, .7)), .45: dict(L=(-44, 0, 8))}))
A["Tiss_A"] = Clip(cut((98, -30), (-84, 10), low=26, reach=1.1, lead=.8, off={.45: dict(L=(-40, -20, 10), p=(-2, 24, -34), fr=(18, -48, 2, 34, 44), fl=(-12, 40, 0, -4, 0))}))
A["Tiss_B"] = Clip([(0, {}), (.28, dict(p=(0, -4, -20), pr=(0, 8, 0), s=(0, 22, 0), h=(0, 16, 0), R=(6, 44, -4), RB=(-.2, .2, .95), RE=(-1, 0, -.2), L=(-6, 44, -4), LB=(0, .3, 1), LE=(0, .9, -.2), er=(1, -.1, 0), el=(-1, -.1, 0))), (.36, {}), (.45, dict(p=(0, -8, -8), pr=(0, -6, 0), s=(0, -16, 0), h=(0, -14, 0), R=(58, 14, 10), RB=(.7, .1, .7), RE=(0, 1, 0), L=(-58, 14, 10), LB=(-.7, .1, .7), LE=(0, .9, .3))), (.70, {}), (1, dict(BASE))], fingers=OPEN)
# Forge soul: a boxer with a steam engine on one arm.
BOX = dict(p=(0, 0, -12), R=(14, 26, -14), RB=(-.3, .1, 1), RE=(0, 1, .3), L=(-14, 32, -10), LB=(.3, .1, 1), LE=(0, 1, .3))
A["Forg_L1"] = Clip([(0, {}), (.25, dict(p=(3, -6, -16), pr=(36, 4, 0), s=(42, 4, 0), R=(38, -4, -4), RB=(-.2, .1, 1), RE=(.4, .9, 0), er=(1, -.6, 0))), (.45, dict(p=(-2, 14, -16), pr=(-22, 8, 0), s=(-52, 8, 4), R=(-10, 48, 0), RB=(-.1, .1, 1), RE=(-.9, .5, 0), er=(1, .1, .1), L=(-20, 14, -8), **STEP)), (.56, dict(R=(-26, 34, -4), s=(-60, 10, 4))), (1, dict(BASE, **BOX))], base=BOX)
A["Forg_L2"] = Clip([(0, {}), (.25, dict(p=(-3, -3, -18), pr=(-30, 6, 0), s=(-46, 12, 0), R=(-20, 26, -6), RB=(.1, .1, 1), RE=(-.9, .3, 0), L=(-28, 6, -20))), (.45, dict(p=(2, 12, -13), pr=(24, 4, 0), s=(38, 0, 0), R=(44, 32, 6), RB=(-.1, .1, 1), RE=(.7, .7, 0), er=(1, -.3, -.1), L=(-22, 24, -8), fr=(14, 32, 0, 6, 0), fl=(-15, -26, 0, -30, 12))), (.56, dict(R=(50, 14, 4))), (1, dict(BASE, **BOX))], base=BOX)
A["Forg_L3"] = Clip([(0, {}), (.27, dict(p=(1, -6, -2), pr=(8, -8, 0), s=(14, -18, 0), h=(0, -8, 0), R=(12, 4, 50), RB=(-.9, 0, .3), RE=(0, -.3, .9), L=(-6, 8, 48), LB=(.9, 0, .3), LE=(0, -.3, .9), er=(1, .3, -.2), el=(-1, .3, -.2))), (.45, dict(p=(0, 15, -26), pr=(0, 20, 0), s=(-4, 28, 0), h=(0, -8, 0), R=(6, 42, -26), RB=(-1, 0, 0), RE=(0, .5, -.9), L=(-6, 40, -26), LB=(1, 0, 0), LE=(0, .5, -.9), **STEP)), (.62, dict(p=(0, 15, -29))), (1, dict(BASE, **BOX))], base=BOX, hop=[(0, 0), (.24, 0), (.36, 16), (.45, 0), (1, 0)])
A["Forg_H"] = Clip([(0, {}), (.30, dict(p=(4, -6, -36), pr=(34, 14, 0), s=(40, 20, 8), h=(0, -14, 0), R=(30, -8, -40), RB=(-.4, -.6, .5), RE=(0, .4, -.9), er=(.7, -.9, 0), fl=(-16, 24, 0, -10, 0), fr=(18, -20, 0, 36, 10))), (.45, dict(p=(-1, 16, 0), pr=(-18, -4, 0), s=(-34, -16, 0), h=(0, -16, 0), R=(4, 38, 40), RB=(-.9, -.2, 0), RE=(0, .25, 1), er=(.8, .4, -.5), L=(-26, 4, -26))), (.58, dict(R=(2, 28, 48))), (1, dict(BASE, **BOX))], base=BOX, hop=[(0, 0), (.36, 0), (.48, 26), (.64, 0), (1, 0)])
A["Forg_A"] = Clip([(0, {}), (.28, dict(p=(2, -10, -16), pr=(20, -4, 0), s=(20, -10, 0), R=(26, 0, -18), RB=(-.3, .2, 1), RE=(0, 1, 0), L=(18, 20, -14), LB=(.6, .2, .8), LE=(.2, .9, 0))), (.45, dict(p=(0, 14, -22), pr=(0, 14, 0), s=(0, 14, 0), R=(4, 54, -4), RB=(-1, .1, .1), RE=(0, 1, 0), L=(4, 34, -10), fr=(18, -34, 0, 34, 0), fl=(-16, 34, 0, -8, 0))), (.78, dict(p=(0, 10, -22), s=(6, 10, 0))), (1, dict(BASE, **BOX))], base=BOX)
A["Forg_B"] = Clip([(0, {}), (.2, dict(p=(0, 0, -26), s=(0, 24, 0), h=(0, 10, 0), R=(18, 14, -34), L=(-18, 14, -34))), (.36, dict(p=(0, 0, 0), s=(0, -20, 0), h=(0, -20, 0), R=(26, 0, 48), RB=(-.8, 0, .4), RE=(0, -.2, 1), L=(-26, 0, 48), LB=(.8, 0, .4), LE=(0, -.2, 1), er=(1, .2, 0), el=(-1, .2, 0))), (.45, dict(p=(0, 10, -50), pr=(0, 26, 0), s=(0, 30, 0), h=(0, -10, 0), R=(16, 36, -40), RB=(-1, 0, 0), RE=(0, .2, -1), L=(-16, 36, -40), LB=(1, 0, 0), LE=(0, .2, -1), fr=(18, -34, 2, 20, 56), fl=(-18, 28, 0, -14, 0))), (.70, dict(p=(0, 10, -52))), (1, dict(BASE, **BOX))], base=BOX, hop=[(0, 0), (.2, 0), (.35, 40), (.45, 0), (1, 0)])
# Echo reaper: long circles that come back towards the body.
A["Mois_L1"] = Clip(cut((112, 20), (-84, -22), 1, 1.1, low=6, lead=1.2), **W2); A["Mois_L2"] = Clip(cut((-96, -14), (98, 16), 1, 1.1, low=6, step=-1, lead=1.2), **W2)
A["Mois_L3"] = Clip(cut((70, 84), (-60, -44), 1, 1.05, low=12, lead=1.3), turn=[(0, 0), (.08, 0), (.36, -340), (.45, -360), (1, -360)], **W2)
A["Mois_H"] = Clip(cut((100, 26), (-60, -12), 1, 1.1, low=14, t=(.20, .32, .45, .60, .74)), turn=[(0, 0), (.14, 30), (.45, -360), (.6, -690), (.78, -720), (1, -720)], hop=[(0, 0), (.24, 0), (.42, 14), (.60, 0), (1, 0)], **W2)
A["Mois_A"] = Clip([(0, {}), (.26, dict(p=(4, -4, -30), pr=(40, 14, 0), s=(46, 16, 0), R=(44, 10, -26), RB=(.85, .45, -.2), RE=(-.3, .9, 0), fl=(-16, 30, 0, -10, 0))), (.36, dict(p=(2, 8, -32), s=(16, 20, 0), R=(26, 44, -26), RB=(.3, .95, -.1), RE=(-1, .2, 0))), (.45, dict(p=(-2, 2, -30), pr=(-24, 8, 0), s=(-40, 10, 0), R=(-10, 38, -20), RB=(-.6, .8, 0), RE=(-.7, -.7, 0))), (.58, dict(p=(-3, -10, -20), s=(-54, -4, 0), R=(-22, 12, -8), RB=(-.8, .5, .3), RE=(-.4, -.9, 0))), (1, dict(BASE, two=1))], **W2)
A["Mois_B"] = Clip([(0, {}), (.26, dict(p=(0, -2, -2), s=(0, -14, 0), h=(0, -20, 0), R=(24, 26, 30), RB=(0, .05, 1), RE=(-1, .2, 0), two=0, L=(-38, 22, 20), LB=(-.2, .1, 1), LE=(0, .6, .8), er=(1, -.1, -.4), el=(-1, 0, -.4))), (.38, dict(s=(6, -18, 0), L=(-42, 18, 32))), (.45, dict(p=(0, 8, -16), pr=(0, 8, 0), s=(0, 16, 0), h=(0, 6, 0), R=(22, 36, -14), L=(-22, 50, 6), LB=(0, .5, .8), LE=(0, .8, -.5))), (.7, {}), (1, dict(BASE, two=1))], base=dict(HOLD2), fingers=OPEN)
# Chronarch: a fencer. Stillness, then a cut that already happened.
FENCE = {.25: dict(L=(-34, -20, 4), LB=(-.3, -.3, .9), LE=(0, .7, .5), el=(-1, -.2, .2))}
A["Chro_L1"] = Clip(cut((56, 50), (-58, -14), t=(.20, .38, .45, .52, .74), off={.20: FENCE[.25]}, reach=1.08)); A["Chro_L2"] = Clip(cut((-64, 40), (60, -22), t=(.20, .38, .45, .52, .74), off={.20: FENCE[.25]}, reach=1.08, step=-1))
A["Chro_L3"] = Clip([(0, {}), (.22, dict(p=(2, -10, -14), pr=(50, 0, 0), s=(24, 2, 0), R=(18, 6, 10), RB=(-.1, 1, -.05), RE=(-1, -.1, 0), er=(1, -.5, -.2), **FENCE[.25])), (.38, {}), (.45, dict(p=(-1, 28, -26), pr=(28, 6, 0), s=(-4, 8, 0), R=(4, 64, 8), RB=(0, 1, -.06), L=(-26, -36, 0), fr=(18, -44, 0, 60, 10), fl=(-8, 50, 0, 0, 0))), (.62, {}), (1, dict(BASE))])
A["Chro_H"] = Clip(cut((30, 92), (-40, -50), low=10, t=(.18, .38, .45, .54, .74), off={.18: FENCE[.25]}), turn=[(0, 0), (.06, 0), (.24, -300), (.38, -330), (.45, -360), (1, -360)])
A["Chro_A"] = Clip([(0, {}), (.26, dict(p=(-2, -4, -8), pr=(-20, 0, 0), s=(-24, -2, 0), R=(28, 6, -34), L=(-26, 20, 16), LB=(.6, .1, .7), LE=(.3, .8, .4), el=(-1, 0, -.3))), (.45, dict(p=(1, 10, -11), pr=(18, 4, 0), s=(28, 6, 0), L=(-4, 56, 12), LB=(0, .1, 1), LE=(0, 1, 0), fr=(14, 28, 0, 6, 0), fl=(-15, -22, 0, -30, 12))), (.64, {}), (1, dict(BASE))], fingers=OPEN)
A["Chro_B"] = Clip([(0, {}), (.12, dict(R=(10, 48, -20), RB=(0, .7, -.7), RE=(1, 0, 0), s=(0, 6, 0)))] + [(.12 + .20 * i / 6, dict(R=(6 + 34 * np.sin(a), 42, 6 - 34 * np.cos(a)), RB=(np.sin(a) * .8, .5, -np.cos(a) * .8), RE=(np.cos(a), 0, np.sin(a)), s=(14 * np.sin(a), 2, 0))) for i, a in enumerate(np.linspace(0, 2 * np.pi, 7)) if i] + [(.38, dict(R=(4, 40, 24), RB=(0, .06, -1), RE=(1, 0, 0), L=(-6, 40, 30), LB=(0, 0, -1), LE=(-1, 0, 0))), (.45, dict(p=(0, 4, -30), s=(0, 18, 0), h=(0, 12, 0), R=(3, 38, -10), L=(-4, 38, -2), fr=(17, -26, 0, 30, 24), fl=(-15, 24, 0, -8, 0))), (.72, {}), (1, dict(BASE))])
CLIPS.update(A)

def sample(c):
    """One clip as frames for Unreal."""
    n = max(2, int(round(c.len * 30)) + 1); tr = {}
    for i in range(n):
        pose, _ = solve(c, i / (n - 1))
        for b, (p, q) in pose.items(): tr.setdefault(b, dict(p=[], q=[])); tr[b]["p"].append([round(float(v), 3) for v in p]); tr[b]["q"].append([round(float(v), 5) for v in q.as_quat()])
    for b in tr.values():  # Keep quaternions on the same side, for clean interpolation.
        for i in range(1, n):
            if np.dot(b["q"][i], b["q"][i - 1]) < 0: b["q"][i] = [-v for v in b["q"][i]]
    return dict(frames=n, fps=30, bones=tr)

def bake_set(name, clips):
    """Writes the clips of one boss apart, in ArtSource/Anims/<name>.json. Import: ue_import_anims.py <name> /Game/Characters/Mannequins/Meshes/SK_Mannequin"""
    json.dump({"A_" + n: sample(c) for n, c in clips.items()}, open(f"{ROOT}/ArtSource/Anims/{name}.json", "w")); print("@@", name, len(clips), "clips")

def bake(only=()):
    """Writes every clip, or only the named ones into the existing files."""
    out = {}
    if only: [out.update(json.load(open(f"{ROOT}/ArtSource/Anims/{f}.json"))) for f in ("human", "attacks")]
    for name, c in CLIPS.items():
        if only and name not in only: continue
        out["A_" + name] = sample(c)
    os.makedirs(f"{ROOT}/ArtSource/Anims", exist_ok=True); [json.dump({n: v for n, v in out.items() if (n[2:] in A) == own}, open(f"{ROOT}/ArtSource/Anims/{f}.json", "w")) for f, own in (("human", False), ("attacks", True))]; print("clips", len(out))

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
            h, q = W["hand_l"]; g = h + q.apply([8, -3, 0]); dr.line([pr(g), pr(g - q.apply([0, 0, 42 if n.startswith("Vole") else 18]))], fill="green", width=3)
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
    bake([a for a in sys.argv[1:] if a in CLIPS])
    if "--preview" in sys.argv: i = sys.argv.index("--preview"); preview(sys.argv[i + 1:] or ["Slash_R", "Slash_L", "Heavy_Down", "Stab"])
