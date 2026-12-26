"""Creates /Game/Anims/<name> from ArtSource/Anims/<set>.json. Usage: ue_import_anims.py set skeleton_path [only=part_of_the_name]"""
import unreal, json, sys
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); L = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
ONLY = next((a[5:] for a in sys.argv if a.startswith("only=")), ""); sys.argv = [a for a in sys.argv if not a.startswith("only=")]
which, skel = (sys.argv[1:3] + ["human", "/Game/Characters/Mannequins/Meshes/SK_Mannequin"][len(sys.argv) - 1:])[:2]
S = unreal.load_asset(skel)
if isinstance(S, unreal.SkeletalMesh): S = S.skeleton
def check(rest):
    """Compares the rest pose of the source rig with the reference pose of the skeleton."""
    P = unreal.AnimPoseExtensions; ref = P.get_reference_pose(S); worst = (0, ""); turn = (0, "")
    for b, k in rest.items():
        t = P.get_bone_pose(ref, b, unreal.AnimPoseSpaces.LOCAL); d = (t.translation - unreal.Vector(*k["p"][0])).length(); r = t.rotation; a = 1 - abs(sum(x * y for x, y in zip((r.x, r.y, r.z, r.w), k["q"][0]))); worst = max(worst, (d, b)); turn = max(turn, (a, b))
    unreal.log(f"@@ rest pose: worst offset {worst}, worst turn {turn}")
for name, a in json.load(open(f"{R}ArtSource/Anims/{which}.json")).items():
    if ONLY not in name: continue
    path = f"/Game/Anims/{name}"
    seq = L.load_asset(path) if L.does_asset_exist(path) else None
    if not seq:
        f = unreal.AnimSequenceFactory(); f.set_editor_property("target_skeleton", S)
        seq = T.create_asset(name, "/Game/Anims", unreal.AnimSequence, f)
    c = seq.get_editor_property("controller") if hasattr(seq, "controller") else unreal.AnimationLibrary.get_animation_data_controller(seq)
    c.open_bracket("import", False); c.remove_all_bone_tracks(False)
    c.set_frame_rate(unreal.FrameRate(a["fps"], 1), False); c.set_number_of_frames(unreal.FrameNumber(a["frames"] - 1), False)
    bad = 0
    for b, k in a["bones"].items():
        c.add_bone_curve(b, False)
        ok = c.set_bone_track_keys(b, [unreal.Vector(*p) for p in k["p"]], [unreal.Quat(*q) for q in k["q"]], [unreal.Vector(1, 1, 1)] * a["frames"], False)
        bad += not ok
    c.close_bracket(False)
    if a.get('rest') and name.endswith('Idle'): check(a['rest'])
    L.save_asset(path, False)
    unreal.log(f"@@ {name} {seq.get_play_length():.2f}s bad={bad}")
