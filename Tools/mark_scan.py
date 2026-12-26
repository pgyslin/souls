"""Marks the raised brows and moustache of the grotesque helm, to gild them. Adds M (material index per triangle) to ArtSource/Scans/grotesque.npz."""
import numpy as np
from scipy.ndimage import gaussian_filter as gf, minimum_filter, map_coordinates
P = "ArtSource/Scans/grotesque.npz"; d = np.load(P); V, F = d["V"].astype(float), d["F"]; lo, hi = V.min(0), V.max(0); front = V[:, 1] < (lo[1] + hi[1]) / 2; W, H = 510, 610
px = lambda Q: np.stack([(hi[2] - Q[:, 2]) * 2000, (Q[:, 0] - lo[0]) * 2000]); q = px(V[front]).astype(int); D = np.full((H, W), 9.); np.minimum.at(D, (q[0].clip(0, H - 1), q[1].clip(0, W - 1)), V[front, 1]); D = minimum_filter(D, 5); g = (D < 8).astype(float); D = np.where(g > 0, D, 0)
S = gf(D, 1.2) / np.maximum(gf(g, 1.2), 1e-6); B = gf(S * g, 11) / np.maximum(gf(g, 11), 1e-6); R = gf(np.where(g > 0, (B - S) * 1000, 0), .8)
c = V[F].mean(1); x, z = (c[:, 0] - lo[0]) * 1000, (hi[2] - c[:, 2]) * 1000; r = map_coordinates(R, px(c), order=1); box = lambda a, b, t, u: (x > a) & (x < b) & (z > t) & (z < u)
brow = box(50, 214, 112, 143); lip = box(60, 197, 192, 236) & ~box(107, 153, 190, 212); M = ((c[:, 1] < (lo[1] + hi[1]) / 2) & (r > .85) & (brow | lip)).astype(np.int8); np.savez_compressed(P, V=d["V"], F=F, M=M); print("gilded", M.sum(), "of", len(M))
