"""Imports the pictures of the interface and builds its shaders in /Game/UI.
Usage: RENDER=1 Tools/ue.sh Tools/ue_ui.py [notex] [M_UI_Name ...]"""
import unreal, sys, glob, os
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); sys.path.insert(0, R + "Tools")
from ue_graph import G as Graph, P, L
A = [a for a in sys.argv[1:] if a != "notex"]; F = "/Game/UI"
if "notex" not in sys.argv:
    ts = []
    for f in glob.glob(R + "ArtSource/UI/T_UI_*.png"):
        t = unreal.AssetImportTask(); t.filename = f; t.destination_path = F; t.automated = t.replace_existing = True; t.save = False; ts.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(ts)
    for t in ts:
        x = L.load_asset(f"{F}/{os.path.basename(t.filename)[:-4]}"); logo = "Logo" in t.filename
        for k, v in dict(compression_settings=unreal.TextureCompressionSettings.TC_BC7, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS if logo else unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI, srgb=True, never_stream=True, filter=unreal.TextureFilter.TF_TRILINEAR, address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP).items(): x.set_editor_property(k, v)
        L.save_loaded_asset(x, False)
    unreal.log(f"@@ interface pictures {len(ts)}")

# Every shader works in interface units: S is the size of the element, p the position in it, aa the width of one pixel.
HEAD = "float2 S = 1. / max(abs(float2(DDX(UV.x), DDY(UV.y))), 1e-5) / max(Unit, .1); float2 p = UV * S; float aa = 1. / max(Unit, .1); float3 INK = float3(.0055, .0050, .0085);\n"
def noise(uv): return f"Tex.SampleLevel(TexSampler, {uv}, 0)"
# One stitch of gold thread. In: along (units), across (units, 0 on the seam), STEP, THICK. Out: th (cover), light, hole.
STITCH = """float k_ = along / STEP + across * .05; float f_ = frac(k_); float ex_ = max(abs(f_ - .47) - .29, 0.) * STEP; float ds_ = sqrt(ex_ * ex_ + across * across);
float th = saturate((THICK - ds_) / aa + .5); float light = .50 + .75 * saturate(.62 - across / THICK * .55) * (1. - .45 * smoothstep(.12, .34, abs(f_ - .47)));
float2 h_ = float2((f_ - .97 + step(f_, .4)) * STEP, across); float hole = saturate((THICK * 1.05 - length(h_)) / aa + .5); float shade = saturate((THICK * 2.4 - length(float2(ex_, across - THICK * 1.1))) / (THICK * 1.6));
"""
def build(name, code, tex=None, texfolder="/Game/Textures", **pars):
    if A and name not in A: return
    g = Graph(name, F, material_domain=unreal.MaterialDomain.MD_UI, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)
    ins = dict(UV=g.n("TextureCoordinate"), VC=(g.n("VertexColor"), "RGB"), VA=(g.n("VertexColor"), "A"), T=g.n("Time", ignore_pause=True), Tex=g.obj("T_Noise", "ARM"), Unit=g.sp("Unit", 1.4))
    if tex: ins["Pic"] = g.obj(tex, "D", F)
    for k, v in pars.items(): ins[k] = g.vp(k, *v) if isinstance(v, tuple) else g.sp(k, v)
    c = g.code(HEAD + code, 4, **ins); rgb = g.n("ComponentMask", r=True, g=True, b=True, a=False); g.link(c, rgb); a = g.n("ComponentMask", r=False, g=False, b=False, a=True); g.link(c, a)
    g.out(rgb, P.MP_EMISSIVE_COLOR); g.out(a, P.MP_OPACITY); g.done()

# Dark cloth with a seam of thread along its border. Tint: colour of the thread and opacity of the whole.
build("M_UI_Panel", f"""float2 q = min(p, S - p); float sd = min(min(q.x, q.y), (q.x + q.y - Cut) * .7071);
float n = {noise('p / 620.')}.r, m = {noise('p / 130. + .37')}.g; float d = sd - (m - .3) * Rough; float mask = saturate(d / aa);
float3 c = INK * (1. + 2.6 * n * n + 1.2 * saturate(1. - UV.y * 1.6)) + VC * .012 * saturate(1. - sd / 60.) + INK * .8 * ({noise('float2(p.x * .4 + p.y, p.y * .4 - p.x) / 46.')}.b - .4);
c += VC * exp(-max(d, 0.) * .55) * .055; float a = Fill * lerp(.93, 1., n) * mask; float along = q.x < q.y ? p.y : p.x, across = sd - Inset;
if (q.x + q.y - Cut < min(q.x, q.y) * 1.4142) along = (p.x - p.y) * .7071 + S.y;
float STEP = Step, THICK = Thick; {STITCH} float on = Seam * mask;
c = lerp(c, 0, shade * .55 * on); c = lerp(c, 0, hole * on); c = lerp(c, VC * light, th * on); a = max(a, max(th, hole * .8) * on); return float4(c, a * VA);""", Fill=.93, Seam=1, Inset=8, Cut=16, Rough=3.2, Step=15, Thick=1.15)

# Stroke of ink behind a choice. The opacity of the tint is the heat: the thread runs and the needle advances while it grows.
build("M_UI_Button", f"""float H = saturate(VA); float n = {noise('float2(p.x / 900., p.y / 60.) + Seed')}.r, m = {noise('p / float2(260., 34.) + Seed * 1.7')}.g;
float side = Both > .5 ? 1. - abs(UV.x * 2. - 1.) : 1. - UV.x; float body = smoothstep(0., .035 + .05 * m, UV.x) * smoothstep(-.05, .62, side + (n - .45) * .45); float v = 1. - pow(abs(UV.y * 2. - 1.), 4.); v = saturate((v + (m - .55) * .45) * 2.2);
float a = body * v * lerp(.62, .95, H); float3 c = INK * (1. + n * 2.) + VC * H * (.10 + .20 * n) * smoothstep(-.2, 1., side);
float reach = lerp(.02, .86, H * H * (3. - 2. * H)) * S.x; float along = p.x, across = p.y - (S.y - 5.) - sin(p.x * .021 + Seed * 9.) * .8; float STEP = 13., THICK = 1.05; {STITCH}
float on = step(p.x, reach) * smoothstep(4., 14., p.x) * smoothstep(0., .08, H); c = lerp(c, VC * light, th * on); a = max(a, th * on);
float nx = (p.x - reach) / 30.; float w = 1.9 * saturate(1. - nx) * saturate(nx * 14. + .3); float ne = saturate((w - abs(across)) / aa + .5) * step(0., nx) * step(nx, 1.) * smoothstep(.02, .2, H); float eye = saturate(1. - length(float2((nx - .10) * 30. / 2.4, across / .55)));
c = lerp(c, lerp(float3(.62, .58, .50), .06, eye), ne); a = max(a, ne); return float4(c, a);""", Seed=0, Both=0)

# Liquid in a tapered glass. Fill and Trail go from 0 to 1.
build("M_UI_Bar", f"""float cy = S.y * .5; float y = p.y - cy; float half_ = cy - 2.6; float tip = S.x - 3. - abs(y) * Taper; float left = Both > .5 ? 3. + abs(y) * Taper : 3.;
float d = min(half_ - abs(y), min((tip - p.x) * .72, (p.x - left) * (Both > .5 ? .72 : 1.))); float in_ = saturate(d / aa + .5); float rim = saturate((d + 2.4) / aa + .5) * (1. - in_);
float x = (p.x - left) / max(tip - left, 1.); float wave = (sin(y * .55 + T * 3.1) + sin(y * .31 - T * 2.3)) * 1.1 / S.x; float n = {noise('float2(p.x / 300. - T * .035, p.y / 70. + T * .021)')}.r, m = {noise('float2(p.x / 120. + T * .05, p.y / 44.)')}.g;
float full = saturate((Fill + wave * step(.001, Fill) * step(Fill, .999) - x) * S.x / aa * .7 + .5) * step(.0005, Fill); float old = saturate((Trail - x) * S.x / aa * .7 + .5); float3 col = Color.rgb;
float3 c = INK * 1.6; c = lerp(c, float3(.72, .42, .09) * (.6 + .6 * m), old * step(Fill, Trail)); float v = y / max(half_, .1);
float3 liq = col * (.42 + 1.05 * n * (.55 + .8 * m)) * (1. - .55 * saturate(v)) + col * .9 * pow(saturate(1. - abs(v + .52) * 2.6), 2.) + (col + .10) * exp(-max(Fill - x, 0.) * S.x / 7.) * .85 * step(Fill, .999);
liq *= 1. + Alarm * (.35 + .65 * sin(T * 7.)); c = lerp(c, liq, full); c += .05 * pow(saturate(1. - abs(v + .72) * 5.), 2.);
float mk = 0.; if (Mark1 > .001) mk = max(mk, saturate(1.4 - abs((x - Mark1) * S.x))); if (Mark2 > .001) mk = max(mk, saturate(1.4 - abs((x - Mark2) * S.x))); c = lerp(c, float3(.85, .68, .38), mk * .85);
float3 gold = VC * (.45 + .9 * saturate(-v * .6 + .4)) * (.8 + .5 * {noise('p / 90.')}.r); return float4(lerp(gold, c, in_), max(rim * .95, in_ * .96) * VA);""", Fill=1, Trail=1, Color=(.5, .03, .02, 1), Alarm=0, Taper=1.1, Both=0, Mark1=0, Mark2=0)

# Round medallion: picture, seam around it, shade of the recharge, flash when ready.
build("M_UI_Slot", f"""float2 q = UV * 2. - 1.; float r = length(q), R = S.x * .5; float ang = atan2(q.x, -q.y) / 6.2832; ang = frac(ang + 1.); float n = {noise('UV * .45 + float2(T * .012, -T * .009) + Frame * .13')}.r;
float disc = saturate((.86 - r) * R / aa + .5); float3 col = Color.rgb; float3 c = INK * (1.3 + n) + col * (.05 + .30 * n * n) * smoothstep(.1, .95, r) * lerp(.25, 1., Usable) + col * .10 * saturate(q.y) * Usable;
float2 iu = q / Zoom * .5 + .5; float2 cell = (float2(fmod(Frame + .1, 9.), 0.)); cell = float2(floor(cell.x), floor((Frame + .1) / 9.)); float pic = Pic.Sample(PicSampler, (cell + clamp(iu, .01, .99)) * .109375).a * step(max(abs(q.x), abs(q.y)), Zoom);
float sh = Pic.Sample(PicSampler, (cell + clamp(iu - float2(0., .035), .01, .99)) * .109375).a * step(max(abs(q.x), abs(q.y)), Zoom); c *= 1. - .6 * sh; float3 bone = lerp(float3(.70, .62, .47), float3(.92, .86, .72), saturate(-q.y * .8 + .4)); c = lerp(c, lerp(float3(.13, .12, .13), lerp(bone, col * .8 + .25, .22), Usable), pic);
float cool = step(ang, Cool) * step(.001, Cool); c *= lerp(1., .20, cool); float hand = saturate(1.6 - abs(ang - Cool) * 6.2832 * r * R) * step(.001, Cool) * step(.05, r); c += float3(1., .75, .38) * hand * .8; c += (col + .35) * Flash * (.25 + .9 * pic) * (1. - r * .4);
float along = ang * 6.2832 * .925 * R, across = (r - .925) * R; float STEP = 6.2832 * .925 * R / max(1., round(6.2832 * .925 * R / 11.)), THICK = max(.95, R * .032); {STITCH}
float ring = saturate((.99 - r) * R / aa + .5) * (1. - disc); float3 k = INK * 1.2; k = lerp(k, 0, hole); k = lerp(k, lerp(float3(.26, .22, .17), VC, Usable) * light + col * Flash, th); float done = Level > -.5 ? step(ang, Level) : 1.; k = lerp(k * .28, k, done);
return float4(lerp(k, c, disc), max(disc * .97, ring * .96) * VA);""", "T_UI_Icons", Frame=0, Cool=0, Flash=0, Usable=1, Zoom=.60, Level=-1, Color=(1, .6, .2, 1))

# Stroke of ink with torn ends, behind titles and short messages. The opacity of the tint unrolls it.
build("M_UI_Brush", f"""float n = {noise('float2(p.x / 760., p.y / 150.)')}.r, m = {noise('p / float2(310., 46.) + .21')}.g; float v = 1. - abs(UV.y * 2. - 1.), h = min(UV.x, 1. - UV.x);
float a = smoothstep(.06, .62, v + (m - .5) * .55) * smoothstep(0., .30, h + (n - .5) * .16 - (1. - VA) * .30); return float4(VC * (.6 + .8 * n), a * saturate(VA * 1.6) * Fill);""", Fill=.86)

# Seam between two parts of a page: it opens from the middle.
build("M_UI_Seam", f"""float x = abs(UV.x * 2. - 1.); float along = p.x, across = p.y - S.y * .5 - sin(p.x * .017) * .7; float STEP = 15., THICK = 1.05; {STITCH} float on = smoothstep(1., .72, x) * saturate((VA * 1.15 - x) * 8.); if (Left > .5) on = smoothstep(1., .55, UV.x) * saturate((VA * 1.1 - UV.x) * 8.);
float3 c = lerp(0, VC * light, th); return float4(c, max(th, max(hole * .7, shade * .35)) * on);""", Left=0)

# Whole screen: wound and weakness.
build("M_UI_Wound", f"""float2 q = UV * 2. - 1.; float n = {noise('UV * float2(1.1, .62) + float2(0, T * .006)')}.r, m = {noise('UV * float2(2.6, 1.46)')}.g; float e = pow(dot(q * q, q * q), .5) * .74 + (n - .45) * .42; float vein = pow(saturate(1. - abs(m - .47) * 9.), 2.) * smoothstep(.35, 1.1, e);
float a = saturate(smoothstep(.62, 1.35, e) * 1.2 + vein * .5) * Hurt + (smoothstep(.72, 1.4, e) * .85 + vein * .35) * Low; return float4(lerp(float3(.055, .0, .0), float3(.42, .015, .01), saturate(vein + n * .5) * saturate(Hurt + Low * .5)), saturate(a) * VA);""", Hurt=0, Low=0)

# Backdrop of the menus: darkness from one side, slow smoke, a few loose threads.
build("M_UI_Shade", f"""float n = {noise('UV * float2(.9, .5) + float2(T * .006, T * .002)')}.r, m = {noise('UV * float2(1.7, .95) - float2(T * .009, T * .004)')}.g; float s = n * .6 + m * .4;
float side = smoothstep(Reach + .30, Reach - .22, UV.x + (s - .45) * .30); float full = Full * (.80 + .3 * s); float2 q = UV * 2. - 1.; float vig = smoothstep(.55, 1.7, dot(q, q) * (.75 + s * .3)) * .75; float right = Right > 0. ? smoothstep(1. - Right - .24, 1. - Right + .16, UV.x + (s - .45) * .26) * .90 : 0.;
float a = 1. - (1. - side * .93) * (1. - full) * (1. - vig) * (1. - right); float3 c = INK * (.7 + 1.3 * s); float thr = 0.;
for (int i = 0; i < 3; i++) {{ float y = .16 + i * .37 + sin(UV.x * (2.1 + i * .7) + T * (.05 + i * .021) + i * 2.2) * (.10 + .03 * i) + sin(UV.x * 5.3 - T * .07 + i) * .012; float d = abs(UV.y - y) * S.y; thr += saturate((.9 - d) / aa + .4) * (.35 + .65 * frac(UV.x * S.x / 26.)) * smoothstep(0., .15, UV.x) * smoothstep(1., .8, UV.x); }}
c = lerp(c, VC * .8, saturate(thr) * .16 * saturate(a * 1.3)); return float4(c, saturate(a + thr * .05) * VA);""", Reach=.34, Full=0, Right=0)

# Mark on the locked enemy.
build("M_UI_Lock", """float2 q = UV * 2. - 1.; float r = length(q), R = S.x * .5; float a1 = atan2(q.y, q.x) + T * .9; float seg = abs(frac(a1 / 6.2832 * 3.) - .5); float ring = saturate((1.15 - abs(r - .80) * R) / aa + .3) * smoothstep(.40, .33, seg);
float d = (abs(q.x) + abs(q.y)) * R; float dia = saturate((4.6 - d) / aa + .5), core = saturate((2.6 - d) / aa + .5); float glow = exp(-r * 5.) * .35; return float4(lerp(VC * .25, lerp(VC, 1, .5), core) * step(.01, dia) + VC * (ring + glow), max(max(dia, ring), glow) * VA);""")
unreal.log("@@ interface shaders done")
