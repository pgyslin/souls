"""Builds /Game/Maps/ValCousu from ArtSource/World/layout.json and life.json. With the argument "menu", builds /Game/Maps/Menu:
the same landscape without the game objects, with the actors and shots of the introduction."""
import unreal, json, math, os, sys
MENU = "menu" in sys.argv
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); A = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); L = unreal.EditorAssetLibrary
D = json.load(open(R + "ArtSource/World/layout.json")); LIFE = json.load(open(R + "ArtSource/World/life.json", encoding="utf-8")); V, Ro = unreal.Vector, unreal.Rotator; MAP = "/Game/Maps/Menu" if MENU else "/Game/Maps/ValCousu"
if L.does_asset_exist(MAP): LE.load_level(MAP); A.destroy_actors([a for a in A.get_all_level_actors() if not isinstance(a, unreal.WorldSettings) and a.get_class().get_name() != "Brush"])
else: LE.new_level(MAP)
M = {}; missing = set()
def mesh(n):
    if n not in M:
        M[n] = next((unreal.load_asset(f"/Game/Meshes/{f}/SM_{n}") for f in ("World", "Nature", "Ground") if L.does_asset_exist(f"/Game/Meshes/{f}/SM_{n}")), None)
        if not M[n]: missing.add(n)
    return M[n]
def put(c, x, y, z, yaw=0., pitch=0., roll=0., name=None, folder=None):
    a = A.spawn_actor_from_class(c, V(x * 100, y * 100, z * 100), Ro(roll=roll, pitch=pitch, yaw=yaw))
    if name: a.set_actor_label(name)
    if folder: a.set_folder_path(folder)
    return a
def static(m, x, y, z, pitch, yaw, roll, s, folder="Decor"):
    k = mesh(m)
    if not k: return
    a = put(unreal.StaticMeshActor, x, y, z, yaw, pitch, roll, m, folder); a.static_mesh_component.set_static_mesh(k); a.set_actor_scale3d(V(*s) if isinstance(s, list) else V(s, s, s)); return a
# Ground
T = 8; W = 1024 / T
for i in range(T):
    for j in range(T): static(f"Ground_{i}_{j}", -512 + W * (i + .5), -512 + W * (j + .5), 0, 0, 0, 0, 1, "Sol").static_mesh_component.set_material(0, unreal.load_asset("/Game/Materials/M_Terrain"))
NOCOL = {"CableSpan", "CableFall", "WorldShard"}
# The gaps between the paving stones could hold a character: a smooth hidden floor carries everybody instead.
FLOORS = {"Plaza": ("Cube", 10, 10, .12), "PlazaRound": ("Cylinder", 42, 42, .14), "PlazaTomb": ("Cylinder", 46, 46, .14), "PlazaMetal": ("Cylinder", 48.4, 48.4, .14)}
for o in D["statics"] + LIFE["statics"]:
    a = static(*o)
    if a and o[0] in FLOORS:
        kind, sx, sy, top = FLOORS[o[0]]
        f = put(unreal.StaticMeshActor, o[1], o[2], o[3] + top - .5, o[5], name=f"Sol_{o[0]}", folder="Decor"); f.static_mesh_component.set_static_mesh(unreal.load_asset(f"/Engine/BasicShapes/{kind}")); f.set_actor_scale3d(V(sx, sy, 1)); f.set_actor_hidden_in_game(True)
        f.static_mesh_component.set_editor_property("cast_shadow", False)
    if a and (o[0] in NOCOL or o[0] in FLOORS): a.static_mesh_component.set_collision_profile_name("NoCollision"); a.static_mesh_component.set_editor_property("can_ever_affect_navigation", False)
def kept(n, x, y):
    """False where a camp or a building needs open ground. Grass only leaves the middle of it."""
    g = "Grass" in n
    return all((x - a) ** 2 + (y - b) ** 2 > (q if g else r) ** 2 for a, b, r, q in LIFE["clear"] if abs(x - a) < r)
for n, items in D["scatter"].items():
    items = [i for i in items if kept(n, i[0], i[1])]
    k = mesh(n)
    if not k: continue
    a = put(unreal.SutureScatter, 0, 0, 0, name=f"Scatter_{n}", folder="Nature"); low = any(q in n for q in ("Grass", "Flower", "GlowBells", "BloodLilies", "Reeds", "LilyPads")); plant = low or any(q in n for q in ("Fern", "Shrub", "Branches")); a.set_editor_property("mesh", k); a.set_editor_property("collide", not plant)
    a.set_editor_property("cull_distance", 9000. if low else 14000. if plant else 0.); a.set_editor_property("shadow", not low)
    a.set_editor_property("items", [unreal.Transform(V(x * 100, y * 100, z * 100), Ro(roll=r, pitch=p, yaw=w), V(s, s, s)) for x, y, z, p, w, r, s in items]); a.rerun_construction_scripts() if hasattr(a, "rerun_construction_scripts") else None
COL = dict(ember=(1, .42, .12), gold=(1, .68, .3), arc=(.35, .62, 1), void=(.55, .25, 1), blood=(1, .1, .08))
for x, y, z, c, i, r, f in D["flames"] + LIFE["flames"]:
    a = put(unreal.SutureFlame, x, y, z, name="Lueur", folder="Lumieres"); a.intensity = i; a.set_editor_property("flicker", f)
    if c == "ember" and f: a.fire_high, a.fire_wide, a.fire_drop = (95., 74., 42.) if i <= 40 else (125., 105., 58.)
    a.light.set_light_color(unreal.LinearColor(*COL[c])); a.light.set_attenuation_radius(r * 100)
for x, y, z, w in LIFE["sails"]:
    a = put(unreal.SutureProp, x, y, z, w, name="Ailes", folder="Decor"); a.weapon.set_static_mesh(mesh("WindmillSails")); a.spin = Ro(roll=0, pitch=9, yaw=0)
def game():
    for n, x, y, z, w, turns in LIFE["npcs"]: a = put(unreal.SutureNpc, x, y, z + .90, w, name=f"Habitant_{n}", folder="Jeu"); a.npc_id = n; a.set_editor_property("turns", turns)
    for q, i, m, t, x, y, z, beacon in LIFE["finds"]:
        a = put(unreal.SutureFind, x, y, z + (0 if beacon else .12), i * 77, 0 if beacon else 14, name=f"Quete_{q}_{i}", folder="Jeu"); a.quest_id = q; a.index = i; a.prompt = t; a.set_editor_property("beacon", beacon); a.mesh.set_static_mesh(mesh(m)); a.light.set_relative_location(V(0, 0, 330 if m == "Beacon" else 150 if beacon else 40), False, False)
        if m == "Beacon": a.fire.set_static_mesh(mesh("BeaconFire")); a.fire.set_relative_location(V(0, 0, 180), False, False)
    for x, y, z, n, r, up in LIFE["flocks"]: a = put(unreal.SutureFlock, x, y, z, name="Corbeaux", folder="Jeu"); a.count = n; a.radius = r * 100.; a.set_editor_property("circling", up)
    for e, x, y, z, w in D["spawns"] + LIFE["spawns"]: put(unreal.SutureSpawnPoint, x, y, z + .05, w, name=f"Ennemi_{e}", folder="Jeu").enemy_id = e
    for i, n, x, y, z, w in D["anchors"] + LIFE["anchors"]:
        a = put(unreal.SutureAnchor, x, y, z - .05, w, name=f"Ancre_{i}", folder="Jeu"); a.anchor_id = i; a.display_name = n; a.mesh.set_static_mesh(mesh("AnchorDevice")); a.core.set_static_mesh(mesh("AnchorCore"))
    for b, s, x, y, z, r, w, n in D["arenas"]:
        a = put(unreal.SutureArena, x, y, z + .05, w, name=f"Arene_{b}", folder="Jeu"); a.boss_id = b; a.seal = s; a.radius = r * 100.; a.set_editor_property("needs_seals", n)
    t = put(unreal.SutureRoute, 0, 0, 0, name="Parcours", folder="Jeu"); t.points = [V(x * 100, y * 100, z * 100) for x, y, z, _ in D["route"]]; t.goals = [g for *_, g in D["route"]]
    n = put(unreal.NavMeshBoundsVolume, 0, 0, 30, folder="Jeu"); n.set_actor_scale3d(V(480, 480, 100)); unreal.log(f"@@ nav {n.get_actor_bounds(False)}")
def intro():
    """Actors and shots of the introduction. Heights come from the layout file."""
    P = {k: V(x * 100, y * 100, z * 100) for k, (x, y, z) in D["cine"].items()}; look = unreal.MathLibrary.find_look_at_rotation; up = lambda k, h=0.: P[k] + V(0, 0, h * 100)
    static("AnchorDevice", *D["cine"]["anchor"], 0, 0, 0, 1); static("AnchorCore", *D["cine"]["anchor"][:2], D["cine"]["anchor"][2] + 2.15, 0, 0, 0, 1); f = put(unreal.SutureFlame, *D["cine"]["anchor"][:2], D["cine"]["anchor"][2] + 2.2); f.intensity = 60; f.light.set_attenuation_radius(1600)
    def actor(n, at, to, anim, w=None, s=1., rate=1., off=0., lift=0.):
        a = A.spawn_actor_from_class(unreal.SutureProp, at + V(0, 0, lift), Ro(roll=0, pitch=0, yaw=look(at, to).yaw)); a.set_actor_label(n); a.set_folder_path("Intro"); a.tags = [n]; a.mesh.set_skeletal_mesh_asset(unreal.load_asset(f"/Game/Meshes/Characters/SK_{n}")); a.set_actor_scale3d(V(s, s, s))
        a.anim = unreal.load_asset(anim if anim.startswith("/") else f"/Game/Anims/{anim}"); a.rate = rate; a.offset = off
        if w: a.weapon.set_static_mesh(unreal.load_asset(f"/Game/Meshes/Weapons/SM_{w}"))
        return a
    IDLE = "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle"
    for i, (n, w, an) in enumerate((("Chevalier", "Longsword", "A_Idle_Knight"), ("Gunslinger", "Revolver", IDLE), ("Sorcier", "Staff", IDLE), ("Chronarque", "ClockBlade", IDLE), ("TisseFaille", "RiftBlade", "A_Idle_Knight"))): actor(n, P[f"h{i}"], P["camA"], an, w, off=i * .7)
    actor("Chevalier", P["rimh"], P["ou"], "A_Idle_Knight", "Longsword"); actor("Vharn", P["vh"], P["vc"], "A_Idle_Knight", "Anchorblade", 1.55); actor("Matriarche", P["mh"], P["mc"], "A_Spider_Idle"); actor("Osric", P["oh"], P["oc"], IDLE, "KingMaul", 1.6); actor("Ouroth", P["ou"], P["ouc"], "A_Ouroth_Roar", s=2.6)
    SKY = 1400; far = [(0, 0, 0, 2.2), (150, 60, -40, 1.6), (-160, 120, 30, 1.8), (60, 220, 60, 2.6), (-90, 260, -70, 1.4), (240, 260, 20, 2.0), (-260, 300, 40, 2.4), (120, 420, -20, 3.2), (-60, 480, 70, 2.2), (330, 480, -60, 2.6)]
    for i, (x, y, z, k) in enumerate(far):
        a = put(unreal.SutureProp, x, y, SKY + z, i * 70, i % 3 * 5 - 5, i % 4 * 5 - 7, name="Monde", folder="Intro"); a.weapon.set_static_mesh(mesh("WorldShard")); a.set_actor_scale3d(V(k, k, k)); a.drift = V(30 * (i % 3 - 1), -60, 12 * (i % 2)); a.spin = Ro(roll=0, pitch=0, yaw=1.2 - i % 3)
    shots = []
    def shot(d, a, ta, b, tb, sub="", voice=None, f=(55, 50), cues=(), cut=False, sound=None, at=0., jolt=0., time=.6):
        k = unreal.SutureShot(); k.set_editor_property("From", unreal.Transform(a, look(a, ta))); k.set_editor_property("To", unreal.Transform(b, look(b, tb))); k.set_editor_property("FovFrom", f[0]); k.set_editor_property("FovTo", f[1]); k.set_editor_property("Duration", d); k.set_editor_property("Subtitle", sub)
        if voice: k.set_editor_property("Voice", voice)
        k.set_editor_property("cut", cut); k.set_editor_property("SoundAt", at); k.set_editor_property("Jolt", jolt); k.set_editor_property("JoltTime", time); q = []
        if sound: k.set_editor_property("Sound", sound)
        for n, anim, start, rate in cues: u = unreal.SutureCue(); u.set_editor_property("Actor", n); u.set_editor_property("Anim", unreal.load_asset(f"/Game/Anims/{anim}")); u.set_editor_property("From", start); u.set_editor_property("Rate", rate); q.append(u)
        k.set_editor_property("Cues", q)
        shots.append(k)
    q = lambda x, y, z: V(x * 100, y * 100, (SKY + z) * 100)
    shot(8.6, q(-70, -190, 45), q(30, 160, 10), q(40, -120, 20), q(40, 220, 20), "Il y avait mille mondes.|Chacun avait son ciel, ses rois, et ses morts.", "Intro_1", (60, 52))
    shot(8.6, up("ouc", 1.6), up("ou", 13), up("oud", 3), up("ou", 17), "Puis Ouroth s'est éveillé. Le Dévoreur d'univers.|Il les a avalés, un par un.", "Intro_2", (62, 70), [("Ouroth", "A_Ouroth_Intro", 0, .75)], sound="Roar", at=4.8, jolt=2.2, time=2.4)
    shot(2.9, up("w0", 60), V(6000, -6000, 1000), up("w1", 55), V(4000, -9000, 1500), "Ce qu'il ne digère pas se recoud en lui.", "Intro_3", (65, 62)); shot(1.15, up("g0", 3), up("vh", 9), up("g1", 3), up("vh", 9), "Des royaumes, des époques, des machines sans maître."); shot(1.05, up("n0", 3), up("oh", 5), up("n1", 3), up("oh", 5), "Des royaumes, des époques, des machines sans maître."); shot(1.95, up("r0", 2.2), up("mh", 7), up("r1", 2.6), up("mh", 7), "Des royaumes, des époques, des machines sans maître.")
    shot(4.8, up("f0", 45), V(-29000, 6000, 1500), up("f1", 34), V(-29000, 3000, 1500), "Une seule terre, cousue de mille autres.", None, (62, 55))
    shot(2.8, up("k0", 34), up("ou", 6), up("k1", 32), up("ou", 6), "Trois gardiens tiennent les sceaux de sa gueule.", "Intro_4a", (50, 44))
    # Each boss plays its own scene, once, with a blow or a cry that shakes the camera.
    shot(4.6, up("vc", .5), up("vh", 1.5), up("vc", 1.3), up("vh", 2.3), "Un chevalier sans porte.", "Intro_4b", (46, 36), [("Vharn", "A_Intro_Vharn", 0, 1)], True, "Impact", 3.0, 1.0)
    shot(5.0, up("mc", 1.0), up("mh", 1.6), up("mc", 2.0), up("mh", 3.0), "Une mère de câbles.", "Intro_4c", (58, 50), [("Matriarche", "A_Spider_Intro", 0, 1)], True, "Zap", 3.1, 1.4, 1.1)
    shot(5.0, up("oc", 1.6), up("oh", 1.8), up("oc", .9), up("oh", 2.4), "Un roi fait de sept rois.", "Intro_4d", (40, 46), [("Osric", "A_Intro_Osric", 0, 1)], True, "Impact", 3.1, 1.8, .9)
    shot(8.4, up("camA", 1.0), up("anchor", 2.2), up("camB", 1.7), up("anchor", 1.9), "Mais les Ancres se rallument.|Elles ramènent des Rescapés, arrachés à des univers qui ne se sont jamais connus.", "Intro_5", (62, 50))
    shot(1.65, up("rimd", 1.7), up("rimh", 1.6), up("rimd", 1.75), up("rimh", 1.62), "Lève-toi, Rescapé.", "Intro_6", (36, 34)); shot(7.4, up("rimd", 2.2), up("ou", 14), up("rimc", 6.5), up("ou", 16), "Brise les sceaux.|Et tue, de l'intérieur, ce qui a mangé le ciel.", None, (60, 72), [("Ouroth", "A_Ouroth_Intro", 2, .6)], sound="Roar", at=2.7, jolt=1.6, time=2.2)
    c = put(unreal.SutureCinematic, 0, 0, 0, name="Cinematique", folder="Intro"); c.shots = shots; m = up("camB", 1.35) + V(260, 60, 0); c.menu_view = unreal.Transform(m, look(m, up("anchor", 2.0) + V(-420, 0, 0))); unreal.log(f"@@ intro {len(shots)} shots, {sum(k.get_editor_property('Duration') for k in shots):.1f}s")
intro() if MENU else game()
# The devourer's eye over the maw, the wound of the sky, and the lake.
MV = unreal.ComponentMobility.MOVABLE; mx, my, mz = D["places"]["maw"]
def shell(n, x, y, z, r, mat, order):
    a = put(unreal.StaticMeshActor, x, y, z, name=n, folder="Ciel"); c = a.static_mesh_component; c.set_mobility(MV); c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Sphere")); c.set_material(0, unreal.load_asset(mat)); a.set_actor_scale3d(V(r * 2, r * 2, r * 2)); c.set_collision_profile_name("NoCollision")
    for k, v in dict(cast_shadow=False, affect_dynamic_indirect_lighting=False, affect_distance_field_lighting=False, visible_in_ray_tracing=False, can_ever_affect_navigation=False, translucency_sort_priority=order).items(): c.set_editor_property(k, v)
shell("Oeil", mx, my, 230, 96, "/Game/FX/M_Hole", -50); shell("Dechirure", 0, 0, 0, 9000, "/Game/FX/M_Tear", -100)
lx, ly, lz, lw, lh = D["places"]["lake"]; a = put(unreal.StaticMeshActor, lx, ly, lz, name="Lac", folder="Sol"); c = a.static_mesh_component; c.set_static_mesh(mesh("Lake")); c.set_collision_profile_name("NoCollision"); c.set_editor_property("cast_shadow", False); c.set_editor_property("can_ever_affect_navigation", False)
# Weather of the zones, followed by the camera.
a = put(unreal.SutureAtmosphere, 0, 0, 0, name="Atmosphere", folder="Lumieres"); a.set_editor_property("cells", [unreal.Color(r=c[0], g=c[1], b=c[2], a=c[3]) for c in D["zones"]]); a.set_editor_property("span", 102400.); a.set_editor_property("lake", V(lx * 100, ly * 100, lz * 100)); a.set_editor_property("lake_radius", 5600.)
# Light: a low sun behind the fortress, thick haze, shadows of clouds.
s = put(unreal.DirectionalLight, 0, 0, 200, 38, -17, name="Soleil", folder="Lumieres").light_component; s.set_mobility(MV); s.set_intensity(8.); s.set_light_color(unreal.LinearColor(1, .76, .50)); s.set_editor_property("volumetric_scattering_intensity", 1.6); s.set_editor_property("atmosphere_sun_light", True); s.set_editor_property("light_source_angle", 1.2); s.set_light_function_material(unreal.load_asset("/Game/FX/M_CloudShadow")); s.set_editor_property("light_function_fade_distance", 200000.)
s.set_editor_property("enable_light_shaft_bloom", True); s.set_editor_property("bloom_scale", .12); s.set_editor_property("bloom_threshold", .3)
k = put(unreal.SkyLight, 0, 0, 200, folder="Lumieres").light_component; k.set_mobility(MV); k.set_editor_property("real_time_capture", True); k.set_intensity(2.1); k.set_light_color(unreal.LinearColor(.72, .86, 1))
put(unreal.SkyAtmosphere, 0, 0, 0, folder="Lumieres"); put(unreal.VolumetricCloud, 0, 0, 0, folder="Lumieres")
f = put(unreal.ExponentialHeightFog, 0, 0, -10, folder="Lumieres").component; f.set_editor_property("fog_density", .016); f.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(.030, .034, .040)); f.set_editor_property("fog_height_falloff", .06); f.set_editor_property("enable_volumetric_fog", True); f.set_editor_property("volumetric_fog_scattering_distribution", .6); f.set_editor_property("volumetric_fog_extinction_scale", 1.1); f.set_editor_property("volumetric_fog_distance", 9000); f.set_editor_property("fog_max_opacity", .92)
def mist(x, y, z, r, dens, col, low=1.6, flat=1., glow=(0, 0, 0)):
    """Pool of mist: a flattened sphere, denser near the ground."""
    a = put(unreal.LocalFogVolume, x, y, z, name="Brume", folder="Lumieres"); a.set_actor_scale3d(V(r, r, r * flat)); c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
    for k, v in dict(radial_fog_extinction=dens * .35, height_fog_extinction=dens, height_fog_falloff=low * 1000, height_fog_offset=-.12, fog_albedo=unreal.LinearColor(*col, 1), fog_phase_g=.35, fog_emissive=unreal.LinearColor(*glow, 1)).items(): c.set_editor_property(k, v)
for x, y, r in ((85, 318, 46), (122, 330, 40), (70, 296, 34)): mist(x, y, lz + .5, r, .55, (1, .93, .86), 3.2)
for x, y, z, _ in D["route"]:
    if z < -12 and x > 120 and y > -120: mist(x, y, z, 30, .22, (.70, 1, .95), 3.2, 1, (0, .0012, .001))
for x, y, r in ((-150, -262, 40), (-70, -262, 40), (-110, -215, 36), (-110, -330, 42)): mist(x, y, D["places"]["necro"][2], r, .6, (.84, .90, 1), 3.4)
for a0 in range(0, 360, 60): mist(mx + 62 * math.cos(math.radians(a0)), my + 62 * math.sin(math.radians(a0)), mz + 1, 44, .32, (1, .62, .60), 3.0, 1, (.0022, .0002, .0003))
p = put(unreal.PostProcessVolume, 0, 0, 0, folder="Lumieres"); p.set_editor_property("unbound", True); q = p.get_editor_property("settings")
for n, x in dict(auto_exposure_min_brightness=-3.0, auto_exposure_max_brightness=2.2, auto_exposure_bias=.3, bloom_intensity=.85, vignette_intensity=.42, film_grain_intensity=.06, motion_blur_amount=0., lumen_scene_lighting_quality=.75, lumen_final_gather_quality=.6).items(): q.set_editor_property("override_" + n, True); q.set_editor_property(n, x)
p.set_editor_property("settings", q)
LE.save_current_level(); unreal.log(f"@@ world saved, {len(A.get_all_level_actors())} actors, missing {sorted(missing)}")
