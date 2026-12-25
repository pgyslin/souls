import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
clear(); b = Body(); print("@@ skin", len(b.sv), "joints", {k: np.round(b.j[k], 3).tolist() for k in ("pelvis", "spine_05", "neck_01", "head", "upperarm_l", "hand_l", "thigh_l", "calf_l", "foot_l", "ball_l")}); h = b.co[b.co[:, 2] > 1.55]; print("@@ head", h.min(0).round(3), h.max(0).round(3))
m = Model(b); m.raw(b.sv, b.sf, b.sv[:, :2], "Leather", None); ob = m.build("SK_Test"); m.skin(ob, b.arm); export_skeletal(ob, b.arm, f"{ROOT}/ArtSource/Export/SK_Test.fbx"); print("@@ ok", ob["tris"])
