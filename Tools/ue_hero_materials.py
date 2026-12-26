"""Materials of the playable characters: imports ArtSource/Hero, builds M_Hero, M_HeroCloth, M_HeroMask and one instance per class and slot.
Usage: ue_hero_materials.py [--force-textures] [--master] [Class ...]"""
import unreal, glob, os, sys
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); sys.path.insert(0, R + "Tools")
from ue_graph import *
import hero_looks
ARG = sys.argv[1:]; CLS = [a for a in ARG if not a.startswith("--")] or list(hero_looks.LOOKS); D = "/Game/Textures/Hero"; C = unreal.TextureCompressionSettings
jobs = []
for f in sorted(glob.glob(R + "ArtSource/Hero/T_H_*.png")):
    n = os.path.basename(f)[:-4]
    if "--force-textures" in ARG or any(a[6:] in n for a in ARG if a.startswith("--tex=")) or not L.does_asset_exist(f"{D}/{n}"): t = unreal.AssetImportTask(); t.filename = f; t.destination_path = D; t.destination_name = n; t.automated = True; t.replace_existing = True; t.save = False; jobs.append((t, n))
if jobs: T.import_asset_tasks([j[0] for j in jobs])
for _, n in jobs:
    a = L.load_asset(f"{D}/{n}"); a.set_editor_property("srgb", n.endswith("_D")); a.set_editor_property("compression_settings", C.TC_NORMALMAP if n.endswith("_N") else C.TC_BC7 if n in ("T_H_Fur_M", "T_H_Feather_M", "T_H_Leaf_M", "T_H_Mail_M", "T_H_MailFine_M") else C.TC_MASKS if not n.endswith("_D") else C.TC_DEFAULT)
    if n in ("T_H_Fur_M", "T_H_Feather_M", "T_H_Leaf_M", "T_H_Mail_M", "T_H_MailFine_M"): a.set_editor_property("do_scale_mips_for_alpha_coverage", True); a.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0, 0, 0, .4))
    if n.startswith(("T_H_Emblems", "T_H_Fur", "T_H_Feather", "T_H_Leaf")): a.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); a.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    L.save_loaded_asset(a, False)
unreal.log(f"@@ hero textures {len(jobs)}")
CODE = """float3 tex = D * 2.; float tone = lerp(.90, 1.10, Info.y); float3 c = Tint * lerp(1., tex, Contrast) * tone; float st = Grime.r; c *= lerp(1. - Stain * .55, 1. + Stain * .30, st);
float r = saturate(M.g * Rough + RoughAdd + (st - .5) * Stain * .28 + (Info.y - .5) * .06); float me = Metal; float2 nx = N.xy * Bump; float ao = lerp(1., M.b * 1.4, .35);
// Memory of the cloth: crumples between the weave and the modelled folds. Crests are rubbed, hollows keep the dust.
if (Crease > 0.) { nx += CR.xy * Crease; float cs = CM.g - .5; c *= 1. + cs * .55 * saturate(Crease); c = lerp(c, WearColor, smoothstep(.62, .95, CM.g) * .22 * saturate(Crease * Wear)); r = saturate(r - cs * .12 * saturate(Crease)); ao *= lerp(1., .72 + .5 * CM.g, saturate(Crease) * .6); }
// Ornament strips: raised pattern, dark ground. On cloth the pattern is embroidered: clean edge, slanted threads that fade with the distance.
float tg = TrimCloth > .5 ? smoothstep(.30, .62, TM.g) : TM.g; float tp = (TU.x * 8. + TU.y * .6 + TM.r * .12) * 6.2832 * 46.; float ts = sin(tp) * saturate(1.6 - fwidth(tp) * .55) * TrimCloth * TrimOn;
float tm = TrimOn * tg; if (TrimOn > 0.) { float hol = lerp(1., TM.b, .85); float3 g = lerp(c * lerp(1. - TrimDepth, 1., TM.r * .6 + .4 * TM.g), c * 1.12, TM.g); if (TrimCloth > .5) g = lerp(TrimBack * lerp(.7, 1.3, tex.g), c * (.72 + .5 * TM.r) * (1. + .30 * ts), tg); c = g * hol; r = saturate(r + (1. - TM.g) * .16 - TM.g * .05); nx += TN.xy * TrimBump + float2(ts, ts * .4) * .22 * tg; ao *= hol; }
// Emblem.
float2 eu = EU; float inside = step(0., eu.x) * step(eu.x, 1.) * step(0., eu.y) * step(eu.y, 1.) * EmblemOn; if (inside > 0.) { float a = smoothstep(.28, .60, EM.g); float2 ec = eu - .5; float ep = (length(ec) * 1.0 + EM.r * .010 + atan2(ec.y, ec.x) * .012) * 6.2832 * 300.; float es = sin(ep) * saturate(1.6 - fwidth(ep) * .55); nx += normalize(ec + 1e-4) * es * .26 * a; c = lerp(c, EmblemColor * (.62 + .60 * EM.r) * lerp(.85, 1.1, tex.g) * (1. + .30 * es), a); me = lerp(me, EmblemMetal, a); r = lerp(r, .42 + .2 * (1. - EmblemMetal), a); nx += EN.xy * a * 1.9 + EN.xy * (1. - a) * .3; }
// Worn edges, broken up by the stains and by the relief of the material.
float brk = Grime.r * .45 + M.r * .35 + Grime.g * .3 - .5; float w = (1. - .75 * TrimCloth * TrimOn) * smoothstep(.22, .78, VC.r * Wear + brk * .8 * smoothstep(.02, .40, VC.r)); c = lerp(c, WearColor * lerp(.8, 1.15, tex.g), w * .85); r = lerp(r, r * lerp(1.08, .72, Metal), w); float sc = Grime.b * Scratch; r = saturate(r + sc * .18 * (1. - Metal * .3)); c = lerp(c, WearColor, sc * .22 * Metal); nx += SN.xy * Scratch * .35;
// Grime in the hollows and up from the ground.
float cav = min(1. - VC.g, .46); float d = saturate((cav * 1.7 - .22) * Dirt * Cavity * lerp(.55, 1.5, st) + lerp(.13 * Info.x * Dirt, saturate(Info.x * Dirt * 1.15), smoothstep(-.14, .24, Info.x * Dirt * 1.05 - 1.02 + .62 * st + .30 * Grime.g + .30 * M.r))); d *= 1. - w * .5; c = lerp(c, DirtColor * lerp(.7, 1.4, tex.g), d * .88); r = lerp(r, .90, d * .8); me *= 1. - d * .8; c *= lerp(1., VC.g, .45 * lerp(.45, 1., Cavity));
nx *= 1. - .35 * w * (1. - Metal); Ro = clamp(r, lerp(.08, .30, me), 1.); Me = me; Nx = float3(nx, sqrt(saturate(1. - dot(nx, nx)))); if (Hair > .5) Nx *= Side; Ao = saturate(VC.g * ao); Fz = lerp(c, dot(c, .33).xxx + .02, .35) * (1. + Fuzz * 2.) + Fuzz * .02; return c;"""
def master(name, **props):
    g = G(name, used_with_skeletal_mesh=True, used_with_static_lighting=False, used_with_nanite=True, used_with_instanced_static_meshes=True, **props); uv = g.n("TextureCoordinate"); t = g.mul(uv, g.sp("Tiling", 3)); vc = g.n("VertexColor"); info = g.n("TextureCoordinate", coordinate_index=3)
    def tx(name, tex, u, kind): e = g.n("TextureSampleParameter2D", parameter_name=name, texture=L.load_asset(f"{D}/{tex}"), sampler_type={"D": unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "N": unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, "M": unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, "A": unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR}[kind], sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS); g.link(u, e, "UVs"); return e
    mask = props.get("blend_mode") == unreal.BlendMode.BLEND_MASKED; d = tx("Diffuse", "T_H_Steel_D", t, "D"); n = tx("Normal", "T_H_Steel_N", t, "N"); m = tx("Mask", "T_H_Mail_M" if mask else "T_H_Steel_M", t, "A" if mask else "M"); gr = tx("Grime", "T_H_Grime", g.mul(uv, g.sp("GrimeTiling", 1.35)), "M"); sn = tx("Scratches", "T_H_Scratch_N", g.mul(uv, g.sp("GrimeTiling", 1.35)), "N")
    cuv = g.mul(uv, g.sp("CreaseTiling", 1.25)); cr = tx("CreaseNormal", "T_H_Crease_N", cuv, "N"); cm = tx("CreaseMask", "T_H_Crease_M", cuv, "M")
    u1 = g.n("TextureCoordinate", coordinate_index=1); tuv = g.code("return float2(U.x, (Row + clamp(U.y, .01, .99)) / 8.);", 2, U=u1, Row=g.sp("TrimRow", 0)); tm = tx("TrimMask", "T_H_Trims_M", tuv, "M"); tn = tx("TrimNormal", "T_H_Trims_N", tuv, "N"); u2 = g.n("TextureCoordinate", coordinate_index=2); euv = g.code("float2 q = clamp(U, .004, .996); return (float2(fmod(I, 4.), floor(I / 4.)) + q) / 4.;", 2, U=u2, I=g.sp("EmblemIndex", 0)); em = tx("EmblemMask", "T_H_Emblems_M", euv, "M"); en = tx("EmblemNormal", "T_H_Emblems_N", euv, "N")
    S = {k: g.sp(k, v) for k, v in dict(Contrast=.7, Rough=1, RoughAdd=0, Metal=0, Bump=1, Stain=.4, Wear=1, Scratch=0, Dirt=1, TrimOn=0, TrimDepth=.6, TrimCloth=0, TrimBump=1, EmblemOn=0, EmblemMetal=0, Fuzz=0, Hair=0, Cavity=1, Crease=0).items()}; K = {k: g.vp(k, *v, 1) for k, v in dict(Tint=(.5, .5, .5), WearColor=(.8, .8, .8), DirtColor=(.05, .04, .03), TrimBack=(.02, .03, .06), EmblemColor=(.7, .5, .2)).items()}
    e = g.code(CODE, 3, dict(Ro=1, Me=1, Nx=3, Ao=1, Fz=3), D=(d, "RGB"), N=(n, "RGB"), M=(m, "RGB"), Grime=(gr, "RGB"), SN=(sn, "RGB"), CR=(cr, "RGB"), CM=(cm, "RGB"), TM=(tm, "RGB"), TN=(tn, "RGB"), EM=(em, "RGB"), EN=(en, "RGB"), EU=u2, TU=u1, Info=info, Side=g.n("TwoSidedSign") if mask else g.n("Constant", r=1.), VC=g.n("VertexColor"), **S, **K)
    g.out((e, "return"), P.MP_BASE_COLOR); g.out((e, "Ro"), P.MP_ROUGHNESS); g.out((e, "Me"), P.MP_METALLIC); g.out((e, "Nx"), P.MP_NORMAL); g.out((e, "Ao"), P.MP_AMBIENT_OCCLUSION); g.out(g.sp("Specular", .5), P.MP_SPECULAR); g.out(g.mul(g.mul((vc, "B"), g.add((e, "return"), .03)), g.mul(g.vp("GlowColor", 1, .5, .2, 1), g.sp("GlowPower", 0))), P.MP_EMISSIVE_COLOR)
    if props.get("shading_model") == unreal.MaterialShadingModel.MSM_CLOTH: g.out((e, "Fz"), P.MP_SUBSURFACE_COLOR); g.out(g.sp("FuzzAmount", .6), P.MP_CUSTOM_DATA0)
    if mask: g.out((m, "A"), P.MP_OPACITY_MASK)
    wp = g.n("WorldPosition"); off = g.code("float p = T * 1.7 + WP.x * .012 + WP.z * .02; return float3(.8, .6, .1) * (sin(p) + .4 * sin(p * 2.3)) * A * Sway;", 3, T=g.n("Time"), WP=wp, A=(vc, "A"), Sway=g.sp("Sway", 4)); g.out(off, P.MP_WORLD_POSITION_OFFSET); return g.done()
if "--master" in ARG or not L.does_asset_exist("/Game/Materials/M_HeroMask"):
    master("M_Hero"); master("M_HeroCloth", shading_model=unreal.MaterialShadingModel.MSM_CLOTH); master("M_HeroMask", two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, opacity_mask_clip_value=.4)
if "--master" in ARG or not L.does_asset_exist("/Game/Materials/M_Embers"):
    # Burning coal: the vertex blue channel is the heat, noise opens cracks in the crust, everything breathes slowly.
    g = G("M_Embers", shading_model=unreal.MaterialShadingModel.MSM_DEFAULT_LIT, used_with_skeletal_mesh=True, used_with_nanite=True, used_with_instanced_static_meshes=True); uv = g.n("TextureCoordinate"); t = g.n("Time"); a = g.tx("Noise", "T_Noise", g.mul(uv, 9.), "ARM"); b = g.tx("Noise2", "T_Noise", g.add(g.mul(uv, 2.3), g.mul(t, .035)), "ARM")
    e = g.code("float h = saturate(Heat * (.55 + .95 * B.r) + (A.g - .5) * .55 + .07 * sin(T * 2.1 + B.g * 12.)); float3 c = lerp(float3(.10, .004, .0), float3(1., .115, .010), smoothstep(.28, .62, h)); c = lerp(c, float3(1., .36, .055), smoothstep(.60, .95, h)); return c * Tone * Power * smoothstep(.16, .95, h) * h;", 3, Heat=(g.n("VertexColor"), "B"), A=(a, "RGB"), B=(b, "RGB"), T=t, Tone=g.vp("Color", 1, 1, 1, 1), Power=g.sp("Power", 9))
    g.out(e, P.MP_EMISSIVE_COLOR); g.out(g.code("return .012 + .03 * A.g;", 3, A=(a, "RGB")), P.MP_BASE_COLOR); g.out(g.c(.95), P.MP_ROUGHNESS); g.done()
if "--master" in ARG or not L.does_asset_exist("/Game/Materials/M_HeroGlow"):
    # Light held in glass or crystal: hot in the heart, saturated on the edges, with a wet skin that takes the lights of the scene. The vertex blue channel is the strength.
    g = G("M_HeroGlow", shading_model=unreal.MaterialShadingModel.MSM_DEFAULT_LIT, used_with_skeletal_mesh=True, used_with_nanite=True, used_with_instanced_static_meshes=True); a = g.tx("Noise", "T_Noise", g.mul(g.n("TextureCoordinate"), g.sp("Veins", 6.)), "ARM"); col = g.vp("Color", 1, 1, 1, 1)
    e = g.code("float nv = saturate(dot(normalize(N), normalize(V))); float c = pow(nv, 1.8); float h = saturate(Heat); float m = smoothstep(.15, .85, A.r * .6 + A.g * .4); float3 deep = Color * Color * .22; float3 hot = lerp(Color, 1., .30 * h * c); return lerp(deep, hot, saturate(c * lerp(1., .35 + 1.1 * m, Vary))) * Power * h;", 3, N=g.n("PixelNormalWS"), V=g.n("CameraVectorWS"), Heat=(g.n("VertexColor"), "B"), A=(a, "RGB"), Color=col, Vary=g.sp("Vary", .8), Power=g.sp("Power", 10.))
    g.out(e, P.MP_EMISSIVE_COLOR); g.out(g.code("return C * C * .06 + .004;", 3, C=col), P.MP_BASE_COLOR); g.out(g.sp("Rough", .10), P.MP_ROUGHNESS); g.out(g.c(.7), P.MP_SPECULAR); g.done()
def inst(name, k):
    p = f"/Game/Materials/Hero/MI_{name}"; mi = L.load_asset(p) if L.does_asset_exist(p) else T.create_asset(f"MI_{name}", "/Game/Materials/Hero", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); k = dict(k)
    if "glow" in k: M.clear_all_material_instance_parameters(mi); M.set_material_instance_parent(mi, L.load_asset("/Game/Materials/" + k.get("parent", "M_HeroGlow"))); M.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*k["glow"], 1)); M.set_material_instance_scalar_parameter_value(mi, "Power", float(k["power"])); M.update_material_instance(mi); L.save_loaded_asset(mi, False); return
    M.clear_all_material_instance_parameters(mi); M.set_material_instance_parent(mi, L.load_asset("/Game/Materials/" + k.pop("parent", "M_Hero"))); x = k.pop("tex")
    for a, s in (("Diffuse", "D"), ("Normal", "N"), ("Mask", "M")): M.set_material_instance_texture_parameter_value(mi, a, L.load_asset(f"{D}/T_H_{x}_{s}"))
    for a, v in k.items(): M.set_material_instance_vector_parameter_value(mi, a, unreal.LinearColor(*v, 1)) if isinstance(v, tuple) else M.set_material_instance_scalar_parameter_value(mi, a, float(v))
    M.update_material_instance(mi); L.save_loaded_asset(mi, False)
for c in CLS:
    for k, v in hero_looks.look(c).items(): inst(f"{c}_{k}", v)
unreal.log("@@ hero materials " + " ".join(CLS))
