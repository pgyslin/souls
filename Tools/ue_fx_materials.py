"""Builds the materials of the combat effects in /Game/FX. Run after ue_materials.py, which imports the masks.
Usage: RENDER=1 Tools/ue.sh Tools/ue_fx_materials.py"""
import unreal, sys
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); sys.path.insert(0, R + "Tools")
from ue_graph import G, P, L, M
U, BL, D = unreal.MaterialShadingModel.MSM_UNLIT, unreal.BlendMode, unreal.MaterialDomain
def cell(g, uv, frame, nx, ny):
    """Coordinates of one picture of an atlas. The picture of row 0 is at the top."""
    return g.code(f"float f = floor(F + .5); return (saturate(UV) + float2(fmod(f, {nx}.), floor(f / {nx}.))) / float2({nx}., {ny}.);", 2, UV=uv, F=frame)
def data(g, i, d=1.): return g.n("PerInstanceCustomData", data_index=i, const_default_value=float(d))
def rgb(g, a, b, c): x = g.n("AppendVector"); g.link(a, x, "A"); g.link(b, x, "B"); y = g.n("AppendVector"); g.link(x, y, "A"); g.link(c, y, "B"); return y
def soft(g, a, d=45.): e = g.n("DepthFade", fade_distance_default=float(d)); g.link(a, e, ""); return e
def mono(g, v, ch): k = dict(r=False, g=False, b=False, a=False); k[ch] = True; e = g.n("ComponentMask", **k); g.link(v, e, ""); return e

# Strong colours turn white on the screen. This keeps the hue: the brightest channel bends towards LIMIT instead of growing without end, and the hue is deepened.
# The shapes also cover part of what is behind them (premultiplied alpha), because light alone disappears on sunlit stone.
KEEP = "float m = max(max(c.r, c.g), max(c.b, 1e-4)); c = pow(c / m, 1.6) * LIMIT * (1. - exp(-m * GAIN / LIMIT)); "
def glow(g, colour, cover, limit=1.05, gain=.36):
    g.out(g.code("float3 c = C; " + KEEP.replace("LIMIT", f"{limit:.2f}").replace("GAIN", f"{gain:.2f}") + "return c;", 3, C=colour), P.MP_EMISSIVE_COLOR)
    g.out(g.code(f"float m = max(C.r, max(C.g, C.b)); return saturate(m * .5) * {cover:.2f};", 1, C=colour), P.MP_OPACITY)
def near(g, a=180., b=460.): return g.code(f"return smoothstep({a:.0f}., {b:.0f}., D);", 1, D=g.n("PixelDepth"))  # Nothing bright right in front of the camera.
LIT = BL.BLEND_ALPHA_COMPOSITE

# --- Sprites: one instanced quad per particle. Data: picture, opacity, dissolve, colour, white core.
for name, blend in (("M_FxSprite", LIT), ("M_FxSmoke", BL.BLEND_TRANSLUCENT)):
    g = G(name, "/Game/FX", shading_model=U, blend_mode=blend, two_sided=True, used_with_instanced_static_meshes=True)
    t = g.tx("Sprites", "T_FxSprites", cell(g, g.n("TextureCoordinate"), data(g, 0, 0), 4, 4), "ARM"); col = rgb(g, data(g, 3), data(g, 4), data(g, 5))
    a = g.code("return saturate(T.r * smoothstep(E * 1.2 - .2, E * 1.2, T.b + .02));", 1, T=(t, "RGB"), E=data(g, 2, 0))
    if "Smoke" in name:
        g.out(g.code("return C * (.55 + .9 * T.g + .5 * T.r);", 3, C=col, T=(t, "RGB")), P.MP_EMISSIVE_COLOR); g.out(soft(g, g.mul(a, data(g, 1)), 70), P.MP_OPACITY)
    else: glow(g, g.mul(g.code("return lerp(C, dot(C, .4).xxx + C * .6, saturate(T.g * W)) * (A + T.g * .25 * (1 - E)) * O;", 3, C=col, T=(t, "RGB"), W=data(g, 6), A=a, E=data(g, 2, 0), O=data(g, 1)), soft(g, g.c(1), 40)), .6, 1.25)
    g.done()

# --- Shapes: U runs along the mesh, V across it, bright at 1. Used by cuts, pillars, cones, domes and weapon trails.
SHAPE = """float edge = pow(saturate(V), Edge);
float n = N1.r * .6 + N2.g * .6;
float body = edge * (.35 + 1.1 * n) - Erode * 1.25;
float mask = saturate(body * 3.2);
float front = saturate((Sweep * 1.15 - U) * 9.) * saturate((U - Sweep * 1.15 + Tail) * 4.);
float core = mask * mask * pow(saturate(edge * (.75 + .5 * n)), 5.);
return lerp(Color, Core, core) * (mask * (.35 + n) + core * 1.6) * front * Fade * Power * VC.a;"""
g = G("M_FxShape", "/Game/FX", shading_model=U, blend_mode=LIT, two_sided=True, used_with_instanced_static_meshes=True)
uv = g.n("TextureCoordinate"); time = g.n("Time"); u, v = mono(g, uv, "r"), mono(g, uv, "g"); tile = dict(UV=uv, X=g.sp("TileU", 2), Y=g.sp("TileV", 1), S=g.sp("Scroll", .6), T=time, O=g.sp("Seed", 0))
n1 = g.tx("Noise", "T_Noise", g.code("return UV * float2(X, Y) * .5 + float2(-S * T, S * T * .23) + O;", 2, **tile), "ARM"); n2 = g.tx("Noise2", "T_Noise", g.code("return UV * float2(X, Y) * 1.1 + float2(-S * T * 1.7, -S * T * .4) + O * 1.7;", 2, **tile), "ARM"); vc = g.n("VertexColor")
s = \
    g.code(SHAPE.replace("VC.a", "VC"), 3, U=u, V=v, N1=(n1, "RGB"), N2=(n2, "RGB"), VC=(vc, "A"), Color=g.vp("Color", 1, .6, .2, 1), Core=g.vp("Core", 1, .9, .7, 1), Edge=g.sp("Edge", 1.6), Erode=g.sp("Erode", 0), Sweep=g.sp("Sweep", 1), Tail=g.sp("Tail", 2), Fade=g.sp("Fade", 1), Power=g.sp("Power", 6))
glow(g, g.mul(g.mul(s, soft(g, g.c(1), 25)), near(g)), .85); g.done()

# --- Magic circles: projected on the ground (decal) or floating in the air (card).
SIGIL = """float2 p = UV * 2. - 1.; float r = length(p); float front = Reveal * 1.15;
float on = saturate((front - r) * 14.); float wave = exp(-pow((r - front) * 11., 2.)) * step(r, 1.) * step(Reveal, .98);
float keep = smoothstep(Erode * 1.2 - .2, Erode * 1.2, T.b + .02);
return float4((Color * (T.r * 1.5 + T.g * .55) + Core * T.r * T.r * .7 + Color * wave * .8) * on * keep * Fade * Power, saturate(T.r * 1.2 + T.g * .3) * on * keep);"""
def sigil(g, uv):
    t = g.tx("Sigils", "T_FxSigils", cell(g, uv, g.sp("Frame", 0), 4, 3), "ARM")
    return g.code(SIGIL, 4, UV=uv, T=(t, "RGB"), Reveal=g.sp("Reveal", 1), Erode=g.sp("Erode", 0), Color=g.vp("Color", 1, .6, .2, 1), Core=g.vp("Core", 1, .9, .7, 1), Fade=g.sp("Fade", 1), Power=g.sp("Power", 5))
def head(g, v): e = g.n("ComponentMask", r=True, g=True, b=True, a=False); g.link(v, e, ""); return e
g = G("M_FxGround", "/Game/FX", material_domain=D.MD_DEFERRED_DECAL, blend_mode=BL.BLEND_TRANSLUCENT); s = sigil(g, g.n("TextureCoordinate"))
g.out(g.code("float3 c = C; " + KEEP.replace("LIMIT", "1.15").replace("GAIN", ".42") + "return c;", 3, C=head(g, s)), P.MP_EMISSIVE_COLOR); g.out(g.c((.006, .005, .005)), P.MP_BASE_COLOR); g.out(g.c(.9), P.MP_ROUGHNESS); g.out(g.sat(g.mul(mono(g, s, "a"), g.sp("Dark", 0))), P.MP_OPACITY); g.done()
g = G("M_FxCard", "/Game/FX", shading_model=U, blend_mode=LIT, two_sided=True); s = sigil(g, g.n("TextureCoordinate")); glow(g, g.mul(head(g, s), near(g, 150., 400.)), .6); g.done()

# --- Ghosts: bright outline of a body or of a giant weapon.
g = G("M_FxGhost", "/Game/FX", shading_model=U, blend_mode=LIT, two_sided=False, used_with_skeletal_mesh=True, used_with_instanced_static_meshes=True)
f = g.n("Fresnel", exponent=1.0, base_reflect_fraction=0.); w = g.n("WorldPosition"); n = g.tx("Noise", "T_Noise", g.code("return float2(W.x + W.y, W.z) * .004 + float2(0, -T * .35);", 2, W=w, T=g.n("Time")), "ARM")
glow(g, g.mul(g.code("float rim = pow(saturate(F), Edge); float keep = smoothstep(Erode * 1.2 - .25, Erode * 1.2, N.r); float burn = keep * (1. - smoothstep(Erode * 1.2, Erode * 1.2 + .16, N.r)) * step(.02, Erode); return (lerp(Color, Core, rim * rim) * (rim * 1.4 + Fill * (.4 + N.g)) * keep + Core * burn * 1.5) * Fade * Power;", 3,
    F=f, N=(n, "RGB"), Color=g.vp("Color", 1, .6, .2, 1), Core=g.vp("Core", 1, .9, .7, 1), Edge=g.sp("Edge", 1.8), Fill=g.sp("Fill", .15), Erode=g.sp("Erode", 0), Fade=g.sp("Fade", 1), Power=g.sp("Power", 4)), soft(g, g.c(1), 12)), .55, 1.0); g.done()

# --- Black heart of a rift, and air bent by a blow.
g = G("M_FxVoid", "/Game/FX", shading_model=U, blend_mode=BL.BLEND_TRANSLUCENT, two_sided=False); f = g.n("Fresnel", exponent=1.0, base_reflect_fraction=0.)
g.out(g.code("float e = pow(saturate(F), 3.); return (Color * e * 1.5 + Core * pow(saturate(F), 9.) * 2.) * Power * Fade;", 3, F=f, Color=g.vp("Color", .5, .2, 1, 1), Core=g.vp("Core", 1, .9, 1, 1), Power=g.sp("Power", 5), Fade=g.sp("Fade", 1)), P.MP_EMISSIVE_COLOR); g.out(g.sp("Fade", 1), P.MP_OPACITY); g.done()
g = G("M_FxWarp", "/Game/FX", shading_model=U, blend_mode=BL.BLEND_TRANSLUCENT, two_sided=False, refraction_method=unreal.RefractionMode.RM_INDEX_OF_REFRACTION); f = g.n("Fresnel", exponent=1.0, base_reflect_fraction=0.); fade = g.sp("Fade", 1)
g.out(g.mul(g.vp("Color", 1, 1, 1, 1), 0), P.MP_EMISSIVE_COLOR); g.out(g.c(.01), P.MP_OPACITY); g.out(g.code("float s = saturate(F); return 1. + Fade * .35 * s * (1. - s) * 4. * Amount;", 1, F=f, Fade=fade, Amount=g.sp("Amount", 1)), P.MP_REFRACTION); g.done()
unreal.log("@@ effect materials ok")
