"""Cuts the height map of the Val Cousu into 8x8 tiles and exports them as SM_Ground_<i>_<j>."""
import bpy, numpy as np, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); D = np.load(f"{R}/ArtSource/World/terrain.npz"); H, st, half = D["H"].astype(float), float(D["step"]), float(D["half"]); N = H.shape[0]; T = 8; q = (N - 1) // T
g0, g1 = np.gradient(H, st); nrm = np.stack([-g0, g1, np.ones_like(H)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True); meta = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
for i in range(T):
    for j in range(T):
        a, b = slice(i * q, (i + 1) * q + 1), slice(j * q, (j + 1) * q + 1); h = H[a, b]; n0, n1 = h.shape; X, Y = np.meshgrid(np.arange(n0) * st - q * st / 2, np.arange(n1) * st - q * st / 2, indexing="ij")
        V = np.stack([X, -Y, h], -1).reshape(-1, 3); I = np.arange(n0 * n1).reshape(n0, n1); F = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4)
        # Split each quad along its flatter diagonal.
        z = h.ravel(); d = np.abs(z[F[:, 0]] - z[F[:, 2]]) < np.abs(z[F[:, 1]] - z[F[:, 3]]); tri = np.where(d[:, None], F[:, [0, 1, 2, 0, 2, 3]], F[:, [0, 1, 3, 1, 2, 3]]).reshape(-1, 3)
        me = bpy.data.meshes.new("g"); me.from_pydata(V.tolist(), [], tri.tolist()); L = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", L)
        me.uv_layers.new(name="UV").data.foreach_set("uv", (V[L, :2] / 4).ravel()); C = np.stack([D["path"][a, b], D["rock"][a, b], D["ash"][a, b], np.ones_like(h)], -1).reshape(-1, 4)
        me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color", C[L].ravel()); me.materials.append(bpy.data.materials.get("Terrain") or bpy.data.materials.new("Terrain")); me.shade_smooth(); me.normals_split_custom_set_from_vertices(nrm[a, b].reshape(-1, 3).tolist())
        n = f"SM_Ground_{i}_{j}"; ob = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(ob); rig.export_static(ob, f"{R}/ArtSource/Export/{n}.fbx"); bpy.data.objects.remove(ob); meta[n] = dict(folder="/Game/Meshes/Ground", nanite=True, collision="complex")
json.dump(meta, open(f"{R}/ArtSource/Export/ground.json", "w")); print("@@ tiles", len(meta), "tile size", q * st, "first normal", nrm[5, 5], "tri up", np.cross(V[tri[0][1]] - V[tri[0][0]], V[tri[0][2]] - V[tri[0][0]])[2] > 0)
