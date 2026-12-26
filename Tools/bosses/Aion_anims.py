"""Clips of Aion. Run: python Tools/bosses/Aion_anims.py [--preview]. Import: ue_import_anims.py Aion <skeleton>. The sceptre is in the right hand, the key in the left one."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import make_anims
from make_anims import *
C_ = {}
# Stands like the statue of a god: weight on one leg, sceptre upright, key lowered beside him. Nothing human in the calm.
STAND = dict(p=(1.5, 0, -1.2), pr=(-5, 0, 1), s=(-3, -3, -1), h=(5, 4, 0), R=(41, 16, -18), RB=(.10, .06, 1), RE=(.1, 1, 0), er=(1, -.4, -.5), L=(-37, 16, -36), LB=(-.30, .72, -.55), LE=(-.5, -.4, -.6), el=(-1, -.5, -.3), fr=(12, -3, 0, 24, 0), fl=(-12, 8, 0, -14, 0), two=0)
C_["Idle_Aion"] = breathe(STAND, a=.9, length=6.0)
K = lambda **k: k
END = (1, dict(STAND))
# Sceptre sweep: far behind the shoulder, then the whole circle in front of him; the key opens to the other side.
ks = cut((112, 20), (-92, -8), 0, 1.10, lean=3, low=4, back=4, off={.25: K(L=(-28, 30, -10), LB=(.2, .8, .4), LE=(-.5, .2, -.8)), .45: K(L=(-46, -2, -20), LB=(-.8, -.2, -.4))}); ks[0] = (0, STAND); ks[-1] = END
C_["Aion_Sweep"] = Clip(ks, base=STAND)
# Key thrust: the key goes back along the hip like a spear, the body turns behind it.
C_["Aion_Key"] = Clip([(0, STAND), (.16, K(p=(0, -4, -8), pr=(-18, 2, 0), s=(-26, 2, 0), L=(-30, 0, -20), LB=(.1, 1, .08), LE=(0, -.1, -1), el=(-.7, -1, .1))), (.33, K(p=(-2, -12, -15), pr=(-32, 4, 0), s=(-42, 6, 0), h=(20, 0, 0), L=(-28, -14, -14), LB=(.12, 1, .04), R=(22, 40, -4), RB=(.5, .2, .8), RE=(-.3, .9, 0), **FEET)),
    (.45, K(p=(1, 24, -20), pr=(18, 12, 0), s=(34, 14, 0), h=(-12, -6, 0), L=(-3, 64, -4), LB=(0, 1, -.02), LE=(0, 0, -1), el=(-1, -.2, -.3), R=(44, -14, -14), RB=(.5, -.6, .6), fr=(16, -36, 0, 30, 24), fl=(-11, 46, 0, -4, 0))), (.62, K(p=(1, 25, -21))), (.78, K(p=(0, 12, -12), pr=(6, 6, 0), s=(12, 6, 0), L=(-20, 40, -20))), END], base=STAND)
# Wings: he gathers himself, arms crossed on the chest, then throws the chest forward and lets the wings speak.
C_["Aion_Wings"] = Clip([(0, STAND), (.24, K(p=(0, -10, -16), pr=(0, 10, 0), s=(0, 24, 0), h=(0, 14, 0), R=(-4, 32, -8), RB=(-.55, .1, .85), RE=(.2, 1, 0), L=(4, 28, -12), LB=(.6, .1, .8), LE=(.2, .9, 0), el=(-1, -.1, -.5), **FEET)), (.36, K(p=(0, -13, -18), s=(0, 28, 0))),
    (.45, K(p=(0, 14, -8), pr=(0, -4, 0), s=(0, -16, 0), h=(0, -16, 0), R=(56, 12, 6), RB=(.75, .3, .6), RE=(-.2, .9, 0), L=(-56, 12, 6), LB=(-.75, .3, .6), LE=(.2, .9, 0), **STEP)), (.60, K(p=(0, 15, -8), h=(0, -20, 0))), (.78, K(p=(0, 6, -5), s=(0, -4, 0), h=(0, 0, 0))), END], base=STAND)
# Snake: he stays still and only points; the snake goes.
C_["Aion_Snake"] = Clip([(0, STAND), (.28, K(p=(0, -4, -6), pr=(8, 0, 0), s=(12, -6, 0), h=(-8, -4, 0), R=(30, 12, 22), RB=(.2, -.3, .95), RE=(0, .9, .3), er=(1, 0, -.3), **FEET)), (.45, K(p=(0, 8, -9), pr=(-6, 5, 0), s=(-10, 10, 0), h=(4, 6, 0), R=(16, 58, 2), RB=(-.05, 1, .15), RE=(0, .2, -1))), (.74, K(p=(0, 7, -9))), END], base=STAND)
# Leap: he folds down, rises with one beat of the wings and falls on the key and the sceptre.
C_["Aion_Dive"] = Clip([(0, STAND), (.17, K(p=(0, -4, -34), pr=(0, 20, 0), s=(0, 26, 0), h=(0, -20, 0), R=(34, -16, -20), RB=(.6, -.7, .2), L=(-34, -16, -20), LB=(-.6, -.7, .2), LE=(0, -.2, -1), fr=(16, -14, 0, 24, 18), fl=(-15, 12, 0, -14, 0))),
    (.26, K(p=(0, 4, 4), pr=(0, -10, 0), s=(0, -18, 0), h=(0, -10, 0), air=1, R=(26, 6, 44), RB=(.2, -.6, .8), RE=(0, .8, .6), er=(1, .2, 0), L=(-24, 6, 44), LB=(-.2, -.6, .8), LE=(0, .8, .6), el=(-1, .2, 0), fr=(11, -14, 4, 10, 40), fl=(-11, -4, 14, -10, 30))),
    (.36, K(p=(0, 6, 6), pr=(0, 22, 0), s=(0, -10, 0), R=(20, 10, 50), L=(-18, 10, 50), fr=(12, -26, 18, 10, 50), fl=(-12, -10, 30, -10, 40))),
    (.45, K(p=(0, 10, -40), pr=(0, 26, 0), s=(0, 30, 0), h=(0, -6, 0), air=0, R=(12, 44, -34), RB=(0, .75, -.65), RE=(0, -.6, -.8), er=(.8, -.3, -.4), L=(-12, 44, -34), LB=(0, .75, -.65), LE=(0, -.6, -.8), el=(-.8, -.3, -.4), fr=(17, -30, 0, 28, 40), fl=(-14, 32, 0, -8, 0))), (.62, K(p=(0, 10, -44))), (.82, K(p=(0, 4, -18), pr=(0, 8, 0), s=(0, 8, 0), R=(34, 26, -26), RB=(.2, .5, .8), L=(-32, 26, -34))), END], base=STAND, hop=[(0, 0), (.17, 0), (.31, 62), (.45, 0), (1, 0)])
# Dome: sceptre lifted to heaven, then its foot struck on the ground.
C_["Aion_Dome"] = Clip([(0, STAND), (.30, K(p=(0, -2, 1), pr=(0, -3, 0), s=(2, -12, 0), h=(0, -18, 0), R=(22, 26, 46), RB=(0, .02, 1), RE=(0, 1, 0), er=(1, .2, -.3), L=(-46, 14, -4), LB=(-.5, .4, .75), LE=(.2, .8, -.4))), (.38, K(R=(22, 27, 49), p=(0, -2, 2))),
    (.45, K(p=(0, 3, -9), s=(0, 10, 0), h=(0, 10, 0), R=(24, 40, -26), RB=(0, .02, 1), L=(-50, 10, -16))), (.70, K(p=(0, 3, -9), h=(0, -4, 0))), END], base=STAND)
# Procession: both arms open slowly, the head goes back, he calls the hours that are over.
C_["Aion_Procession"] = Clip([(0, STAND), (.22, K(p=(0, 2, -6), s=(0, 16, 0), h=(0, 20, 0), R=(12, 34, -14), RB=(-.35, .1, .95), RE=(0, 1, 0), L=(-10, 32, -16), LB=(.35, .1, .95), LE=(0, 1, 0), el=(-1, -.2, -.5))), (.45, K(p=(0, -3, 3), pr=(0, -5, 0), s=(0, -20, 0), h=(0, -24, 0), R=(54, 12, 24), RB=(.35, .1, .95), L=(-54, 12, 24), LB=(-.35, .1, .95), LE=(0, .9, 0))), (.80, K(p=(0, -3, 4), h=(0, -26, 0))), END], base=STAND)
# Feathers: he pulls the sky down with the sceptre.
C_["Aion_Feathers"] = Clip([(0, STAND), (.26, K(p=(0, -4, 0), pr=(10, -4, 0), s=(16, -14, -4), h=(-8, -20, 0), R=(20, 8, 48), RB=(.2, -.3, .95), RE=(0, .9, .3), er=(1, .3, 0), L=(-44, 18, 4), LB=(-.6, .5, .5), LE=(.2, .7, -.5))), (.36, K(R=(20, 14, 50))), (.45, K(p=(0, 9, -14), pr=(-6, 10, 0), s=(-10, 18, 0), h=(4, 6, 0), R=(14, 48, -10), RB=(0, .9, .4), RE=(0, .4, -.9), **STEP)), (.66, {}), END], base=STAND)
# Entrance, 5.8 s: a statue wrapped in its wings; the snake moves at 0.05, the wings open at 0.36, the roar comes at 0.62.
HOLY = K(p=(0, 0, -1), pr=(0, 0, 0), s=(0, 4, 0), h=(0, 22, 0), R=(-5, 25, -6), RB=(-.42, .06, .9), RE=(.2, 1, 0), er=(1, -.1, -.7), L=(6, 21, -10), LB=(.42, .06, .9), LE=(-.2, 1, 0), el=(-1, -.1, -.7), fr=(9, 0, 0, 12, 0), fl=(-9, 1, 0, -10, 0), two=0)
C_["Intro_Aion"] = Clip([(0, HOLY), (.30, HOLY), (.38, K(h=(0, 2, 0), s=(0, 0, 0))), (.48, K(p=(0, 0, 0), s=(0, -6, 0), h=(0, -2, 0), R=(36, 20, -4), RB=(.2, .1, 1), RE=(0, 1, 0), er=(1, -.3, -.4), L=(-38, 16, -14), LB=(-.35, .5, .6), LE=(-.2, .4, -.8), el=(-1, -.4, -.4))),
    (.57, K(p=(0, -7, -6), s=(0, -14, 0), h=(0, -16, 0), **FEET)), (.63, K(p=(0, 9, -9), pr=(0, 6, 0), s=(0, 16, 0), h=(0, -24, 0), R=(52, 2, 0), RB=(.5, -.1, .85), L=(-52, 0, -8), LB=(-.7, .3, .4))), (.80, K(p=(0, 10, -10), s=(0, 18, 0), h=(0, -26, 0))), (.90, K(p=(0, 3, -4), s=(0, 2, 0), h=(0, -4, 0))), END], length=5.8)
bake_set("Aion", C_)
if "--preview" in sys.argv: CLIPS.update(C_); preview(list(C_), path="Saved/Agents/Aion/work/anims.png")
