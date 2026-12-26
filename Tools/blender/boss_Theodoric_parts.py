"""Reads the scanned statue as height fields around the axis of each limb, so that every part can be laid again on the axes of the Manny skeleton (boss_Theodoric.py).
Writes ArtSource/Scans/theodoric_parts.npz and pictures of the fields in Saved/Agents/Theodoric/work."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wardrobe import *
clear(); WORK = ROOT + "/Saved/Agents/Theodoric/work/"
V, F = scan("theodoric"); TR = BVHTree.FromPolygons([Vector(v) for v in V], F.tolist()); print("@@ tree")
def probe(O, D, lim, gap=.012):
    """Distance of the last way out of the bronze along each ray, before `lim`; nan when the limit is passed inside it. Gaps thinner than `gap` belong to the same piece."""
    sh = O.shape[:-1]; O, D = O.reshape(-1, 3), D.reshape(-1, 3); lim = np.broadcast_to(lim, sh).ravel(); R = np.full(len(O), np.nan)
    for i in range(len(O)):
        o, d = Vector(O[i]), Vector(D[i]); t, w, last = 0., 1, None
        for _ in range(24):
            h = TR.ray_cast(o + d * t, d, lim[i] - t if lim[i] > t else 1e-6)
            if h[0] is None: break
            t = t + h[3] + 2e-5; s = h[1].dot(d)
            if last is not None and w <= 0 and s < 0 and t - last > gap: break
            w += 1 if s < 0 else -1
            if w <= 0: last = t
        if last is not None: R[i] = last
    return R.reshape(sh)
def first(O, D, lim): return np.array([[(lambda h: h[3] if h[0] is not None else np.nan)(TR.ray_cast(Vector(o), Vector(d), lim)) for o, d in zip(x, y)] for x, y in zip(O, D)])
def tube(z, C, yaw, lim, n=360, m=200, sq=None):
    """Horizontal rays around a line of centres given at heights z."""
    zz = np.linspace(z[0], z[-1], m); C = np.asarray(C, float); c = np.stack([np.interp(zz, z[::int(np.sign(z[-1] - z[0]))], C[::int(np.sign(z[-1] - z[0])), k]) for k in (0, 1)] + [zz], 1); y = np.interp(zz, z[::int(np.sign(z[-1] - z[0]))], np.asarray(yaw, float)[::int(np.sign(z[-1] - z[0]))]) * DEG
    th = np.linspace(-PI, PI, n + 1)[:-1]; a = th[:, None] + y[None]; D = np.stack([np.sin(a), -np.cos(a), 0 * a], -1); return probe(np.broadcast_to(c[None], D.shape), D, lim(th[:, None], zz[None]))
def picture(name, R):
    """Relief of a field, seen flat."""
    X = np.where(np.isnan(R), 0, R); g0, g1 = np.gradient(X); q = np.clip(.5 + (g1 * 1.3 - g0) * 160, 0, 1); q = np.where(np.isnan(R), 0, q).T[::-1]; I = np.stack([np.where(q == 0, .6, q), q, q, q * 0 + 1], -1); o = bpy.data.images.new("t", I.shape[1], I.shape[0]); o.pixels.foreach_set(I.astype(np.float32).ravel()); o.filepath_raw = WORK + f"f_{name}.png"; o.file_format = "PNG"; o.save()
P = {}
ell = lambda a, f, b: lambda th, z: 1 / np.sqrt((np.sin(th) / a(z)) ** 2 + (np.cos(th) / np.where(np.cos(th) > 0, f(z), b(z))) ** 2); I = lambda x, y: lambda z: np.interp(z, x, y)
# Trunk, from the hem of the fauld to the neck.
zs = [.965, 1.02, 1.14, 1.26, 1.32, 1.44, 1.52, 1.62]; P["trunk"] = tube(zs, [(.07, .02), (.065, .03), (.07, .02), (.04, .03), (.035, .02), (.012, .055), (.02, .06), (.02, .055)], [0, 0, 0, 0, 0, -6, -13, -13], ell(I([.96, 1.14, 1.22, 1.34, 1.5, 1.56], [.215, .185, .165, .185, .165, .12]), I([.96, 1.1, 1.2, 1.34, 1.45, 1.6], [.19, .165, .15, .175, .165, .11]), I([.96, 1.1, 1.3, 1.6], [.19, .165, .16, .12])), 840, 480)
# Mail skirt, down to its dagged hem.
P["skirt"] = tube([.80, .965], [(.065, .02), (.07, .02)], [0, 0], lambda th, z: .20 + 0 * th + 0 * z, 420, 90)
# Left arm from the point of the shoulder to the wrist.
za = [1.47, 1.38, 1.32, 1.26, 1.2, 1.14, 1.08]; ca = [(.235, .038), (.275, .045), (.31, .05), (.335, .05), (.345, .03), (.345, .01), (.338, -.02)]; P["arm"] = tube(za, ca, [0] * 7, lambda th, z: np.interp(z, [1.08, 1.17, 1.22, 1.30, 1.47], [.055, .062, .085, .10, .12]) + 0 * th, 480, 380)
# Left leg, thigh to ankle.
P["leg"] = tube([.80, .655, .52, .34, .262], [(.118, 0), (.097, -.005), (.07, .01), (.035, .003), (.03, .002)], [0] * 5, lambda th, z: np.interp(z, [.26, .34, .52, .56, .62, .80], [.075, .06, .075, .085, .09, .11]) + 0 * th, 420, 380)
# Shoulder cap: rays from the joint, the pole along the finial.
c0 = A(.205, .035, 1.475); pole = unit(A(.62, .02, .78)); X = unit(F_ - pole * (F_ @ pole)); Y = np.cross(pole, X); a = np.linspace(-PI, PI, 541)[:-1, None]; p = np.linspace(.02, 115 * DEG, 300)[None]; D = (np.sin(p) * np.cos(a))[..., None] * X + (np.sin(p) * np.sin(a))[..., None] * Y + np.cos(p)[..., None] * pole; P["cap"] = .145 - first(c0 + D * .145, -D, .11); P["capframe"] = np.stack([c0, pole, X, Y])
# Helm around its own leaning axis, then the face from the middle of the head.
top, mid = A(.043, -.048, 1.905), A(-.008, -.050, 1.72); ax = unit(top - mid); fr = unit(A(.03, -1, 0)); fr = unit(fr - ax * (fr @ ax)); sd = np.cross(ax, fr) * 1.; sd = sd * np.sign(sd[0]); t = np.linspace(-.115, .196, 380); a = np.linspace(-PI, PI, 541)[:-1, None]; D = np.cos(a)[..., None] * fr + np.sin(a)[..., None] * sd; D = np.broadcast_to(D, (540, 380, 3)); P["helm"] = probe(mid + ax * t[None, :, None] + 0 * D, D, .165 + 0 * a + 0 * t[None]); P["helmframe"] = np.stack([mid, ax, fr, sd])
a = np.linspace(-85 * DEG, 85 * DEG, 260)[:, None]; e = np.linspace(-75 * DEG, 40 * DEG, 240)[None]; c1 = mid - ax * .075; D = np.cos(e)[..., None] * (np.cos(a)[..., None] * fr + np.sin(a)[..., None] * sd) + np.sin(e)[..., None] * ax
P["face"] = first(np.broadcast_to(c1, D.shape), D, .13); P["facec"] = c1
# Shield: rays along its normal, from the front.
n = unit(A(.67, -.74, 0)); u = unit(A(.74, .67, 0)); m = A(.32, -.19, 0); g, z = np.linspace(-.20, .20, 300), np.linspace(.24, 1.04, 500); O = m + u * g[:, None, None] + UP * z[None, :, None] + n * .10; P["shield"] = .10 - first(O, np.broadcast_to(-n, O.shape), .16)
for k_, R in P.items():
    if R.ndim == 2 and min(R.shape) > 4: picture(k_, R); print("@@", k_, R.shape, f"empty {np.isnan(R).mean():.2f}", np.round(np.nanpercentile(R, [2, 50, 98]), 3))
np.savez_compressed(f"{SCANS}theodoric_parts.npz", **P)
