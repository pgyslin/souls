"""Builds /Game/Maps/Gallery, a lit stage with every character, creature and weapon, and writes the camera list."""
import unreal
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); A = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); L = unreal.EditorAssetLibrary
V, R = unreal.Vector, unreal.Rotator
def put(c, at, yaw=0, pitch=0): return A.spawn_actor_from_class(c, V(*at), R(roll=0, pitch=pitch, yaw=yaw))
if L.does_asset_exist("/Game/Maps/Gallery"): LE.load_level("/Game/Maps/Gallery"); A.destroy_actors([a for a in A.get_all_level_actors() if not isinstance(a, (unreal.WorldSettings, unreal.Brush))])
else: LE.new_level("/Game/Maps/Gallery")
s = put(unreal.DirectionalLight, (0, 0, 1000), 200, -38); s.light_component.set_intensity(7); s.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); s.light_component.set_light_color(unreal.LinearColor(1, .86, .7))
k = put(unreal.SkyLight, (0, 0, 1000)); k.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); k.light_component.set_editor_property("real_time_capture", True); put(unreal.SkyAtmosphere, (0, 0, 0))
f = put(unreal.StaticMeshActor, (0, 0, -50)); f.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube")); f.set_actor_scale3d(V(120, 120, 1)); f.static_mesh_component.set_material(0, unreal.load_asset("/Game/Materials/MI_StoneDark"))
def anim(n): p = f"/Game/Anims/{n}"; return unreal.load_asset(p) if L.does_asset_exist(p) else None
IDLE = unreal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle"); cams = []
W = dict(Chevalier="Longsword", Guerrier="Greatsword", Voleur="Dagger", Pisteur="Bow", Sorcier="Staff", Clerc="Mace", Gunslinger="Revolver", TisseFaille="RiftBlade", ForgeAme="Gauntlet", Moissonneur="Scythe", Chronarque="ClockBlade", Husk="RustSword", Soldat="Longsword", Brute="Maul", Vharn="Vharn_Anchor", Osric="KingMaul")
def prop(n, at, yaw, a, w=None, scale=1):
    p = put(unreal.SutureProp, at, yaw); p.mesh.set_skeletal_mesh_asset(unreal.load_asset(f"/Game/Meshes/Characters/SK_{n}")); p.anim = a; p.set_actor_scale3d(V(scale, scale, scale))
    if w: p.weapon.set_static_mesh(unreal.load_asset(f"/Game/Meshes/Weapons/SM_{w}"))
    return p
for i, (n, w) in enumerate(W.items()):
    y = (i % 8) * 170 - 595; x = -(i // 8) * 900; prop(n, (x, y, 0), 0, IDLE if i % 2 == 0 or n == "Pisteur" else anim("A_Idle_Knight") or IDLE, w)
for r in (0, 1):
    for h in (0, 1): cams.append((f"g{r}{h}", 430 - 900 * r, -340 + 680 * h, 120, -5, 180, 78))
for i, (n, a, d, z) in enumerate((("Drone", "A_Drone_Idle", 300, 120), ("Matriarche", "A_Spider_Walk", 900, 230), ("Ouroth", "A_Ouroth_Idle", 1300, 420))): prop(n, (-2600 - 600 * i, -2200 + 2200 * i, 0), 0, anim(a)); cams.append((f"m{i}", -2600 - 600 * i + d, -2200 + 2200 * i - d * .35, z, -3, 160, 62))
for i, (n, x) in enumerate((("A_Ouroth_Slam", 0), ("A_Ouroth_Death", 1))): pass
open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Saved/cams_gallery.txt", "w").write("\n".join(" ".join(map(str, c)) for c in cams))
LE.save_current_level(); unreal.log("@@ gallery saved")
