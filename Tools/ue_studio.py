"""Builds /Game/Maps/Studio: one lit booth per playable class, used to judge the models. Writes the camera lists Saved/studio_<Class>.txt.
Usage: ue_studio.py [animation]"""
import unreal, sys, math
EV, SKY, BACK = -2.35, 1.10, .30  # Exposure, panorama strength, backdrop brightness.
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); A = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); L = unreal.EditorAssetLibrary; MOV = unreal.ComponentMobility.MOVABLE
V, R, C = unreal.Vector, unreal.Rotator, unreal.LinearColor; ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
def put(c, at, yaw=0, pitch=0): return A.spawn_actor_from_class(c, V(*at), R(roll=0, pitch=pitch, yaw=yaw))
P = "/Game/Maps/Studio"
if L.does_asset_exist(P): LE.load_level(P); A.destroy_actors([a for a in A.get_all_level_actors() if not isinstance(a, (unreal.WorldSettings, unreal.Brush))])
else: LE.new_level(P)
# Neutral backdrop material, so that nothing tints the model.
M = "/Game/Materials/M_StudioFloor"
if "--floor" in sys.argv and L.does_asset_exist(M): L.delete_asset(M)
if not L.does_asset_exist(M):
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_StudioFloor", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew()); E = unreal.MaterialEditingLibrary
    for v, p in ((.022, unreal.MaterialProperty.MP_BASE_COLOR),): n = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector); n.constant = C(v, v, v * 1.05); E.connect_material_property(n, "", p)
    n = E.create_material_expression(m, unreal.MaterialExpressionConstant); n.r = 1.; E.connect_material_property(n, "", unreal.MaterialProperty.MP_ROUGHNESS); n = E.create_material_expression(m, unreal.MaterialExpressionConstant); n.r = 0.; E.connect_material_property(n, "", unreal.MaterialProperty.MP_SPECULAR); E.recompile_material(m); L.save_loaded_asset(m, False)
grey = unreal.load_asset(M); cube = unreal.load_asset("/Engine/BasicShapes/Cube")
def slab(at, s):
    f = put(unreal.StaticMeshActor, at); f.static_mesh_component.set_static_mesh(cube); f.set_actor_scale3d(V(*s)); f.static_mesh_component.set_material(0, grey)
def lamp(at, aim, w, h, power, color):
    d = [b - a for a, b in zip(at, aim)]; yaw = math.degrees(math.atan2(d[1], d[0])); pitch = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
    l = put(unreal.RectLight, at, yaw, pitch); c = l.get_component_by_class(unreal.RectLightComponent); c.set_mobility(MOV); c.set_intensity_units(unreal.LightUnits.CANDELAS); c.set_intensity(power); c.set_light_color(C(*color)); c.set_source_width(w); c.set_source_height(h); c.set_attenuation_radius(1100); c.set_editor_property("barn_door_length", 0); c.set_editor_property("specular_scale", .55)
pp = put(unreal.PostProcessVolume, (0, 0, 0)); pp.unbound = True; s = pp.settings
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=EV, auto_exposure_apply_physical_camera_exposure=False, bloom_intensity=.25, vignette_intensity=0., motion_blur_amount=0., film_grain_intensity=0.).items(): s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
pp.settings = s
# The studio panorama lights the metals; the backdrop is only seen by the camera.
H = "/Game/Textures/T_Studio"
if not L.does_asset_exist(H) or "--sky" in sys.argv:
    t = unreal.AssetImportTask(); t.replace_existing = True; t.filename = ROOT + "ArtSource/PolyHaven/HDRI/studio_soft_1k.hdr"; t.destination_path = "/Game/Textures"; t.destination_name = "T_Studio"; t.automated = True; t.save = True; unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
k = put(unreal.SkyLight, (0, 0, 500)); c = k.light_component; c.set_mobility(MOV); c.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP); c.set_editor_property("cubemap", unreal.load_asset(H)); c.set_editor_property("source_cubemap_angle", 130.); c.set_intensity(SKY); c.set_editor_property("lower_hemisphere_is_black", False)
B = "/Game/Materials/M_StudioBack"; E = unreal.MaterialEditingLibrary
m = L.load_asset(B) if L.does_asset_exist(B) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_StudioBack", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew()); E.delete_all_material_expressions(m)
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("two_sided", True); n = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector); n.constant = C(*[x * BACK for x in (1, 1.03, 1.08)]); E.connect_material_property(n, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR); E.recompile_material(m); L.save_loaded_asset(m, False)
put(unreal.PlayerStart, (-6000, 0, 120)); slab((-6000, 0, -50), (6, 6, 1))
IDLE = unreal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle")
T = unreal.load_asset("/Game/Data/DT_Classes"); names = [str(n) for n in unreal.DataTableFunctionLibrary.get_data_table_row_names(T)]
col = {k: unreal.DataTableFunctionLibrary.get_data_table_column_as_string(T, k) for k in ("Mesh", "Weapon", "Offhand")}
path = lambda t: t.split("'")[1] if "'" in t else t
for i, n in enumerate(names):
    y = (i + 2) * 3000.; f = put(unreal.StaticMeshActor, (0, y, -10)); f.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cylinder")); f.set_actor_scale3d(V(2.6, 2.6, .2)); f.static_mesh_component.set_material(0, grey)
    d = put(unreal.StaticMeshActor, (0, y, 0)); d.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Sphere")); d.set_actor_scale3d(V(24, 24, 24)); q = d.static_mesh_component; q.set_material(0, unreal.load_asset(B)); q.set_cast_shadow(False)
    for prop in ("affect_dynamic_indirect_lighting", "affect_distance_field_lighting", "visible_in_ray_tracing", "visible_in_reflection_captures"): q.set_editor_property(prop, False)
    p = put(unreal.SutureProp, (0, y, 0)); p.mesh.set_skeletal_mesh_asset(unreal.load_asset(path(col["Mesh"][i])))
    for c, k in ((p.weapon, "Weapon"), (p.offhand, "Offhand")):
        q = path(col[k][i])
        if q and q != "None": c.set_static_mesh(unreal.load_asset(q))
    own = f"/Game/Anims/A_Idle_{n}"; p.anim = unreal.load_asset(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else unreal.load_asset(own) if L.does_asset_exist(own) else IDLE
    a = (0, y, 105)
    lamp((330, y - 300, 300), a, 160, 160, 420, (1, .93, .84)); lamp((300, y + 380, 170), a, 200, 260, 90, (.80, .88, 1)); lamp((-330, y + 260, 330), a, 90, 200, 620, (.85, .92, 1)); lamp((-330, y - 280, 260), a, 90, 200, 380, (1, .90, .80))
    cams = []
    def cam(tag, yaw, dist, at, fov, up=0.):
        r = math.radians(yaw); e = (math.cos(r) * dist, y + math.sin(r) * dist, at[2] + up); d = (at[0] - e[0], y + at[1] - e[1], at[2] - e[2])
        cams.append(f"{n}_{tag} {e[0]:.1f} {e[1]:.1f} {e[2]:.1f} {math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))):.2f} {math.degrees(math.atan2(d[1], d[0])):.2f} {math.degrees(2 * math.atan(16 / 9 * math.tan(math.radians(fov / 2)))):.2f}")
    cam("1front", -24, 520, (0, 0, 99), 23.5, 12); cam("2back", 152, 480, (0, 0, 99), 25, 25); cam("3side", 78, 520, (0, 0, 99), 23.5, 5); cam("4bust", -20, 220, (0, 0, 158), 21, 6); cam("5torso", 16, 240, (0, 0, 118), 21, 8); cam("6legs", -30, 260, (0, 0, 42), 21, 18)
    open(f"{ROOT}Saved/studio_{n}.txt", "w").write("\n".join(cams))
LE.save_current_level(); unreal.log("@@ studio saved " + " ".join(names))
