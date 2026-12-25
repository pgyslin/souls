"""Builds a flat test level and an empty menu level, used only to prove the combat code."""
import unreal
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); A = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
V, R = unreal.Vector, unreal.Rotator
def put(c, at, rot=(0, 0, 0)): return A.spawn_actor_from_class(c, V(*at), R(roll=rot[0], pitch=rot[1], yaw=rot[2]))
def light():
    s = put(unreal.DirectionalLight, (0, 0, 1000), (0, -35, 40)); s.light_component.set_intensity(6.0); s.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    k = put(unreal.SkyLight, (0, 0, 1000)); k.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); k.light_component.set_editor_property("real_time_capture", True)
    put(unreal.SkyAtmosphere, (0, 0, 0)); put(unreal.ExponentialHeightFog, (0, 0, 0))
LE.new_level("/Game/Maps/Menu"); light(); c = put(unreal.SutureCinematic, (0, 0, 200)); LE.save_current_level()
LE.new_level("/Game/Maps/ValCousu"); light()
cube = unreal.load_asset("/Engine/BasicShapes/Cube")
f = put(unreal.StaticMeshActor, (0, 0, -50)); f.static_mesh_component.set_static_mesh(cube); f.set_actor_scale3d(V(140, 140, 1))
f.static_mesh_component.set_material(0, unreal.load_asset("/Engine/EngineMaterials/WorldGridMaterial"))
a = put(unreal.SutureAnchor, (-4000, 0, 0)); a.anchor_id = "Lande"; a.display_name = "Lande"
for i, (e, x, y) in enumerate([("Husk", -2200, 0), ("Soldat", -1200, 300), ("Arbaletrier", -900, -900)]):
    s = put(unreal.SutureSpawnPoint, (x, y, 0), (0, 0, 180)); s.enemy_id = e
r = put(unreal.SutureArena, (3000, 0, 0), (0, 0, 180)); r.boss_id = "Vharn"; r.seal = 1; r.radius = 1800
t = put(unreal.SutureRoute, (0, 0, 0)); t.points = [V(-2200, 0, 0), V(-1000, 0, 0), V(400, 0, 0), V(3000, 0, 0)]; t.goals = [0, 0, 0, 1]
n = put(unreal.NavMeshBoundsVolume, (0, 0, 0)); n.set_actor_scale3d(V(70, 70, 10)); unreal.log(f"@@ nav {n.get_actor_bounds(False)}")
LE.save_current_level(); unreal.log("@@ maps saved")
