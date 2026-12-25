"""Dead trees and dense patches of grass and fern (from the Poly Haven tufts). Usage: flora.py [--view]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from envkit import *
EXPO = f"{ROOT}/ArtSource/Export/"; meta = {}
clear(); obs = []
for i, (H, r, l, s) in enumerate(((8.5, .34, .15, 1.), (6.2, .30, -.35, 1.2), (11., .46, .08, .85), (4.2, .24, .5, 1.1)), 1):
    e = Env(40 + i); tree(e, H, r, l, s); ob = e.build(f"SM_DeadTree{i}", 60); export_static(ob, f"{EXPO}SM_DeadTree{i}.fbx"); meta[ob.name] = dict(folder="/Game/Meshes/Nature", nanite=True, collision="complex"); print("@@", ob.name, tuple(round(x, 1) for x in ob.dimensions), ob["tris"], flush=True); obs.append(ob)
if "--view" in sys.argv:
    for i, o in enumerate(obs): o.location.x = i * 8
    preview(obs, f"{ROOT}/Saved/flora_trees.png", (1200, 520), ((-32, 8),), (12, 0, 4.5), 24, dict(Bark=(.12, .1, .085, 0, .9)))
g, m = tufts("GrassMedium1", 6, .12)
for i in range(1, 4): meta[f"SM_GrassPatch{i}"] = patch(f"SM_GrassPatch{i}", g, m, 60, 1.9, 2.0, 3.6, i)
g, m = tufts("Fern2", 4, 1)
for i in range(1, 3): meta[f"SM_FernPatch{i}"] = patch(f"SM_FernPatch{i}", g, m, 16, 1.3, 1.1, 2.0, 10 + i)
json.dump(meta, open(f"{EXPO}flora.json", "w"), indent=1)
