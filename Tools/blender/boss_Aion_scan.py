"""Reads the scan of the lion headed god (threedscans.com) and writes ArtSource/Scans/aion.npz: metres, Z up, front -Y.
Usage: boss_Aion_scan.py [--views] [--turn a b c]. The file is data only: it is parsed here, never executed."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *
a = sys.argv[sys.argv.index("--") + 1:]; src = ROOT + "/Saved/tmp/web/dl_aion/Aion Louvre.stl"; b = open(src, "rb").read(); n = int(np.frombuffer(b[80:84], "<u4")[0]); print("@@ faces", n, "size ok", len(b) == 84 + 50 * n)
r = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); P = r["v"].reshape(-1, 3).astype(float); assert np.isfinite(P).all()
sz = np.ptp(P, 0).max(); print("@@ size", np.ptp(P, 0)); P = P / sz
_, i, inv = np.unique(np.round(P, 6), axis=0, return_index=True, return_inverse=True); V, F = P[i], inv.reshape(-1, 3); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; print("@@ verts", len(V), "box", V.min(0).round(2), V.max(0).round(2))
V = np.stack([-V[:, 0], V[:, 2], V[:, 1]], 1); V -= [(V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2, V[:, 2].min()]
np.savez_compressed(ROOT + "/ArtSource/Scans/aion.npz", V=V.astype(np.float32), F=F.astype(np.int32)); print("@@ aion", len(F), "box", V.min(0).round(3), V.max(0).round(3))
if "--views" in a:
    clear(); me = bpy.data.meshes.new("aion"); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new("aion", me); bpy.context.collection.objects.link(o); m = bpy.data.materials.new("Bone_x"); me.materials.append(m); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); ca.data.foreach_set("color", np.tile([0, 1, 1, 1.], len(me.loops)))
    D = ROOT + "/Saved/agents/Aion/work/"; preview([o], D + "scan_all.png", size=(1800, 1000), views=((0, 0), (90, 0), (180, 0), (270, 0)), center=(0, 0, .5), span=1.08); preview([o], D + "scan_head.png", size=(1800, 640), views=((0, 0), (60, 0), (120, 10), (-45, 30)), center=(0, 0, .92), span=.24)
# The head alone: 2.15 times larger than on the statue scaled to the body, x and y on the neck, z = 0 at the top.
K = 2.15; k = (V[F][..., 2] > .8585).all(1); F = F[k]; u, i = np.unique(F, return_inverse=True); V, F = V[u], i.reshape(-1, 3); lab = np.arange(len(V))
for _ in range(400):
    m = lab[F].min(1); old = lab.copy(); [np.minimum.at(lab, F[:, c], m) for c in range(3)]; lab = lab[lab]
    if (lab == old).all(): break
F = F[lab[F[:, 0]] == lab[V[:, 2].argmax()]]; u, i = np.unique(F, return_inverse=True); V, F = V[u], i.reshape(-1, 3); print("@@ head faces", len(F), "box", V.min(0).round(4), V.max(0).round(4))
me = bpy.data.meshes.new("h"); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new("h", me); bpy.context.collection.objects.link(o); m = o.modifiers.new("d", "DECIMATE"); m.ratio = 62000 / len(F); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.calc_loop_triangles()
v = np.array([q.co for q in me.vertices]); f = np.array([q.vertices[:] for q in me.loop_triangles]); neck = v[v[:, 2] < .866]; c = np.array([(v[:, 0].min() + v[:, 0].max()) / 2, neck[:, 1].mean(), v[:, 2].max()]); v = (v - c) * K; print("@@ centre", c, "head", len(f), v.min(0).round(3), v.max(0).round(3))
tr = BVHTree.FromPolygons([Vector(q) for q in v], f.tolist())
for x, z in ((-.025, .9695), (.031, .9688), (0, .945), (0, .915), (.0, .93)): h = tr.ray_cast(Vector(((x - c[0]) * K, -2, (z - c[2]) * K)), Vector((0, 1, 0))); print("@@ hit", x, z, h[0], h[1])
np.savez_compressed(ROOT + "/ArtSource/Scans/aion_head.npz", V=v.astype(np.float32), F=f.astype(np.int32))
clear(); me = bpy.data.meshes.new("h"); me.from_pydata(v.tolist(), [], f.tolist()); o = bpy.data.objects.new("h", me); bpy.context.collection.objects.link(o); me.materials.append(bpy.data.materials.new("Bone_x")); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); ca.data.foreach_set("color", np.tile([0, 1, 1, 1.], len(me.loops)))
preview([o], ROOT + "/Saved/Agents/Aion/work/head_cut.png", size=(1600, 600), views=((0, 0), (45, 0), (90, 0), (0, -50)), center=(0, 0, -.15), span=.4)
