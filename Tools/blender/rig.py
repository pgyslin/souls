"""Mannequin loading, geometry helpers built on parameter grids, and skeletal export."""
import bpy, os, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PI = math.pi
def smooth(a, b, x): t = np.clip((x - a) / (b - a + 1e-9), 0, 1); return t * t * (3 - 2 * t)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

class CubicSpline:
    """Natural cubic spline through points, with the first derivative on request."""
    def __init__(self, t, P):
        t, P = np.asarray(t, float), np.asarray(P, float); n = len(t); h = np.diff(t); A = np.eye(n); B = np.zeros_like(P)
        for i in range(1, n - 1): A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; B[i] = 6 * ((P[i + 1] - P[i]) / h[i] - (P[i] - P[i - 1]) / h[i - 1])
        self.t, self.P, self.M, self.h = t, P, np.linalg.solve(A, B), h
    def __call__(self, x, d=0):
        x = np.asarray(x, float); i = np.clip(np.searchsorted(self.t, x, side="right") - 1, 0, len(self.t) - 2); h = self.h[i][..., None]; a = (self.t[i + 1] - x)[..., None]; b = (x - self.t[i])[..., None]; P, M = self.P, self.M
        if d: return (-3 * M[i] * a * a + 3 * M[i + 1] * b * b) / (6 * h) - (P[i] / h - M[i] * h / 6) + (P[i + 1] / h - M[i + 1] * h / 6)
        return (M[i] * a ** 3 + M[i + 1] * b ** 3) / (6 * h) + (P[i] / h - M[i] * h / 6) * a + (P[i + 1] / h - M[i + 1] * h / 6) * b

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

class Body:
    """The mannequin in bind pose: joints, a smoothed skin and its weights."""
    def __init__(self, voxel=.0065, quinn=False):
        bpy.ops.import_scene.fbx(filepath=f"{ROOT}/ArtSource/Reference/SKM_{'Quinn' if quinn else 'Manny'}.fbx", automatic_bone_orientation=False)
        self.arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); src = next(o for o in bpy.data.objects if o.type == "MESH")
        self.arm.animation_data_clear()
        m = self.arm.matrix_world
        self.j = {b.name: np.array(m @ b.head_local) for b in self.arm.data.bones}
        self.names = [b.name for b in self.arm.data.bones]
        mw = src.matrix_world; n = len(src.data.vertices)
        co = np.empty(n * 3); src.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        M = np.array(mw); self.co = co @ M[:3, :3].T + M[:3, 3]
        used = [g.name for g in src.vertex_groups]; self.gn = used + [b for b in self.names if b not in used]
        self.w = np.zeros((n, len(self.gn)))
        for v in src.data.vertices:
            for g in v.groups: self.w[v.index, g.group] = g.weight
        self.w /= np.maximum(self.w.sum(1, keepdims=True), 1e-6)
        self.kd = KDTree(n)
        for i, c in enumerate(self.co): self.kd.insert(c, i)
        self.kd.balance()
        # Smoothed skin used as cloth and as the support of every plate.
        me = bpy.data.meshes.new("skin"); me.from_pydata(self.co.tolist(), [], [p.vertices[:] for p in src.data.polygons]); ob = bpy.data.objects.new("skin", me); bpy.context.collection.objects.link(ob)
        r = ob.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel
        s = ob.modifiers.new("s", "SMOOTH"); s.iterations = 10; s.factor = .5
        d = ob.modifiers.new("d", "DECIMATE"); d.ratio = .2
        dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); m2 = bpy.data.meshes.new_from_object(e)
        v = np.empty(len(m2.vertices) * 3); m2.vertices.foreach_get("co", v); self.sv = v.reshape(-1, 3)
        self.sf = [tuple(p.vertices) for p in m2.polygons]
        self.bvh = BVHTree.FromPolygons([Vector(c) for c in self.sv], self.sf)
        for o in (ob, src): bpy.data.objects.remove(o)
    def weights(self, pts, only=None, k=6):
        out = np.zeros((len(pts), len(self.gn)))
        for i, p in enumerate(pts):
            for c, idx, d in self.kd.find_n(p, k): out[i] += self.w[idx] / (d + .004)
        if only is not None:
            only = list(only) + [f"{o[:-2]}_twist_0{i}{o[-2:]}" for o in only if o[-2:] in ("_l", "_r") for i in (1, 2)]
            out *= np.array([g in only for g in self.gn])
        s = out.sum(1, keepdims=True); bad = s[:, 0] < 1e-6
        if bad.any(): out[bad, self.gn.index((only or ["pelvis"])[0])] = 1; s = out.sum(1, keepdims=True)
        return out / s
    def radius(self, o, d, far=.4, default=.08):
        hit = self.bvh.ray_cast(Vector(o), Vector(d), far)
        return hit[3] if hit[0] is not None else default

class Model:
    """Collects grids into one mesh with UVs in metres, vertex colours (wear, occlusion, glow, sway) and weights."""
    def __init__(self, body=None, groups=None):
        self.b = body; self.gn = body.gn if body else list(groups or ["root"]); self.v, self.f, self.uv, self.c, self.w, self.m, self.mats, self.n = [], [], [], [], [], [], [], 0; self.cover, self.skins, self.boxed, self.soft = [], [], [], []
    def slot(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def raw(self, v, f, uv, mat, w, c=None):
        v = np.asarray(v, float).reshape(-1, 3); k = len(v)
        c = np.tile([0., 1., 0., 0.], (k, 1)) if c is None else np.asarray(c, float)
        self.v.append(v); self.uv.append(np.asarray(uv, float).reshape(-1, 2)); self.c.append(c); self.w.append(self.wt(w, v))
        s = self.slot(mat)
        for q in f: self.f.append(tuple(int(i) + self.n for i in q)); self.m.append(s)
        self.n += k
    def wt(self, w, v):
        if isinstance(w, str): a = np.zeros((len(v), len(self.gn))); a[:, self.gn.index(w)] = 1; return a
        if isinstance(w, dict):
            a = np.zeros((len(v), len(self.gn)))
            for g, x in w.items(): a[:, self.gn.index(g)] = np.asarray(x).reshape(-1)
            return a / np.maximum(a.sum(1, keepdims=True), 1e-6)
        if callable(w): return self.wt(w(v), v)
        if isinstance(w, (list, tuple)): return self.b.weights(v, list(w))
        if w is None: return self.b.weights(v)
        return np.asarray(w)
    def grid(self, G, mat, w, thick=.004, closed=False, wear=1., glow=0., sway=None, uvs=1., inner=None, flip=False, wearmap=None, dark=None):
        """G[u][v] is a surface seen from outside; the plate has a thickness and worn rims."""
        G = np.asarray(G, float); nu, nv = G.shape[:2]
        du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1)
        if closed: du = np.concatenate([[(G[1] - G[-2]) / 2], du[1:-1], [(G[1] - G[-2]) / 2]])
        N = unit(np.cross(du, dv)) * (-1 if flip else 1); f0 = len(self.f)
        lu = np.concatenate([np.zeros((1, nv)), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)]).mean(1, keepdims=True).repeat(nv, 1)
        lv = np.concatenate([np.zeros((nu, 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1)
        uv = np.stack([lu, lv], -1).reshape(-1, 2) * uvs + (self.n * .137 % 1)
        eu = np.minimum(lu, lu[-1:] - lu) if not closed else np.full_like(lu, 9.); ev = np.minimum(lv, lv[:, -1:] - lv)
        edge = np.minimum(eu, ev); lap = np.zeros((nu, nv))
        if nu > 2 and nv > 2:
            L = np.zeros_like(G); L[1:-1] += G[2:] + G[:-2] - 2 * G[1:-1]; L[:, 1:-1] += G[:, 2:] + G[:, :-2] - 2 * G[:, 1:-1]
            lap = -(L * N).sum(-1) / np.maximum(np.linalg.norm(du, axis=2) * np.linalg.norm(dv, axis=2), 1e-8) * .02
        wr = np.clip(np.exp(-edge / .004) + np.clip(lap, 0, 1) * .8, 0, 1) * wear
        if wearmap is not None: wr = np.clip(wr + wearmap, 0, 1)
        occ = 1 - np.clip(-lap, 0, 1) * .7
        if dark is not None: occ = occ * (1 - dark)
        sw = np.zeros((nu, nv)) if sway is None else np.broadcast_to(sway, (nu, nv)); gl = np.broadcast_to(np.asarray(glow, float), (nu, nv))
        col = np.stack([wr, occ, gl, sw], -1).reshape(-1, 4)
        idx = np.arange(nu * nv).reshape(nu, nv); a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
        F = np.stack([a, b, c, d], 1) if not flip else np.stack([a, d, c, b], 1)
        W = self.wt(w, G.reshape(-1, 3))
        self.raw(G, F, uv, mat, W, col)
        if thick and sway is not None and np.max(sway) > .5: self.soft.append((f0, len(self.f)))
        if thick and sway is None: self.cover.append((f0, len(self.f)))
        if thick:
            I = G - N * thick; ci = col.copy(); ci[:, 1] *= .35; ci[:, 0] = 0
            self.raw(I, F[:, ::-1], uv, inner or mat, W, ci)
            loops = [(np.s_[:, 0], 1), (np.s_[:, -1], -1)] + ([] if closed else [(np.s_[0], -1), (np.s_[-1], 1)])
            for s, o in loops:
                p, q = G[s], I[s]; k = len(p); R = np.concatenate([p, q]); lw = W.reshape(nu, nv, -1)[s]; l = lu[s] if s in (loops[0][0], loops[1][0]) else lv[s]
                e = np.arange(k - 1); Q = np.stack([e, e + k, e + k + 1, e + 1], 1)
                if (o < 0) != flip: Q = Q[:, ::-1]
                cr = np.concatenate([col.reshape(nu, nv, 4)[s]] * 2); cr[:, 0] = wear
                self.raw(R, Q, np.concatenate([np.stack([l, np.zeros(k)], 1), np.stack([l, np.full(k, thick)], 1)]), mat, np.concatenate([lw, lw]), cr)
    def ellipsoid(self, c, r, mat, w, n=16, frame=None, v0=0., v1=1., **k):
        u = np.linspace(0, 2 * PI, n + 1); v = np.linspace(v0 * PI, v1 * PI, max(4, int(n * .6 * (v1 - v0)) + 2)); U, V = np.meshgrid(u, v, indexing="ij")
        P = np.stack([np.cos(U) * np.sin(V), np.sin(U) * np.sin(V), np.cos(V)], -1) * np.asarray(r)
        if frame is not None: P = P @ np.asarray(frame)
        k.setdefault("thick", 0); self.grid(P + np.asarray(c), mat, w, closed=True, flip=True, **k)
    def cull(self):
        """Drops the skin hidden behind rigid plates, which also stops it from showing through them."""
        V = np.concatenate(self.v); cov = [f for a, b in self.cover for f in self.f[a:b]]
        if not cov: return
        so = [f for a, b in self.soft for f in self.f[a:b]]; sb = BVHTree.FromPolygons([Vector(p) for p in V], so) if so else None
        bvh = BVHTree.FromPolygons([Vector(p) for p in V], cov); keep = np.ones(len(self.f), bool)
        for a, b in self.skins:
            F = self.f[a:b]; ids = np.unique([i for f in F for i in f]); N = np.zeros_like(V)
            for f in F:
                n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
                for i in f: N[i] += n
            hid = np.zeros(len(V), bool)
            for i in ids:  # Cloth that sticks out of a plate is pushed back under it.
                n = unit(N[i]); h = bvh.ray_cast(Vector(V[i]), Vector(-n), .035)
                if h[0] is not None: V[i] -= n * (h[3] + .006)
            for i in ids:
                n = Vector(unit(N[i])); hid[i] = bvh.ray_cast(Vector(V[i]), n, .055)[0] is not None or bvh.ray_cast(Vector(V[i]), -n, .03)[0] is not None or bool(sb and .5 < V[i][2] < .98 and abs(V[i][0]) < .33 and sb.ray_cast(Vector(V[i]), n, .17)[0] is not None)
            for _ in range(2):
                h2 = hid.copy()
                for f in F:
                    if not all(hid[i] for i in f):
                        for i in f: h2[i] = False
                hid = h2
            for q, f in enumerate(F):
                if all(hid[i] for i in f): keep[a + q] = False
        k = 0
        for a in self.v: a[:] = V[k:k + len(a)]; k += len(a)
        self.f = [f for f, k in zip(self.f, keep) if k]; self.m = [m for m, k in zip(self.m, keep) if k]
    def tube(self, pts, r, mat, w, n=8, **k):
        """Round tube along points; r may vary along it."""
        P = np.asarray(pts, float); m = len(P); T = unit(np.gradient(P, axis=0)); r = np.broadcast_to(np.asarray(r, float), (m,))
        a = unit(np.cross(T[0], [0, 0, 1] if abs(T[0][2]) < .9 else [1, 0, 0])); G = np.zeros((n + 1, m, 3)); th = np.linspace(0, 2 * PI, n + 1)
        for i in range(m):
            a = unit(a - T[i] * a.dot(T[i])); b = np.cross(T[i], a); G[:, i] = P[i] + r[i] * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b)
        k.setdefault("thick", 0); k.setdefault("wear", .3); self.grid(G, mat, w, closed=True, **k)
    def box(self, c, s, mat, w, frame=None, bevel=.12, **k):
        """Rounded box: a superellipsoid, which keeps clean highlights."""
        n = 20; u = np.linspace(0, 2 * PI, n + 1); v = np.linspace(0, PI, 13); U, V = np.meshgrid(u, v, indexing="ij"); e = max(bevel, .06)
        f = lambda x: np.sign(x) * np.abs(x) ** e
        P = np.stack([f(np.cos(U)) * f(np.sin(V)), f(np.sin(U)) * f(np.sin(V)), f(np.cos(V))], -1) * np.asarray(s) / 2
        if frame is not None: P = P @ np.asarray(frame)
        k.setdefault("thick", 0); self.grid(P + np.asarray(c), mat, w, closed=True, flip=True, **k)
    def lathe(self, prof, mat, w, n=24, origin=(0, 0, 0), frame=None, sx=1., **k):
        """prof: list of (radius, height)."""
        p = np.asarray(prof, float); th = np.linspace(0, 2 * PI, n + 1)
        G = np.stack([np.cos(th)[:, None] * p[:, 0] * sx, np.sin(th)[:, None] * p[:, 0], np.broadcast_to(p[:, 1], (n + 1, len(p)))], -1)
        if frame is not None: G = G @ np.asarray(frame)
        k.setdefault("thick", 0); self.grid(G + np.asarray(origin), mat, w, closed=True, **k)
    def arrays(self): return np.concatenate(self.v), np.concatenate(self.uv), np.concatenate(self.c), np.concatenate(self.w)
    def occlude(self, rays=14, far=.12, step=1):
        V, UV, C, W = self.arrays(); bvh = BVHTree.FromPolygons([Vector(p) for p in V], self.f)
        N = np.zeros_like(V); 
        for q in self.f:
            n = np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]]); 
            for i in q: N[i] += n
        N = unit(N); rng = np.random.default_rng(1); D = unit(rng.normal(size=(rays, 3)))
        for i in range(len(V)):
            hit = 0.; o = Vector(V[i] + N[i] * .002)
            for d in D:
                d = d if d.dot(N[i]) > 0 else -d; h = bvh.ray_cast(o, Vector(d), far)
                if h[0] is not None: hit += 1 - h[3] / far
            C[i, 1] *= 1 - min(1, hit / rays * 1.5) * .85
        k = 0
        for a in self.c: a[:] = C[k:k + len(a)]; k += len(a)
    def build(self, name, sharp=38):
        V, UV, C, W = self.arrays(); me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], self.f); me.validate()
        ul = me.uv_layers.new(name="UV"); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); ul.data.foreach_set("uv", UV[li].ravel())
        for a, b, k in self.boxed:  # Box projection for fused organic shapes.
            for p in me.polygons[a:b]:
                ax = int(np.argmax(np.abs(p.normal[:]))); o = [i for i in range(3) if i != ax]
                for q in p.loop_indices: ul.data[q].uv = V[me.loops[q].vertex_index][o] * k
        ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); ca.data.foreach_set("color_srgb" if False else "color", C[li].ravel())
        me.polygons.foreach_set("material_index", self.m)
        for m in self.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
        ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
        ob["tris"] = sum(len(p.vertices) - 2 for p in me.polygons); self.W = W
        return ob
    def fuse(self, build, mat, w, voxel=.05, smooth_it=4, noise=(.0, 1.), k=1., colour=None, ratio=1.):
        """Melts the parts made by build(model) into one organic surface."""
        t = Model(None, self.gn); build(t); me = bpy.data.meshes.new("f"); me.from_pydata(np.concatenate(t.v).tolist(), [], t.f); ob = bpy.data.objects.new("f", me); bpy.context.collection.objects.link(ob)
        r = ob.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel
        if smooth_it: q = ob.modifiers.new("s", "SMOOTH"); q.iterations = smooth_it; q.factor = .5
        if noise[0]:
            for i, (amp, sz, ty) in enumerate(((noise[0], noise[1], "RIDGED_MULTIFRACTAL"), (noise[0] * .35, noise[1] * .3, "FBM"))):
                tx = bpy.data.textures.new(f"n{i}", "MUSGRAVE"); tx.noise_scale = sz; tx.musgrave_type = ty; d = ob.modifiers.new(f"d{i}", "DISPLACE"); d.texture = tx; d.strength = amp; d.mid_level = .6 if i == 0 else 0
        if ratio < 1: d = ob.modifiers.new("dc", "DECIMATE"); d.ratio = ratio
        m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); V = np.array([v.co for v in m2.vertices]); F = [tuple(p.vertices) for p in m2.polygons]; bpy.data.objects.remove(ob); a = len(self.f)
        c = np.tile([0., 1., 0., 0.], (len(V), 1)); N = np.array([v.normal for v in m2.vertices])
        L = np.zeros(len(V)); n = np.zeros(len(V))
        for e in m2.edges: i, j = e.vertices; d = (V[j] - V[i]).dot(N[i]); L[i] += d; L[j] += (V[i] - V[j]).dot(N[j]); n[i] += 1; n[j] += 1
        L = -L / np.maximum(n, 1) / voxel; c[:, 0] = np.clip(L * 3, 0, 1); c[:, 1] = 1 - np.clip(-L * 5, 0, .85)
        if colour: colour(V, N, c)
        self.raw(V, F, V[:, :2], mat, w, c); self.boxed.append((a, len(self.f), k)); return V
    def skin(self, ob, arm):
        for i, g in enumerate(self.gn):
            vg = ob.vertex_groups.new(name=g); idx = np.nonzero(self.W[:, i] > .004)[0]
            for v in idx: vg.add([int(v)], float(self.W[v, i]), "REPLACE")
        ob.parent = arm; ob.matrix_parent_inverse = arm.matrix_world.inverted(); ob.modifiers.new("Armature", "ARMATURE").object = arm

def export_skeletal(ob, arm, path):
    arm.name = "root"
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, axis_forward="-Y", axis_up="Z", mesh_smooth_type="FACE", colors_type="LINEAR", use_armature_deform_only=False, primary_bone_axis="Y", secondary_bone_axis="X")
def export_static(ob, path, extra=()):
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)
    for e in extra: e.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, axis_forward="-Y", axis_up="Z", mesh_smooth_type="FACE", colors_type="LINEAR", apply_scale_options="FBX_SCALE_UNITS")

PALETTE = dict(Steel=(.42, .43, .45, 1, .33), DarkSteel=(.07, .075, .085, 1, .4), Gold=(.75, .5, .2, 1, .32), Brass=(.42, .28, .12, 1, .4), Leather=(.12, .065, .035, 0, .6), Bone=(.55, .48, .36, 0, .6), Rust=(.2, .09, .045, .5, .75), Black=(.004, .004, .005, 0, .9), Copper=(.5, .22, .12, 1, .4), Flesh=(.3, .22, .18, 0, .55), Wood=(.16, .09, .05, 0, .65), Silver=(.7, .72, .75, 1, .25), Stone=(.25, .24, .23, 0, .85))
def preview(objs, path, size=(1100, 900), views=((-28, 6), (152, 6)), center=(0, 0, .95), span=2.1, colors=None):
    """Quick EEVEE render from several angles, tiled side by side."""
    sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = size[0] // len(views), size[1]; sc.eevee.taa_render_samples = 16
    colors = colors or {}
    for m in bpy.data.materials:
        m.use_nodes = True; b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not b: continue
        c = colors.get(m.name) or PALETTE.get(m.name.split("_")[0]) or ((.2, .2, .2, 0, .8))
        if m.name.startswith("Glow"):
            g = colors.get(m.name, (1, .4, .1)); b.inputs["Emission Color"].default_value = (*g[:3], 1); b.inputs["Emission Strength"].default_value = 6; b.inputs["Base Color"].default_value = (*g[:3], 1); continue
        a = m.node_tree.nodes.get("AO") or m.node_tree.nodes.new("ShaderNodeVertexColor"); a.name = "AO"; a.layer_name = "Col"
        s = m.node_tree.nodes.new("ShaderNodeSeparateColor"); mx = m.node_tree.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MIX"; L = m.node_tree.links
        L.new(a.outputs[0], s.inputs[0]); L.new(s.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*c[:3], 1); mx.inputs[7].default_value = (*[min(1, x * 2 + .12) for x in c[:3]], 1) if c[3] > .4 else (*[x * 1.4 for x in c[:3]], 1)
        mu = m.node_tree.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1; L.new(mx.outputs[2], mu.inputs[6]); L.new(s.outputs[1], mu.inputs[7]); L.new(mu.outputs[2], b.inputs["Base Color"])
        b.inputs["Metallic"].default_value = c[3]; b.inputs["Roughness"].default_value = c[4]; m.use_backface_culling = False
    w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (.32, .36, .42, 1); bg.inputs[1].default_value = .8
    c = Vector(center)
    for a, e, col, s in (((-60), 45, (1, .85, .65), 5), (130, 30, (.5, .65, 1), 4)):
        l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); l.data.energy = s; l.data.color = col; l.rotation_euler = (math.radians(90 - e), 0, math.radians(a)); bpy.context.collection.objects.link(l)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = span
    ims = []
    for i, (yaw, pitch) in enumerate(views):
        y, p = math.radians(yaw), math.radians(pitch); d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
        cam.location = c + d * 12; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); f = f"{path}.{i}.png"; sc.render.filepath = f; bpy.ops.render.render(write_still=True); ims.append(f)
    A = [bpy.data.images.load(f) for f in ims]; px = [np.array(a.pixels[:]).reshape(a.size[1], a.size[0], 4) for a in A]; T = np.concatenate(px, 1)
    o = bpy.data.images.new("t", T.shape[1], T.shape[0]); o.pixels.foreach_set(T.ravel().astype(np.float32)); o.filepath_raw = path; o.file_format = "PNG"; o.save()
    for f in ims: os.remove(f)

def make_armature(bones):
    """bones: name -> (parent, head, tail)."""
    a = bpy.data.armatures.new("root"); ob = bpy.data.objects.new("root", a); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode="EDIT")
    for n, (p, h, t) in bones.items():
        b = a.edit_bones.new(n); b.head, b.tail = Vector(h), Vector(t)
        if p: b.parent = a.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT"); return ob
def bone_weights(bones, names, V, power=5, only=None):
    """Smooth weights by distance to the bone segments."""
    V = np.asarray(V); W = np.zeros((len(V), len(names)))
    for n, (p, h, t) in bones.items():
        if only and n not in only: continue
        h, t = np.array(h, float), np.array(t, float); d = t - h; u = np.clip(((V - h) @ d) / max(d.dot(d), 1e-9), 0, 1); r = np.linalg.norm(V - h - u[:, None] * d, axis=1); W[:, names.index(n)] = 1 / (r + .02) ** power
    W[W < W.max(1, keepdims=True) * .03] = 0; return W / W.sum(1, keepdims=True)
