"""Imports textures and builds every master material and instance."""
import unreal, glob, os, sys, json
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); L = unreal.EditorAssetLibrary; T = unreal.AssetToolsHelpers.get_asset_tools(); M = unreal.MaterialEditingLibrary
E = lambda n: getattr(unreal, "MaterialExpression" + n); P = unreal.MaterialProperty
# --- Textures ---
jobs = []
FORCE = [a[6:] for a in sys.argv if a.startswith("--tex=")]
def tex(path, name, kind):
    dst = f"/Game/Textures/{name}"
    if name in FORCE or not L.does_asset_exist(dst):
        t = unreal.AssetImportTask(); t.filename = path; t.destination_path = "/Game/Textures"; t.destination_name = name; t.automated = True; t.replace_existing = True; t.save = False; jobs.append((t, name, kind))
SETS = {}
for d in sorted(glob.glob(R + "ArtSource/PolyHaven/Textures/*")):
    n = os.path.basename(d); SETS[n] = f"T_{n}"
    for f, k in (("Diffuse", "D"), ("nor_dx", "N"), ("arm", "ARM")): tex(f"{d}/{n}_{f}.jpg", f"T_{n}_{k}", k)
for d in sorted(glob.glob(R + "ArtSource/PolyHaven/Models/*/textures")):
    n = os.path.basename(os.path.dirname(d)); SETS["PH_" + n] = f"T_{n}"
    for f in glob.glob(d + "/*.jpg"): "_diff_" in f and os.path.exists(R + f"ArtSource/Textures/T_{n}_D.png") or tex(f, f"T_{n}_" + ("D" if "_diff_" in f else "NGL" if "_nor_" in f else "ARM"), "D" if "_diff_" in f else "NGL" if "_nor_" in f else "ARM")
for f in glob.glob(R + "ArtSource/Textures/*.png"):
    n = os.path.basename(f)[:-4]; tex(f, n, "N" if n.endswith("_N") else "D" if n.endswith("_D") else "UI" if n.startswith("T_UI") else "ARM")
if jobs: T.import_asset_tasks([j[0] for j in jobs])
for _, n, k in jobs:
    a = L.load_asset(f"/Game/Textures/{n}")
    if not a: unreal.log(f"@@ texture failed {n}"); continue
    a.set_editor_property("srgb", k in ("D", "UI"))
    a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if k in ("N", "NGL") else unreal.TextureCompressionSettings.TC_MASKS if k == "ARM" else unreal.TextureCompressionSettings.TC_EDITOR_ICON if k == "UI" else unreal.TextureCompressionSettings.TC_DEFAULT)
    if k == "NGL": a.set_editor_property("flip_green_channel", True)
    L.save_loaded_asset(a, False)
unreal.log(f"@@ textures imported {len(jobs)}")
# --- Graph helper ---
class G:
    def __init__(s, name, folder="/Game/Materials", **props):
        p = f"{folder}/{name}"
        if L.does_asset_exist(p): s.m = L.load_asset(p); M.delete_all_material_expressions(s.m)
        else: s.m = T.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
        for k, v in props.items(): s.m.set_editor_property(k, v)
        s.i = 0
    def n(s, cls, **props):
        s.i += 1; e = M.create_material_expression(s.m, E(cls), -300 * (s.i % 12), 150 * (s.i // 12))
        for k, v in props.items(): e.set_editor_property(k, v)
        return e
    def link(s, a, b, pin=""):
        a, out = a if isinstance(a, tuple) else (a, "")
        if not M.connect_material_expressions(a, out, b, pin): unreal.log(f"@@ link failed {s.m.get_name()} {a.get_class().get_name()}.{out} to {b.get_class().get_name()}.{pin}")
    def c(s, v): return s.n("Constant", r=float(v)) if not isinstance(v, tuple) else s.n("Constant3Vector", constant=unreal.LinearColor(*v, 1))
    def v(s, x): return x if not isinstance(x, (int, float)) and not (isinstance(x, tuple) and isinstance(x[0], (int, float))) else s.c(x)
    def op(s, cls, a, b): e = s.n(cls); s.link(s.v(a), e, "A"); s.link(s.v(b), e, "B"); return e
    def mul(s, a, b): return s.op("Multiply", a, b)
    def add(s, a, b): return s.op("Add", a, b)
    def sub(s, a, b): return s.op("Subtract", a, b)
    def lerp(s, a, b, t): e = s.n("LinearInterpolate"); s.link(s.v(a), e, "A"); s.link(s.v(b), e, "B"); s.link(s.v(t), e, "Alpha"); return e
    def sat(s, a): e = s.n("Saturate"); s.link(a, e, ""); return e
    def one(s, cls, a, **k): e = s.n(cls, **k); s.link(a, e, ""); return e
    def pow(s, a, b): e = s.n("Power"); s.link(a, e, "Base"); s.link(s.v(b), e, "Exp"); return e
    def sp(s, name, d): return s.n("ScalarParameter", parameter_name=name, default_value=float(d))
    def vp(s, name, *d): return s.n("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*d))
    def tx(s, name, tex, uv=None, kind="D"):
        e = s.n("TextureSampleParameter2D", parameter_name=name, texture=L.load_asset(f"/Game/Textures/{tex}"), sampler_type={"D": unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "N": unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, "ARM": unreal.MaterialSamplerType.SAMPLERTYPE_MASKS}[kind], sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        if uv is not None: s.link(uv, e, "UVs")
        return e
    def out(s, a, prop): 
        a, o = a if isinstance(a, tuple) else (a, "")
        if not M.connect_material_property(a, o, prop): unreal.log(f"@@ output failed {prop}")
    def done(s): M.recompile_material(s.m); L.save_loaded_asset(s.m, False); return s.m
    def worlduv(s, scale):
        w = s.n("WorldPosition"); k = s.n("ComponentMask", r=True, g=True, b=False, a=False); s.link(w, k, ""); return s.mul(k, scale)
def noise(g, scale, ch="R"): return (g.tx("Noise", "T_Noise", g.worlduv(scale), "ARM"), ch)
# --- Surface: characters, weapons and buildings ---
def surface(name, two=False, sway=False, foliage=False):
    pr = dict(two_sided=two, used_with_skeletal_mesh=not foliage, used_with_instanced_static_meshes=True, used_with_nanite=True)
    if foliage: pr["shading_model"] = unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE; pr["blend_mode"] = unreal.BlendMode.BLEND_MASKED; pr["opacity_mask_clip_value"] = .35
    g = G(name, **pr); uv = g.mul(g.n("TextureCoordinate"), g.sp("Tiling", 1)); vc = g.n("VertexColor")
    d = g.tx("Diffuse", "T_Forged_D", uv); arm = g.tx("ARM", "T_Forged_ARM", uv, "ARM"); nm = g.tx("Normal", "T_Forged_N", uv, "N")
    # Tint keeps the texture's contrast; Grey removes its own hue first.
    des = g.n("Desaturation"); g.link((d, "RGB"), des, "Input" if False else ""); g.link(g.sp("Grey", 0), des, "Fraction")
    base = g.mul(des, g.vp("Tint", 1, 1, 1, 1)); big = noise(g, .0011)
    base = g.mul(base, g.lerp(1, g.lerp(.72, 1.22, big), g.sp("Variation", .6)))
    wear = g.sat(g.mul((vc, "R"), g.sp("Wear", 1))); base = g.lerp(base, g.vp("WearColor", .5, .48, .45, 1), wear) if not foliage else base
    if not foliage:  # Dirt gathers in the hollows, moss on what faces the sky.
        ao = (vc, "G"); base = g.lerp(g.mul(base, g.vp("DirtColor", .35, .3, .25, 1)), base, g.lerp(1, ao, g.sp("Dirt", 1)))
        nw = g.n("VertexNormalWS"); nz = g.n("ComponentMask", r=False, g=False, b=True, a=False); g.link(nw, nz, "")
        moss = g.sat(g.mul(g.sub(g.add(nz, noise(g, .004, "G")), 1.05), g.mul(g.sp("Moss", 0), 3))); base = g.lerp(base, g.mul(g.vp("MossColor", .075, .085, .03, 1), g.add((d, "G"), .6)), moss)
        rough = g.sat(g.add(g.mul((arm, "G"), g.sp("Rough", 1)), g.sp("RoughAdd", 0))); rough = g.lerp(rough, .92, moss); rough = g.lerp(rough, g.mul(rough, .7), wear)
        met = g.mul(g.sat(g.add(g.mul((arm, "B"), g.sp("MetalTex", 0)), g.sp("Metal", 0))), g.one("OneMinus", moss))
        g.out(met, P.MP_METALLIC); g.out(g.mul(g.lerp((arm, "R"), 1, .3), g.lerp(1, ao, .8)), P.MP_AMBIENT_OCCLUSION)
        g.out(g.mul((vc, "B"), g.mul(g.vp("Glow", 1, .4, .1, 1), g.sp("GlowPower", 0))), P.MP_EMISSIVE_COLOR)
    else:
        rough = g.sat(g.add((arm, "G"), .1)); g.out((d, "A"), P.MP_OPACITY_MASK); g.out(g.mul(base, .5), P.MP_SUBSURFACE_COLOR); g.out((arm, "R"), P.MP_AMBIENT_OCCLUSION)
    g.out(base, P.MP_BASE_COLOR); g.out(rough, P.MP_ROUGHNESS); g.out(g.sp("Specular", .4), P.MP_SPECULAR)
    fl = g.n("FlattenNormal") if hasattr(unreal, "MaterialExpressionFlattenNormal") else None
    k = g.sp("Bump", 1); rgb = g.n("AppendVector"); m2 = g.n("ComponentMask", r=True, g=True, b=False, a=False); g.link((nm, "RGB"), m2, ""); b = g.n("ComponentMask", r=False, g=False, b=True, a=False); g.link((nm, "RGB"), b, ""); g.link(g.mul(m2, k), rgb, "A"); g.link(b, rgb, "B"); g.out(rgb, P.MP_NORMAL)
    if sway or foliage:
        t = g.n("Time"); wp = g.n("WorldPosition"); f = g.n("ComponentMask", r=True, g=False, b=False, a=False); g.link(wp, f, ""); f2 = g.n("ComponentMask", r=False, g=False, b=True, a=False); g.link(wp, f2, "")
        ph = g.add(g.mul(t, 1.7 if not foliage else 1.1), g.add(g.mul(f, .012), g.mul(f2, .02))); s1 = g.one("Sine", ph, period=6.283); s2 = g.one("Sine", g.mul(ph, 2.3), period=6.283)
        amt = g.mul((vc, "A"), 1) if not foliage else g.sat(g.mul(g.n("TextureCoordinate"), 0)) 
        if foliage:
            ob = g.n("ObjectPositionWS"); h = g.sub(wp, ob); hz = g.n("ComponentMask", r=False, g=False, b=True, a=False); g.link(h, hz, ""); amt = g.sat(g.mul(hz, .012))
        off = g.mul(g.mul(amt, g.sp("Sway", 5)), g.add(s1, g.mul(s2, .4))); v = g.mul(off, (.8, .6, .1)); g.out(v, P.MP_WORLD_POSITION_OFFSET)
    return g.done()
surface("M_Surface"); surface("M_Cloth", two=True, sway=True); surface("M_Plant", two=True, foliage=True)
# --- Light emitting and effects ---
g = G("M_Glow", shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_skeletal_mesh=True, used_with_instanced_static_meshes=True, used_with_nanite=True)
t = g.n("Time"); pulse = g.lerp(1, g.add(.75, g.mul(g.one("Sine", g.mul(t, g.sp("PulseSpeed", 1.6)), period=6.283), .25)), g.sp("Pulse", 1)); nz = g.tx("Noise", "T_Noise", g.add(g.mul(g.n("TextureCoordinate"), 3), g.mul(t, .03)), "ARM")
g.out(g.mul(g.mul(g.vp("Color", 1, .4, .1, 1), g.sp("Power", 8)), g.mul(pulse, g.lerp(.45, 1.3, (nz, "R")))), P.MP_EMISSIVE_COLOR); g.done()
fx = dict(shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True, used_with_instanced_static_meshes=True)
g = G("M_FX", "/Game/FX", **fx); uv = g.n("TextureCoordinate"); u = g.n("ComponentMask", r=True, g=False, b=False, a=False); g.link(uv, u, ""); w = g.n("ComponentMask", r=False, g=True, b=False, a=False); g.link(uv, w, "")
# V runs across the shape: bright on one side, nothing on the other. U is revealed by Sweep.
sweep = g.sat(g.mul(g.sub(g.sp("Sweep", 1), g.sub(u, .1)), 10)); tail = g.lerp(1, u, g.sp("Tail", 0)); nz = g.tx("Noise", "T_Noise", g.add(g.mul(uv, 2), g.mul(g.n("Time"), .4)), "ARM")
g.out(g.mul(g.mul(g.vp("Color", 1, .6, .2, 1), g.mul(g.sp("Fade", 1), g.sp("Power", 9))), g.mul(g.mul(g.pow(g.sat(w), 2.2), sweep), g.mul(tail, g.lerp(.5, 1.3, (nz, "G"))))), P.MP_EMISSIVE_COLOR); g.done()
g = G("M_Barrier", "/Game/FX", **fx); uv = g.n("TextureCoordinate"); w = g.n("ComponentMask", r=False, g=True, b=False, a=False); g.link(uv, w, "")
a = g.tx("Noise", "T_Noise", g.add(g.mul(uv, (12, 1.5, 0)) if False else g.mul(uv, 6), g.mul(g.n("Time"), .035)), "ARM"); b = g.tx("Noise2", "T_Noise", g.sub(g.mul(uv, 3), g.mul(g.n("Time"), .05)), "ARM")
v = g.pow(g.sat(g.mul((a, "R"), g.mul((b, "R"), 2.2))), 3); g.out(g.mul(g.mul(g.vp("Color", .5, .28, .9, 1), g.mul(g.sp("Fade", 1), .55)), g.add(g.mul(v, g.pow(g.sat(g.one("OneMinus", w)), 1.5)), g.mul(g.pow(g.sat(g.one("OneMinus", w)), 12), .6))), P.MP_EMISSIVE_COLOR); g.done()
p = "/Game/FX/MI_Vortex"; mi = L.load_asset(p) if L.does_asset_exist(p) else T.create_asset("MI_Vortex", "/Game/FX", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); M.set_material_instance_parent(mi, L.load_asset("/Game/FX/M_FX"))
M.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(.42, .16, 1, 1)); M.set_material_instance_scalar_parameter_value(mi, "Power", 2.2); M.update_material_instance(mi); L.save_loaded_asset(mi, False)
# --- Terrain: ground, path and rock, chosen by vertex colour and slope ---
g = G("M_Terrain", used_with_nanite=True); uvs = {k: g.worlduv(v) for k, v in dict(a=1 / 420, b=1 / 330, c=1 / 700, far=1 / 2900).items()}; vc = g.n("VertexColor")
def layer(n, s, uv): return [g.tx(s + "D", n + "_D", uv), g.tx(s + "N", n + "_N", uv, "N"), g.tx(s + "A", n + "_ARM", uv, "ARM")]
Gr, Pa, Ro, As = layer("T_withered_grass", "Grass", uvs["a"]), layer("T_brown_mud_leaves_01", "Path", uvs["b"]), layer("T_rock_face_03", "Rock", uvs["c"]), layer("T_burned_ground_01", "Ash", uvs["b"])
nb = noise(g, 1 / 1900, "G"); br = lambda m: g.sat(g.add(g.mul(g.sub(m, .5), 3.2), g.add(g.mul(g.sub(nb, .5), 1.6), .5)))
mp, mr, ma = br((vc, "R")), br((vc, "G")), br((vc, "B")); mix = lambda i, ch="RGB": g.lerp(g.lerp(g.lerp((Gr[i], ch), (Pa[i], ch), mp), (As[i], ch), ma), (Ro[i], ch), mr)
far = None and g.tx("FarD", "T_withered_grass_D", uvs["far"]); macro = g.lerp(.62, 1.3, noise(g, 1 / 7300, "R")); col = g.mul(mix(0), macro)
tint = g.lerp(g.lerp(g.lerp((.50, .52, .40), (.60, .56, .52), mp), (.42, .39, .41), ma), (.50, .51, .53), mr); g.out(g.mul(col, tint), P.MP_BASE_COLOR)
g.out(g.sat(g.mul(mix(2, "G"), 1.02)), P.MP_ROUGHNESS); g.out(mix(1), P.MP_NORMAL); g.out(mix(2, "R"), P.MP_AMBIENT_OCCLUSION); g.out(g.c(.3), P.MP_SPECULAR); g.done()
# --- Instances ---
def inst(name, parent="M_Surface", tset=None, **k):
    p = f"/Game/Materials/MI_{name}"; mi = L.load_asset(p) if L.does_asset_exist(p) else T.create_asset(f"MI_{name}", "/Game/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(mi, L.load_asset(f"/Game/Materials/{parent}"))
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
for k, s in SETS.items():
    if k.startswith("PH_"):
        pl = any(x in k for x in ("grass", "fern", "shrub", "branches")); inst(k, "M_Plant" if pl else "M_Surface", s, Tint=(.78, .74, .52) if pl and "fern" not in k else (.9, .87, .82), **({"Variation": .8} if pl else dict(Wear=0, Dirt=0, Moss=.25)))
    else: pass
errs = 0
unreal.log("@@ materials done")
