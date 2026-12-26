"""Prepares one scan of threedscans.com for the characters: metres, Z up, front towards -Y, fewer triangles.
Usage: scans.py <name> <file> <triangles>. Writes ArtSource/Scans/<name>.npz."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
name, src, tris = sys.argv[sys.argv.index("--") + 1:][:3]; tris = int(tris)
TURN = dict(goethe=lambda p: np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1) * .001, grotesque=lambda p: np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1) * .001, horned=lambda p: np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1) * .001, saxilby=lambda p: np.stack([p[:, 2], p[:, 0], p[:, 1]], 1) * .1)
clear()
if src.lower().endswith("blend"):  # Heads of the CC0 base meshes of blender.org, kept around the middle of the eyes.
    parts, eye = dict(visage=(["GEO-head_sculpting_realistic", "GEO-head_sculpting_realistic.sclera.R", "GEO-head_sculpting_realistic.sclera.L"], (1.786, -.029, .766)), facets=(["Head - Planar"], (1.8895, -.029, .087)))[name]; VV, FF, o_ = [], [], 0
    with bpy.data.libraries.load(src, link=False) as (_, b): b.objects = parts
    for o in b.objects:
        bpy.context.collection.objects.link(o)
        for m in o.modifiers: m.levels = getattr(m, "total_levels", 0)
        m = o.modifiers.new("s", "SUBSURF" if name == "visage" else "DECIMATE")
        if name == "visage": m.levels = 1
        else: m.ratio = tris / 647000
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.calc_loop_triangles(); M = np.array(o.matrix_world); v = np.array([q.co for q in me.vertices]) @ M[:3, :3].T + M[:3, 3] - eye; f = np.array([q.vertices[:] for q in me.loop_triangles]); VV.append(v); FF.append(f + o_); o_ += len(v)
    V, F = np.concatenate(VV), np.concatenate(FF); np.savez_compressed(f"{ROOT}/ArtSource/Scans/{name}.npz", V=V.astype(np.float32), F=F.astype(np.int32)); print("@@", name, len(F), "box", np.round(V.min(0), 3), np.round(V.max(0), 3)); sys.exit()
if src.lower().endswith("stl"): bpy.ops.wm.stl_import(filepath=src)
else: bpy.ops.wm.obj_import(filepath=src, up_axis="Z", forward_axis="Y")
o = bpy.context.selected_objects[0]; o.matrix_world.identity(); n = len(o.data.polygons)
m = o.modifiers.new("d", "DECIMATE"); m.ratio = tris / n; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.calc_loop_triangles()
V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); F = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", F); F = F.reshape(-1, 3)
if name in TURN: V = TURN[name](V)
lo, hi = V.min(0), V.max(0); os.makedirs(ROOT + "/ArtSource/Scans", exist_ok=True); np.savez_compressed(f"{ROOT}/ArtSource/Scans/{name}.npz", V=V.astype(np.float32), F=F); print("@@", name, n, "to", len(F), "box", np.round(lo, 3), np.round(hi, 3))
