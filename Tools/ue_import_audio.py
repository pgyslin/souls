"""Imports ArtSource/Audio/wav/*.wav to /Game/Audio and marks the loops. Usage: ue_import_audio.py [name prefix, such as S_Theodoric]"""
import unreal, glob, os, sys
ONLY = sys.argv[1] if len(sys.argv) > 1 else ""
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); L = unreal.EditorAssetLibrary; ts = []
for f in glob.glob(R + f"ArtSource/Audio/wav/{ONLY}*.wav"):
    t = unreal.AssetImportTask(); t.filename = f; t.destination_path = "/Game/Audio"; t.destination_name = os.path.basename(f)[:-4]; t.automated = True; t.replace_existing = True; t.save = False; ts.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(ts)
for t in ts:
    a = L.load_asset(f"/Game/Audio/{t.destination_name}")
    if not a: unreal.log(f"@@ FAILED {t.destination_name}"); continue
    a.set_editor_property("looping", str(t.destination_name) in ("S_Music_Menu", "S_Music_Boss", "S_Music_Explore", "S_Music_Final", "S_Ambience")); L.save_loaded_asset(a, False)
unreal.log(f"@@ sounds {len(ts)}")
