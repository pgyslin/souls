import unreal, os
out = "C:/Users/famil/souls/ArtSource/Reference"
os.makedirs(out, exist_ok=True)
B = "/Game/Characters/Mannequins/"
todo = {"SKM_Manny": B + "Meshes/SKM_Manny_Simple", "SKM_Quinn": B + "Meshes/SKM_Quinn_Simple", "Idle": B + "Anims/Unarmed/MM_Idle", "Attack1": B + "Anims/Unarmed/Attack/MM_Attack_01", "PistolFire": B + "Anims/Pistol/MM_Pistol_Fire", "PistolIdle": B + "Anims/Pistol/MF_Pistol_Idle_ADS"}
for name, path in todo.items():
    a = unreal.EditorAssetLibrary.load_asset(path)
    t = unreal.AssetExportTask()
    t.object, t.filename, t.automated, t.replace_identical, t.prompt = a, f"{out}/{name}.fbx", True, True, False
    o = unreal.FbxExportOption(); o.level_of_detail = False; o.collision = False; o.vertex_color = False
    t.options = o
    t.exporter = unreal.SkeletalMeshExporterFBX() if name.startswith("SKM") else unreal.AnimSequenceExporterFBX()
    unreal.log(f"{name} {unreal.Exporter.run_asset_export_task(t)}")
