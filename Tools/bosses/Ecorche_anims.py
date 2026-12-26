"""Clips of L'Écorché. Run: python Tools/bosses/Ecorche_anims.py [--preview]. Import: ue_import_anims.py Ecorche <skeleton>.
Left hand: LE is where the fingers point, LB the side of the thumb. The heart floats just beyond the fingers."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import make_anims
from make_anims import *
C_ = {}
F_ = dict(fingers=("fist", "open"))
UP_ = dict(L=(-38, 20, 40), LB=(0, -1, .15), LE=(-.12, .18, 1), el=(-1, -.25, -.55))          # The heart held up to the light.
HIGH = dict(L=(-24, 20, 50), LB=(.1, -1, .1), LE=(-.02, .12, 1), el=(-1, .1, -.3))             # Higher still: the moment to strike it.
HIDE = dict(L=(-20, 25, -13), LB=(.1, .25, 1), LE=(.86, -.18, .42), el=(-1, -.35, -.5))         # Pressed on the ribs.
LOW = dict(R=(31, 20, -38), RB=(.16, .84, -.50), RE=(-.2, -.45, -.85), er=(1, -.6, -.3))       # Needle at his side, point forward.
ID = dict(p=(0, 0, -4), pr=(-6, 2, 0), s=(-8, 4, 4), h=(8, 4, 0), fr=(13, -12, 0, 26, 0), fl=(-11, 11, 0, -10, 0), **LOW, **UP_)
W = dict(base=dict(ID), **F_)
END = (1, dict(ID))

# Idle: the body hangs under the raised heart and swings slowly, like a thing on a thread.
ks = []
for i in range(9):
    a = 2 * np.pi * i / 8; s_, c_ = np.sin(a), np.cos(a); ks.append((i / 8, dict(ID, p=(2.6 * s_, .8 * np.sin(2 * a), -4.5 - .8 * c_), pr=(-6 + 3 * s_, 2, 1.4 * s_), s=(-8 + 4 * np.sin(a - .5), 5 + 2.5 * c_, 4 + 4.5 * np.sin(a - .4)), h=(8 - 5 * s_, 5 - 2 * c_, 0),
        L=(-38 + 1.6 * s_, 20, 40 + 1.4 * np.sin(2 * a)), R=(31 + 1.4 * np.sin(a - .9), 20 + 1.5 * c_, -38 + c_))))
C_["Idle_Ecorche"] = Clip(ks, 4.8, True, **F_)
C_["Ecorche_Hide"] = breathe(dict(ID, p=(0, -2, -9), pr=(14, 5, 0), s=(12, 15, -3), h=(-12, -6, 0), **HIDE), a=.8, length=2.6, **F_)

# Needle lunge: everything goes back, then the whole body behind the point.
C_["Ecorche_Lunge"] = Clip([(0, dict(ID)), (.20, dict(p=(2, -10, -16), pr=(30, 6, 0), s=(34, 8, 0), h=(-30, -6, 0), R=(30, -12, -10), RB=(-.12, 1, .06), RE=(0, -.06, -1), er=(.8, -1, .2), **HIDE)), (.34, dict(p=(2, -14, -20), s=(38, 9, 0), R=(29, -18, -8))),
    (.45, dict(p=(-1, 26, -26), pr=(-18, 16, 0), s=(-32, 16, 0), h=(20, -8, 0), R=(4, 60, -6), RB=(0, 1, -.04), fr=(16, -46, 2, 26, 38), fl=(-12, 50, 0, -4, 0), L=(-34, -10, -10), LE=(-.5, -.6, .5), LB=(.3, .5, .8))), (.58, dict(p=(-1, 28, -27))),
    (.74, dict(p=(-1, 18, -18), s=(-20, 12, 0), R=(12, 44, -20), RB=(.1, .95, -.3))), END], **W)
# Sweep: the needle and its thread go round him, low.
C_["Ecorche_Sweep"] = Clip([(0, dict(ID)), (.24, dict(p=(4, -6, -12), pr=(34, 4, 0), s=(48, 6, -5), h=(-40, 0, 0), R=(40, -14, 0), RB=(.85, -.5, .15), RE=(.4, .85, 0), er=(1, -.4, 0), **HIDE)), (.36, dict(p=(3, 0, -16), s=(30, 10, 0), R=(44, 16, -10), RB=(.98, .1, -.1))),
    (.45, dict(p=(0, 9, -20), pr=(-4, 12, 0), s=(-10, 16, 0), h=(6, -6, 0), R=(12, 52, -20), RB=(.3, .95, -.15), RE=(-.95, .3, 0), fr=(17, -26, 0, 30, 14), fl=(-12, 32, 0, -5, 0))), (.56, dict(p=(-3, 10, -19), pr=(-24, 10, 0), s=(-44, 14, 4), h=(30, -4, 0), R=(-26, 36, -14), RB=(-.9, .35, -.05), RE=(-.3, -.9, 0))),
    (.72, dict(s=(-38, 10, 3), R=(-28, 28, -10), RB=(-.95, -.1, .05), RE=(.1, -.95, 0))), (.86, dict(p=(0, 3, -10), s=(-18, 8, 0), R=(20, 30, -28), RB=(.0, .9, -.4), RE=(-.4, -.3, -.8), L=(-34, 22, 10), LB=(0, -.6, .8), LE=(-.1, .7, .6))), END], **W)
# Harpoon: the needle leaves on its thread (.42), then both arms pull it back.
C_["Ecorche_Harpoon"] = Clip([(0, dict(ID)), (.24, dict(p=(3, -9, -8), pr=(30, -4, 0), s=(38, -8, -6), h=(-34, 4, 0), R=(28, -14, 26), RB=(-.05, .98, .12), RE=(0, .12, -1), er=(1, .1, 0), **HIDE)), (.34, dict(p=(3, -11, -9), s=(42, -10, -7))),
    (.42, dict(p=(-1, 16, -16), pr=(-16, 12, 0), s=(-34, 16, 0), h=(22, -8, 0), R=(8, 56, 2), RB=(0, 1, 0), fr=(16, -30, 0, 28, 18), fl=(-12, 38, 0, -5, 0))), (.52, dict(p=(-1, 17, -17), R=(8, 56, 0))),
    (.62, dict(p=(2, -10, -20), pr=(24, -8, 0), s=(36, -10, 0), h=(-24, 2, 0), R=(32, -4, -18), RB=(-.05, .95, .2), er=(1, -.8, 0), fr=(16, -34, 0, 34, 0), fl=(-12, 20, 0, -8, 0))), (.74, dict(p=(2, -12, -21), s=(39, -10, 0))), END], **W)
def held(peak, sway, length=1.0):
    """The heart shown (blow at .24), kept up while the threads drink, then the arm comes down."""
    k = [(0, dict(ID)), (.10, dict(p=(0, -3, -14), pr=(8, 10, 0), s=(10, 24, 0), h=(-6, 14, 0), **HIDE)), (.24, dict(peak))]
    for i, t in enumerate((.36, .48, .60, .72)): e = 1 if i % 2 else -1; k.append((t, dict(s=(peak["s"][0] + sway * e, peak["s"][1] - 2 * (i % 2), peak["s"][2] + sway * .6 * e), p=(peak["p"][0] + 2 * e, peak["p"][1], peak["p"][2] - 1.5 * (i % 2)))))
    return Clip(k + [(.86, dict(ID, p=(0, 2, -12), pr=(0, 10, 0), s=(-4, 18, 3), h=(4, 12, 0), L=(-34, 26, 18), LE=(-.1, .5, .8), R=(30, 24, -34))), END], length, **W)
C_["Ecorche_Drain"] = held(dict(p=(0, 0, -3), pr=(0, -4, 0), s=(-4, -12, 4), h=(6, -6, 0), R=(40, 24, -20), RB=(.35, .86, -.30), RE=(-.3, -.2, -.9), **HIGH), 4)
C_["Ecorche_Waves"] = held(dict(p=(0, -2, -10), pr=(0, -6, 0), s=(0, -16, 0), h=(0, -14, 0), R=(44, 8, -10), RB=(.75, .4, -.4), RE=(-.4, -.2, -.9), er=(1, -.2, .1), fr=(18, -10, 0, 34, 0), fl=(-18, 10, 0, -26, 0), **HIGH), 2)
C_["Ecorche_Threads"] = held(dict(p=(0, 2, 0), pr=(-10, -6, 0), s=(-14, -14, 6), h=(16, -10, 0), R=(46, 20, 14), RB=(.4, .5, .75), RE=(-.5, .8, 0), er=(1, .1, -.1), **HIGH), 6)
# Circle: the needle goes in the ground and the thread runs under the earth.
C_["Ecorche_Circle"] = Clip([(0, dict(ID)), (.26, dict(p=(0, -4, 0), pr=(6, -8, 0), s=(8, -14, 0), h=(0, -6, 0), R=(20, 14, 42), RB=(.05, .25, -1), RE=(0, 1, .25), er=(1, .2, 0), **UP_)), (.36, dict(p=(0, -4, 1), s=(8, -16, 0), R=(20, 12, 46))),
    (.45, dict(p=(0, 6, -36), pr=(0, 22, 0), s=(0, 26, 0), h=(0, -10, 0), R=(17, 40, 2), RB=(.02, .10, -1), RE=(0, 1, .1), fr=(16, -30, 2, 24, 44), fl=(-14, 28, 0, -8, 0), L=(-34, 10, 34), LE=(-.25, .05, 1))), (.56, dict(p=(0, 6, -38), s=(0, 28, 0))), (.72, dict(p=(0, 5, -34), s=(0, 24, 0))), (.86, dict(ID, p=(0, 0, -12), s=(-2, 8, 2), R=(26, 28, -14), RB=(.1, .5, -.85), RE=(0, .85, .5))), END], **W)
# Leap: down on himself, in the air with the heart on his chest, needle first on the ground.
C_["Ecorche_Leap"] = Clip([(0, dict(ID)), (.16, dict(p=(0, -4, -36), pr=(0, 20, 0), s=(0, 30, 0), h=(0, -18, 0), R=(34, 0, -30), RB=(.2, .7, .6), RE=(0, .6, -.7), fr=(14, -18, 0, 26, 18), fl=(-13, 12, 0, -10, 0), **HIDE)),
    (.30, dict(p=(0, 4, -4), pr=(0, -10, 0), s=(8, -20, 0), h=(0, 14, 0), R=(12, 4, 44), RB=(0, .2, -1), RE=(0, 1, .2), er=(1, .3, 0), air=.8, fr=(12, -16, 10, 16, 40), fl=(-12, 18, 22, -10, 20))), (.38, dict(s=(6, -12, 0), R=(12, 14, 44))),
    (.45, dict(p=(0, 8, -46), pr=(0, 24, 0), s=(0, 28, 0), h=(0, -4, 0), R=(12, 42, 0), RB=(0, .12, -1), RE=(0, 1, .12), air=0, fr=(16, -34, 2, 16, 56), fl=(-16, 28, 0, -12, 0))), (.70, dict(p=(0, 8, -45), s=(0, 25, 0))), (.86, dict(ID, p=(0, 2, -16), pr=(0, 8, 0), s=(-2, 12, 2), R=(28, 26, -18), RB=(.1, .6, -.75), RE=(0, .75, .6))), END], hop=[(0, 0), (.17, 0), (.33, 120), (.45, 0), (1, 0)], **W)
# Struck in the heart: he bends round it and falls to his knees, the heart hanging low in front of the party.
KN = dict(p=(1, -4, -55), pr=(0, 12, 0), s=(-6, 34, 5), h=(6, 22, 0), fr=(13, -44, 2, 10, 62), fl=(-13, -38, 2, -10, 60), R=(30, 22, -44), RB=(.3, .92, .1), RE=(-.2, .1, -1), er=(1, -.5, -.2), L=(-24, 36, -24), LB=(-.7, .1, .7), LE=(.05, .75, .6), el=(-1, -.3, -.4))
C_["Ecorche_Kneel"] = Clip([(0, dict(ID)), (.12, dict(p=(-2, -12, -8), pr=(-14, -10, 0), s=(-24, -22, 6), h=(14, -20, 0), R=(46, -6, -6), RB=(.8, .3, .3), RE=(.2, -.4, -.9), L=(-40, 2, 26), fr=(17, -30, 0, 30, 0), fl=(-15, 0, 0, -10, 0))), (.34, dict(KN, p=(1, -8, -40), s=(-4, 20, 8))), (.48, dict(KN)), (.62, dict(KN, s=(-7, 37, 3), p=(1, -4, -56))), (.82, dict(KN, s=(-5, 33, 6))), (1, dict(KN))], length=1.5, **W)
C_["Ecorche_Rise"] = Clip([(0, dict(KN)), (.18, dict(KN, s=(-2, 38, 2), h=(4, 30, 0), **HIDE)), (.45, dict(ID, p=(0, 2, -26), pr=(0, 14, 0), s=(4, 20, 0), h=(0, -4, 0), fr=(15, -26, 0, 24, 20), **HIDE)), (.70, dict(ID, p=(0, -2, -2), s=(-6, -10, 3), h=(4, -8, 0), **HIGH)), END], **W)
C_["Ecorche_Death"] = Clip([(0, dict(ID)), (.10, dict(p=(-1, -10, -8), pr=(-8, -10, 0), s=(-14, -20, 6), h=(6, -20, 0), R=(44, 0, -14), **HIGH)), (.32, dict(KN, s=(-4, 14, 4), h=(0, 0, 0), L=(-20, 40, -2), LE=(.05, .6, .8))), (.48, dict(KN, s=(-4, 24, 3), h=(0, 26, 0), R=(34, 24, -52), L=(-20, 42, -14), LE=(.05, .9, .4))), (.56, dict(p=(1, -2, -56), s=(-5, 30, 4))),
    (.74, dict(p=(2, 14, -74), pr=(6, 66, 4), s=(4, 12, 2), h=(10, 0, 0), air=1, fr=(12, -8, 4, 14, 40), fl=(-13, -4, 6, -14, 40), R=(36, 26, -14), RB=(.9, .4, 0), RE=(0, 0, -1), L=(-22, 42, -12), LB=(-.6, 0, .8), LE=(-.1, 1, 0), er=(1, -.2, .3), el=(-1, -.2, .3))), (.84, dict(p=(2, 18, -84), pr=(6, 88, 4), s=(4, -2, 0), h=(20, -6, 0), R=(40, 30, -8), L=(-22, 46, -8), fr=(13, -2, 0, 16, 50), fl=(-15, 0, 4, -20, 50))), (.90, dict(p=(2, 18, -82.5))), (1, dict(p=(2, 18, -84)))], length=2.4, **W)
# Entrance: a heap of cloth on its knees; the hand goes into the ribs, comes out with the heart, holds it to the light. First beat at .70.
HEAP = dict(KN, p=(0, -6, -57), pr=(0, 10, 0), s=(0, 40, 0), h=(0, 38, 0), R=(20, 24, -46), RB=(.5, .85, .05), RE=(-.2, .1, -1), L=(-18, 24, -46), LB=(.3, .3, .9), LE=(.6, .6, -.3), el=(-1, -.3, -.3))
IN = dict(L=(-14, 24, -8), LB=(.1, .15, 1), LE=(.75, -.62, .15), el=(-1, .1, -.3))
C_["Intro_Ecorche"] = Clip([(0, dict(HEAP)), (.08, dict(s=(0, 41, 2))), (.14, dict(s=(0, 37, -3), h=(-10, 34, 0))), (.24, dict(s=(4, 10, 0), h=(0, 4, 0), L=(-22, 34, -20), LB=(.2, .3, .9), LE=(.6, .3, .5))), (.31, dict(s=(8, 2, 0), h=(-6, 16, 0), **IN)), (.36, dict(s=(12, 8, -4), h=(-8, 24, 0), L=(-15, 22, -10))),
    (.42, dict(s=(-6, -8, 4), h=(0, -4, 0), L=(-26, 36, 0), LB=(-.2, -.2, 1), LE=(.3, .7, .5))), (.50, dict(p=(0, -2, -52), s=(-6, -4, 2), h=(4, 10, 0), L=(-20, 38, 6), LB=(0, -.7, .7), LE=(0, .6, .8))),
    (.62, dict(ID, p=(0, 2, -20), pr=(0, 8, 0), s=(-4, 0, 2), h=(6, -14, 0), fr=(15, -26, 0, 24, 20), **UP_)), (.70, dict(p=(0, 0, -1), pr=(0, -4, 0), s=(-4, -16, 4), h=(8, -16, 0), fr=(13, -12, 0, 26, 0), R=(44, 16, -20), RB=(.6, .6, -.4), RE=(-.4, -.3, -.9), **HIGH)), (.75, dict(p=(0, 1, -5), s=(-4, -10, 5))), (.86, dict(s=(-6, -13, 3))), END], length=6.5, base=HEAP, **F_)
# The cut that comes back: starts from the end of the sweep, so that the two make one movement.
C_["Ecorche_Back"] = Clip([(0, dict(ID, p=(-3, 8, -17), pr=(-24, 8, 0), s=(-44, 12, 4), h=(30, -4, 0), R=(-28, 28, -10), RB=(-.95, -.1, .05), RE=(.1, -.95, 0), er=(1, -.4, 0), fr=(17, -26, 0, 30, 14), fl=(-12, 32, 0, -5, 0), **HIDE)), (.22, dict(p=(-4, 2, -21), pr=(-34, 8, 0), s=(-54, 10, 6), h=(42, -4, 0), R=(-30, 18, 2), RB=(-.8, -.55, .2), RE=(.5, -.8, 0))), (.34, dict(s=(-55, 10, 6))),
    (.45, dict(p=(0, 13, -20), pr=(6, 12, 0), s=(8, 16, 0), h=(-6, -6, 0), R=(4, 54, -12), RB=(-.2, .97, -.05), RE=(.97, .2, 0), fr=(16, 26, 0, 16, 0), fl=(-14, -26, 0, -20, 24))), (.56, dict(p=(4, 13, -18), pr=(24, 8, 0), s=(42, 12, -5), h=(-30, -4, 0), R=(44, 18, -2), RB=(.95, .25, .1), RE=(.25, -.95, 0))), (.74, dict(s=(38, 8, -4), R=(46, 10, -6), RB=(.98, -.1, .05), RE=(-.1, -.98, 0))), END], **W)
# The slow one: both hands' weight above the head, a long hold, then straight down through the ground.
C_["Ecorche_Stab"] = Clip([(0, dict(ID, R=(40, 14, -8), RB=(.9, .2, .1), **HIDE)), (.20, dict(p=(0, -8, -2), pr=(10, -10, 0), s=(16, -16, -4), h=(-10, 10, 0), R=(16, 8, 46), RB=(.02, .35, -.94), RE=(0, .94, .35), er=(1, .3, 0), fr=(16, -24, 0, 30, 0), fl=(-12, 16, 0, -8, 0))), (.38, dict(p=(0, -11, 2), s=(20, -20, -5), R=(16, 4, 50))),
    (.45, dict(p=(0, 20, -44), pr=(-4, 28, 0), s=(-8, 32, 0), h=(4, -8, 0), R=(9, 44, -10), RB=(0, .22, -1), RE=(0, 1, .22), fr=(16, -42, 2, 22, 50), fl=(-14, 46, 0, -6, 0))), (.53, dict(p=(0, 21, -46), s=(-8, 35, 0))), (.66, dict(p=(0, 20, -43), s=(-6, 32, 3))), (.78, dict(p=(0, 12, -30), pr=(0, 20, 0), s=(2, 20, 0), R=(18, 34, 0), RB=(.05, .4, -.9), RE=(0, .9, .4))), END], **W)
# Under the arm, without turning: the head looks over the shoulder first.
C_["Ecorche_Heel"] = Clip([(0, dict(ID)), (.20, dict(p=(0, 8, -14), pr=(12, 12, 0), s=(26, 18, 0), h=(62, 0, 0), R=(26, 36, -6), RB=(.06, -1, -.12), RE=(0, .12, -1), er=(1, .2, .1), fr=(18, 10, 0, 40, 0), fl=(-14, 26, 0, 0, 0), **HIDE)), (.36, dict(p=(0, 10, -15), s=(28, 20, 0), R=(25, 41, -4))),
    (.45, dict(p=(2, -16, -26), pr=(30, -8, 0), s=(44, -8, -6), h=(50, 6, 0), R=(36, -26, -28), RB=(.05, -.95, -.30), RE=(0, .30, -.95), er=(1, -.5, .3), fr=(20, -40, 0, 60, 0), fl=(-14, 26, 0, 6, 0))), (.55, dict(p=(2, -18, -28), s=(47, -10, -7))), (.74, dict(p=(2, -12, -20), s=(36, -2, -4), h=(30, 4, 0), R=(38, -14, -28), RB=(.3, -.8, -.4))), END], **W)
# Between the phases: the heart slows and stops, he looks at it, then drives the needle through it. It starts again.
C_["Ecorche_Turn"] = Clip([(0, dict(ID)), (.10, dict(p=(0, -4, -16), pr=(0, 6, 0), s=(0, 14, 6), h=(-10, 20, 0), L=(-22, 34, 4), LB=(-.1, -.8, .6), LE=(.1, .55, .85), R=(36, 14, -34))), (.22, dict(p=(-2, -4, -22), s=(-4, 20, -6), h=(-14, 26, 0))),
    (.34, dict(p=(2, -6, -4), pr=(14, -8, 0), s=(26, -14, -4), h=(-22, 12, 0), L=(-14, 36, 14), LB=(-.2, -.7, .7), LE=(.1, .4, .9), R=(44, 6, 22), RB=(-.85, .42, .20), RE=(.2, .0, 1), er=(1, .1, .2))), (.41, dict(s=(30, -16, -5), R=(47, 4, 24))),
    (.45, dict(p=(-1, 2, -12), pr=(-4, 4, 0), s=(-8, 14, 0), h=(-8, 16, 0), L=(-16, 38, 14), R=(24, 32, 18), RB=(-.95, .28, .12), RE=(.12, .0, 1))), (.56, dict(p=(-1, -2, -16), s=(-6, 8, 3), h=(-6, 8, 0))), (.66, dict(p=(0, -4, -2), pr=(0, -8, 0), s=(0, -24, 0), h=(0, -24, 0), R=(48, 6, 2), RB=(.75, .3, .5), RE=(-.3, .9, -.1), er=(1, -.1, 0), fr=(18, -12, 0, 34, 0), fl=(-17, 10, 0, -24, 0), **HIGH)), (.80, dict(p=(0, -4, -5), s=(0, -20, 3), h=(0, -20, 0))), END], **W)
C_["Ecorche_Stagger"] = Clip([(0, dict(ID)), (.16, dict(p=(-2, -13, -10), pr=(-12, -10, 0), s=(-26, -18, 8), h=(18, -16, 0), R=(44, 4, -20), RB=(.7, .6, -.1), L=(-40, 4, 18), LB=(-.4, -.6, .6), LE=(-.4, .2, .9), fr=(17, -32, 0, 32, 0), fl=(-14, 2, 0, -10, 0))), (.42, dict(p=(-1, -12, -20), pr=(-6, 8, 0), s=(-14, 22, 6), h=(6, 18, 0), R=(34, 18, -44), **HIDE)), (.70, dict(p=(0, -6, -14), s=(-8, 16, 4))), (1, dict(ID, **HIDE))], length=.8, **W)
# Walks: one foot flat while it carries, at the exact speed of the ground; he drags the left leg a little.
def gait(way, stride, length, lift, low, lean, run=False, n=24):
    ks = []; w = np.array(way, float)
    def foot(q, side):
        q = q % 1
        if q < .5: a = .5 - q / .5; up = 0; heel = 26 * max(0, (q - .38) / .12)
        else: x = (q - .5) / .5; e = x * x * (3 - 2 * x); a = -.5 + e; up = lift * np.sin(np.pi * x) * (.62 if side < 0 else 1); heel = (26 * (1 - x) ** 1.5 + (30 if run else 10) * np.sin(np.pi * x)) * (1 if w[1] > 0 else .5)
        return a * stride * w, up, heel
    for i in range(n + 1):
        q = i / n; (a, u, h), (b, v, g) = foot(q + .25, 1), foot(q + .75, -1); c_, s_ = np.cos(2 * np.pi * q), np.sin(2 * np.pi * q)
        ks.append((q, dict(ID, p=(3.2 * c_ * (1 if abs(w[1]) else .4), 2 if w[1] > 0 else -2, low + (3.6 if run else 1.6) * np.cos(4 * np.pi * q) - 1.2 * (c_ < 0) * abs(c_)), pr=(9 * s_ * w[1], lean, -2.5 * c_), s=(-15 * s_ * w[1], lean + 6, 3 * c_), h=(5 * s_ * w[1], -lean * .8, 0),
            fr=(11 + a[0], -2 + a[1], u, 12, h), fl=(-11 + b[0], 2 + b[1], v, -10, g), R=(33 - 2 * s_, 18 - 7 * s_, -38 + 1.5 * c_), RB=(.16, .84, -.50 + .05 * s_), RE=(-.2, -.45, -.85), er=(1, -.6, -.3), **HIDE)))
    return Clip(ks, length, True, **F_)
for d_, w_ in dict(F=(0, 1), B=(0, -1), L=(-1, 0), R=(1, 0)).items():
    C_["Ecorche_Walk" + d_] = gait(w_, 58, 1.15, 9, -11, 5 if d_ == "F" else 2); C_["Ecorche_Jog" + d_] = gait(w_, 92 if d_ in "FB" else 92, .80, 17, -17, 15 if d_ == "F" else 4, True)
if __name__ == "__main__":
    bake_set("Ecorche", C_); make_anims.CLIPS.update(C_)
    if "--preview" in sys.argv:
        T = (0, .16, .24, .34, .45, .56, .72, .86); preview(["Ecorche_" + n for n in ("Back", "Stab", "Heel", "Turn", "Stagger", "WalkF", "JogF", "WalkL")], T, "Saved/Agents/Ecorche/work/a3.png"); preview(["Ecorche_" + n for n in ("Lunge", "Sweep", "Harpoon", "Drain", "Circle", "Leap", "Threads")], T, "Saved/Agents/Ecorche/work/a1.png"); preview(["Ecorche_Hide", "Ecorche_Kneel", "Ecorche_Rise", "Ecorche_Death", "Intro_Ecorche", "Idle_Ecorche"], (0, .12, .31, .42, .5, .62, .7, .95), "Saved/Agents/Ecorche/work/a2.png")
