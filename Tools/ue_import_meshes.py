"""Imports ArtSource/Export/*.fbx. SK_* go on their skeleton, SM_* become static meshes.
Usage: ue_import_meshes.py [name prefix ...]
Material slots are matched by name with /Game/Materials/MI_<slot>."""
import unreal, sys, os, glob, json
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); L = unreal.EditorAssetLibrary; T = unreal.AssetToolsHelpers.get_asset_tools()
MANNY = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
VARIANT = {"SK_Fileuse": "SK_Matriarche", "SK_Meneuse": "SK_Molosse"}  # Same bones and clips as another creature.
OWN = {"SK_Matriarche", "SK_Drone", "SK_Ouroth", "SK_Molosse", "SK_Cerf"}
# A file Tools/bosses/<Name>.own says that SK_<Name> brings its own skeleton, with the clips A_<Name>_*.fbx.
OWNERS = [os.path.splitext(os.path.basename(f))[0] for f in glob.glob(R + "Tools/bosses/*.own")]; OWN |= {"SK_" + n for n in OWNERS}
unreal.load_module("StaticMeshEditor")  # A commandlet does not load it by itself.
meta = {}
for f in glob.glob(R + "ArtSource/Export/*.json"): meta.update(json.load(open(f)))
want = [x for x in sys.argv[1:] if not x.startswith("--")]; tasks = []
for f in sorted(x for x in glob.glob(R + "ArtSource/Export/*.fbx") if not os.path.basename(x).startswith("A_")):
    n = os.path.splitext(os.path.basename(f))[0]
    if want and not any(n.startswith(w) for w in want): continue
    sk = n.startswith("SK_"); folder = "/Game/Meshes/Characters" if sk else meta.get(n, {}).get("folder", "/Game/Meshes/World")
    o = unreal.FbxImportUI(); o.set_editor_property("automated_import_should_detect_type", False)
    o.import_mesh = True; o.import_materials = False; o.import_textures = False; o.import_as_skeletal = sk; o.import_animations = False; o.create_physics_asset = False
    o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH if sk else unreal.FBXImportType.FBXIT_STATIC_MESH
    d = o.skeletal_mesh_import_data if sk else o.static_mesh_import_data
    d.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    d.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    if sk:
        if n in VARIANT: o.skeleton = unreal.load_asset(f"{folder}/{VARIANT[n]}_Skeleton")
        elif n not in OWN: o.skeleton = unreal.load_asset(MANNY)
        elif L.does_asset_exist(f"{folder}/{n}_Skeleton"): o.skeleton = unreal.load_asset(f"{folder}/{n}_Skeleton")
        d.set_editor_property("use_t0_as_ref_pose", False); d.set_editor_property("preserve_smoothing_groups", False)
    else:
        d.set_editor_property("combine_meshes", True); d.set_editor_property("generate_lightmap_u_vs", False); d.set_editor_property("auto_generate_collision", False)
        d.set_editor_property("build_nanite", meta.get(n, {}).get("nanite", True))
    t = unreal.AssetImportTask(); t.filename = f; t.destination_path = folder; t.destination_name = n; t.automated = True; t.replace_existing = True; t.save = False; t.options = o; tasks.append((n, folder, sk, t))
for i in range(0, len(tasks), 12): T.import_asset_tasks([t for *_, t in tasks[i:i + 12]])
missing = set()
for n, folder, sk, t in tasks:
    a = L.load_asset(f"{folder}/{n}")
    if not a: unreal.log(f"@@ FAILED {n}"); continue
    if sk:
        ms = a.materials; out = []
        for m in ms:
            mi = f"/Game/Materials/MI_{m.material_slot_name}"; hero = f"/Game/Materials/Hero/MI_{m.material_slot_name}"; mi = hero if L.does_asset_exist(hero) else mi
            if L.does_asset_exist(mi): m.material_interface = unreal.load_asset(mi)
            else: missing.add(str(m.material_slot_name))
            out.append(m)
        a.set_editor_property("materials", out)
        S = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        hero = any("/Hero/" in str(m.material_interface.get_path_name()) for m in out if m.material_interface)  # Playable characters: levels of detail on demand, they take a minute each. Nanite would lose their colours.
        if not hero or "--lods" in sys.argv: S.regenerate_lod(a, 3, False, False)
        b = a.get_bounds(); unreal.log(f"@@ {n} skeleton={a.skeleton.get_name()} verts={S.get_num_verts(a, 0)} lods={S.get_lod_count(a)} half height={b.box_extent.z:.0f} width={b.box_extent.x:.0f} origin z={b.origin.z:.0f}")
    else:
        for i, m in enumerate(a.static_materials):
            s = str(m.material_slot_name); mi = f"/Game/Materials/MI_{s}"; hero = f"/Game/Materials/Hero/MI_{s}"; mi = hero if L.does_asset_exist(hero) else mi
            if L.does_asset_exist(mi): a.set_material(i, unreal.load_asset(mi))
            else: missing.add(s)
        k = meta.get(n, {}); body = a.get_editor_property("body_setup"); ns = a.get_editor_property("nanite_settings"); ns.enabled = k.get("nanite", True)
        if k.get("collision") == "none" or k.get("nohit"): ns.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)  # Grass and leaves would thin out at a distance.
        a.set_editor_property("nanite_settings", ns)
        SE = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        for i, m in enumerate(a.static_materials):
            if str(m.material_slot_name) in k.get("nohit", ()): SE.enable_section_collision(a, False, 0, i)  # Nobody bumps into leaves.
        if k.get("collision") == "complex" and body: body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        b = a.get_bounding_box(); s = b.max - b.min; unreal.log(f"@@ {n} {s.x:.0f}x{s.y:.0f}x{s.z:.0f} cm body={bool(body)} nanite={a.get_editor_property('nanite_settings').enabled}")
    L.save_loaded_asset(a, False)
    if n in OWN: L.save_loaded_asset(a.skeleton, False)
if missing: unreal.log(f"@@ missing materials: {sorted(missing)}")

# Animations made in Blender for the creatures: A_<Set>_<Clip>.fbx
SETS = {"Drone": "SK_Drone", "Spider": "SK_Matriarche", "Ouroth": "SK_Ouroth", "Hound": "SK_Molosse", "Stag": "SK_Cerf", **{n: "SK_" + n for n in OWNERS}}
tasks = []
for f in sorted(glob.glob(R + "ArtSource/Export/A_*.fbx")):
    n = os.path.splitext(os.path.basename(f))[0]; sk = SETS[n.split("_")[1]]
    if want and not any(n.startswith(w) or sk.startswith(w) for w in want): continue
    mesh = unreal.load_asset(f"/Game/Meshes/Characters/{sk}")
    o = unreal.FbxImportUI(); o.set_editor_property("automated_import_should_detect_type", False); o.import_mesh = False; o.import_materials = False; o.import_textures = False; o.import_as_skeletal = True; o.import_animations = True
    o.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION; o.skeleton = mesh.skeleton
    t = unreal.AssetImportTask(); t.filename = f; t.destination_path = "/Game/Anims"; t.destination_name = n; t.automated = True; t.replace_existing = True; t.save = True; t.options = o; tasks.append((n, t))
if tasks: T.import_asset_tasks([t for _, t in tasks])
for n, _ in tasks:
    a = L.load_asset(f"/Game/Anims/{n}"); unreal.log(f"@@ {n} {a.get_play_length():.2f}s" if a else f"@@ FAILED {n}")
