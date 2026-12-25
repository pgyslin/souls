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
sq = np.linspace(-.5, .5, 2)
mesh("SM_Quad", [[(0, y, z, y + .5, z + .5) for z in sq] for y in sq])   # Faces X, one metre wide.
# Crescent of a cut: pointed ends, thin outside, slightly dished so that it catches the eye from any side.
arc = np.linspace(-1.75, 1.75, 65); mesh("SM_Crescent", [[(math.cos(x) * r, math.sin(x) * r, .10 * (1 - q) * math.cos(x)) for q, r in [(q, 1 - (1 - q) * .46 * math.cos(x * .897) ** .8) for q in np.linspace(0, 1, 9)]] for x in arc])
mesh("SM_Pillar", [[(math.cos(x) * (1 + .12 * z * z), math.sin(x) * (1 + .12 * z * z), z, 1.0 * i / 48, 1 - z) for z in np.linspace(0, 1, 9)] for i, x in enumerate(np.linspace(0, 2 * PI, 49))])
mesh("SM_Cone", [[(z, math.cos(x) * (.04 + z * .5), math.sin(x) * (.04 + z * .5), 1.0 * i / 48, 1 - z) for z in np.linspace(0, 1, 9)] for i, x in enumerate(np.linspace(0, 2 * PI, 49))])
mesh("SM_Dome", [[(math.cos(x) * math.cos(e), math.sin(x) * math.cos(e), math.sin(e), 1.0 * i / 64, 1 - e / (PI / 2)) for e in np.linspace(0, PI / 2, 17)] for i, x in enumerate(np.linspace(0, 2 * PI, 65))])
mesh("SM_Ball", [[(math.cos(x) * math.cos(e), math.sin(x) * math.cos(e), math.sin(e), 1.0 * i / 48, e / PI + .5) for e in np.linspace(-PI / 2, PI / 2, 25)] for i, x in enumerate(np.linspace(0, 2 * PI, 49))])
# Ribbon that climbs twice around an axis: whirlwinds and rising prayers.
mesh("SM_Helix", [[(math.cos(t * 4 * PI) * r, math.sin(t * 4 * PI) * r, t + (q - .5) * .20 * math.sin(PI * t) ** .6, t, q) for q in np.linspace(0, 1, 5) for r in [.55 + .45 * t]] for t in np.linspace(0, 1, 121)])
def spike(w):
    rng = np.random.default_rng(11)
    for x, y, h, r, tx, ty in ((0, 0, 1.0, .20, .16, .04), (.17, .12, .62, .13, .30, .16), (-.13, .15, .52, .12, -.05, .22), (.05, -.18, .70, .13, .18, -.26), (-.18, -.06, .38, .11, -.22, -.08)):
        z = np.array([-.3, 0, .25, .55, .8, 1]); k = np.array([1.1, 1, .82, .52, .26, .01]); a = np.linspace(0, 2 * PI, 7); j = 1 + rng.normal(size=(7, 6)) * .10; j[-1] = j[0]
        w.grid(np.array([[(x + tx * v * h + math.cos(q) * r * c * j[i, n], y + ty * v * h + math.sin(q) * r * c * j[i, n], v * h) for n, (v, c) in enumerate(zip(z, k))] for i, q in enumerate(a)]), "Rock", "root")
def arrow(w): w.tube([(-.42, 0, 0), (.40, 0, 0)], .0055, "Wood", "root", n=8); w.tube([(.38, 0, 0), (.42, 0, 0), (.52, 0, 0)], [.006, .017, .001], "Steel", "root", n=6, wear=.9); [w.grid(np.array([[(x, math.cos(a) * r, math.sin(a) * r) for r in (.004, d)] for x, d in ((-.42, .030), (-.38, .036), (-.28, .006))]), "Bone", "root") for a in (0, 2.09, 4.19)]
for name, parts in (("SM_Spike", spike), ("SM_Arrow", arrow)):
    w = Model(None, ["root"]); parts(w); w.occlude(8, .05); export_static(w.build(name, 34), f"{ROOT}/ArtSource/Export/{name}.fbx")
json.dump({f"SM_{n}": dict(folder="/Game/FX", nanite=False, collision="none") for n in "Ring Disc Arc Barrier Bolt Shard Quad Crescent Pillar Cone Dome Ball Helix Spike Arrow".split()}, open(f"{ROOT}/ArtSource/Export/fx.json", "w"), indent=1); print("@@ fx ok")
