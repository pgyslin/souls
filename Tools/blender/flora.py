"""Dead trees and dense patches of grass and fern (from the Poly Haven tufts). Usage: flora.py [--view]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from envkit import *
EXPO = f"{ROOT}/ArtSource/Export/"; meta = {}
def tree(e, H, r0, lean, spread, depth=4):
    def limb(p, d, L, r, k):
        n = 11 if k == 0 else 8; P = [np.array(p, float)]; d = unit(np.array(d, float)); bends = e.r.normal(size=3) * (.10 if k == 0 else .22)
        for i in range(n - 1): d = unit(d + bends * .45 + e.r.normal(size=3) * (.07 if k == 0 else .15) + np.array([0, 0, .05 if k < 2 else -.03])); P.append(P[-1] + d * L / (n - 1))
        P = np.array(P); t = np.linspace(0, 1, n); R = r * (1 - t * (.84 if k < depth else .93)); 
        if k == 0: R = R * (1 + 1.3 * np.exp(-t * 14))
        fine = np.linspace(0, 1, n * 3); Pf = np.stack([np.interp(fine, t, P[:, a]) for a in range(3)], 1); Pf[1:-1] = (Pf[:-2] + Pf[1:-1] * 2 + Pf[2:]) / 4; Rf = np.interp(fine, t, R) * (1 + e.r.normal(size=len(fine)) * (.07 if k < 2 else .02))
        e.tube(Pf, Rf, "Bark", 14 if k == 0 else 9 if k < 3 else 5, wear=.15, cap=True, uvk=.6)
        if k >= depth: return
        m = e.r.integers(4, 7) if k == 0 else e.r.integers(3, 5)
        for j in range(m):
            u = e.r.uniform(.38 if k == 0 else .25, .97); q = np.array([np.interp(u, t, P[:, a]) for a in range(3)]); a = j * 2.4 + e.r.uniform(0, 1.2); s = np.array([np.cos(a), np.sin(a), e.r.uniform(.1, .8)]); dd = unit(d * .45 + s * spread); limb(q, dd, L * e.r.uniform(.38, .62) * (1.15 - .4 * u), np.interp(u, t, R) * .62, k + 1)
    limb((0, 0, -.5), (lean, 0, 1), H, r0, 0)
    for j in range(6): a = j * 1.05 + e.r.uniform(0, .4); d = np.array([np.cos(a), np.sin(a), 0]); L = e.r.uniform(1., 2.1) * r0 * 4; s = np.linspace(0, 1, 9); e.tube(np.outer(s, d * L) + np.stack([0 * s, .15 * np.sin(s * 5 + j), .28 - .75 * s ** 1.4], 1), r0 * .55 * (1 - s * .85), "Bark", 8, wear=.2, cap=True, uvk=.6)
clear(); obs = []
for i, (H, r, l, s) in enumerate(((8.5, .34, .15, 1.), (6.2, .30, -.35, 1.2), (11., .46, .08, .85), (4.2, .24, .5, 1.1)), 1):
    e = Env(40 + i); tree(e, H, r, l, s); ob = e.build(f"SM_DeadTree{i}", 60); export_static(ob, f"{EXPO}SM_DeadTree{i}.fbx"); meta[ob.name] = dict(folder="/Game/Meshes/Nature", nanite=True, collision="complex"); print("@@", ob.name, tuple(round(x, 1) for x in ob.dimensions), ob["tris"], flush=True); obs.append(ob)
if "--view" in sys.argv:
    for i, o in enumerate(obs): o.location.x = i * 8
    preview(obs, f"{ROOT}/Saved/flora_trees.png", (1200, 520), ((-32, 8),), (12, 0, 4.5), 24, dict(Bark=(.12, .1, .085, 0, .9)))
# --- Patches: many tufts merged into one mesh so that few instances cover the ground ---
def tufts(kind, variants, ratio):
    out = []
    for i in range(1, variants + 1):
        bpy.ops.object.select_all(action="DESELECT"); bpy.ops.import_scene.fbx(filepath=f"{EXPO}SM_{kind}_{i}.fbx"); o = bpy.context.selected_objects[0]; bpy.context.view_layer.objects.active = o
        if ratio < 1: m = o.modifiers.new("d", "DECIMATE"); m.ratio = ratio; bpy.ops.object.modifier_apply(modifier="d")
        me = o.data; V = np.array([v.co for v in me.vertices]); F = np.array([p.vertices[:3] for p in me.polygons if len(p.vertices) == 3]); lp = np.array([p.loop_indices[:3] for p in me.polygons if len(p.vertices) == 3]); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); out.append((V, F, uv.reshape(-1, 2)[lp.ravel()])); mat = me.materials[0].name.split(".")[0]; bpy.data.objects.remove(o)
    return out, mat
def patch(name, src, mat, n, R, smin, smax, seed):
    r = np.random.default_rng(seed); VV, FF, UU, k = [], [], [], 0
    for _ in range(n):
        V, F, U = src[r.integers(len(src))]; a = r.uniform(0, 2 * PI); q = R * r.random() ** .6; b = r.uniform(0, 2 * PI); s = r.uniform(smin, smax) * (1.1 - .45 * q / R); c, d = np.cos(a), np.sin(a); VV.append(V @ np.array([[c, d, 0], [-d, c, 0], [0, 0, 1]]) * s * [1, 1, r.uniform(1., 1.6)] + [q * np.cos(b), q * np.sin(b), -.03]); FF.append(F + k); UU.append(U); k += len(V)
    V, F, U = map(np.concatenate, (VV, FF, UU)); me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.uv_layers.new(name="UV").data.foreach_set("uv", U.ravel()); C = np.ones((len(U), 4)); C[:, 2] = 0; me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color", C.ravel()); me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat)); me.shade_smooth()
    me.normals_split_custom_set_from_vertices(unit(np.array([v.normal for v in me.vertices]) * .4 + [0, 0, 1]).tolist()); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); export_static(o, f"{EXPO}{name}.fbx"); meta[name] = dict(folder="/Game/Meshes/Nature", nanite=True, collision="none"); print("@@", name, len(F), V.max(0).round(2), flush=True)
g, m = tufts("GrassMedium1", 6, .12)
for i in range(1, 4): patch(f"SM_GrassPatch{i}", g, m, 60, 1.9, 2.0, 3.6, i)
g, m = tufts("Fern2", 4, 1)
for i in range(1, 3): patch(f"SM_FernPatch{i}", g, m, 16, 1.3, 1.1, 2.0, 10 + i)
json.dump(meta, open(f"{EXPO}flora.json", "w"), indent=1)
