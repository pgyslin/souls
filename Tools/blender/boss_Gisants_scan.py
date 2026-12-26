"""Cuts the two effigies and the chest of the Grantham tomb (threedscans.com) into pieces for boss_Gisants.py.
Usage: python -I Tools/blender/boss_Gisants_scan.py. Writes ArtSource/Scans/gisant_*.npz: metres, Z towards the head, front -Y."""
import sys, site, os; sys.path.append(site.getusersitepackages())  # With -I, only this folder is added back, for numpy.
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
K = .405  # One unit of the scan in metres, so that the king is as tall as the mannequin.
d = np.fromfile(ROOT + "/Saved/tmp/web/dl_grantham/thegranthamtomb.stl", dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)["v"].astype(float)
V, F = np.unique(np.round(d.reshape(-1, 3), 5), axis=0, return_inverse=True); F = F.reshape(-1, 3); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
def cut(name, lo, hi, turn, keep=None):
    """Triangles inside a box of the scan, moved by turn."""
    k = ((V >= lo) & (V <= hi)).all(1)
    f = F[k[F].all(1)]
    if keep is not None: f = f[keep(V[f].mean(1))]
    u = np.zeros(len(V), bool); u[f] = True; m = np.cumsum(u) - 1; v = turn(V[u]); np.savez_compressed(f"{ROOT}/ArtSource/Scans/gisant_{name}.npz", V=v.astype(np.float32), F=m[f].astype(np.int32)); print("@@", name, len(f), "box", np.round(v.min(0), 3), np.round(v.max(0), 3))
def stand(zc, yc): return lambda p: np.stack([(p[:, 2] - zc) * K, (p[:, 1] - yc) * K, 1.80 - (p[:, 0] - .32) * K], 1)
cut("roi", (.25, -1, 1.75), (4.85, 1.06, 3.5), stand(2.45, .75))
cut("reine", (.25, -1, .02), (5.45, 1.06, 1.85), stand(.93, .75))
cut("tombe", (-9, .95, -9), (9, 9, 9), lambda p: np.stack([(p[:, 2] - 1.925) * K, (p[:, 0] - 2.745) * K, (3.5 - p[:, 1]) * K], 1))
