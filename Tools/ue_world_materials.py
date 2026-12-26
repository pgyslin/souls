"""Builds the shaders of the world: ground, plants, flowers, crystals, water, torn sky, black hole, fire, floating particles, veil, cloud shadows.
Usage: RENDER=1 Tools/ue.sh Tools/ue_world_materials.py [name ...]. ue_materials.py also runs it.
The masks of the zones come from make_world.py: T_Zones R frost, G wet, B corruption, A lush. T_Zones2 R seam (1 on it, 0 at 6 m), G shore, B depth of the lake, A dead leaves."""
import unreal, sys, os, glob
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); sys.path.insert(0, R + "Tools")
from ue_graph import G, P, L, M, T
WANT = [a for a in sys.argv[1:] if a.startswith(("M_", "T_"))] if "ue_world_materials" in sys.argv[0] else []; want = lambda n: not WANT or n in WANT
SM, BL, D = unreal.MaterialShadingModel, unreal.BlendMode, unreal.MaterialDomain; LIT = BL.BLEND_ALPHA_COMPOSITE; ZUV = "((%s).xy / 100. + 512.) / 1024."
# --- Shared values, written every frame by the game: players, wind, weather
p = "/Game/Materials/MPC_World"; mpc = L.load_asset(p) if L.does_asset_exist(p) else T.create_asset("MPC_World", "/Game/Materials", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
VEC = dict(P0=(0, 0, -1e6, 0), P1=(0, 0, -1e6, 0), P2=(0, 0, -1e6, 0), P3=(0, 0, -1e6, 0), Wind=(.82, .57, 1, 0), Sun=(.75, .59, -.29, 0), SunColor=(1, .8, .62, 1), Hole=(21000, -30000, 23000, 9500))
if {str(v.get_editor_property("parameter_name")): v.get_editor_property("default_value").to_tuple() for v in mpc.get_editor_property("vector_parameters")} != {k: unreal.LinearColor(*v).to_tuple() for k, v in VEC.items()}:
    q = []
    for k, v in VEC.items(): c = unreal.CollectionVectorParameter(); c.set_editor_property("parameter_name", k); c.set_editor_property("default_value", unreal.LinearColor(*v)); q.append(c)
    mpc.set_editor_property("vector_parameters", q); L.save_loaded_asset(mpc, False)
# --- Textures of the ground
LAYERS = "forrest_ground_01 withered_grass rocky_trail leaves_forest_ground ganges_river_pebbles mud_cracked_dry_riverbed_002 snow_02 cliff_side dark_rock mossy_rock".split(); jobs = []
for f in sorted(glob.glob(R + "ArtSource/PolyHaven/GroundPacked/*.jpg")):
    n = os.path.basename(f)[:-4]
    if L.does_asset_exist(f"/Game/Textures/Ground/{n}") and n not in WANT: continue
    t = unreal.AssetImportTask(); t.filename = f; t.destination_path = "/Game/Textures/Ground"; t.destination_name = n; t.automated = True; t.replace_existing = True; t.save = False; jobs.append((t, n))
if jobs: T.import_asset_tasks([j[0] for j in jobs])
for _, n in jobs: a = L.load_asset(f"/Game/Textures/Ground/{n}"); a.set_editor_property("srgb", n.endswith("_D")); a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT if n.endswith("_D") else unreal.TextureCompressionSettings.TC_BC7); L.save_loaded_asset(a, False)
unreal.log(f"@@ ground textures {len(jobs)}")
def pos(g, before=True): return g.n("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS if before else unreal.WorldPositionIncludedOffsets.WPT_DEFAULT)
def vc4(g): v = g.n("VertexColor"); a = g.n("AppendVector"); g.link((v, ""), a, "A"); g.link((v, "A"), a, "B"); return a
SMP = "#define SS View.MaterialTextureBilinearWrapedSampler\n"

# --- Ground ---
GROUND = SMP + """
struct Fn {
  // Two shifted copies of the same picture, mixed by a slow noise: no visible repetition.
  void Tile(Texture2D C, Texture2D N, float2 uv, float2 dx, float2 dy, float k, out float3 c, out float3 n) {
    float i = floor(k * 7.), f = frac(k * 7.); float2 a = sin(float2(3., 7.) * i), b = sin(float2(3., 7.) * (i + 1.));
    float3 c1 = Texture2DSampleGrad(C, SS, uv + a, dx, dy).rgb, c2 = Texture2DSampleGrad(C, SS, uv + b, dx, dy).rgb; f = smoothstep(.25, .75, f - .15 * dot(c1 - c2, 1.));
    c = lerp(c1, c2, f); n = lerp(Texture2DSampleGrad(N, SS, uv + a, dx, dy).rgb, Texture2DSampleGrad(N, SS, uv + b, dx, dy).rgb, f); }
  void One(Texture2D C, Texture2D N, float2 uv, float2 dx, float2 dy, out float3 c, out float3 n) { c = Texture2DSampleGrad(C, SS, uv, dx, dy).rgb; n = Texture2DSampleGrad(N, SS, uv, dx, dy).rgb; }
  // Rock is projected from its three sides. Returns the world slope in s and the height in h.
  void Rock(Texture2D C, Texture2D N, float3 p, float3 dx, float3 dy, float3 w, out float3 c, out float3 s, out float h) {
    c = 0; s = 0; h = 0; float3 a, b;
    [branch] if (w.x > .02) { One(C, N, float2(p.y, -p.z), float2(dx.y, -dx.z), float2(dy.y, -dy.z), a, b); c += a * w.x; h += b.b * w.x; b.xy = b.xy * 2. - 1.; s += float3(0, b.x, -b.y) * w.x; }
    [branch] if (w.y > .02) { One(C, N, float2(p.x, -p.z), float2(dx.x, -dx.z), float2(dy.x, -dy.z), a, b); c += a * w.y; h += b.b * w.y; b.xy = b.xy * 2. - 1.; s += float3(b.x, 0, -b.y) * w.y; }
    [branch] if (w.z > .02) { One(C, N, p.xy, dx.xy, dy.xy, a, b); c += a * w.z; h += b.b * w.z; b.xy = b.xy * 2. - 1.; s += float3(b.x, b.y, 0) * w.z; } }
}; Fn F;
float3 dx = DDX(WP), dy = DDY(WP); float3 N0 = normalize(NW); float2 zuv = (WP.xy / 100. + 512.) / 1024.;
float4 Z = Zones.SampleLevel(SS, zuv, 0), Y = Zones2.SampleLevel(SS, zuv, 0);
float3 n1 = Noise.SampleLevel(SS, WP.xy / 1900., 0).rgb, n2 = Noise.SampleLevel(SS, WP.xy / 7300., 0).rgb, n3 = Texture2DSampleGrad(Noise, SS, WP.xy / 370., dx.xy / 370., dy.xy / 370.).rgb; float big = n2.r, mid = n1.g, fin = n3.r;
#define BR(m, k) saturate(((m) - .5) * (k) + (mid - .5) * 1.5 + (fin - .5) * .5 + .5)
float path = BR(VC.r, 3.2), rock = BR(VC.g, 3.4), ash = BR(VC.b, 3.), frost = saturate((Z.r - .5) * 2.6 + (mid - .5) * 1.3 + .5), corrupt = saturate((Z.b - .5) * 2.4 + (mid - .5) * 1.2 + .5), lush = saturate((Z.a - .5) * 2.8 + (n1.r - .5) * 1.8 + .5), leaf = saturate(Y.a * 1.5 + (mid - .5) * 1.6 * step(.02, Y.a)), peb = saturate(Y.g * 1.6 + (mid - .5) * 1.4 * step(.02, Y.g)), wet = Z.g;
rock = max(rock, smoothstep(.80, .66, N0.z + (fin - .5) * .14)); frost *= smoothstep(.62, .82, N0.z + (fin - .5) * .2);
float W[10]; float left = 1.;
W[6] = frost * (1. - path * .55); left -= W[6]; float rk = rock * left; left -= rk; W[8] = rk * saturate(corrupt * 1.6 + Z.r * .7); W[9] = (rk - W[8]) * saturate(max(Z.g, lush * .9)); W[7] = rk - W[8] - W[9];
W[5] = max(corrupt, ash * .85) * left; left -= W[5]; W[4] = peb * left; left -= W[4]; W[2] = path * left; left -= W[2]; W[3] = leaf * left; left -= W[3]; W[0] = lush * left; W[1] = left - W[0];
float3 C[10], S[10]; float H[10]; for (int i = 0; i < 10; ++i) { C[i] = 0; S[i] = 0; H[i] = 0; }
float3 c, n; float k = n2.g * .6 + n1.b * .12;
#define TOP(i, CT, NT, size) [branch] if (W[i] > .012) { F.Tile(CT, NT, WP.xy / size, dx.xy / size, dy.xy / size, k, c, n); C[i] = c; S[i] = float3(n.xy * 2. - 1., 0); H[i] = n.b; }
TOP(0, C0, N0t, 360.) TOP(1, C1, N1t, 400.) TOP(2, C2, N2t, 420.) TOP(3, C3, N3t, 330.) TOP(4, C4, N4t, 300.) TOP(5, C5, N5t, 520.) TOP(6, C6, N6t, 460.)
float dist = length(WP - Cam), farther = smoothstep(1500., 9000., dist) * .92; float3 tw = pow(abs(N0), 5.); tw /= dot(tw, 1.); float h;
#define SIDE(i, CT, NT, size) [branch] if (W[i] > .012) { [branch] if (farther < .99) { F.Rock(CT, NT, WP / size, dx / size, dy / size, tw, c, n, h); C[i] = c; S[i] = n; H[i] = h; } [branch] if (farther > .01) { float big_ = size * 4.7; F.Rock(CT, NT, WP / big_ + .37, dx / big_, dy / big_, tw, c, n, h); C[i] = lerp(C[i], c, farther); S[i] = lerp(S[i], n, farther); H[i] = lerp(H[i], h, farther); } }
SIDE(7, C7, N7t, 620.) SIDE(8, C8, N8t, 560.) SIDE(9, C9, N9t, 520.)
// Average colour of each picture, then the colour wanted on the ground: the pictures only bring their relief and their contrast.
const float3 Avg[10] = { float3(.21,.17,.075), float3(.39,.27,.17), float3(.24,.18,.12), float3(.155,.085,.028), float3(.20,.165,.13), float3(.245,.165,.105), float3(.30,.30,.31), float3(.21,.085,.028), float3(.0105,.0076,.005), float3(.145,.14,.09) };
float dry = saturate(big * 1.6 - .45 + (n1.b - .5) * .3); float3 want[10];
want[0] = lerp(Moss, Moss * float3(1.35, 1.1, .8), dry); want[1] = lerp(Straw, Straw * float3(.72, .92, .74), 1. - dry); want[2] = lerp(Road, Road * .7, Z.b); want[3] = LeafC; want[4] = lerp(Pebble, Pebble * float3(.7, .95, 1.), Z.g); want[5] = lerp(Ash, Maw, saturate(Z.b * 2.)); want[6] = Snow; want[7] = Cliff; want[8] = lerp(Dark, Maw * 1.25, saturate(Z.b * 1.5)); want[9] = lerp(Cliff * float3(.8, .95, .8), Moss, .25 + .5 * saturate(N0.z));
const float Keep[10] = { .55, .6, .5, .7, .75, .5, .8, .55, .8, .6 }, Ro[10] = { .92, .94, .88, .85, .72, .8, .62, .86, .74, .88 }, Bu[10] = { 1., .9, 1., 1.1, 1.15, 1.2, .8, 1.35, 1.35, 1.3 };
float top = 0, sum = 0; for (int j = 0; j < 10; ++j) top = max(top, W[j] * (.3 + H[j]) * step(.012, W[j]));
float3 col = 0, slope = 0; float rough = 0, height = 0;
for (int m = 0; m < 10; ++m) { float b = W[m] > .012 ? max(W[m] * (.3 + H[m]) - top * .62, 0.) : 0.; sum += b; float3 r = C[m] / Avg[m]; float l = dot(r, float3(.3, .5, .2)); col += lerp(l.xxx, r, Keep[m]) * want[m] * b; slope += S[m] * Bu[m] * b; rough += Ro[m] * b; height += H[m] * b; }
sum = max(sum, 1e-4); col /= sum; slope /= sum; rough /= sum; height /= sum;
slope *= lerp(1., .55, saturate(dist / 9000.));
col *= lerp(.72, 1.28, big) * lerp(.88, 1.12, mid); float ao = lerp(.62, 1., saturate(height * 1.5)); 
// Wet ground is darker and shines; water stays in the hollows.
float damp = saturate(wet * 1.25) * (1. - frost); float pool = smoothstep(.02, .12, damp * .62 + (n1.r - .5) * .7 - height * .22 - .30) * smoothstep(.965, .992, N0.z) * step(.05, wet); col *= lerp(1., .52, damp); rough = lerp(rough, rough * .55, damp);
float2 rip = (Noise.SampleLevel(SS, WP.xy / 160. + T * float2(.05, .035), 0).rg - .5) * .05; col = lerp(col, float3(.012, .016, .015), pool * .9); rough = lerp(rough, .03, pool); slope = lerp(slope, float3(rip, 0), pool); ao = lerp(ao, 1., pool);
// Snow glitters with the angle of view.
float3 glow = 0; float3 V = normalize(Cam - WP); float snow = W[6]; [branch] if (snow > .05 && dist < 3500.) { float g1 = Noise.SampleLevel(SS, WP.xy / 47. + V.xy * .11, 0).b, g2 = Noise.SampleLevel(SS, WP.yx / 61. - V.yx * .13, 0).b; glow += float3(.75, .9, 1.2) * smoothstep(.86, .97, g1 * g2 * 1.12) * snow * 2.2 * saturate(1. - dist / 3500.); }
// Cracks of the maw: light runs outwards from the devourer.
float hot = corrupt * (W[5] + W[8] * .02) * (1. - pool) * lerp(1., .12, saturate(dist / 7000.)); float r0 = length(WP.xy - Maw0.xy); float beat = .55 + .45 * sin(r0 * .0042 - T * 1.7) ; float crack = pow(saturate(1. - height * 1.55), 3.) * smoothstep(.35, .7, mid * .6 + big * .55); glow += float3(1.7, .22, .09) * crack * hot * (1.2 + 3.5 * beat * beat);
// Seams between two worlds: a torn line of light with burnt lips.
float away = (1. - Y.r) * 600.; float ragged = away + (n1.g - .5) * 130. + (fin - .5) * 70. + (n3.b - .5) * 26.; float lip = saturate(1. - ragged / 190.); [branch] if (Y.r > .02) { float core = smoothstep(26., 4., ragged); float pulse = .75 + .25 * sin(T * 1.3 + WP.x * .004 + WP.y * .006); col *= lerp(1., .16, saturate(lip * 1.4)); rough = lerp(rough, .55, lip); glow += (Seam * 5.5 * core + Seam * float3(1., .55, .3) * pow(lip, 3.) * .75 * (.4 + n3.g)) * pulse; slope *= 1. + lip; }
#undef BR
#undef TOP
#undef SIDE
Rough = saturate(rough); AO = ao; Glow = glow * GlowPower; float3 w = N0 + slope * Bump; Normal = normalize(w); return saturate(col);"""
if want("M_Terrain"):
    g = G("M_Terrain", used_with_nanite=True, tangent_space_normal=False); wp = pos(g); inp = dict(WP=wp, NW=g.n("VertexNormalWS"), VC=vc4(g), Cam=g.n("CameraPositionWS"), T=g.n("Time"), Noise=g.obj("T_Noise"), Zones=g.obj("T_Zones"), Zones2=g.obj("T_Zones2"), Maw0=g.shared("Hole"))
    for i, n in enumerate(LAYERS): inp[f"C{i}"] = g.obj(f"T_G_{n}_D", "D", "/Game/Textures/Ground"); inp[f"N{i}t"] = g.obj(f"T_G_{n}_N", "LIN", "/Game/Textures/Ground")
    for n, v in dict(Moss=(.095, .125, .036), Straw=(.27, .215, .10), Road=(.21, .165, .115), LeafC=(.24, .115, .035), Pebble=(.20, .195, .18), Ash=(.13, .095, .075), Maw=(.075, .036, .036), Snow=(.60, .68, .80), Cliff=(.235, .205, .17), Dark=(.07, .075, .095), Seam=(1., .62, .2)).items(): inp[n] = g.vp(n, *v, 1)
    e = g.code(GROUND, 3, dict(Rough=1, AO=1, Glow=3, Normal=3), Bump=g.sp("Bump", .9), GlowPower=g.sp("GlowPower", 1), **inp); g.out((e, "return"), P.MP_BASE_COLOR); g.out((e, "Rough"), P.MP_ROUGHNESS); g.out((e, "AO"), P.MP_AMBIENT_OCCLUSION); g.out((e, "Glow"), P.MP_EMISSIVE_COLOR); g.out((e, "Normal"), P.MP_NORMAL); g.out(g.c(.35), P.MP_SPECULAR); g.done()

# --- Wind and footsteps, shared by every plant. A is the weight, LP the place in the plant.
WIND = """float2 dir = Wind.xy; float3 w = WP; float r = Rnd * 6.28; float tall = saturate(LP.z / Tall); float a = A * tall; float gust = smoothstep(.30, .82, Noise.SampleLevel(NoiseSampler, w.xy / 5600. - dir * T * .085, 0).r);
float s = sin(T * 1.7 + dot(w.xy, dir) * .0055 + r), f = sin(T * 6.3 + w.x * .031 + w.y * .047 + r * 3.) * .22 + sin(T * 9.7 + w.z * .06 + r) * .10; float3 o = 0; o.xy = dir * (gust * 1.7 + .25 + s * (.25 + .55 * gust)) * Sway * a + float2(-dir.y, dir.x) * f * Sway * .5 * a * (.4 + gust); o.z = -length(o.xy) * .28 + f * Sway * .18 * a * (.5 + gust); o *= Wind.z;
#define FOOT(q) { float2 d = w.xy - q.xy; float l = length(d); float k = saturate(1. - l / 125.) * saturate(1. - abs(w.z - q.z) / 260.) * q.w; o.xy += d / max(l, 1.) * k * k * 62. * Bend * tall; o.z -= k * 34. * Bend * tall; }
FOOT(P0) FOOT(P1) FOOT(P2) FOOT(P3)
#undef FOOT
o.z -= max(LP.z, 0.) * Size * smoothstep(Far * .70, Far * .97, length(w - Cam)) * step(1., Far); return o;"""
def wind(g, sway, bend, tall, far=0): return g.code(WIND, 3, WP=pos(g), LP=g.n("LocalPosition"), A=(g.n("VertexColor"), "A"), T=g.n("Time"), Noise=g.obj("T_Noise"), Rnd=g.n("PerInstanceRandom"), Sway=g.sp("Sway", sway), Bend=g.sp("Bend", bend), Tall=g.sp("Tall", tall), Far=g.sp("Far", far), Size=g.sp("Size", 1), Cam=g.n("CameraPositionWS"), Wind=g.shared("Wind"), P0=g.shared("P0"), P1=g.shared("P1"), P2=g.shared("P2"), P3=g.shared("P3"))
FOLIAGE = dict(two_sided=True, shading_model=SM.MSM_TWO_SIDED_FOLIAGE, used_with_nanite=True, used_with_instanced_static_meshes=True)
# --- Plants with a scanned texture. Their colour follows the zone: green and gold, white in the frost, red near the maw.
LEAF = """float4 Z = Zones.SampleLevel(ZonesSampler, (WP.xy / 100. + 512.) / 1024., 0); float big = Noise.SampleLevel(NoiseSampler, WP.xy / 7300., 0).r, mid = Noise.SampleLevel(NoiseSampler, WP.xy / 1500., 0).g; float r = frac(Rnd * 7.13 + VC.r * .37);
float3 t = D.rgb; float l = dot(t, float3(.3, .55, .15)); float3 own = lerp(l.xxx, t, Hue) * Tint; float dry = saturate(big * 1.5 - .35 + (r - .5) * .7); own *= lerp(float3(.82, 1.04, .78), float3(1.42, 1.02, .52), dry * Dry); float frost = saturate((Z.r - .5) * 2.2 + (mid - .5) * .8 + .5), hot = saturate((Z.b - .28) * 2.6 + (mid - .5) * .8 + .3 * step(.2, Z.b)); 
own = lerp(own, l * lerp(Cold, Cold * float3(1.05, .9, 1.25), r), frost * Zone); own = lerp(own, l * lerp(Hot, Hot * float3(1.5, 2.6, 1.2), r * r), hot * Zone); own *= lerp(.82, 1.22, r); own = lerp(own, own * float3(.7, .85, .75), Z.g * .5);
float gust = smoothstep(.30, .82, Noise.SampleLevel(NoiseSampler, WP.xy / 5600. - Wind.xy * T * .085, 0).r); own *= 1. + gust * Shine * saturate(LP.z / Tall); float low = lerp(Root, 1., saturate(LP.z / Tall)); Shade = low * lerp(.35, 1., VC.g) * A.r; float3 V = normalize(WP - Cam); Through = own * lerp(float3(1., 1., 1.), float3(1.25, 1.1, .55), 1. - frost) * Trans * lerp(.35, 1., VC.g); Glow = own * own * Light * (.6 + .4 * sin(T * .8 + r * 6.28)); return saturate(own * low);"""
if want("M_Plant"):
    g = G("M_Plant", blend_mode=BL.BLEND_MASKED, opacity_mask_clip_value=.35, **FOLIAGE); uv = g.n("TextureCoordinate"); d = g.tx("Diffuse", "T_grass_medium_01_D", uv); arm = g.tx("ARM", "T_Forged_ARM", uv, "ARM"); nm = g.tx("Normal", "T_Forged_N", uv, "N"); dd = g.n("AppendVector"); g.link((d, "RGB"), dd, "A"); g.link((d, "A"), dd, "B"); tall = g.sp("Tall", 45)
    e = g.code(LEAF, 3, dict(Shade=1, Through=3, Glow=3), D=dd, A=(arm, "RGB"), VC=vc4(g), WP=pos(g), LP=g.n("LocalPosition"), Rnd=g.n("PerInstanceRandom"), T=g.n("Time"), Cam=g.n("CameraPositionWS"), Zones=g.obj("T_Zones"), Noise=g.obj("T_Noise"), Wind=g.shared("Wind"), Tint=g.vp("Tint", 1, 1, 1, 1), Cold=g.vp("Cold", 2.4, 2.7, 3.4, 1), Hot=g.vp("Hot", 2.6, .28, .22, 1), Hue=g.sp("Hue", 1), Dry=g.sp("Dry", 1), Zone=g.sp("Zone", 1), Shine=g.sp("Shine", .3), Root=g.sp("Root", .45), Trans=g.sp("Trans", .7), Light=g.sp("Light", 0), Tall=tall)
    g.out((e, "return"), P.MP_BASE_COLOR); g.out((e, "Through"), P.MP_SUBSURFACE_COLOR); g.out((e, "Shade"), P.MP_AMBIENT_OCCLUSION); g.out((e, "Glow"), P.MP_EMISSIVE_COLOR); g.out((d, "A"), P.MP_OPACITY_MASK); g.out(g.sat(g.add((arm, "G"), .12)), P.MP_ROUGHNESS); g.out(g.c(.25), P.MP_SPECULAR)
    # The engine turns the normal of a back face: undo it, because the normals follow the mass of the plant.
    g.out(g.code("float3 n = float3(N.xy * Bump, N.z); return normalize(n) * lerp(1., S, Mass);", 3, N=(nm, "RGB"), S=g.n("TwoSidedSign"), Bump=g.sp("Bump", .6), Mass=g.sp("Mass", 1)), P.MP_NORMAL); g.out(wind(g, 7, 1, 45), P.MP_WORLD_POSITION_OFFSET); g.done()
# --- Flowers made of coloured geometry, with petals that give light.
if want("M_Bloom"):
    g = G("M_Bloom", **FOLIAGE); uv = g.n("TextureCoordinate")
    e = g.code("""float r = Rnd; float3 c = VC.rgb * Tint * lerp(.85, 1.2, r); float v = saturate(1. - UV.y); float beat = .8 + .2 * sin(T * 1.1 + r * 20. + WP.x * .01); float near = 0; float3 q = WP;
#define TOUCH(p) near = max(near, saturate(1. - length(q.xy - p.xy) / 420.) * p.w);
TOUCH(P0) TOUCH(P1) TOUCH(P2) TOUCH(P3)
#undef TOUCH
Glow = VC.rgb * VC.rgb * v * Light * beat * (1. + near * 1.8); Through = c * .8; return saturate(c);""", 3, dict(Glow=3, Through=3), VC=vc4(g), UV=uv, Tint=g.vp("Tint", 1, 1, 1, 1), Light=g.sp("Light", 6), T=g.n("Time"), Rnd=g.n("PerInstanceRandom"), WP=pos(g), P0=g.shared("P0"), P1=g.shared("P1"), P2=g.shared("P2"), P3=g.shared("P3"))
    g.out((e, "return"), P.MP_BASE_COLOR); g.out((e, "Through"), P.MP_SUBSURFACE_COLOR); g.out((e, "Glow"), P.MP_EMISSIVE_COLOR); g.out(g.sp("Rough", .55), P.MP_ROUGHNESS); g.out(g.code("return float3(0, 0, S);", 3, S=g.n("TwoSidedSign")), P.MP_NORMAL); g.out(wind(g, 6, 1, 40), P.MP_WORLD_POSITION_OFFSET); g.done()
# --- Crystals: light trapped under the faces. Gold on the seams, red near the maw, green water in the ravine.
if want("M_Crystal"):
    g = G("M_Crystal", used_with_nanite=True, used_with_instanced_static_meshes=True)
    e = g.code("""float4 Z = Zones.SampleLevel(ZonesSampler, (WP.xy / 100. + 512.) / 1024., 0); float3 hue = lerp(Color, float3(1., .10, .12), saturate(Z.b * 1.6)); hue = lerp(hue, float3(.12, .95, .8), saturate(Z.g * 1.4) * (1. - saturate(Z.b * 1.6))); float3 V = normalize(Cam - WP); float f = 1. - saturate(dot(V, N)); float3 q = WP - V * 26.; float3 q2 = WP - V * 60.;
float a = Noise.SampleLevel(NoiseSampler, float2(q.x + q.y, q.z * 1.6) / 95., 0).g, b = Noise.SampleLevel(NoiseSampler, float2(q2.x - q2.y, q2.z) / 140. + .3, 0).r; float vein = smoothstep(.5, .62, a) * smoothstep(.75, .62, a); float beat = .7 + .3 * sin(T * .9 + VC.r * 12.); float inner = b * b * (.35 + .9 * VC.b);
Glow = hue * (inner * 1.7 + vein * 1.1 + pow(f, 3.) * 1.6) * Light * beat * (.35 + .65 * VC.g); return hue * .16 + .02;""", 3, dict(Glow=3), WP=pos(g), Cam=g.n("CameraPositionWS"), N=g.n("PixelNormalWS"), VC=vc4(g), T=g.n("Time"), Color=g.vp("Color", 1., .62, .22, 1), Light=g.sp("Light", 1.6), Noise=g.obj("T_Noise"), Zones=g.obj("T_Zones"))
    g.out((e, "return"), P.MP_BASE_COLOR); g.out((e, "Glow"), P.MP_EMISSIVE_COLOR); g.out(g.c(.09), P.MP_ROUGHNESS); g.out(g.c(.9), P.MP_SPECULAR); g.done()
# --- Lake: clear water that answers to the wind and to the steps.
if want("M_Water"):
    g = G("M_Water", tangent_space_normal=False); o = g.n("SingleLayerWaterMaterialOutput"); g.m.set_editor_property("shading_model", SM.MSM_SINGLE_LAYER_WATER)
    e = g.code("""float2 p = WP.xy; float dist = length(WP - Cam); float2 w = Wind.xy; float3 a = Waves.Sample(WavesSampler, p / 900. - w * T * .028).rgb, b = Waves.Sample(WavesSampler, float2(p.y, -p.x) / 520. - w.yx * T * .021).rgb, c = Waves.Sample(WavesSampler, p / 210. - w * T * .05).rgb; float2 s = (a.xy - .5) * .9 + (b.xy - .5) * .8 + (c.xy - .5) * .55; float gust = smoothstep(.3, .8, Noise.Sample(NoiseSampler, p / 5600. - w * T * .085).r); s *= (.10 + .16 * gust) * lerp(1., .45, saturate(dist / 9000.));
float ring = 0;
#define STEP(q) { float2 d = p - q.xy; float l = max(length(d), 1.); float on = saturate(1. - abs(q.z - 60. - WP.z) / 190.) * q.w; float k = on * exp(-l / 150.) * smoothstep(12., 45., l); float ph = l * .125 - T * 7.5; s += d / l * cos(ph) * k * .34; ring += k * smoothstep(.72, 1., sin(ph + 1.2)) * .5; }
STEP(P0) STEP(P1) STEP(P2) STEP(P3)
#undef STEP
float n = Noise.Sample(NoiseSampler, p / 260. + float2(T * .012, 0) + s * .3).g; float edge = saturate(1. - VC.g); float lap = edge + .05 * sin(T * .7 + n * 9.); float line_ = smoothstep(.70, .84, lap) * smoothstep(1., .90, edge) * smoothstep(.46, .66, n); Foam = saturate(line_ * .26 + ring * .55 * n); // A broken line where the lake is a few centimetres deep, nothing at the very edge. float ca = Waves.Sample(WavesSampler, p / 330. + w * T * .02).b, cb = Waves.Sample(WavesSampler, p.yx / 280. - w * T * .024).b; Caustic = 1. + 2.6 * pow(saturate(1. - abs(ca - cb) * 7.), 5.) * float3(1., 1.05, .9);
Rough = .035 + Foam * .5; return normalize(float3(s, 1.));""", 3, dict(Foam=1, Caustic=3, Rough=1), WP=pos(g), Cam=g.n("CameraPositionWS"), VC=vc4(g), T=g.n("Time"), Waves=g.obj("T_Waves"), Noise=g.obj("T_Noise"), Wind=g.shared("Wind"), P0=g.shared("P0"), P1=g.shared("P1"), P2=g.shared("P2"), P3=g.shared("P3"))
    g.out((e, "return"), P.MP_NORMAL); g.out(g.c((.55, .62, .6)), P.MP_BASE_COLOR); g.out((e, "Foam"), P.MP_OPACITY); g.out((e, "Rough"), P.MP_ROUGHNESS); g.out(g.c(.255), P.MP_SPECULAR); g.link(g.vp("Scatter", .00030, .00072, .00070, 1), o, "ScatteringCoefficients"); g.link(g.vp("Absorb", .0105, .0031, .0026, 1), o, "AbsorptionCoefficients"); g.link(g.c(.35), o, "PhaseG"); g.link((e, "Caustic"), o, "ColorScaleBehindWater"); g.done()

# --- Sky: a wound across the whole vault. Stars and other worlds show inside, giant stitches hold its lips together.
SKY = """struct Fn { float3 H(float3 p) { p = frac(p * float3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return frac((p.xxy + p.yxx) * p.zyx); }
  float Stars(float3 d, float s, float k) { float3 p = d * s, i = floor(p), f = frac(p) - .5; float3 r = H(i); float3 q = f - (r - .5) * .7; return step(k, r.x) * exp(-dot(q, q) * 130. * (.6 + r.y)) * (.4 + 1.6 * r.z); } }; Fn F;
float3 d = -normalize(V); float3 ax = normalize(Axis.xyz); float3 fw = normalize(Along.xyz - ax * dot(Along.xyz, ax)); float3 sd = cross(ax, fw);
float b = asin(clamp(dot(d, ax), -1., 1.)); float a = atan2(dot(d, sd), dot(d, fw)); // a runs along the wound, b across it.
float2 u = float2(a * 1.1, b * 1.6); float n = Noise.SampleLevel(NoiseSampler, float2(a * .55, .31), 0).r - .5, m = Noise.SampleLevel(NoiseSampler, float2(a * 1.9, .73), 0).g - .5, j = Noise.SampleLevel(NoiseSampler, float2(a * .9, b * .9) + .4, 0).g - .5; float half_ = Wide * smoothstep(1.62, .25, abs(a)) * (1. + n * .9); float mid = n * .10 + m * .035 * 2.; float x = b - mid; float e = half_ + (m * .045 + j * .060) * smoothstep(0., .05, half_) - abs(x); // Positive inside.
float in_ = smoothstep(0., .012, e) * step(.004, half_); float up = smoothstep(-.02, .10, d.z);
float3 nb = Noise.SampleLevel(NoiseSampler, d.xy * .55 + d.z * .2 + T * .0009, 0).rgb, nc = Noise.SampleLevel(NoiseSampler, d.yz * 1.1 - T * .0013, 0).rgb; float3 deep = float3(.006, .008, .028); float3 cloud = lerp(float3(.10, .16, .75), float3(.85, .16, .55), nc.r) * pow(saturate(nb.r * nc.g * 1.9), 3.) * .85 + float3(1., .55, .22) * pow(saturate(nb.g * nb.r * 1.7), 6.) * .9;
float st = F.Stars(d, 95., .72) * 2.2 + F.Stars(d, 210., .66) * 1.1 + F.Stars(d, 41., .86) * 4.; float tw = .75 + .25 * sin(T * 2. + a * 90.); float depth = smoothstep(0., .09, e); float3 inside = (deep + cloud * depth + st * tw * float3(.85, .93, 1.15)) * Power;
float lip = exp(-abs(e) * 150.) * .8 + .16 * exp(-abs(e) * 26.); float run = .65 + .35 * sin(a * 26. - T * 1.1 + n * 12.); float3 c = inside * in_ + Edge * lip * run * 1.5 * step(.004, half_);
// Stitches: threads that cross the wound, thicker where they enter the sky.
float cell = a * 8.; float id = floor(cell); float3 h = F.H(float3(id, 3., 7.)); float t = (frac(cell) - .5 + (h.x - .5) * .4) / 8. + x * (h.y - .5) * .55; float reach = half_ + .035 + .02 * h.z; float bow = .008 * sin(x / max(reach, .01) * 3.1); float w = .0011 + .0010 * smoothstep(reach * .6, reach, abs(x)); float thread = smoothstep(w * 1.9, w * .7, abs(t + bow)) * step(abs(x), reach) * step(.012, half_) * step(.10, h.z); float halo = exp(-abs(t + bow) * 260.) * step(abs(x), reach) * step(.012, half_) * step(.10, h.z); float knot = exp(-pow(length(float2(t + bow, abs(x) - reach)) * 330., 2.)) * step(.012, half_) * step(.10, h.z); c += Thread * (thread * 1.5 + halo * .10 + knot * 3.) ;
Alpha = saturate(in_ * .96 + thread) * up * Fade; return c * up * Fade;"""
SKYARGS = lambda g: dict(V=g.n("CameraVectorWS"), T=g.n("Time"), Noise=g.obj("T_Noise"), Axis=g.vp("Axis", .52, .62, .32, 0), Along=g.vp("Along", .25, -.45, .85, 0), Wide=g.sp("Wide", .16), Power=g.sp("Power", 1), Edge=g.vp("Edge", 1., .55, .22, 1), Thread=g.vp("Thread", 1., .74, .34, 1), Fade=g.sp("Fade", 1))
if want("M_Tear"):
    g = G("M_Tear", "/Game/FX", shading_model=SM.MSM_UNLIT, blend_mode=LIT, two_sided=True, use_translucency_vertex_fog=False, disable_depth_test=False); e = g.code(SKY, 3, dict(Alpha=1), **SKYARGS(g)); g.out((e, "return"), P.MP_EMISSIVE_COLOR); g.out((e, "Alpha"), P.MP_OPACITY); g.done()

# --- The devourer's eye: light bends around it and falls in a burning disc.
HOLE = """float3 c = Hole.xyz; float R = Hole.w; float3 ro = (Cam - c) / R, rd = -normalize(V); float b = dot(ro, rd), q = dot(ro, ro) - 1.; float h = b * b - q; if (h < 0.) { Alpha = 0; return 0; }
h = sqrt(h); float t0 = max(-b - h, 0.), t1 = -b + h; float3 p = ro + rd * t0; float3 v = rd; const float rs = .17; const int N = 40; float ds = (t1 - t0) / N * 1.12; p += v * ds * frac(52.98 * frac(dot(SP.xy, float2(.0671, .00584)))); float3 n = normalize(Tilt.xyz); float3 e1 = normalize(cross(n, float3(.31, .2, .93))), e2 = cross(n, e1); float3 acc = 0; float tr = 1.; float dead = 0.;
for (int i = 0; i < N; ++i) { float r = length(p); if (r < rs) { dead = 1.; break; } if (r > 1.02 && i > 3) break; float st = ds * lerp(.45, 1., saturate((r - .2) * 2.2)); v = normalize(v - p / (r * r * r) * rs * 1.05 * st); float3 p2 = p + v * st; float z = dot(p, n), z2 = dot(p2, n); 
  float rr = length(p - n * z); float ang = atan2(dot(p, e2), dot(p, e1)); float swirl = ang + 1.9 / (rr + .12) - T * (.30 / (rr * rr + .10)); float band = Noise.SampleLevel(NoiseSampler, float2(rr * 1.35 - T * .012, swirl * .159155 * 2.), 0).r, fine = Noise.SampleLevel(NoiseSampler, float2(rr * 4.2, swirl * .159155 * 3.), 0).g; float ring = smoothstep(rs * 1.55, rs * 2.2, rr) * smoothstep(.98, .42, rr); float thick = .018 + .06 * rr; float den = ring * exp(-z * z / (thick * thick)) * smoothstep(.22, .85, band * .75 + fine * .5) * 9.; float hot = saturate((.62 - rr) / .45);
  float dop = 1. + .75 * dot(normalize(cross(n, p) + 1e-4), -v); float3 em = lerp(Outer, lerp(Color, float3(1., .86, .62), hot * hot), saturate(hot * 1.6)) * (.5 + 3.4 * hot * hot) * dop * dop; float a = 1. - exp(-den * st * 2.6); acc += tr * a * em; tr *= 1. - a * .75; p = p2; }
float im = length(cross(ro, rd)); float photon = exp(-pow((im - rs * 2.62) * 34., 2.)); acc += tr * photon * float3(1., .74, .5) * 1.4 * (1. - dead * .3); float rim = smoothstep(1., .55, im); float shade = dead > .5 ? 1. : saturate((1. - tr) * .85 + .55 * smoothstep(.62, rs * 2., im)); Alpha = saturate(shade) * rim; Alpha = dead > .5 ? 1. : Alpha; return acc * Power * smoothstep(1., .8, im);"""
if want("M_Hole"):
    g = G("M_Hole", "/Game/FX", shading_model=SM.MSM_UNLIT, blend_mode=LIT, two_sided=True, use_translucency_vertex_fog=False); e = g.code(HOLE, 3, dict(Alpha=1), V=g.n("CameraVectorWS"), Cam=g.n("CameraPositionWS"), SP=g.n("ScreenPosition"), T=g.n("Time"), Noise=g.obj("T_Noise"), Hole=g.shared("Hole"), Tilt=g.vp("Tilt", .22, .30, .93, 0), Color=g.vp("Color", 1., .34, .10, 1), Outer=g.vp("Outer", .60, .09, .05, 1), Power=g.sp("Power", 2.2)); g.out((e, "return"), P.MP_EMISSIVE_COLOR); g.out((e, "Alpha"), P.MP_OPACITY); g.done()

# --- Fire: three tongues that face the camera around their own axis, and sparks.
def carrier(g, uv=0): return g.n("TextureCoordinate", coordinate_index=uv)
if want("M_Flame"):
    g = G("M_Flame", "/Game/FX", shading_model=SM.MSM_UNLIT, blend_mode=LIT, two_sided=True); s = g.sp("Seed", 0)
    g.out(g.code("float3 to = Cam - Obj; float3 r = normalize(cross(float3(0, 0, 1), to)); float3 q = Obj + r * (UV.x - .5) * Wide * (.75 + .5 * S.x) + float3(0, 0, (1. - UV.y) * High * (.7 + .45 * S.y)) + normalize(float3(to.xy, 0)) * (S.x - .5) * Wide * .3 + r * (S.y - .5) * Wide * .28; return q - WP;", 3, Cam=g.n("CameraPositionWS"), Obj=g.n("ObjectPositionWS", origin_type=unreal.PositionOrigin.ABSOLUTE) if False else g.code("return P;", 3, P=g.vp("Place", 0, 0, 0, 0)), UV=carrier(g), S=carrier(g, 1), Wide=g.sp("Wide", 60), High=g.sp("High", 110), WP=pos(g)), P.MP_WORLD_POSITION_OFFSET)
    e = g.code("""float y = 1. - UV.y, x = (UV.x - .5) * 2.; float o = S.x * 7. + S.y * 3. + Seed; float n1 = Noise.Sample(NoiseSampler, float2(UV.x * .28 + o, UV.y * .42 + T * .62 + o)).r - .5, n2 = Noise.Sample(NoiseSampler, float2(UV.x * .55 - o, UV.y * .8 + T * 1.05)).g - .5; x += (n1 * 1.5 + n2 * .5) * y * 1.25; float w = pow(saturate(y * 7.), .5) * pow(saturate(1. - y), .75) * .78; float f = saturate((1. - abs(x) / max(w, .02)) * 1.15 + n2 * 1.1 - y * .35); f *= smoothstep(1., .72, y); float hot = saturate(f * 1.25 - y * .55); float3 c = lerp(Color * float3(1., .22, .06), Color, smoothstep(.12, .5, f)); c = lerp(c, float3(1., .86, .55), smoothstep(.45, .95, hot)); Alpha = saturate(f * .55) * Fade; return c * f * (.7 + 2.3 * hot) * Power * Fade;""", 3, dict(Alpha=1), UV=carrier(g), S=carrier(g, 1), T=g.n("Time"), Noise=g.obj("T_Noise"), Seed=s, Color=g.vp("Color", 1., .42, .10, 1), Power=g.sp("Power", 3), Fade=g.sp("Fade", 1)); g.out((e, "return"), P.MP_EMISSIVE_COLOR); g.out((e, "Alpha"), P.MP_OPACITY); g.done()
FACE = "float3 rx = ResolvedView.ViewToTranslatedWorld[0].xyz, uy = ResolvedView.ViewToTranslatedWorld[1].xyz; "
if want("M_Sparks"):
    g = G("M_Sparks", "/Game/FX", shading_model=SM.MSM_UNLIT, blend_mode=LIT, two_sided=True)
    g.out(g.code(FACE + "float k = frac(T * (.22 + .3 * S.x) + S2.x * 5.); float3 q = Place + float3(sin(S.y * 40. + k * 5.) * Wide * (.12 + .45 * k), cos(S.y * 60. + k * 4.) * Wide * (.12 + .45 * k), High * (.25 + 1.9 * k)); q.xy += Wind.xy * k * k * 60.; float z = (1.2 + 1.8 * S2.y) * (1. - k * .6); q += rx * (UV.x - .5) * z + uy * (.5 - UV.y) * z; return q - WP;", 3, T=g.n("Time"), S=carrier(g, 1), S2=carrier(g, 2), UV=carrier(g), Place=g.vp("Place", 0, 0, 0, 0), Wide=g.sp("Wide", 60), High=g.sp("High", 110), WP=pos(g), Wind=g.shared("Wind")), P.MP_WORLD_POSITION_OFFSET)
    e = g.code("float k = frac(T * (.22 + .3 * S.x) + S2.x * 5.); float a = saturate(1. - length(UV - .5) * 2.2); a = a * a * smoothstep(0., .08, k) * smoothstep(1., .5, k); Alpha = 0; return lerp(Color, float3(1., .8, .45), .4) * a * Power * 5. * Fade;", 3, dict(Alpha=1), UV=carrier(g), S=carrier(g, 1), S2=carrier(g, 2), T=g.n("Time"), Color=g.vp("Color", 1., .42, .10, 1), Power=g.sp("Power", 3), Fade=g.sp("Fade", 1)); g.out((e, "return"), P.MP_EMISSIVE_COLOR); g.out((e, "Alpha"), P.MP_OPACITY); g.done()
# --- Air of each zone: thousands of petals, flakes, embers or fireflies in a box that follows the camera. Everything happens in the vertex shader.
if want("M_Motes"):
    g = G("M_Motes", "/Game/FX", shading_model=SM.MSM_UNLIT, blend_mode=LIT, two_sided=True); v = g.n("VertexInterpolator") if False else None
    PLACE = FACE + "float3 q = float3(S, S2.x) * Box + Flow * (.55 + .9 * S2.y); float3 rel = (frac((q - Cam) / Box) - .5) * Box; float3 sw = float3(sin(T * .71 + S.x * 41.), cos(T * .83 + S.y * 37.), sin(T * .57 + S2.x * 29.) * .6) * Swirl; rel += sw; "
    g.out(g.code(PLACE + "float3 e = abs(rel) / (Box * .5); float edge = saturate((1. - max(e.x, max(e.y, e.z))) * 5.); float l = length(rel); float z = Size * (.45 + 1.1 * S2.y * S2.y) * edge * smoothstep(60., 190., l) * step(S.x * .37 + S.y * .63, Amount); float2 c = float2(UV.x - .5, .5 - UV.y); float a = T * (S2.y - .3) * Spin + S.x * 6.28; float2 k = float2(c.x * cos(a) - c.y * sin(a), c.x * sin(a) + c.y * cos(a)); float fl = lerp(1., abs(cos(T * Spin * 1.7 * (S.y + .3) + S2.x * 9.)) * .85 + .15, Flat); k.x *= fl; return Cam + rel + (rx * k.x + uy * k.y * Long) * z - WP;", 3, S=carrier(g, 1), S2=carrier(g, 2), UV=carrier(g), T=g.n("Time"), Cam=g.n("CameraPositionWS"), WP=pos(g), Box=g.vp("Box", 3000, 3000, 1500, 0), Flow=g.vp("Flow", 0, 0, 0, 0), Swirl=g.sp("Swirl", 40), Size=g.sp("Size", 5), Amount=g.sp("Amount", 1), Spin=g.sp("Spin", 1), Flat=g.sp("Flat", 1), Long=g.sp("Long", 1)), P.MP_WORLD_POSITION_OFFSET)
    e = g.code("""float2 c = (UV - .5) * 2.; float dot_ = saturate(1. - length(c)); float petal = smoothstep(0., .12, .62 - length(float2(c.x * 1.5 + c.y * c.y * .35, c.y * .82 + .12))) * (.7 + .3 * c.y); float ang = atan2(c.y, c.x); float flake = smoothstep(0., .25, .72 * (.55 + .45 * abs(cos(ang * 3.))) - length(c)); float shape = Shape < .5 ? dot_ * dot_ : Shape < 1.5 ? petal : flake; float on = lerp(1., pow(saturate(sin(T * (.6 + S2.y) + S.x * 60.) * .6 + .45), 3.), Blink); float3 col = lerp(Color, Color2, S.y); Alpha = shape * Cover * on * Fade; return col * shape * on * Power * Fade;""", 3, dict(Alpha=1), UV=carrier(g), S=carrier(g, 1), S2=carrier(g, 2), T=g.n("Time"), Color=g.vp("Color", 1, .7, .3, 1), Color2=g.vp("Color2", 1, .9, .6, 1), Shape=g.sp("Shape", 0), Blink=g.sp("Blink", 0), Cover=g.sp("Cover", 0), Power=g.sp("Power", 1), Fade=g.sp("Fade", 1)); so = g.n("DepthFade", fade_distance_default=18.); g.link(g.c(1), so, ""); g.out(g.mul((e, "return"), so), P.MP_EMISSIVE_COLOR); g.out(g.mul((e, "Alpha"), so), P.MP_OPACITY); g.done()

# --- Veil of the arenas: a cloth of light, woven and sewn, that shivers near a body.
if want("M_Barrier"):
    g = G("M_Barrier", "/Game/FX", shading_model=SM.MSM_UNLIT, blend_mode=LIT, two_sided=True, used_with_instanced_static_meshes=True); so = g.n("DepthFade", fade_distance_default=90.); g.link(g.c(1), so, "")
    e = g.code("""float y = saturate(1. - UV.y); float3 q = WP; float a = Noise.Sample(NoiseSampler, float2(UV.x * 4., q.z / 3800. - T * .022)).r, b = Noise.Sample(NoiseSampler, float2(UV.x * 7. + .3 + a * .06, q.z / 1900. - T * .040)).r; float u = UV.x * 420. + (a - .5) * 9. + sin(q.z * .006 + T * .7) * .8; float thread = pow(abs(cos(u * 3.14159)), 10.); float fold = pow(saturate(1. - abs(a - b) * 5.5), 3.); float silk = fold * (.45 + .55 * thread) + thread * .10 * b; float foot = pow(saturate(1. - y * 4.), 5.); float hem = 1. - S; float ring = 0;
#define TOUCH(k) { float l = length(q - k.xyz); ring = max(ring, saturate(1. - l / 480.) * (.35 + .65 * pow(abs(sin(l * .022 - T * 2.6)), 6.)) * k.w); }
TOUCH(P0) TOUCH(P1) TOUCH(P2) TOUCH(P3)
#undef TOUCH
float row = (q.z - Base) / 100. - 3.4 - (a - .5) * .7, c1 = frac(UV.x * 46.) - .5; float st = smoothstep(.055, .025, abs(c1 - row * .42)) + smoothstep(.055, .025, abs(c1 + row * .42)); st *= smoothstep(.62, .52, abs(row)); float up = pow(saturate(1. - y), 1.4); float3 c = Color * (silk * 1.15 + foot * 1.1) * up + Thread * (saturate(st) * .9 + hem * 1.1) + lerp(Color, Thread, .35) * ring * (.35 + thread) * .7; float near_ = smoothstep(90., 320., Dp); Alpha = saturate((silk * .32 + foot * .4) * up) * Fade * near_; return c * Fade * near_ * Power;""", 3, dict(Alpha=1), UV=g.n("TextureCoordinate"), WP=pos(g), T=g.n("Time"), Noise=g.obj("T_Noise"), S=so, Base=g.sp("Base", 0), Dp=g.n("PixelDepth"), Color=g.vp("Color", .42, .20, .95, 1), Thread=g.vp("Thread", 1., .66, .25, 1), Fade=g.sp("Fade", 1), Power=g.sp("Power", .8), P0=g.shared("P0"), P1=g.shared("P1"), P2=g.shared("P2"), P3=g.shared("P3")); g.out((e, "return"), P.MP_EMISSIVE_COLOR); g.out((e, "Alpha"), P.MP_OPACITY); g.done()
# --- Shadows of the clouds, which cross the land slowly.
if want("M_CloudShadow"):
    g = G("M_CloudShadow", "/Game/FX", material_domain=D.MD_LIGHT_FUNCTION); g.out(g.code("float2 p = WP.xy - WP.z * Sun.xy / min(Sun.z, -.1); float a = Noise.SampleLevel(NoiseSampler, p / 52000. - Wind.xy * T * .0016, 0).r, b = Noise.SampleLevel(NoiseSampler, p / 19000. - Wind.xy * T * .0031, 0).r; return lerp(Low, 1., smoothstep(.34, .58, a * .7 + b * .3)).xxx;", 3, WP=g.n("WorldPosition"), T=g.n("Time"), Noise=g.obj("T_Noise"), Wind=g.shared("Wind"), Sun=g.shared("Sun"), Low=g.sp("Low", .22)), P.MP_EMISSIVE_COLOR); g.done()
unreal.log("@@ world materials done")
