"""Clips of the two gisants. Run: python Tools/bosses/Gisants_anims.py [--preview]. Import: ue_import_anims.py Gisants <skeleton>."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import make_anims
from make_anims import *
C_ = {}
OPENL, FIST = ("fist", "open"), ("fist", "fist")
# Lying on the back, feet forward. The feet stay where they are while the body sits up.
LIE = dict(p=(0, 0, -82), pr=(0, -88, 0), s=(0, 0, 0), h=(0, 0, 0), fr=(10, 91, 3, 8, -74), fl=(-10, 91, 3, -8, -74), air=0)
SIT = dict(p=(0, 0, -83), pr=(0, -14, 0), s=(0, 22, 0), h=(0, 6, 0))
PLANT = dict(R=(4, 34, -10), RB=(0, .04, -1), RE=(1, 0, 0), L=(-3, 35, -2), LB=(-.3, 0, -1), LE=(-1, .2, 0), er=(1, -.2, -.3), el=(-1, -.2, -.3), two=0, grip=20)
ROI = dict(PLANT, p=(0, 0, -2), pr=(0, 0, 0), s=(0, 5, 0), h=(0, 6, 0), fr=(17, -3, 0, 24, 0), fl=(-17, 3, 0, -24, 0))
# The candelabrum stands beside her like a staff; the left hand is open in front, as if it still held the hand of the king.
REINE = dict(p=(0, 0, -1), pr=(-4, 0, 0), s=(-4, 1, 0), h=(6, 6, 2), R=(34, 27, -30), RB=(.04, .05, 1), RE=(.1, 1, 0), L=(-25, 30, -24), LB=(.25, .9, .35), LE=(.2, -.3, .9), er=(1, -.5, -.5), el=(-1, -.5, -.6), fr=(8, -2, 0, 12, 0), fl=(-8, 3, 0, -10, 0), two=0)
C_["Idle_GisantRoi"] = breathe(ROI, a=.7, length=6.0)
C_["Idle_GisantReine"] = breathe(REINE, a=.8, length=5.6, fingers=OPENL)

# --- Entrance: one clip each, same length, same moments. The hands break at 0.44.
SWORD = dict(R=(9, 6, 17), RB=(-.06, 1, .02), RE=(1, 0, 0), er=(1, .1, .4))
HELD_L = dict(L=(-49, 0, 24), LB=(-.2, -.2, 1), LE=(-.3, 1, .2), el=(-1, .3, -.4))
HELD_R = dict(R=(51, 0, 26), RB=(.05, 1, .12), RE=(.2, -.1, 1), er=(1, .3, -.4))
def entry(side, lie, sit, pull, apart, kneel, up, out, end, fingers):
    """side: +1 turns to its right, -1 to its left."""
    # Up on the knee, then standing; the backs meet and the weapons come up before they face the party.
    return Clip([(0, dict(LIE, **lie)), (.10, {}), (.13, dict(p=(0, 0, -81.5), h=(0, -4, 0))), (.17, dict(p=(0, 0, -82), h=(0, 6, 0))),
        (.31, dict(SIT, **sit)), (.36, dict(h=(-24 * side, 4, 0))), (.41, dict(s=(6 * side, 18, 7 * side), **pull)), (.44, dict(s=(10 * side, 14, 14 * side), **pull)), (.475, dict(s=(16 * side, 12, 20 * side), h=(10 * side, -10, 0), **apart)),
        (.56, dict(p=(4 * side, 26, -52), pr=(0, 18, 0), s=(4 * side, 26, 4 * side), h=(0, 14, 0), fr=(14, -14, 2, 12, 60), fl=(-13, 46, 0, -8, 0), **kneel)),
        (.67, dict(p=(0, 10, -8), pr=(0, 6, 0), s=(0, 8, 0), h=(0, 0, 0), fr=(15, -14, 0, 24, 6), fl=(-13, 20, 0, -8, 0), **up)),
        (.78, dict(p=(0, 0, -5), s=(0, -6, 0), h=(0, -8, 0), **out)), (.87, {}), (1, end)], length=6.0, fingers=fingers, turn=[(0, 0), (.62, 0), (.76, 82 * side), (.87, 82 * side), (1, 0)])
KN = dict(L=(-26, 30, -40), LB=(.3, .3, -.9), LE=(.9, .3, .2), el=(-1, -.3, -.3))
C_["GisantRoi_Intro"] = entry(1, dict(SWORD, **HELD_L), dict(R=(16, 30, -14), RB=(-.05, 1, .05), L=(-49, 2, -6)), dict(L=(-46, 4, -4)), dict(L=(-20, 34, 16), LB=(.2, .1, 1), LE=(.4, .9, 0)),
    dict(PLANT, R=(6, 38, 2), L=(-1, 39, 10)), dict(R=(20, 34, -20), RB=(.3, .7, .5), RE=(0, -.5, .8), L=(-24, 26, -26), LB=(.2, .3, .9), LE=(.6, .7, -.2)),
    dict(R=(22, 22, 32), RB=(.10, -.1, 1), RE=(0, 1, .1), er=(1, .2, -.3), L=(-34, 8, -36)), dict(ROI), FIST)
C_["GisantReine_Intro"] = entry(-1, dict(HELD_R, L=(-6, 8, 17), LB=(.8, .5, .3), LE=(0, .2, 1), el=(-1, .1, .4)), dict(R=(51, 2, -4), RB=(.1, .7, .7), L=(-8, 26, -12), LB=(.6, .2, .7)), dict(R=(47, 4, -2)), dict(R=(28, 32, 14), RB=(.1, .2, 1), L=(-36, 14, 12), LB=(-.2, .1, 1), LE=(.3, .9, .2)),
    dict(R=(24, 40, -10), RB=(0, .1, 1), RE=(.1, 1, 0), **KN), dict(R=(30, 32, -26), RB=(.04, .05, 1), RE=(.1, 1, 0), L=(-30, 24, -22), LB=(.1, .3, 1), LE=(.3, .9, -.2)),
    dict(R=(30, 24, 26), RB=(.10, .05, 1), er=(1, .2, -.4), L=(-46, 12, 8), LB=(-.5, .3, .8), LE=(-.3, .9, 0)), dict(REINE), OPENL)

# --- King. Everything starts from the planted sword and goes back to it.
W = dict(base=dict(ROI))
def roi(ks): ks = list(ks); ks[0] = (0, dict(ROI)); ks[1] = (ks[1][0], dict(ks[1][1], two=1)); ks[-1] = (1, dict(ROI)); return ks
C_["GisantRoi_1"] = Clip(roi(cut((118, 26), (-98, -12), 1, 1.08, lean=5, low=8, back=3)), **W)
C_["GisantRoi_2"] = Clip(roi(cut((-104, -34), (96, 30), 1, 1.08, step=-1, lean=3, low=5, lead=1.1)), **W)
# Chained blows start where the one before stopped, so that the sword never goes back to the ground in between.
def after(c, ks, i=5): ks = list(ks); ks[0] = (0, dict(C_[c].k[i])); return ks
C_["GisantRoi_2"] = Clip(after("GisantRoi_1", roi(cut((-104, -34), (96, 30), 1, 1.08, step=-1, lean=3, low=5, lead=1.1))), **W)
C_["GisantRoi_6"] = Clip(after("GisantRoi_2", [(0, {}), (.22, dict(p=(4, -12, -20), pr=(34, 6, 0), s=(44, 8, 0), h=(0, 2, 0), two=1, R=(26, -8, -12), RB=(-.22, .97, .10), RE=(.1, .1, -1), er=(1, -.5, .1), el=(-.7, .3, -.5), fr=(16, -34, 0, 38, 10), fl=(-13, 16, 0, -4, 0))), (.38, dict(p=(4, -15, -23), s=(48, 9, 0), R=(27, -13, -12))),
    (.45, dict(p=(0, 28, -26), pr=(-12, 18, 0), s=(-18, 20, 0), h=(0, -10, 0), R=(6, 58, -4), RB=(-.04, 1, .02), RE=(.1, 0, -1), er=(1, .2, -.2), fr=(15, -46, 3, 26, 40), fl=(-13, 44, 0, -4, 0))), (.52, dict(p=(0, 32, -28), s=(-22, 22, 0), R=(6, 61, -6))), (.70, dict(p=(0, 29, -26), s=(-16, 20, 0), R=(8, 54, -8))),
    (.86, dict(p=(0, 10, -12), pr=(0, 8, 0), s=(4, 12, 0), h=(0, 0, 0), R=(12, 34, -6), RB=(.1, .5, -.85), RE=(1, 0, 0), fr=(17, -14, 0, 24, 4), fl=(-16, 16, 0, -16, 0))), (1, dict(ROI))]), **W)
C_["GisantRoi_7"] = Clip([(0, dict(ROI)), (.16, dict(p=(-7, -2, -8), pr=(4, 4, 0), s=(4, 10, -4))), (.30, dict(p=(-10, -5, 0), pr=(10, -10, -5), s=(8, -14, -8), h=(0, 14, 0), fr=(18, 16, 46, 14, -14), fl=(-14, 0, 0, -20, 0), L=(-34, 14, 6), LB=(-.5, .4, .7), LE=(-.2, .9, 0), two=0, R=(18, 26, 0))), (.39, dict(p=(-10, -7, 2), s=(9, -17, -9), fr=(18, 18, 54, 14, -18))),
    (.45, dict(p=(6, 6, -26), pr=(2, 16, 4), s=(0, 26, 4), h=(0, 6, 0), fr=(21, 18, 0, 26, 0), fl=(-16, -22, 0, -22, 14), R=(12, 30, -16), L=(-40, 8, -34), LB=(-.6, .5, .2))), (.54, dict(p=(6, 7, -29), s=(0, 29, 5))), (.74, dict(p=(5, 5, -22), s=(0, 20, 3))), (1, dict(ROI))], **W)
def jolt(base, side, deep, length): return Clip([(0, dict(base)), (.12, dict(p=(0, -10, -6), pr=(0, -8, 0), s=(14 * side, -20, 9 * side), h=(-12 * side, -18, 0), fr=(15, -22, 0, 26, 10), fl=(-15, 6, 0, -14, 0), R=(34, 16, -18), L=(-38, 10, -10))), (.34, dict(p=(2, -6, -8 - deep), s=(-6 * side, 14 + deep * .3, -5 * side), h=(6 * side, 20, 0), **({} if deep < 20 else dict(fr=(14, -38, 2, 12, 60), fl=(-15, 24, 0, -10, 0))))), (.60, dict(s=(-2 * side, 18 + deep * .3, 3 * side))), (1, dict(base))], length=length, base=dict(base), fingers=FIST if base is ROI else OPENL)
for n_, b_, s_ in (("GisantRoi", ROI, 1), ("GisantReine", REINE, -1)): C_[n_ + "_Stagger"] = jolt(b_, s_, 4, 1.); C_[n_ + "_Broken"] = jolt(b_, s_, 40, 2.4)
C_["GisantRoi_3"] = Clip([(0, dict(ROI)), (.14, dict(p=(0, -3, -14), s=(0, 16, 0), two=1, R=(8, 32, -20), RB=(.1, .7, -.6), RE=(0, .6, .7))), (.31, dict(p=(1, -9, -2), pr=(10, -10, 0), s=(12, -20, -3), h=(0, 2, 0), R=(8, 0, 46), RB=(.08, -.72, .6), RE=(0, .6, .7), er=(.8, .3, -.3), el=(-.8, .4, -.2), fr=(16, -20, 0, 30, 0), fl=(-14, 12, 0, -8, 0))),
    (.36, dict(p=(1, -10, -1), s=(13, -22, -3))), (.45, dict(p=(0, 20, -40), pr=(0, 26, 0), s=(-4, 26, 0), h=(0, 6, 0), R=(3, 46, -26), RB=(0, .93, -.36), RE=(0, -.36, -.93), fr=(16, -40, 2, 18, 46), fl=(-15, 40, 0, -8, 0))), (.50, dict(p=(0, 21, -43), s=(-4, 30, 0))), (.72, dict(p=(0, 20, -41), s=(-4, 27, 0))), (.86, dict(p=(0, 6, -14), pr=(0, 8, 0), s=(0, 12, 0), R=(8, 34, -18), RB=(0, .4, -.9), RE=(1, 0, 0), fr=(17, -14, 0, 24, 10), fl=(-16, 14, 0, -14, 0))), (1, dict(ROI))], **W)
C_["GisantRoi_4"] = Clip([(0, dict(ROI)), (.20, dict(p=(-3, -12, -26), pr=(-34, 16, 0), s=(-34, 20, 0), h=(0, -8, 0), two=0, R=(30, -14, -26), RB=(.2, -.9, -.25), RE=(1, 0, .2), er=(1, -.6, 0), L=(-14, 34, -10), LB=(.5, .2, .8), LE=(.6, .8, 0), el=(-1, .2, -.2), fr=(18, -30, 0, 34, 16), fl=(-14, 26, 0, -10, 0))),
    (.36, dict(p=(-3, -14, -28), s=(-36, 22, 0))), (.45, dict(p=(-2, 26, -24), pr=(-30, 22, 0), s=(-26, 16, 0), L=(-12, 40, -6), fr=(16, 34, 0, 10, 0), fl=(-15, -34, 0, -24, 30))), (.60, dict(p=(2, 22, -18), pr=(24, 10, 0), s=(34, 4, 0), h=(0, -4, 0), R=(-22, 38, 12), RB=(-.6, .5, .6), RE=(-.7, -.5, -.2), L=(-34, 6, -24))), (.76, dict(s=(24, 4, 0))), (1, dict(ROI))], **W)
C_["GisantRoi_5"] = Clip([(0, dict(ROI)), (.18, dict(p=(0, -4, -34), pr=(0, 16, 0), s=(0, 28, 0), h=(0, -14, 0), R=(10, 26, -30), RB=(.2, .3, -.9), L=(-12, 28, -26))), (.32, dict(p=(0, 4, 0), pr=(0, -12, 0), s=(0, -18, 0), h=(0, 18, 0), two=1, R=(6, 14, 44), RB=(0, -.2, -1), RE=(1, 0, 0), er=(1, .3, 0), el=(-1, .3, 0), fr=(13, -12, 14, 14, 40), fl=(-13, 10, 18, -12, 34))),
    (.45, dict(p=(0, 8, -52), pr=(0, 22, 0), s=(0, 26, 0), h=(0, 14, 0), R=(4, 34, -6), RB=(0, .05, -1), two=0, L=(-3, 35, 2), LB=(-.3, 0, -1), LE=(-1, .2, 0), fr=(16, -36, 2, 14, 60), fl=(-16, 30, 0, -12, 0))), (.72, dict(p=(0, 8, -51), s=(0, 24, 0))), (1, dict(ROI))], hop=[(0, 0), (.19, 0), (.34, 66), (.45, 0), (1, 0)], **W)
C_["GisantRoi_K"] = Clip([(0, dict(ROI)), (.10, dict(p=(0, -6, -10), s=(8, -8, 4), h=(20, -10, 0))), (.26, dict(KNEEL, h=(0, 36, 0), s=(0, 32, 0), R=(5, 36, -4), L=(-3, 37, 4))), (.40, dict(s=(0, 35, 2))), (.52, dict(s=(0, 31, -2))), (.60, dict(s=(0, 6, 0), h=(0, -26, 0), p=(0, -2, -42), L=(-44, 6, 8), LB=(-.7, .3, .6), LE=(-.3, .8, 0))), (.72, dict(s=(0, -8, 0), h=(0, -30, 0))),
    (.86, dict(ROI, s=(0, -10, 0), h=(0, -16, 0), R=(24, 18, 34), RB=(.1, -.1, 1), RE=(0, 1, .1), L=(-44, 4, -10), LB=(-.5, .5, .6), LE=(-.3, .8, 0))), (1, dict(ROI))], length=4.0, **W)

# --- Queen. Small steps, a straight back; the gown hides the feet.
SMALL = dict(fr=(9, -14, 0, 14, 8), fl=(-8, 16, 0, -8, 0))
V_ = dict(base=dict(REINE), fingers=OPENL)
C_["GisantReine_1"] = Clip([(0, dict(REINE)), (.28, dict(p=(0, -3, 0), s=(-6, -12, 0), h=(0, -18, 0), R=(20, 16, 46), RB=(.05, .02, 1), RE=(0, 1, 0), er=(1, .2, -.4), L=(-38, 14, 18), LB=(-.5, .2, .85), LE=(-.2, .9, 0))), (.38, dict(R=(20, 14, 49))), (.45, dict(p=(0, 7, -9), s=(6, 14, 0), h=(0, 8, 0), R=(16, 46, -4), RB=(0, .55, .82), RE=(0, .8, -.5), L=(-20, 48, -20), LB=(.2, .95, -.2), LE=(.2, .2, -.95), **SMALL)), (.70, dict(s=(-4, 10, 0), L=(-30, 40, -18))), (1, dict(REINE))], **V_)
C_["GisantReine_2"] = Clip([(0, dict(REINE)), (.15, dict(s=(4, -2, 0), R=(24, 32, -6), RB=(0, .05, 1))), (.22, dict(p=(0, 2, -6), s=(2, 8, 0), R=(24, 34, -32))), (.36, dict(p=(0, -2, 0), s=(8, -10, 0), h=(0, -10, 0), R=(20, 30, 18), er=(1, .1, -.4), L=(-18, 34, 14), LB=(.3, .1, 1), LE=(.3, .9, 0))), (.45, dict(p=(0, 6, -20), pr=(0, 10, 0), s=(0, 20, 0), h=(0, 12, 0), R=(17, 38, -30), RB=(0, .03, 1), L=(-34, 34, -34), LB=(-.2, .8, -.5), LE=(.2, .5, .8), **SMALL)), (.54, dict(L=(-34, 34, 10), LB=(-.1, .6, .8), LE=(.1, .8, -.6), p=(0, 4, -14), s=(0, 8, 0))), (.72, {}), (1, dict(REINE))], **V_)
def reine(ks): ks = list(ks); ks[0] = (0, dict(REINE)); ks[-1] = (1, dict(REINE)); return ks
C_["GisantReine_3"] = Clip(reine([(t, {n: (v if n not in ("fr", "fl") else SMALL[n]) for n, v in k.items()}) for t, k in cut((100, 12), (-84, -8), 1, 1.02, lean=2, low=0)]), base=dict(REINE), turn=[(0, 0), (.14, 0), (.45, 0), (.72, -360), (1, -360)])
C_["GisantReine_4"] = Clip([(0, dict(REINE)), (.28, dict(p=(2, -5, -3), pr=(20, 0, 0), s=(28, -6, 0), R=(34, -4, 28), RB=(.3, -.35, .9), RE=(0, .9, .4), er=(1, -.1, -.2), L=(-10, 42, -2), LB=(.2, .5, .85), LE=(.2, .85, -.5))), (.45, dict(p=(-1, 10, -9), pr=(-10, 6, 0), s=(-20, 10, 0), h=(0, -4, 0), R=(2, 56, 8), RB=(-.2, .85, .5), RE=(0, .5, -.85), L=(-36, 10, -16), LB=(-.4, .4, .8), LE=(.2, .9, 0), **SMALL)), (.62, dict(s=(-24, 10, 0), R=(-6, 52, 0))), (1, dict(REINE))], **V_)
PRAY = dict(p=(0, 2, -44), pr=(0, 4, 0), s=(0, 12, 0), h=(0, 22, 0), R=(6, 30, 6), RB=(0, .05, 1), RE=(.1, 1, 0), L=(-3, 30, 8), LB=(.15, .1, 1), LE=(.9, .4, 0), er=(1, -.3, -.6), el=(-1, -.3, -.6), fr=(9, -36, 2, 8, 62), fl=(-9, 10, 0, -6, 0))
C_["GisantReine_5"] = Clip([(0, dict(REINE)), (.14, dict(PRAY)), (.34, dict(s=(0, 14, 1))), (.50, dict(s=(0, 10, -1))), (.62, dict(s=(0, -4, 0), h=(0, -22, 0), R=(24, 26, 26), L=(-30, 26, 26), LB=(-.3, .2, .9), LE=(-.2, .9, 0))), (.76, {}), (1, dict(REINE))], length=2.6, **V_)
C_["GisantReine_6"] = Clip([(0, dict(REINE)), (.16, dict(p=(0, 0, -4), s=(-18, 4, 0), h=(-16, 4, 0), L=(-14, 28, 2), LB=(.7, .3, .7), LE=(-.2, .2, .95))), (.32, dict(p=(0, -3, 0), s=(-30, -8, 0), h=(-20, -10, 0), L=(-22, 14, 26), LB=(.3, -.1, 1), LE=(-.3, .95, 0), R=(30, 28, -4), **SMALL)), (.40, dict(s=(-32, -10, 0), L=(-22, 12, 28))),
    (.45, dict(p=(0, 6, -6), pr=(4, 4, 0), s=(10, 10, 0), h=(0, 0, 0), L=(-30, 48, 8), LB=(-.1, 1, .15), LE=(-.9, 0, .4), R=(30, 30, 10))), (.60, dict(s=(12, 8, 0), L=(-32, 47, 6))), (.80, dict(s=(6, 6, 0), L=(-30, 38, -8), LB=(0, .9, .4))), (1, dict(REINE))], **V_)
C_["GisantReine_K"] = Clip([(0, dict(REINE)), (.10, dict(p=(0, -4, -6), s=(-8, -6, -4), h=(-20, -8, 0))), (.26, dict(PRAY, s=(0, 34, 0), h=(0, 34, 0), R=(10, 30, -14), L=(-4, 18, -10), LB=(.8, -.2, .5), LE=(.3, .7, .3))), (.42, dict(s=(3, 37, 3))), (.52, dict(s=(-3, 33, -3))), (.60, dict(p=(0, 0, -36), s=(0, 0, 0), h=(0, -30, 0), R=(34, 18, 30), RB=(.2, 0, 1), L=(-42, 12, 16), LB=(-.6, .2, .8), LE=(-.2, .9, 0))), (.72, dict(s=(0, -12, 0))), (.86, dict(REINE, s=(0, -10, 0), h=(0, -18, 0), R=(24, 22, 40), er=(1, .2, -.4), L=(-46, 8, 4), LB=(-.6, .3, .7), LE=(-.3, .9, 0))), (1, dict(REINE))], length=4.0, **V_)

# --- Death: they go back to the pose of the tomb, the hands joined on nothing.
def end(base, hands, f): return Clip([(0, dict(base)), (.12, dict(p=(0, -8, -8), pr=(0, -10, 0), s=(8, -14, 6), h=(10, -18, 0), R=(36, 10, -8), RB=(.7, .2, .5), RE=(0, .9, .3), L=(-36, 10, -8), LB=(-.6, .2, .6), LE=(-.2, .9, 0))), (.30, dict(p=(0, -14, -46), pr=(0, -14, 0), s=(0, 14, 0), h=(0, 18, 0), fr=(13, 12, 0, 10, 0), fl=(-13, 20, 0, -8, 0), R=(30, 20, -30), L=(-30, 20, -30))),
    (.46, dict(p=(0, -32, -80), pr=(0, -30, 0), s=(0, 16, 0), h=(0, 12, 0), fr=(12, 34, 0, 10, -20), fl=(-12, 40, 0, -8, -20))), (.62, dict(p=(0, -34, -82), pr=(0, -88, 0), s=(0, 0, 0), h=(0, -6, 0), fr=(10, 57, 3, 8, -70), fl=(-10, 57, 3, -8, -70), **hands)), (.68, dict(h=(0, 3, 0))), (.74, dict(h=(0, 0, 0))), (1, {})], length=2.6, fingers=f, base=base)
C_["GisantRoi_Death"] = end(ROI, dict(SWORD, L=(-4, 8, 21), LB=(.6, .5, .4), LE=(0, .2, 1), el=(-1, .1, .4)), FIST)
C_["GisantReine_Death"] = end(REINE, dict(R=(8, 6, 17), RB=(-.05, 1, .02), RE=(1, 0, 0), er=(1, .1, .4), L=(-5, 9, 21), LB=(.6, .5, .4), LE=(0, .2, 1), el=(-1, .1, .4)), OPENL)
if __name__ == "__main__":
    bake_set("Gisants", C_); make_anims.CLIPS.update(C_)
    if "--preview" in sys.argv:
        T = (0, .1, .2, .28, .36, .45, .56, .7, .85)
        preview(["GisantRoi_Intro", "GisantReine_Intro", "GisantRoi_K", "GisantReine_K", "GisantRoi_Death", "Idle_GisantReine"], (0, .17, .31, .42, .475, .56, .67, .8, .95), "Saved/Agents/Gisants/w/anim1.png")
        preview([f"GisantRoi_{i}" for i in range(1, 8)] + ["GisantRoi_Stagger", "GisantRoi_Broken"], T, "Saved/Agents/Gisants/w/anim2.png"); preview([f"GisantReine_{i}" for i in range(1, 7)], T, "Saved/Agents/Gisants/w/anim3.png")
