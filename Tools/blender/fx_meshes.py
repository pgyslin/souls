"""Meshes for effects: u runs along the shape, v across it (1 is the bright edge)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
def mesh(name, G, closed=False):
    G = np.asarray(G, float); nu, nv = G.shape[:2]; V = G[..., :3].reshape(-1, 3); me = bpy.data.meshes.new(name); i = np.arange(nu * nv).reshape(nu, nv)
    F = np.stack([i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()], 1); me.from_pydata(V.tolist(), [], F.tolist()); ul = me.uv_layers.new(name="UV"); uv = np.stack(np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij"), -1).reshape(-1, 2) if G.shape[2] == 3 else G[..., 3:].reshape(-1, 2)
    for l in me.loops: ul.data[l.index].uv = uv[l.vertex_index]
    me.materials.append(bpy.data.materials.new("FX")); me.shade_smooth(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); export_static(ob, f"{ROOT}/ArtSource/Export/{name}.fbx")
clear(); a = np.linspace(0, 2 * PI, 97)
ring = lambda r0, r1, n=6, z=0.: [[(math.cos(x) * r, math.sin(x) * r, z) for r in np.linspace(r0, r1, n)] for x in a]
mesh("SM_Ring", ring(.62, 1.)); mesh("SM_Disc", ring(.0, 1., 12))
mesh("SM_Arc", [[(math.cos(x) * r, math.sin(x) * r, 0) for r in np.linspace(.50 + .45 * abs(2 * i / 48 - 1) ** 2, 1., 6)] for i, x in enumerate(np.linspace(-1.35, 1.35, 49))])
mesh("SM_Barrier", [[(math.cos(x), math.sin(x), z) for z in np.linspace(0, 1, 5)] for x in a])
b = np.linspace(0, 2 * PI, 17); mesh("SM_Bolt", [[(x, math.cos(q) * r, math.sin(q) * r, v, 1) for x, r, v in ((-1.6, .0, 0), (-.9, .13, .3), (-.2, .32, .7), (.2, .36, 1), (.42, .24, 1), (.5, 0, 1))] for q in b])
mesh("SM_Shard", [[(x, math.cos(q) * r, math.sin(q) * r, .5, 1) for x, r in ((-1, 0), (.3, .8), (1, 0))] for q in np.linspace(0, 2 * PI, 5)])
json.dump({f"SM_{n}": dict(folder="/Game/FX", nanite=False, collision="none") for n in "Ring Disc Arc Barrier Bolt Shard".split()}, open(f"{ROOT}/ArtSource/Export/fx.json", "w"), indent=1); print("@@ fx ok")
