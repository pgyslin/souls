"""Material graph helper shared by ue_materials.py and ue_fx_materials.py."""
import unreal
L = unreal.EditorAssetLibrary; T = unreal.AssetToolsHelpers.get_asset_tools(); M = unreal.MaterialEditingLibrary
E = lambda n: getattr(unreal, "MaterialExpression" + n); P = unreal.MaterialProperty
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
    def code(s, hlsl, kind=3, outs=None, **inputs):
        """Shader code with named inputs. kind is the number of floats returned, outs names further outputs and their size."""
        ty = unreal.CustomMaterialOutputType; e = s.n("Custom", code=hlsl, output_type={1: ty.CMOT_FLOAT1, 2: ty.CMOT_FLOAT2, 3: ty.CMOT_FLOAT3, 4: ty.CMOT_FLOAT4}[kind]); pins = []
        for k in inputs: c = unreal.CustomInput(); c.set_editor_property("input_name", k); pins.append(c)
        e.set_editor_property("inputs", pins)
        if outs:
            q = []
            for k, v in outs.items(): o = unreal.CustomOutput(); o.set_editor_property("output_name", k); o.set_editor_property("output_type", {1: ty.CMOT_FLOAT1, 2: ty.CMOT_FLOAT2, 3: ty.CMOT_FLOAT3, 4: ty.CMOT_FLOAT4}[v]); q.append(o)
            e.set_editor_property("additional_outputs", q)
        for k, v in inputs.items(): s.link(s.v(v), e, k)
        return e
    def obj(s, tex, kind="ARM", folder="/Game/Textures"):
        """Texture handed whole to shader code."""
        ST = unreal.MaterialSamplerType; return s.n("TextureObject", texture=L.load_asset(f"{folder}/{tex}"), sampler_type={"D": ST.SAMPLERTYPE_COLOR, "N": ST.SAMPLERTYPE_NORMAL, "ARM": ST.SAMPLERTYPE_MASKS, "LIN": ST.SAMPLERTYPE_LINEAR_COLOR}[kind])
    def shared(s, name): return s.n("CollectionParameter", collection=L.load_asset("/Game/Materials/MPC_World"), parameter_name=name)
    def out(s, a, prop): 
        a, o = a if isinstance(a, tuple) else (a, "")
        if not M.connect_material_property(a, o, prop): unreal.log(f"@@ output failed {prop}")
    def done(s): M.recompile_material(s.m); L.save_loaded_asset(s.m, False); return s.m
    def worlduv(s, scale):
        w = s.n("WorldPosition"); k = s.n("ComponentMask", r=True, g=True, b=False, a=False); s.link(w, k, ""); return s.mul(k, scale)
def noise(g, scale, ch="R"): return (g.tx("Noise", "T_Noise", g.worlduv(scale), "ARM"), ch)
