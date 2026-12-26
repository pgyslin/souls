"""Cuts the head of a scanned statue into a mask or a helm: straightens it, removes the neck, gives each triangle a material index.
Usage: statues.py <mars|athena> [--grid]. Reads Saved/tmp/hd_<name>.npz, writes ArtSource/Scans/<name>.npz and Saved/statue_<name>.jpg."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import *
def turn(V, axis, deg): return V @ np.array(Matrix.Rotation(math.radians(deg), 3, axis)).T
def cmi(y, *q): y = np.asarray(y) * 100; return np.interp(y, q[0::2], q[1::2]) / 100  # Broken line in centimetres.
def ell(x, z, cx, cz, a, b, tilt=0.): t = math.radians(tilt); u, w = (x - cx) * math.cos(t) + (z - cz) * math.sin(t), (z - cz) * math.cos(t) - (x - cx) * math.sin(t); return (u / a) ** 2 + (w / b) ** 2
def mars(V):
    """0 helmet, 1 face, beard and hair, 2 lion's brow, ear discs and crest, 3 eyes. Returns the straightened points, the final ones and the fields that part them (negative inside)."""
    P = turn(V - A(-.14, .03, .82), "Y", 5); Q = turn(P, "Z", -4.5)
    rim = lambda y: cmi(y, -12, 3.1, -10, 3.0, -8, 2.6, -6, 1.7, -4, .8, -2, .2, 0, -.2, 2, .1, 3, .8)
    def low(p): x, y, z = p.T; return z - np.where(y < .036, rim(y), cmi(y, 3.6, 1.2, 5, -1, 6, -4.5, 8, -6.0, 10, -7.4, 13, -7.6))
    def band(p):
        x, y, z = p.T; up = np.where(x > 0, cmi(y, -12, 10.4, -9, 10.0, -7.7, 9.0, -1.6, 4.0, 6, -2.0), cmi(y, -12, 10.4, -10, 10.2, -9.1, 9.3, -1.4, 3.6, 6, -1.9)); disc = np.hypot(y - np.where(x > 0, .008, .0152), z - np.where(x > 0, .0250, .0220)) - np.where(x > 0, .0285, .0270); return np.minimum(np.maximum(np.maximum(z - up, rim(y) - z), y - .02), disc)
    def crest(p): x, y, z = p.T; q = .9925 * x + .1219 * y; return np.maximum(np.abs(q - (.008 + (y - .045) * .22)) - .027 - .012 * (z > .135), cmi(z, -5, 12.7, -3, 12.4, 0, 12.1, 3, 11.7, 6, 10.9, 9.5, 9.0, 11.8, 7.0, 14, 4.2, 15, 3.8) - y + (z < -.045))
    def eyes(p): x, y, z = p.T; e = np.minimum(ell(x, z, -.0215, -.0085, .0170, .0058, -9), ell(x, z, .0530, -.0085, .0170, .0058, 9)); return np.where(y < -.045, (np.sqrt(e) - 1) * .0058, .1)
    keep = lambda p: cmi(p[:, 1], -12, -14, -4, -12.6, -3, -10.8, 0, -7, 3, -6, 6, -7.4, 10, -9.6, 14, -10) - p[:, 2]
    return P, Q, keep, [(low, 1), (band, 2), (crest, 2), (eyes, 3)], eyes
def athena(V):
    """0 face, 1 hair. Everything of the raised helmet goes: a hood takes its place."""
    P = turn(V - A(0, 0, .9), "Z", 33.)
    top = lambda y: cmi(y, -13, 9, -9.5, 8.2, -8, 6.6, -5, 4.8, -2, 3.0, 0, 1.4, 3, -1.6, 5, -5, 8, -8, 11, -9, 16, -14)
    neck = lambda y: cmi(y, -13, -15, -5, -14, -1, -9.2, 1.5, -10.2, 3, -12.5, 6, -15, 9, -18, 16, -18)
    line = lambda p: np.where(p[:, 1] < -.045, cmi(np.abs(p[:, 0] + .004), 0, 7.3, 3, 6.9, 5, 6.1, 6.5, 4.6, 7.5, 2.6, 8, -2, 9, -9) - p[:, 2], .1); hair = lambda p: np.minimum(cmi(p[:, 2], -18, -4, -9, -1.5, -6, -2.5, -2, -5.0, 2, -7.0, 5, -8.6, 7, -9.8, 9, -13) - p[:, 1], line(p))
    keep = lambda p: np.maximum(p[:, 2] - top(p[:, 1]), neck(p[:, 1]) - p[:, 2]); return P, P, keep, [(hair, 1)], None
def snap(P, F, f, lim=.0035):
    """Moves the nearest vertices onto the zero line of a field, so that triangles do not cross it."""
    d = f(P); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); a, b = e.T; k = (d[a] * d[b] < 0) & (np.abs(d[a]) <= np.abs(d[b])); a, b = a[k], b[k]; t = d[a] / (d[a] - d[b]); g = P[a] + (P[b] - P[a]) * t[:, None]; l = np.linalg.norm(g - P[a], axis=1); o = np.argsort(-l); o = o[l[o] < lim]; R = P.copy(); R[a[o]] = g[o]; return R
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; name = a[0]; d = np.load(f"{ROOT}/Saved/tmp/hd_{name}.npz"); F = d["F"]; clear(); P0, Q, keep, fields, eyes = globals()[name](d["V"].astype(float)); F = F[(keep(P0)[F] < .01).any(1)]; P = P0
    for f in [keep] + [f for f, _ in fields]: P = snap(P, F, f)
    k = keep(P[F].mean(1)) < 0; F = F[k]
    # Only the largest piece stays.
    lb = np.arange(len(P))
    while True:
        m = lb[F].min(1); q = lb.copy(); [np.minimum.at(q, F[:, i], m) for i in range(3)]; q = q[q]
        if (q == lb).all(): break
        lb = q
    b = lb[F[:, 0]]; k = b == np.bincount(b).argmax(); F = F[k]; c = P[F].mean(1); M = np.zeros(len(F), int)
    for f, m in fields: M[f(c) < 0] = m
    T = np.linalg.lstsq(np.c_[P0, np.ones(len(P0))], Q, rcond=None)[0]; n = np.zeros_like(P); w = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); [np.add.at(n, F[:, i], w) for i in range(3)]; P = P if eyes is None else P - unit(n) * (.0065 * smooth(-.0002, -.0022, eyes(P)))[:, None]; Q = np.c_[P, np.ones(len(P))] @ T  # The eyes become holes.
    u, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); V = Q[u]; np.savez_compressed(f"{SCANS}{name}.npz", V=V.astype(np.float32), F=F.astype(np.int32), M=M.astype(np.int8)); print("@@", name, len(F), "triangles, materials", np.bincount(M), "box", V.min(0).round(3), V.max(0).round(3))
    ob = mesh_ob(V, F.tolist(), "h"); me = ob.data; [me.materials.append(bpy.data.materials.new("K_" + m)) for m in ("Metal2", "Metal", "Trim", "Black")]; me.polygons.foreach_set("material_index", M.astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); ca.data.foreach_set("color", np.tile(np.array([.2, 1, 0, 0], np.float32), len(F) * 3)); o = (V.max(0) + V.min(0)) / 2
    views = ((0, 0, (0, 0, 0), .13),) if "--eyes" in a else ((0, 0, tuple(o), .32), (90, 0, tuple(o), .32), (-90, 0, tuple(o), .32), (180, 0, tuple(o), .32), (35, 5, tuple(o), .32)); look([ob], f"{ROOT}/Saved/statue_{name}.jpg", views, size=(1200, 1200) if "--eyes" in a else (640, 760), samples=8, colors=dict(Metal2=(.12, .13, .16, 0, .5), Metal=(.55, .55, .55, 0, .5), Trim=(.7, .4, .12, 0, .5)))
