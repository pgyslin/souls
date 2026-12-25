"""Dumps reference and sampled poses of the mannequin (component space and local) to ArtSource/Reference/poses.json."""
import unreal, json, os
P = unreal.AnimPoseExtensions
def tr(t): return [t.translation.x, t.translation.y, t.translation.z, t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w]
def pose(p):
    return {str(n): dict(l=tr(P.get_bone_pose(p, n, unreal.AnimPoseSpaces.LOCAL)), w=tr(P.get_bone_pose(p, n, unreal.AnimPoseSpaces.WORLD))) for n in P.get_bone_names(p)}
S = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin")
out = {"ref": pose(P.get_reference_pose(S))}
A = "/Game/Characters/Mannequins/Anims/"
for k, path, t in [("idle", "Unarmed/MM_Idle", 0), ("pistol", "Pistol/MF_Pistol_Idle_ADS", 0)]:
    out[k] = pose(P.get_anim_pose_at_time(unreal.load_asset(A + path), t, unreal.AnimPoseEvaluationOptions()))
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
json.dump(out, open(R + "ArtSource/Reference/poses.json", "w"))
for b in ["pelvis", "spine_05", "head", "upperarm_r", "lowerarm_r", "hand_r", "hand_l", "thigh_r", "calf_r", "foot_r", "ball_r"]:
    unreal.log("@@ %s ref %s idle %s" % (b, [round(x, 2) for x in out["ref"][b]["w"]], [round(x, 2) for x in out["idle"][b]["w"]]))
unreal.log("@@ bones %d %s" % (len(out["ref"]), list(out["ref"])))
