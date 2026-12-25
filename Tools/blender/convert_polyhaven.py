"""Splits each Poly Haven glTF into separate static meshes, one FBX per variant, with a shared material slot.
Usage: convert_polyhaven.py [model ...]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
import glob
J = f"{ROOT}/ArtSource/Export/nature.json"; meta = json.load(open(J)) if os.path.exists(J) else {}; want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for g in sorted(glob.glob(f"{ROOT}/ArtSource/PolyHaven/Models/*/*.gltf")):
    n = os.path.splitext(os.path.basename(g))[0]
    if want and n not in want: continue
    clear(); bpy.ops.import_scene.gltf(filepath=g)
    obs = [o for o in bpy.data.objects if o.type == "MESH"]
    short = "".join(w.capitalize() for w in n.split("_") if not w.isdigit()) + "".join(w for w in n.split("_") if w.isdigit())[-1:]
    for i, o in enumerate(sorted(obs, key=lambda o: o.name)[:6]):
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        co = np.array([v.co for v in o.data.vertices]); c = (co.min(0) + co.max(0)) / 2; c[2] = co.min(0)[2]
        for v in o.data.vertices: v.co -= Vector(c)
        o.data.materials.clear(); m = bpy.data.materials.get("PH_" + n) or bpy.data.materials.new("PH_" + n); o.data.materials.append(m)
        name = f"SM_{short}" + (f"_{i + 1}" if len(obs) > 1 else ""); o.name = name; s = co.max(0) - co.min(0)
        plant = any(k in n for k in ("grass", "fern", "shrub", "branches", "flower"))
        export_static(o, f"{ROOT}/ArtSource/Export/{name}.fbx"); meta[name] = dict(folder="/Game/Meshes/Nature", nanite=True, collision="none" if plant else "complex", src=n)
        print("@@", name, s.round(2), "tris", sum(len(p.vertices) - 2 for p in o.data.polygons))
json.dump(meta, open(J, "w"), indent=1)
