"""Imports textures and builds every master material and instance."""
import unreal, glob, os, sys
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); L = unreal.EditorAssetLibrary; T = unreal.AssetToolsHelpers.get_asset_tools(); M = unreal.MaterialEditingLibrary
E = lambda n: getattr(unreal, "MaterialExpression" + n); P = unreal.MaterialProperty
# --- Textures ---
jobs = []
FORCE = [a[6:] for a in sys.argv if a.startswith("--tex=")]
def tex(path, name, kind):
    dst = f"/Game/Textures/{name}"
    if name in FORCE or not L.does_asset_exist(dst):
        t = unreal.AssetImportTask(); t.filename = path; t.destination_path = "/Game/Textures"; t.destination_name = name; t.automated = True; t.replace_existing = True; t.save = False; jobs.append((t, name, kind))
SETS = {}; PLANTS = ("grass_medium_01", "fern_02", "shrub_02", "flower_gazania", "flower_ursinia", "flower_empodium", "shrub_sorrel_01", "quiver_tree_02", "leaves")
for d in sorted(glob.glob(R + "ArtSource/PolyHaven/Textures/*")):
    n = os.path.basename(d); SETS[n] = f"T_{n}"
    for f, k in (("Diffuse", "D"), ("nor_dx", "N"), ("arm", "ARM")): tex(f"{d}/{n}_{f}.jpg", f"T_{n}_{k}", k)
for d in sorted(glob.glob(R + "ArtSource/PolyHaven/Models/*/textures")):
    n = os.path.basename(os.path.dirname(d)); SETS["PH_" + n] = f"T_{n}"
    for f in glob.glob(d + "/*.jpg"): "_diff_" in f and os.path.exists(R + f"ArtSource/Textures/T_{n}_D.png") or tex(f, f"T_{n}_" + ("D" if "_diff_" in f else "NGL" if "_nor_" in f else "ARM"), "D" if "_diff_" in f else "NGL" if "_nor_" in f else "ARM")
for f in glob.glob(R + "ArtSource/Textures/*.png"):
    n = os.path.basename(f)[:-4]; tex(f, n, "N" if n.endswith("_N") else "D" if n.endswith("_D") else "UI" if n.startswith("T_UI") else "ZONE" if n.startswith("T_Zones") else "ARM")
if jobs: T.import_asset_tasks([j[0] for j in jobs])
for _, n, k in jobs:
    a = L.load_asset(f"/Game/Textures/{n}")
    if not a: unreal.log(f"@@ texture failed {n}"); continue
    a.set_editor_property("srgb", k in ("D", "UI"))
    a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if k in ("N", "NGL") else unreal.TextureCompressionSettings.TC_MASKS if k == "ARM" else unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP if k == "ZONE" else unreal.TextureCompressionSettings.TC_EDITOR_ICON if k == "UI" else unreal.TextureCompressionSettings.TC_DEFAULT)
    if k == "NGL": a.set_editor_property("flip_green_channel", True)
    if k == "D" and n[2:-2] in PLANTS: a.set_editor_property("do_scale_mips_for_alpha_coverage", True); a.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0, 0, 0, .35))  # Leaves keep their surface at a distance.
    if k == "ZONE": a.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS); a.set_editor_property("never_stream", True); a.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); a.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    L.save_loaded_asset(a, False)
unreal.log(f"@@ textures imported {len(jobs)}")
sys.path.insert(0, R + "Tools")
from ue_graph import G, noise
import ue_world_materials
# --- Surface: characters, weapons and buildings ---
# Things of the world take the weather of their zone: snow and rime, wet stone, moss, red veins near the maw. Characters are not Nanite and stay as they are.
ZONE = """float mid = Noise.SampleLevel(NoiseSampler, WP.xy / 1500., 0).g; float3 w = abs(N); w /= w.x + w.y + w.z; float3 q = WP / 170.; float3 k = Noise.Sample(NoiseSampler, q.xy).rgb * w.z + Noise.Sample(NoiseSampler, q.yz).rgb * w.x + Noise.Sample(NoiseSampler, q.xz).rgb * w.y; float3 c = C;
float moss = saturate((N.z + M1 - 1.05) * Moss * 3. * (.45 + 1.3 * Z.a + .5 * Z.g) * (1. - Z.b)); c = lerp(c, MossColor * (L + .6) * lerp(.8, 1.3, k.r), moss); Rough = lerp(R, .92, moss); Metal = Me * (1. - moss);
float frost = saturate((Z.r - .5) * 2.4 + (mid - .5) * .8 + .5) * step(.02, Z.r); float snow = frost * smoothstep(.42, .72, N.z + (k.g - .5) * .5); c = lerp(c, dot(c, .33) * float3(.86, .96, 1.18) + float3(.018, .024, .036), frost * (.35 + .5 * k.r)); c = lerp(c, float3(.60, .68, .80) * lerp(.85, 1.05, k.b), snow); Rough = lerp(Rough, .70, snow); Metal *= 1. - snow;
float wet = saturate(Z.g * 1.2) * (1. - frost); c *= lerp(1., .55, wet); Rough *= lerp(1., .48 + .3 * k.g, wet);
float hot = saturate((Z.b - .35) * 2.); c = lerp(c, c * float3(.46, .30, .34), hot); float vein = smoothstep(.030, .004, abs(k.r - .5)) * smoothstep(.42, .62, mid * .5 + k.g * .5); Glow = float3(1.2, .13, .07) * vein * hot * saturate(1.2 - length(WP - Cam) / 5000.) * .6 * (1.1 + sin(length(WP.xy - Hole.xy) * .0042 - T * 1.7)) * 1.2; Flat = max(snow, moss * .5); return c;"""
def surface(name, two=False, sway=False):
    g = G(name, two_sided=two, used_with_skeletal_mesh=True, used_with_instanced_static_meshes=True, used_with_nanite=True); uv = g.mul(g.n("TextureCoordinate"), g.sp("Tiling", 1)); vc = g.n("VertexColor")
    d = g.tx("Diffuse", "T_Forged_D", uv); arm = g.tx("ARM", "T_Forged_ARM", uv, "ARM"); nm = g.tx("Normal", "T_Forged_N", uv, "N")
    # Tint keeps the texture's contrast; Grey removes its own hue first.
    des = g.n("Desaturation"); g.link((d, "RGB"), des, ""); g.link(g.sp("Grey", 0), des, "Fraction")
    base = g.mul(des, g.vp("Tint", 1, 1, 1, 1)); big = noise(g, .0011)
    base = g.mul(base, g.lerp(1, g.lerp(.72, 1.22, big), g.sp("Variation", .6)))
    wear = g.sat(g.mul((vc, "R"), g.sp("Wear", 1))); base = g.lerp(base, g.vp("WearColor", .5, .48, .45, 1), wear)
    ao = (vc, "G"); base = g.lerp(g.mul(base, g.vp("DirtColor", .35, .3, .25, 1)), base, g.lerp(1, ao, g.sp("Dirt", 1)))  # Dirt gathers in the hollows.
    rough = g.sat(g.add(g.mul((arm, "G"), g.sp("Rough", 1)), g.sp("RoughAdd", 0))); rough = g.lerp(rough, g.mul(rough, .7), wear); met = g.sat(g.add(g.mul((arm, "B"), g.sp("MetalTex", 0)), g.sp("Metal", 0)))
    wp = g.n("WorldPosition"); z = g.code("return Zones.SampleLevel(ZonesSampler, (WP.xy / 100. + 512.) / 1024., 0);", 4, WP=wp, Zones=g.obj("T_Zones")); sw = g.n("NaniteReplace"); g.link(g.n("Constant4Vector", constant=unreal.LinearColor(0, 0, 0, 0)), sw, "Default"); g.link(z, sw, "Nanite")
    e = g.code(ZONE, 3, dict(Rough=1, Metal=1, Glow=3, Flat=1), C=base, R=rough, Me=met, Z=sw, WP=wp, N=g.n("VertexNormalWS"), M1=noise(g, .004, "G"), L=(d, "G"), Moss=g.sp("Moss", 0), MossColor=g.vp("MossColor", .075, .095, .022, 1), Noise=g.obj("T_Noise"), T=g.n("Time"), Cam=g.n("CameraPositionWS"), Hole=g.shared("Hole"))
    g.out((e, "return"), P.MP_BASE_COLOR); g.out(g.sat((e, "Rough")), P.MP_ROUGHNESS); g.out((e, "Metal"), P.MP_METALLIC); g.out(g.mul(g.lerp((arm, "R"), 1, .3), g.lerp(1, ao, .8)), P.MP_AMBIENT_OCCLUSION); g.out(g.sp("Specular", .4), P.MP_SPECULAR)
    g.out(g.add(g.mul((vc, "B"), g.mul(g.vp("Glow", 1, .4, .1, 1), g.sp("GlowPower", 0))), (e, "Glow")), P.MP_EMISSIVE_COLOR)
    g.out(g.code("return float3(N.xy * Bump * (1. - F * .75), N.z);", 3, N=(nm, "RGB"), Bump=g.sp("Bump", 1), F=(e, "Flat")), P.MP_NORMAL)
    if sway:
        t = g.n("Time"); f = g.n("ComponentMask", r=True, g=False, b=False, a=False); g.link(wp, f, ""); f2 = g.n("ComponentMask", r=False, g=False, b=True, a=False); g.link(wp, f2, "")
        ph = g.add(g.mul(t, 1.7), g.add(g.mul(f, .012), g.mul(f2, .02))); s1 = g.one("Sine", ph, period=6.283); s2 = g.one("Sine", g.mul(ph, 2.3), period=6.283)
        off = g.mul(g.mul(g.mul((vc, "A"), 1), g.sp("Sway", 5)), g.add(s1, g.mul(s2, .4))); g.out(g.mul(off, (.8, .6, .1)), P.MP_WORLD_POSITION_OFFSET)
    return g.done()
surface("M_Surface"); surface("M_Cloth", two=True, sway=True)
# --- Light emitting and effects ---
g = G("M_Glow", shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_skeletal_mesh=True, used_with_instanced_static_meshes=True, used_with_nanite=True)
t = g.n("Time"); pulse = g.lerp(1, g.add(.75, g.mul(g.one("Sine", g.mul(t, g.sp("PulseSpeed", 1.6)), period=6.283), .25)), g.sp("Pulse", 1)); nz = g.tx("Noise", "T_Noise", g.add(g.mul(g.n("TextureCoordinate"), 3), g.mul(t, .03)), "ARM")
g.out(g.mul(g.mul(g.vp("Color", 1, .4, .1, 1), g.sp("Power", 8)), g.mul(pulse, g.lerp(.45, 1.3, (nz, "R")))), P.MP_EMISSIVE_COLOR); g.done()
fx = dict(shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True, used_with_instanced_static_meshes=True)
g = G("M_FX", "/Game/FX", **fx); uv = g.n("TextureCoordinate"); u = g.n("ComponentMask", r=True, g=False, b=False, a=False); g.link(uv, u, ""); w = g.n("ComponentMask", r=False, g=True, b=False, a=False); g.link(uv, w, "")
# V runs across the shape: bright on one side, nothing on the other. U is revealed by Sweep.
sweep = g.sat(g.mul(g.sub(g.sp("Sweep", 1), g.sub(u, .1)), 10)); tail = g.lerp(1, u, g.sp("Tail", 0)); nz = g.tx("Noise", "T_Noise", g.add(g.mul(uv, 2), g.mul(g.n("Time"), .4)), "ARM")
g.out(g.mul(g.mul(g.vp("Color", 1, .6, .2, 1), g.mul(g.sp("Fade", 1), g.sp("Power", 9))), g.mul(g.mul(g.pow(g.sat(w), 2.2), sweep), g.mul(tail, g.lerp(.5, 1.3, (nz, "G"))))), P.MP_EMISSIVE_COLOR); g.done()
# --- Instances ---
def inst(name, parent="M_Surface", tset=None, **k):
    p = f"/Game/Materials/MI_{name}"; mi = L.load_asset(p) if L.does_asset_exist(p) else T.create_asset(f"MI_{name}", "/Game/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(mi, L.load_asset(parent if parent.startswith("/") else f"/Game/Materials/{parent}"))
    if tset:
        for a, s in (("Diffuse", "_D"), ("Normal", "_N"), ("ARM", "_ARM")):
            t = f"/Game/Textures/{tset}{s}"; t = t if L.does_asset_exist(t) else f"/Game/Textures/{tset}_NGL" if s == "_N" else t
            if L.does_asset_exist(t): M.set_material_instance_texture_parameter_value(mi, a, L.load_asset(t))
    for a, v in k.items():
        if isinstance(v, tuple): M.set_material_instance_vector_parameter_value(mi, a, unreal.LinearColor(*v, 1))
        else: M.set_material_instance_scalar_parameter_value(mi, a, float(v))
    M.update_material_instance(mi); L.save_loaded_asset(mi, False)
F = "T_Forged"; met = dict(Metal=1, Tiling=2.2)
inst("Steel", tset=F, Tint=(.52, .53, .56), WearColor=(.78, .78, .8), Rough=.85, **met); inst("DarkSteel", tset=F, Tint=(.13, .135, .15), WearColor=(.5, .5, .52), Rough=.95, **met)
inst("Gold", tset=F, Tint=(.95, .62, .26), WearColor=(1, .8, .45), Rough=.75, **met); inst("Brass", tset=F, Tint=(.62, .4, .17), WearColor=(.9, .66, .32), Rough=.9, **met); inst("Copper", tset=F, Tint=(.7, .3, .16), WearColor=(.95, .55, .35), Rough=.9, **met); inst("Silver", tset=F, Tint=(.8, .82, .86), WearColor=(.95, .95, 1), Rough=.65, **met)
inst("Rust", tset="T_rusty_metal_02", Tint=(.8, .7, .62), WearColor=(.4, .3, .22), Metal=.35, MetalTex=.5, Tiling=1.4); inst("Leather", tset="T_brown_leather", Tint=(.42, .32, .26), WearColor=(.3, .2, .13), Tiling=3, Rough=1.05); inst("LeatherDark", tset="T_brown_leather", Tint=(.13, .11, .1), WearColor=(.16, .12, .09), Tiling=3)
inst("Bone", tset="T_concrete_moss", Grey=.75, Tint=(1.5, 1.25, .9), WearColor=(.8, .7, .52), Tiling=2.5, Rough=.8); inst("Black", tset=F, Tint=(.012, .012, .014), Wear=0, Metal=0, Rough=1.6, Specular=.05); inst("Flesh", tset="T_concrete_moss", Grey=.6, Tint=(.62, .46, .38), WearColor=(.35, .2, .17), Tiling=2.2, Rough=.65); inst("Wood", tset="T_dark_wooden_planks", Tint=(.8, .7, .6), WearColor=(.3, .22, .15), Tiling=.8)
for n, c in dict(Blue=(.09, .14, .26), Red=(.26, .035, .03), Green=(.09, .13, .065), Grey=(.2, .2, .21), White=(.75, .7, .6), Black=(.035, .035, .042), Purple=(.115, .06, .16), Brown=(.22, .14, .085), Teal=(.05, .15, .165), Rag=(.26, .22, .17), Ochre=(.34, .2, .07)).items():
    inst(f"Cloth{n}", "M_Cloth", "T_rough_linen", Grey=.85, Tint=tuple(x * 1.25 for x in c), WearColor=tuple(min(1, x * 1.5 + .04) for x in c), Tiling=4, Rough=1.1, Specular=.2)
for n, c, p in (("Ember", (1, .3, .05), 14), ("Arc", (.22, .55, 1), 14), ("Void", (.5, .13, 1), 14), ("Gold", (1, .66, .22), 12), ("Blood", (1, .04, .03), 12), ("Time", (.2, 1, .75), 10), ("White", (1, .92, .8), 14)): inst(f"Glow{n}", "M_Glow", Color=c, Power=p)
S = dict(WearColor=(.42, .4, .37), Wear=.5)
inst("Brick", tset="T_castle_brick_07", Tint=(.82, .78, .74), Moss=.7, Tiling=.5, **S); inst("BrickDark", tset="T_castle_brick_07", Tint=(.45, .43, .44), Moss=.35, Tiling=.5, **S); inst("Slab", tset="T_monastery_stone_floor", Tint=(.8, .77, .72), Moss=.35, Tiling=.45, **S); inst("Stone", tset="T_concrete_moss", Grey=.5, Tint=(.95, .9, .84), Moss=.6, Tiling=.7, **S); inst("StoneDark", tset="T_concrete_moss", Grey=.7, Tint=(.42, .41, .44), Moss=.2, Tiling=.7, **S)
inst("Wall", tset="T_mossy_stone_wall", Tint=(.85, .8, .75), Moss=.7, Tiling=.45, **S); inst("Roof", tset="T_castle_wall_slates", Tint=(.42, .42, .48), Moss=.5, Tiling=.45, **S); inst("Plank", tset="T_dark_wooden_planks", Tint=(.75, .68, .6), Tiling=.5, Moss=.25, WearColor=(.3, .24, .17), Wear=.6); inst("Rock", tset="T_rock_face_03", Tint=(.8, .77, .74), Moss=.6, Tiling=.25, **S); inst("Bark", tset="T_pine_bark", Tint=(.7, .65, .6), Tiling=1, Moss=.4, Wear=0)
inst("Plate", tset="T_metal_plate", Tint=(.42, .42, .45), Metal=.9, Tiling=.6, WearColor=(.5, .42, .35), Moss=.12); inst("RustPlate", tset="T_rusty_metal_02", Tint=(.8, .72, .66), Metal=.25, MetalTex=.5, Tiling=.6, WearColor=(.4, .3, .22), Moss=.25); inst("Cable", tset="T_rough_linen", Grey=1, Tint=(.09, .085, .085), Tiling=2, Wear=.2, Moss=.2, Rough=.8); inst("Meat", tset="T_rock_face_03", Glow=(.55, .12, 1), GlowPower=5, Grey=.6, Tint=(.27, .085, .09), Tiling=.35, Rough=.5, WearColor=(.36, .15, .13), Wear=.5, Moss=0)
inst("Thread", tset="T_rough_linen", Grey=1, Tint=(.62, .42, .17), WearColor=(.9, .66, .3), Wear=.5, Tiling=2, Rough=.9, Moss=.15)
# Plants. Tall is the height, in centimetres, above which the wind has its full strength; Far the distance where grass has sunk into the ground.
GRASS = dict(Tint=(.62, .66, .26), Hue=.35, Dry=1, Shine=.45, Root=.35, Trans=.9, Sway=11, Bend=1, Tall=55, Far=9000, Size=1.1, Mass=1, Bump=.4)
for k, s in SETS.items():
    n = k[3:]
    if not k.startswith("PH_"): continue
    if n == "grass_medium_01": inst(k, "M_Plant", s, **GRASS)
    elif n == "fern_02": inst(k, "M_Plant", s, Tint=(.95, 1.05, .55), Hue=.8, Dry=.8, Shine=.25, Root=.4, Trans=.9, Sway=6, Tall=45, Far=14000, Size=1.1)
    elif n == "shrub_02": inst(k, "M_Plant", s, Tint=(1.05, 1.0, .6), Hue=.8, Dry=.9, Root=.45, Trans=.7, Sway=6, Tall=70, Far=14000, Size=1.4)
    elif n == "shrub_sorrel_01": inst(k, "M_Plant", s, Tint=(1.0, 1.05, .75), Hue=1, Dry=.2, Zone=.3, Root=.6, Trans=.8, Sway=3, Tall=25, Far=8000, Size=1.1)
    elif n.startswith("flower"): inst(k, "M_Plant", s, Tint=(1.35, 1.25, 1.1), Hue=1.15, Dry=0, Zone=.15, Shine=.1, Root=.6, Trans=.6, Sway=4, Tall=30, Far=9500, Size=1.1)
    elif n == "dry_branches_medium_01": inst(k, "M_Plant", s, Tint=(.8, .72, .6), Hue=.7, Dry=0, Zone=.4, Trans=0, Sway=0, Bend=0, Tall=60, Far=14000, Size=1.2)
    elif n == "quiver_tree_02": inst(k, "M_Plant", s, Tint=(.9, .95, .8), Hue=1, Dry=.1, Zone=.5, Trans=.2, Sway=1, Bend=0, Tall=200, Mass=0)
    else: inst(k, "M_Surface", s, Tint=(.9, .87, .82), Wear=0, Dirt=0, Moss=.45)
LEAF = dict(Shine=.12, Root=1, Bend=0, Tall=300, Mass=1, Bump=.5); inst("Leaves", "M_Plant", "T_leaves", Hue=.6, Tint=(.98, 1.10, .50), Dry=.75, Trans=.85, Sway=13, Cold=(3.4, 3.5, 4.6), Hot=(3.0, .40, .28), **LEAF); inst("LeavesSuture", "M_Plant", "T_leaves", Hue=0, Tint=(3.1, 1.45, 1.05), Dry=0, Zone=0, Trans=.9, Sway=16, Light=.35, **LEAF)
inst("Bloom", "M_Bloom", Light=6, Sway=5, Tall=45, Size=1.1, Far=9000); inst("Crystal", "M_Crystal"); inst("Water", "M_Water")
for n in ("Motes", "Flame", "Sparks"): inst(n, f"/Game/FX/M_{n}")
unreal.log("@@ materials done")
