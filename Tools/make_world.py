"""Designs the Val Cousu: terrain heights, paint, and the position of every object. Output: ArtSource/World/*.
Units are metres, x east, y south (as in Unreal), z up."""
import numpy as np, json, os, math, sys
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt, maximum_filter
from PIL import Image, ImageDraw
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "World"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(77); HALF = 512.; STEP = 1.6; N = int(2 * HALF / STEP) + 1; ax = np.linspace(-HALF, HALF, N); X, Y = np.meshgrid(ax, ax, indexing="ij")
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def noise(scale, seed): r = np.random.default_rng(seed); n = int(2 * HALF / scale) + 5; g = r.normal(size=(n, n)); return map_coordinates(g, [(X + HALF) / scale + 2, (Y + HALF) / scale + 2], order=3, mode="nearest")
def fbm(scale, seed, o=4, ridge=False):
    z, a, t = 0, 1., 0
    for i in range(o): n = noise(scale / 2 ** i, seed + i); z = z + a * ((1 - np.abs(n)) if ridge else n); t += a; a *= .5
    return z / t
# --- Places (x, y, ground height) ---
START = (-40, 400); CROSS = (0, 120); FORT = (-270, 60); RAV = (300, 60); NECRO = (-110, -260); MAW = (210, -300)
ZF, ZR, ZN, ZM = 16., -20., 10., -24.
paths = dict(
    start=[(-40, 418), (-30, 360), (20, 300), (35, 240), (10, 180), CROSS],
    fort=[CROSS, (-60, 105), (-120, 125), (-160, 100), (-205, 62), (-236, 60)],
    rav=[CROSS, (70, 130), (120, 175), (175, 190), (225, 170), (250, 125), (275, 90), (300, 60)],
    necro=[CROSS, (-10, 50), (-45, -20), (-30, -90), (-75, -150), (-105, -190), (-110, -232)],
    maw=[(-30, -90), (45, -105), (110, -150), (150, -210), (185, -262), MAW],
    link=[(300, 60), (300, 5), (265, -60), (190, -85), (110, -150)])
pz = dict(start=[15, 11, 6, 4, 4, 5], fort=[5, 7, 10, 13, 15.5, ZF], rav=[5, 3, -2, -9, -15, -19, ZR, ZR], necro=[5, 6, 9, 9, 9.5, ZN, ZN], maw=[9, 5, -4, -13, -21, ZM], link=[ZR, ZR, -14, -8, -4])
def curve(P, n=60):
    P = np.array(P, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]); t = np.linspace(0, d[-1], int(d[-1] / 2) + 2); Q = np.stack([np.interp(t, d, P[:, i]) for i in range(P.shape[1])], 1)
    k = 9; pad = np.concatenate([np.repeat(Q[:1], k, 0), Q, np.repeat(Q[-1:], k, 0)]); w = np.hanning(2 * k + 3)[1:-1]; w /= w.sum(); return np.stack([np.convolve(pad[:, i], w, "valid") for i in range(Q.shape[1])], 1)
curves = {k: curve([(*p, z) for p, z in zip(P, pz[k])]) for k, P in paths.items()}
# --- Heights ---
R = np.hypot(X, Y); edge = np.maximum(np.abs(X), np.abs(Y)) + 26 * fbm(190, 11, 3)
H = 7 + 6.5 * fbm(150, 1, 5) + 1.0 * fbm(26, 5, 3); H += sm(395, 500, edge) * (62 + 42 * fbm(95, 21, 5, True)) + sm(360, 420, edge) * 8
H += 22 * np.exp(-((X + 290) / 130) ** 2 - ((Y - 40) / 110) ** 2) * .6                                # The fortress stands on a rise.
H += 26 * np.exp(-((X - 95) / 75) ** 2 - ((Y - 15) / 75) ** 2) * (1 + .3 * fbm(40, 31, 3)) + 20 * np.exp(-((X + 150) / 60) ** 2 - ((Y + 80) / 70) ** 2) + 18 * np.exp(-((X + 200) / 80) ** 2 - ((Y - 280) / 70) ** 2)
def dist(curve):
    g = np.ones((N, N), bool); i = np.round((curve[:, :2] + HALF) / STEP).astype(int); g[np.clip(i[:, 0], 0, N - 1), np.clip(i[:, 1], 0, N - 1)] = False; d, (a, b) = distance_transform_edt(g, return_indices=True); z = np.zeros((N, N)); z[np.clip(i[:, 0], 0, N - 1), np.clip(i[:, 1], 0, N - 1)] = curve[:, 2]; return d * STEP, z[a, b]
# Ravine: a canyon that follows its path between steep walls.
rc = np.concatenate([curves["rav"][60:], curves["link"][:95]]); dr, zr = dist(rc); wob = 7 * fbm(45, 51, 3); wall = sm(17, 34, dr + wob); mask = sm(75, 40, dr); H = H * (1 - mask) + mask * (zr * (1 - wall) + wall * np.maximum(H, zr + 24 + 7 * fbm(35, 61, 4, True)))
# Maw: a crater.
dm = np.hypot(X - MAW[0], Y - MAW[1]); crater = sm(118, 48, dm + 9 * fbm(40, 71, 3)); H = H * (1 - crater) + crater * ZM; rim = np.exp(-((dm - 112) / 22) ** 2); H += rim * (13 + 8 * fbm(30, 81, 4, True))
def flat(c, r0, r1, z, box=None):
    global H
    d = np.hypot(X - c[0], Y - c[1]) if box is None else np.hypot(np.maximum(np.abs(X - c[0]) - box[0], 0), np.maximum(np.abs(Y - c[1]) - box[1], 0)); w = sm(r1, r0, d); H = H * (1 - w) + z * w
flat(START, 14, 40, 15); flat((-34, 372), 5, 14, 13); flat(CROSS, 16, 40, 5); flat((-292, 60), 4, 34, ZF, (58, 44)); flat((300, 60), 27, 40, ZR); flat((NECRO[0], NECRO[1] - 22), 6, 36, ZN, (56, 62)); flat(MAW, 30, 46, ZM)
# Arenas of the six buried kings, on places where the way was empty. Name, seal, centre, radius, height (None keeps the ground), heading of the entrance.
KINGS = dict(Karkinos=(8, 46, 330, 22, 3.5, -134), Theodoric=(5, -291, -93, 25, 11.1, 64), Oceanus=(9, 139, 302, 25, 3.45, 162), Gisants=(6, -26, -134, 21, 9.2, 109), Aion=(10, -152, -75, 25, 30.4, -21), Ecorche=(7, 16, -260, 25, 9.2, 90))
for n_, (_, x_, y_, r_, z_, _) in KINGS.items():
    if z_ is not None: flat((x_, y_), r_ + 1, r_ * 2, z_)
# Mirror lake: knee deep, so that everybody can wade through it. Islands carry the great tree and some ruins.
LAKE = (98, 314, 3.1); rl = np.hypot((X - LAKE[0]) / 1.25, Y - LAKE[1]) + 6 * fbm(36, 301, 3); w = sm(98, 50, rl)
bed = LAKE[2] - .46 * sm(49, 38, rl) - .10 * sm(30, 10, rl) + 1.5 * sm(47, 66, rl) + .05 * fbm(7, 311, 2); H = H * (1 - w) + w * bed
ISLES = ((104, 306, 9.5, 1.5), (76, 330, 5, .8), (128, 334, 6, 1.), (118, 282, 5.5, .8), (72, 296, 4, .6))
for a, b, r, z in ISLES: q = np.hypot(X - a, Y - b) + 1.2 * fbm(6, 321, 2); H = np.maximum(H, np.where(q < r * 1.8, LAKE[2] - .5 + (z + .5) * sm(r * 1.8, r * .45, q), -99))
P_ = np.zeros((N, N))
for k, c in curves.items(): d, z = dist(c); w = sm(17, 3.2, d); H = H * (1 - w) + w * (z + .12 * fbm(9, 91, 2)); P_ = np.maximum(P_, sm(4.6, 1.4, d + 1.4 * fbm(8, 95, 2)))
# Trails to the buried kings: narrower than the road, they follow the ground and only soften it.
TRAILS = dict(Karkinos=[(18, 301), (27, 310), (35, 319)], Theodoric=[(-224, 61), (-226, 5), (-255, -40), (-280, -70)], Gisants=[(-39, -102), (-33, -114)], Aion=[(-45, -110), (-66, -122), (-84, -116), (-92, -98), (-110, -92), (-129, -84)], Ecorche=[(23, -101), (28, -160), (22, -210), (16, -235)])
SOFT = gaussian_filter(H, 6)
for k, P in TRAILS.items():
    c = curve([(a, b, SOFT[int(round((a + HALF) / STEP)), int(round((b + HALF) / STEP))]) for a, b in P]); c[-1, 2] = KINGS[k][4] or c[-1, 2]; c[:, 2] = np.interp(np.arange(len(c)), [0, len(c) * .25, len(c) * .5, len(c) * .75, len(c) - 1], c[[0, len(c) // 4, len(c) // 2, len(c) * 3 // 4, -1], 2]); d, z = dist(c); w = sm(9, 2.2, d) * (P_ < .05); w = gaussian_filter(w, .8); H = H * (1 - w) + w * z; P_ = np.maximum(P_, .8 * sm(3.2, 1.0, d + 1.2 * fbm(8, 96, 2)))
for n_, (_, x_, y_, r_, z_, _) in KINGS.items():
    if z_ is not None: flat((x_, y_), r_ - 1, r_ + 4, z_)
H = gaussian_filter(H, .7)
g0, g1 = np.gradient(H, STEP); slope = np.hypot(g0, g1); NZ = 1 / np.sqrt(1 + slope ** 2)
rock = sm(.62, 1.05, slope + .22 * fbm(14, 101, 3)); ash = sm(165, 105, dm + 18 * fbm(30, 111, 3)) * .95; P_ = np.maximum(P_, .75 * sm(26, 12, np.hypot(X, Y - 120)))
for c, bx in (((-292, 60), (50, 36)), ((NECRO[0], NECRO[1] - 22), (50, 56))): P_ = np.maximum(P_, .6 * sm(10, 0, np.hypot(np.maximum(np.abs(X - c[0]) - bx[0], 0), np.maximum(np.abs(Y - c[1]) - bx[1], 0))) * (fbm(12, 121, 3) > -.25))
# --- Zones: how each world shows on the ground, and the seams where they were sewn together ---
box = lambda c, bx, by: np.hypot(np.maximum(np.abs(X - c[0]) - bx, 0), np.maximum(np.abs(Y - c[1]) - by, 0))
frost = sm(92, 22, box((NECRO[0], NECRO[1] - 22), 58, 64) + 16 * fbm(34, 401, 3)); corrupt = sm(195, 100, dm + 22 * fbm(40, 411, 3)); ravine = sm(62, 22, dr + 6 * fbm(28, 421, 3)) * (1 - corrupt); fort = sm(75, 15, box((-292, 60), 58, 46) + 12 * fbm(30, 431, 3))
water = np.where(rl < 70, LAKE[2] - H, -9.); shore = np.where(rl < 80, sm(1.25, .05, H - LAKE[2]), 0.)
SEAMS = [[(-13, 134), (-48, 172), (-118, 214), (-150, 208), (-246, 226), (-330, 210), (-430, 236)], [(-17, 100), (-62, 34), (-100, -8), (-168, -24), (-236, -52), (-318, -40), (-440, -76)], [(17, 100), (52, 44), (62, -34), (96, -64), (116, -118), (134, -178)], [(17, 137), (66, 196), (118, 226), (196, 246), (262, 236), (340, 262), (440, 250)]]
seams = []; SD = np.full((N, N), 99.)
for k, q in enumerate(SEAMS):
    c = curve([(*p, 0) for p in q])[:, :2]; t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); j = np.arange(len(c)); r_ = np.random.default_rng(500 + k); off = np.interp(j, j[::3], gaussian_filter(r_.normal(size=len(j[::3])), .8) * 3.4) * np.clip(j / 6, 0, 1); c = c + np.stack([-t[:, 1], t[:, 0]], 1) * off[:, None]; seams.append(c)
    f = np.concatenate([c[:-1] + (c[1:] - c[:-1]) * u for u in np.linspace(0, 1, 6)[:-1]]); g = np.ones((N, N), bool); i = np.round((f + HALF) / STEP).astype(int); g[np.clip(i[:, 0], 0, N - 1), np.clip(i[:, 1], 0, N - 1)] = False; SD = np.minimum(SD, distance_transform_edt(g) * STEP)
np.savez_compressed(f"{OUT}/terrain.npz", water=water.astype(np.float32), shore=shore.astype(np.float32), H=H.astype(np.float32), step=STEP, half=HALF, path=P_.astype(np.float32), rock=rock.astype(np.float32), ash=ash.astype(np.float32))
def h(x, y): return float(map_coordinates(H, [[(x + HALF) / STEP], [(y + HALF) / STEP]], order=1, mode="nearest")[0])
at = lambda A, x, y: map_coordinates(A, [(np.asarray(x) + HALF) / STEP, (np.asarray(y) + HALF) / STEP], order=1, mode="nearest")
# --- Objects: [mesh, x, y, z, pitch, yaw, roll, scale]; yaw 0 keeps the front towards +y here (Blender -Y) ---
S = []; keep = []; flames = []; spawns = []; anchors = []; arenas = []; props = []
WIDE = dict(Machine=4., Pylon=2.5, Coil=2.5)  # Half width of the heavy pieces: on a slope they stand on the lowest corner.
def put(m, x, y, yaw=0., z=None, s=1., pitch=0., roll=0., r=0.):
    if z is None and m in WIDE: z = min(h(x + a * WIDE[m] * s, y + b * WIDE[m] * s) for a in (-1, 0, 1) for b in (-1, 0, 1))
    S.append([m, round(x, 2), round(y, 2), round(h(x, y) if z is None else z, 2), pitch, round(yaw, 1), roll, round(s, 3)]); 
    if r: keep.append((x, y, r))
def flame(x, y, dz=1.5, c="ember", i=30, r=11, flick=True): flames.append([round(x, 2), round(y, 2), round(h(x, y) + dz, 2), c, i, r, flick])
GX_, GY_ = np.gradient(H, STEP); TILT = np.degrees(np.arctan(np.hypot(GX_, GY_)))
def rest(x, y, limit=20., reach=14.):
    """Nearest place where a thing can stand: some wishes fall on a wall of the terrain."""
    if float(at(TILT, [x], [y])[0]) < limit: return x, y
    d = np.hypot(X - x, Y - y); ok = (maximum_filter(TILT, 3) < limit) & (d < reach) & (P_ < .15)
    for a, b, c in keep: ok &= np.hypot(X - a, Y - b) > c + 2
    assert ok.any(), ("no flat ground", x, y)
    i = np.unravel_index(np.argmin(np.where(ok, d, 1e9)), d.shape); q = float(X[i]), float(Y[i]); print(f"moved {x:.0f},{y:.0f} to {q[0]:.1f},{q[1]:.1f}"); return q
def brazier(x, y): x, y = rest(x, y); put("Brazier", x, y, rng.uniform(0, 360), r=1); flame(x, y)
def lamp(x, y, yaw=0): put("Lamp", x, y, yaw, r=1); a = math.radians(yaw); flame(x + .9 * math.cos(a), y + .9 * math.sin(a), 3.1, "gold", 22, 9, False)
def foe(e, x, y, yaw=0): spawns.append([e, x, y, round(h(x, y), 2), yaw])
def anchor(i, name, x, y, yaw=0): x, y = rest(x, y, 12.); anchors.append([i, name, x, y, round(h(x, y), 2), yaw]); keep.append((x, y, 5))
def arena(b, seal, x, y, r, yaw, needs=False): arenas.append([b, seal, x, y, round(h(x, y), 2), r, yaw, needs]); keep.append((x, y, r + 1))
def line(m, a, b, L, alt=None, p=0., yaw=0., s=1.):
    """Row of pieces of length L, stretched a little so that no gap stays between them."""
    a, b = np.array(a, float), np.array(b, float); d = np.linalg.norm(b - a); n = max(1, round(d / L)); t = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for i in range(n): q = a + (b - a) * (i + .5) / n; put(alt if alt and rng.random() < p else m, *q, t + yaw, z=min(h(*(a + (b - a) * u / n)) for u in (i, i + .5, i + 1)) , s=s, r=5.5); S[-1][7] = [round(max(1., d / n / L) * s, 3), s, s]
# 1. Lande des Rescapes
anchor("Lande", "Lande des Rescapés", -34, 378, 0); put("GiantAnchor", -95, 335, 25, z=h(-95, 335) - 3, pitch=0, roll=14, r=13); put("Hull", 62, 352, 200, z=h(62, 352) - 1.2, roll=9, r=19); put("Monolith", -66, 398, 30, r=2.5); put("Monolith", -8, 425, -40, s=.8, r=2.5)
for x, y, w in ((-14, 345, 40), (4, 305, -30), (52, 268, 80)):
    if w != 80:  # The road goes through the arches.
        c = curves["start"]; i = int(np.hypot(c[:, 0] - x, c[:, 1] - y).argmin()); d = c[min(i + 3, len(c) - 1)] - c[max(i - 3, 0)]; x, y = c[i, :2]; w = math.degrees(math.atan2(-d[0], d[1])) + 180
    put("ArchRuin" if w != 80 else "TowerBroken", x + (18 if w == 80 else 0), y, w, r=6)
put("House", 58, 208, 100, r=7); put("House", -28, 196, -20, r=7); put("Crates", -20, 206, 20, r=2); [brazier(*p) for p in ((-24, 384), (-42, 384), (26, 262), (-8, 150))]; [foe("Husk", *p) for p in ((8, 312, 90), (24, 288, 90), (38, 240, 90), (28, 226, 80), (4, 176, 90))]; foe("Soldat", 22, 200, 90); foe("Drone", 50, 285, 120)
# The lake: the great sewn tree on its island, drowned ruins, and the wreck on the shore.
lx, ly = ISLES[0][:2]; put("SutureTree", lx, ly, 40, s=1., r=8); flame(lx, ly, 7, "gold", 240, 34, False); keep.append((lx, ly, 6))
for m, x, y, w, z, s, p in (("ArchRuin", 108, 342, 24, -.5, .9, 0), ("PillarBroken", 84, 288, 40, -.3, 1.2, 0), ("PillarBroken", 91, 281, 10, -.35, 1., 6), ("Pillar", 100, 276, 70, -.4, 1., 0), ("GothicStatue", 76.5, 330.5, 200, -.1, 2., 0), ("Pillar", 112, 329, 10, -.4, .9, 0), ("PillarBroken", 150, 333, 100, -.3, 1.1, 0), ("GiantGear", 80, 300, 60, -2.6, .8, 0), ("StandingStone", 128, 334, 20, -.1, 1.5, 0), ("StandingStone", 72, 296, 80, -.1, 1.2, 0)): put(m, x, y, w, z=h(x, y) + z, s=s, pitch=p, r=4)
# 2. Crossroads
anchor("Croisee", "Croisée des Mondes", 0, 128); put("Observatory", 46, 92, 150, r=9); put("GiantGear", -34, 150, 30, z=h(-34, 150) - 3, roll=12, r=8); put("Pylon", 30, 158, 20, r=4); put("Coil", -30, 92, 0, r=4); [lamp(*p) for p in ((-9, 112, 0), (12, 130, 90), (8, 106, 200))]; put("PillarBroken", 16, 116, 40, r=3); put("Tower", -58, 60, 0, r=6); foe("Husk", -52, 112, 0); foe("Soldat", -92, 118, 0); foe("Husk", 60, 128, 180); foe("Arbaletrier", -118, 108, 0)
# 3. Fortress of Vharn: gate to the east, keep to the west, arena in the court.
fx, fy = -292, 60; E_, W_, N_, S_ = fx + 56, fx - 56, fy - 42, fy + 42
line("WallStraight", (E_, S_), (E_, fy + 8), 10, "WallBroken", .25); line("WallStraight", (E_, fy - 8), (E_, N_), 10, "WallBroken", .25); line("WallStraight", (W_, S_), (E_, S_), 10, "WallBroken", .2, 0); line("WallStraight", (E_, N_), (W_, N_), 10, "WallBroken", .2, 0); line("WallStraight", (W_, N_), (W_, S_), 10, None, 0, 0)
put("Gate", E_, fy, -90, z=ZF, r=9); [put("Tower", x, y, rng.uniform(0, 360), z=ZF, r=6) for x, y in ((E_, N_), (W_, S_), (W_, N_))]; put("TowerBroken", E_, S_, 40, z=ZF, r=6); put("Keep", W_ + 7, fy, -90, z=ZF, r=16); arena("Vharn", 1, fx - 14, fy, 19, 0); put("PlazaRound", fx - 14, fy, 0, z=ZF - .02)
[put("Plaza", fx + 14 + 10 * i, fy + 10 * j, 90 * rng.integers(4), z=ZF - .03) for i in range(4) for j in (-1, 0, 1)]; [put("Pillar" if (i + k) % 3 else "PillarBroken", fx + 14 + 11 * i, fy + k * 17, 0, z=ZF, r=2) for i in range(4) for k in (-1, 1)]; [put("GothicStatue", fx + 9 + 13 * i, fy + k * 13, 90 + 90 * k, z=ZF + .1, s=1.7, r=1.5) for i in (0, 3) for k in (-1, 1)]
[brazier(fx + x, fy + y) for x, y in ((11, -15), (11, 15), (36, -9), (36, 9), (-34, -14), (-34, 14), (-14, -22), (-14, 22), (66, -7), (66, 7))]; [put("Crates", fx + x, fy + y, w, z=ZF, r=2.5) for x, y, w in ((48, 33, 20), (44, -33, 80), (20, 34, 140))]; put("House", fx + 30, fy + 31, 0, z=ZF, r=7); put("House", fx + 28, fy - 31, 180, z=ZF, r=7); put("Machine", fx - 2, fy - 35, 0, z=ZF, r=6); put("Coil", fx - 34, fy + 33, 0, z=ZF, r=4)
put("GiantAnchor", W_ - 30, fy - 20, -70, z=h(W_ - 30, fy - 20) - 4, roll=-10, r=14); anchor("Fort", "Porte de Vharn", E_ + 24, fy + 12); [foe(*p) for p in (("Soldat", E_ + 40, fy + 4, 0), ("Soldat", fx + 46, fy - 6, 0), ("Husk", fx + 42, fy + 9, 0), ("Arbaletrier", fx + 24, fy - 20, 0), ("Arbaletrier", fx + 26, fy + 21, 0), ("Brute", fx + 24, fy, 0), ("Soldat", fx + 18, fy + 10, 0))]
# 4. Ravine of the cables
py = [(120, 215), (165, 235), (228, 215), (292, 150), (345, 110), (350, 30), (330, -40), (258, 30), (244, 103)]
for i, p in enumerate(py): put("Pylon", *p, rng.uniform(0, 90), r=4)
def span(a, b, za, zb):
    d = math.hypot(b[0] - a[0], b[1] - a[1]); S.append(["CableSpan", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2, round(math.degrees(math.atan2(zb - za, d)), 1), round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 1), 0, [round(d / 40, 3), 1, 1]])
for a, b in zip(py, py[1:] + py[:1]): [span(a, b, h(*a) + k, h(*b) + k) for k in (16, 20)]
for a, b in ((0, 6), (2, 7), (3, 8), (4, 7), (5, 8), (3, 7)): span(py[a], py[b], h(*py[a]) + 18, h(*py[b]) + 18)
arena("Matriarche", 2, 300, 60, 22, 90); put("PlazaMetal", 300, 60, 0, z=ZR); anchor("Ravin", "Ravin des Câbles", 176, 196)
for x, y, w in ((205, 192, 60), (262, 128, 160), (322, 92, 200), (284, 41, -40), (312, 8, 20)): put("Machine", x + 0, y, w, s=.9, r=6)
for x, y, w in ((150, 204, 20), (234, 150, -50), (290, 18, 60), (318, 30, 120), (290, -30, 80)): put("Pipe", x, y, w, r=4)
for x, y, w in ((248, 160, 120), (326, 70, -80), (270, 60, 90)): put("PipeEnd", x, y, w, r=4); flame(x, y, 1.8, "ember", 40, 13)
[put("Coil", *p, r=4) for p in ((276, 84), (320, 44))]; [flame(*p, 9, "arc", 120, 26) for p in ((276, 84), (320, 44))]; put("GiantGear", 330, 60, 90, z=ZR - 2, r=8); put("GiantGear", 262, 78, 40, z=ZR - 1, roll=20, r=8)
[lamp(*p) for p in ((120, 168, 0), (190, 180, 90), (238, 135, 200), (276, 100, 30), (292, -8, 0))]; [foe(*p) for p in (("Husk", 108, 160, 180), ("Drone", 135, 186, 180), ("Soldat", 160, 184, 180), ("Drone", 222, 178, 150), ("Drone", 232, 160, 150), ("Brute", 250, 132, 110), ("Arbaletrier", 262, 104, 110), ("Drone", 300, -10, 90), ("Husk", 288, -32, 90), ("Soldat", 262, -62, 0))]
# 5. Necropolis of the stitched king
nx, ny = NECRO; a0 = ny + 40; a1 = ny - 84
line("Crypt", (nx - 56, a0), (nx - 56, a1), 10); line("Crypt", (nx + 56, a1), (nx + 56, a0), 10); line("Crypt", (nx - 56, a1), (nx + 56, a1), 10); line("Fence", (nx - 53, a0), (nx - 8, a0), 5.2); line("Fence", (nx + 8, a0), (nx + 53, a0), 5.2); put("ArchRuin", nx, a0, 0, r=5)
cy = ny - 45; arena("Osric", 3, nx, cy, 21, 90); put("PlazaTomb", nx, cy, 0, z=ZN - .02); put("Throne", nx, cy - 30, 0, z=ZN, r=6); anchor("Necropole", "Nécropole du Roi Cousu", nx + 6, a0 + 16)
[put("KingStatue", nx + s * 20, ny + 24 - 24 * i, -90 * s, z=ZN, r=3.5) for s in (-1, 1) for i in range(2)]; [put("Mausoleum", nx + s * 42, ny + 24 - 26 * i, -90 * s, z=ZN, r=6) for s in (-1, 1) for i in range(4)]; [put("Obelisk", nx + s * 26, cy + 18 * k, 0, z=ZN, r=2.5) for s in (-1, 1) for k in (-1, 1)]
for i in range(-4, 5):
    for j in range(8):
        x, y = nx + i * 5.2 + (2.6 if j % 2 else 0), ny + 32 - j * 5.4
        if abs(x - nx) > 5 and math.hypot(x - nx, y - cy) > 25 and all(math.hypot(x - a, y - b) > c + 1 for a, b, c in keep if c < 20): put(f"Tomb{rng.choice([1, 1, 1, 2, 3])}", x, y, rng.uniform(-8, 8), z=ZN, r=1.3)
[brazier(nx + x, ny + y) for x, y in ((-5, 36), (5, 36), (-6, 6), (6, 6), (-6, -18), (6, -18), (-9, -72), (9, -72))]; [flame(nx + s * 26, cy + 18 * k, 3, "void", 40, 14, False) for s in (-1, 1) for k in (-1, 1)]; [foe(*p) for p in (("Husk", nx - 2, ny + 24, 90), ("Husk", nx + 9, ny + 14, 90), ("Husk", nx - 11, ny + 8, 90), ("Soldat", nx + 3, ny + 2, 90), ("Brute", nx, ny - 14, 90), ("Arbaletrier", nx - 14, ny - 8, 90), ("Husk", -40, -40, 90), ("Soldat", -36, -86, 90), ("Drone", -72, -128, 90), ("Husk", -82, -160, 90))]
# 6. The maw of Ouroth
def glow(x, y, r, c, i):  # Lights high above an arena, so that fights stay readable.
    for k in range(3): a = 2.1 * k + .6; flame(x + r * math.cos(a), y + r * math.sin(a), 10, c, i, 42, False)
glow(300, 60, 15, "arc", 420); glow(nx, cy, 15, "void", 160); glow(*MAW, 18, "void", 210); glow(fx - 14, fy, 13, "gold", 160)
mx, my = MAW; arena("Ouroth", 4, mx, my, 28, 130, True); anchor("Gueule", "Gueule d'Ouroth", 180, -270)
for i in range(16): a = 2 * math.pi * i / 16; dgap = abs((math.degrees(a) - 124 + 540) % 360 - 180); dgap > 16 and put("RibArch", mx + 40 * math.cos(a), my + 40 * math.sin(a), math.degrees(a) , z=ZM - 1, s=rng.uniform(.95, 1.3), r=4)
for i in range(30): a = 2 * math.pi * (i + rng.uniform(0, .7)) / 30; d = rng.uniform(33, 38); abs((math.degrees(a) - 124 + 540) % 360 - 180) > 15 and put("Tooth", mx + d * math.cos(a), my + d * math.sin(a), math.degrees(a) + 90, z=ZM - .5, s=rng.uniform(.45, .95), r=1.5)
for i in range(26):
    a, d = rng.uniform(0, 2 * math.pi), rng.uniform(46, 98); x, y = mx + d * math.cos(a), my + d * math.sin(a)
    if at(P_, [x], [y])[0] < .1 and all(math.hypot(x - q, y - b) > c + 2 for q, b, c in keep if c < 25): put(rng.choice(["Tentacle", "FleshMound", "EyePod", "FleshMound", "Tooth"]), x, y, rng.uniform(0, 360), z=h(x, y) - .4, s=rng.uniform(.8, 1.5), r=4)
[flame(mx + 36 * math.cos(a), my + 36 * math.sin(a), 4, "blood" if i % 2 else "void", 130, 24, True) for i, a in enumerate(np.linspace(0, 2 * math.pi, 9)[:-1])]; [foe(*p) for p in (("Soldat", 48, -106, 180), ("Husk", 78, -124, 180), ("Husk", 84, -132, 180), ("Brute", 112, -152, 150), ("Drone", 138, -182, 130), ("Drone", 146, -190, 130), ("Husk", 172, -246, 120), ("Husk", 180, -250, 120))]; [brazier(*p) for p in ((118, -138), (190, -278), (62, -94))]
# 7. The six buried kings: a floor, ruins on the rim, fires at the entrance.
def rim(n, r, f, gap=26, a0=0.):  # Calls f(x, y, angle) around a centre, except in front of the entrance.
    for i in range(n):
        a = a0 + 360 * i / n
        if abs((a - yaw_ + 540) % 360 - 180) > gap: f(x_ + r * math.cos(math.radians(a)), y_ + r * math.sin(math.radians(a)), a, i)
OPEN = ("Theodoric", "Gisants", "Ecorche", "Karkinos", "Oceanus", "Aion")  # Only the bosses that are finished: a missing one would close the last door for ever.
for n_, (seal_, x_, y_, r_, z_, yaw_) in KINGS.items():
    if n_ not in OPEN: keep.append((x_, y_, r_ + 1)); continue
    arena({"Gisants": "GisantRoi"}.get(n_, n_), seal_, x_, y_, r_, yaw_); e_ = math.radians(yaw_)
    for s in (-1, 1): brazier(x_ + (r_ + 4) * math.cos(e_ + s * .24), y_ + (r_ + 4) * math.sin(e_ + s * .24))
    if n_ in TRAILS: lamp(*[q + 2.2 for q in TRAILS[n_][0]], yaw_)
    if n_ == "Theodoric": put("PlazaRound", x_, y_, 0, z=z_ - .02, s=r_ / 20); rim(12, r_ + 3.5, lambda x, y, a, i: put("PillarBroken" if i % 3 == 1 else "Pillar", x, y, a, r=2)); rim(4, r_ + 9, lambda x, y, a, i: put("ArchRuin", x, y, a + 90, z=h(x, y) - .4, r=6), a0=45); glow(x_, y_, 15, "gold", 170)
    if n_ == "Gisants": put("PlazaTomb", x_, y_, 0, z=z_ - .02); rim(8, r_ + 3, lambda x, y, a, i: put("Obelisk" if i % 2 else "PillarBroken", x, y, a, r=2)); rim(14, r_ + 7, lambda x, y, a, i: put(f"Tomb{1 + i % 3}", x, y, a + 90 + 9 * (i % 3 - 1), r=1.3)); glow(x_, y_, 14, "void", 150)
    if n_ == "Ecorche": put("PlazaTomb", x_, y_, 0, z=z_ - .02, s=r_ / 21); rim(16, r_ + 4, lambda x, y, a, i: put("Tooth" if i % 2 else "RibArch", x, y, a + (90 if i % 2 else 0), z=z_ - .6, s=.55 + .12 * (i % 3), r=2.5)); glow(x_, y_, 15, "blood", 170)
    if n_ == "Aion": put("PlazaRound", x_, y_, 0, z=z_ - .02, s=r_ / 20); rim(12, r_ + 3, lambda x, y, a, i: put("StandingStone", x, y, a + 90, z=h(x, y) - .3, s=1.5 + .2 * (i % 3), r=2)); glow(x_, y_, 15, "gold", 190)
    if n_ == "Oceanus": put("PlazaRound", x_, y_, 0, z=z_ - .02, s=r_ / 20); rim(7, r_ + 2, lambda x, y, a, i: put("PillarBroken" if i % 2 else "Pillar", x, y, a * 3, z=h(x, y) - .4, s=1.1, pitch=(i % 3 - 1) * 6, r=2), gap=40); glow(x_, y_, 15, "arc", 150)
    if n_ == "Karkinos": rim(5, r_ + 3, lambda x, y, a, i: put("GiantAnchor" if i == 2 else "PillarBroken", x, y, a, z=h(x, y) - (3.5 if i == 2 else .4), roll=12 if i == 2 else 0, s=.7 if i == 2 else 1., r=3), gap=40); glow(x_, y_, 13, "gold", 130)
for x, y, z, w in ((250, -420, 95, 0), (90, -380, 120, 50), (330, -240, 135, 100), (160, -160, 150, 200), (-260, -380, 140, 20), (380, 260, 130, 70), (-420, 260, 120, 140), (0, 0, 190, 300)): S.append(["WorldShard", x, y, z, rng.uniform(-14, 14), w, rng.uniform(-14, 14), round(rng.uniform(.9, 1.9), 2)])
# Wayside ruins
for x, y, w, m in ((-70, 300, 10, "WallBroken"), (-150, 180, 60, "ArchRuin"), (96, 236, 0, "TowerBroken"), (-120, 60, 30, "WallBroken"), (30, 20, 80, "WallBroken"), (-60, -60, 10, "ArchRuin"), (10, -70, 130, "Monolith"), (90, -90, 0, "Monolith"), (-180, -60, 40, "TowerBroken"), (190, 20, 0, "Tower"), (-10, -160, 40, "Mausoleum"), (60, -190, 20, "GiantGear"), (-215, 190, 50, "House"), (-140, 230, 200, "House")): put(m, x, y, w, z=h(x, y) - .4, r=8)
# --- Nature ---
C = {}
def free(x, y, pad=0.): 
    for a, b, c in keep:
        if (x - a) ** 2 + (y - b) ** 2 < (c + pad) ** 2: return False
    return True
def scatter(meshes, n, cond, smin, smax, sink=.05, pad=0., tilt=0., clump=None, face=False, push=0., wet=False, level=False):
    """face turns the front (UE +Y at yaw 0) downhill, and push moves the piece into the slope: for rock faces open at the back.
    wet allows the lake, level puts the piece on the water. Nothing stands on the seams."""
    x, y = rng.uniform(-HALF + 12, HALF - 12, (2, n))
    q = dict(w=at(water, x, y), f=at(frost, x, y), v=at(ravine, x, y), k=at(corrupt, x, y), o=at(fort, x, y), e=at(SD, x, y), n=rng.random(n), p=at(P_, x, y), r=at(rock, x, y), s=at(slope, x, y), a=at(ash, x, y), c=at(clump, x, y) if clump is not None else 0, x=x, y=y, d=np.hypot(x - MAW[0], y - MAW[1])); ok = cond(q) & (q["e"] > (1.3 if smax < 1.6 else 2.4)) & (wet | (q["w"] < -.12))
    for a, b in zip(x[ok], y[ok]):
        if not free(a, b, pad): continue
        s = rng.uniform(smin, smax); w = rng.uniform(0, 360)
        if face:
            gx, gy = (h(a + 5, b) - h(a - 5, b)) / 10, (h(a, b + 5) - h(a, b - 5)) / 10; g = math.hypot(gx, gy)
            if g < .5: continue
            w = math.degrees(math.atan2(gx, -gy)) % 360; a += gx / g * push * s; b += gy / g * push * s
            if max(abs(a), abs(b)) > HALF - 12: continue
            s_ = min(h(a + dx, b + dy) for dx in (-6, 6) for dy in (-6, 6)); C.setdefault(rng.choice(meshes), []).append([round(a, 2), round(b, 2), round(min(h(a, b) - 2.2 * s, s_ + 1), 2), 0, round(w, 0), 0, round(s, 2)]); continue
        C.setdefault(rng.choice(meshes), []).append([round(a, 2), round(b, 2), round((LAKE[2] if level else h(a, b)) - sink * s, 2), round(rng.normal() * tilt, 1), round(w, 0), round(rng.normal() * tilt, 1), round(s, 2)])
cl = fbm(38, 201, 3); cl2 = fbm(55, 211, 3)
grass = [f"GrassMedium1_{i}" for i in range(1, 7)]; r1 = [f"RockMossSet1_{i}" for i in range(1, 7)]; r2 = [f"RockMossSet2_{i}" for i in range(1, 7)]
cl3, cl4, cl5 = fbm(64, 221, 3), fbm(24, 231, 3), fbm(30, 241, 3); green = lambda q: (1 - q["f"]) * (1 - q["k"]) * (1 - q["v"])  # 1 in the open heath.
scatter(["Boulder1"], 1500, lambda q: (q["r"] > .4) & (q["p"] < .05), 1.4, 4.0, .3, 3, 9); scatter(["NamaqualandCliff2", "RockFace1", "RockFace2", "NamaqualandCliff2"], 1100, lambda q: (q["s"] > .75) & (q["p"] < .02), 1.4, 2.4, .3, 6, 0, None, True, 1.2); scatter(["Mountainside"], 900, lambda q: (q["s"] > .8) & (q["p"] < .02), .9, 1.7, .3, 8, 0, None, True, 1.0)
scatter(r1 + r2, 9000, lambda q: (q["p"] < .25) & (q["c"] > .1), .8, 2.4, .1, .8, 10, cl2); scatter(r1 + r2, 26000, lambda q: (q["w"] > -.35) & (q["w"] < .36) & (q["n"] < .45), .6, 1.9, .16, .6, 8, None, wet=True); scatter(["DeadTreeTrunk2", "TreeStump1", "RootCluster1"], 1500, lambda q: (q["p"] < .05) & (q["r"] < .4) & (q["c"] > .28), .9, 1.7, .08, 2, 5, cl)
# Living trees in the heath, pale ones around the dead king, red ones near the fortress and the maw. Bare trunks elsewhere.
LT = [f"LeafTree{i}" for i in (1, 1, 2, 2, 3, 4)]
scatter(LT, 2300, lambda q: (q["p"] < .02) & (q["r"] < .4) & (q["v"] < .3) & (q["k"] < .45) & (q["f"] < .4) & (q["c"] > .10), .8, 1.45, .12, 4, 3, cl3); scatter(LT, 900, lambda q: (q["p"] < .02) & (q["r"] < .4) & (q["f"] > .35) & (q["c"] > -.2), .7, 1.2, .12, 4, 3, cl3); scatter(LT, 1500, lambda q: (q["p"] < .02) & (q["r"] < .5) & (((q["k"] > .25) & (q["k"] < .8)) | (q["o"] > .4)) & (q["c"] > -.1), .75, 1.25, .12, 4, 4, cl4)
scatter([f"DeadTree{i}" for i in (1, 1, 2, 2, 3, 4, 4)], 3600, lambda q: (q["p"] < .04) & (q["r"] < .35) & (q["c"] > .12) & (q["n"] < .30 + .7 * np.maximum(q["v"], np.maximum(q["k"], q["f"]))), .75, 1.35, .1, 3.5, 4, cl); scatter(["QuiverTree2"], 700, lambda q: (q["p"] < .02) & (q["r"] < .6) & (q["v"] > .02) & (q["k"] < .3) & (q["c"] > 0), .8, 1.4, .06, 3, 3, cl4)
scatter(["DryBranchesMedium1_1", "DryBranchesMedium1_2", "DryBranchesMedium1_3"], 3500, lambda q: (q["p"] < .5) & (q["r"] < .5) & (q["c"] > .2), .9, 1.6, .02, 0, 4, cl)
scatter([f"GrassPatch{i}" for i in (1, 2, 3)], 230000, lambda q: (q["p"] < .28) & (q["r"] < .35) & (q["a"] < .35) & (q["c"] > -.42) & (q["n"] < 1 - .55 * q["f"]), .75, 1.35, .02, 0, 5, cl); scatter(["FernPatch1", "FernPatch2"], 26000, lambda q: (q["p"] < .3) & (q["r"] < .6) & (q["a"] < .25) & (q["c"] > .22) & (q["f"] < .5), .8, 1.5, .02, 0, 6, cl); scatter([f"Shrub2_{i}" for i in range(1, 5)], 12000, lambda q: (q["p"] < .1) & (q["r"] < .4) & (q["a"] < .4) & (q["c"] > .1), .9, 1.9, .02, 1, 5, cl2)
# Flowers grow in drifts. Those that glow follow the dead and the water, the red ones follow the blood.
near = lambda q: (q["p"] < .35) & (q["r"] < .4); scatter(["FlowerPatch1", "FlowerPatch2", "FlowerPatch1", "FlowerPatch3"], 34000, lambda q: near(q) & (green(q) > .6) & (q["o"] < .4) & (q["c"] > .34), .8, 1.4, .0, 0, 5, cl4); scatter(["FlowerPatch2", "FlowerPatch3", "FlowerPatch4"], 30000, lambda q: near(q) & (green(q) > .6) & (q["o"] < .4) & (q["c"] > .40), .8, 1.4, .0, 0, 5, cl5)
scatter(["GlowBells1", "GlowBells2"], 26000, lambda q: near(q) & (((q["f"] > .45) & (q["c"] > .12)) | ((q["w"] > -.9) & (q["n"] < .5))), .8, 1.35, .0, .3, 5, cl4); scatter(["BloodLilies1", "BloodLilies2"], 26000, lambda q: (q["p"] < .35) & (q["r"] < .6) & (((q["k"] > .2) & (q["k"] < .97)) | (q["o"] > .55)) & (q["c"] > .16), .8, 1.4, .0, .5, 5, cl5)
scatter(["Reeds1", "Reeds2"], 90000, lambda q: (q["w"] > -.18) & (q["w"] < .34) & (q["c"] > .02), .8, 1.35, .02, .3, 4, cl4, wet=True); scatter(["LilyPads1", "LilyPads2"], 60000, lambda q: (q["w"] > .24) & (q["c"] > .20), .8, 1.3, -.012, .6, 0, cl5, wet=True, level=True)
scatter([f"Crystal{i}" for i in (1, 2, 3)], 9000, lambda q: (q["p"] < .02) & (((q["k"] > .55) & (q["n"] < .16)) | ((q["e"] < 7) & (q["n"] < .10)) | ((q["v"] > .6) & (q["n"] < .05))), .5, 1.7, .12, 1, 12)
scatter(["Rubble"], 14000, lambda q: (np.minimum.reduce([np.hypot(np.maximum(abs(q["x"] - fx) - 56, 0), np.maximum(abs(q["y"] - fy) - 42, 0)), np.hypot(q["x"], q["y"] - 200), np.hypot(q["x"] - nx, q["y"] - ny)]) < 45) & (q["p"] < .4) & (q["n"] < .5), .5, 1.0, .1, 1.5, 4)
# --- Stitches: thick ropes that hold two worlds together. Position of the middle, heading, pitch and roll. The road stays free.
STITCH = []
for c in seams:
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    for u in np.arange(5, d[-1] - 4, 6.4):
        x, y = (np.interp(u, d, c[:, k]) for k in (0, 1)); a, b = (np.interp([u - 1.5, u + 1.5], d, c[:, k]) for k in (0, 1)); w = math.atan2(b[1] - b[0], a[1] - a[0]) + math.pi / 2 + rng.normal() * .16; k = rng.uniform(.8, 1.25); L = 3.1 * k
        if at(P_, [x], [y])[0] > .02 or max(abs(x), abs(y)) > HALF - 45 or min(math.hypot(x - a_, y - b_) - r_ for a_, b_, r_ in keep) < 2.5: continue
        z0, z1 = h(x - L * math.cos(w), y - L * math.sin(w)), h(x + L * math.cos(w), y + L * math.sin(w))
        if abs(z1 - z0) > 4.5: continue
        STITCH.append([round(x, 2), round(y, 2), round((z0 + z1) / 2, 2), round(math.degrees(math.atan2(z1 - z0, 2 * L)), 1), round(math.degrees(w), 1), 0, round(k, 2)])
C["Stitch"] = STITCH
# --- Masks of the zones for the materials: 1 texel is 1 m, or 0.5 m for the seams ---
def grid(A, n): t = (np.arange(n) + .5) / n * 2 * HALF - HALF; gx_, gy_ = np.meshgrid(t, t, indexing="ij"); return at(A, gx_, gy_).T  # Rows follow y.
lush = np.clip(.5 + .42 * fbm(70, 441, 4), 0, 1) * (1 - corrupt) * (1 - .8 * ravine); wet_ = np.maximum(np.maximum(ravine * .75, shore), sm(.15, .75, fbm(16, 451, 3)) * .55 * (1 - frost)); TEX = os.path.join(OUT, "..", "Textures")
Image.fromarray((np.stack([grid(a, 1024) for a in (frost, wet_, corrupt, np.maximum(lush, .01))], -1).clip(0, 1) * 255).astype(np.uint8)).save(f"{TEX}/T_Zones.png")
litter = np.zeros((N, N))
for n, items in C.items():
    if n.startswith("LeafTree"):
        i = np.array([[a, b] for a, b, *_ in items]); np.add.at(litter, (np.round((i[:, 0] + HALF) / STEP).astype(int), np.round((i[:, 1] + HALF) / STEP).astype(int)), 1)
litter = np.clip(gaussian_filter(litter, 2.1) * 26, 0, 1); lk = np.zeros((N, N)); lk[int((lx + HALF) / STEP), int((ly + HALF) / STEP)] = 1; litter = np.maximum(litter, np.clip(gaussian_filter(lk, 4) * 90, 0, 1))
fine = lambda A: np.asarray(Image.fromarray(grid(A, 2048).astype(np.float32)))
Image.fromarray((np.stack([1 - np.clip(fine(SD) / 6, 0, 1), fine(shore), fine(np.clip(water / 1.2 + .5, 0, 1)), np.maximum(fine(litter), .01)], -1).clip(0, 1) * 255).astype(np.uint8)).save(f"{TEX}/T_Zones2.png")
# --- Route for the bots and the compass ---
def way(k, a=0, b=None, st=9): return [[round(float(p[0]), 1), round(float(p[1]), 1), 0] for p in curves[k][a:b:st]]
back = lambda q: q[::-1]
route = way("start", 14) + way("fort") + [[E_ + 4, fy, 0], [E_ - 10, fy, 0], [fx + 14, fy, 0], [fx - 14, fy, 1], [fx + 14, fy, 0], [E_ - 10, fy, 0], [E_ + 4, fy, 0]] + back(way("fort")) + way("rav") + [[300, 60, 2]] + way("link") + back(way("maw", 0, 70)) + way("necro", 118) + [[nx, a0 + 2, 0], [nx, ny + 10, 0], [nx, ny - 16, 0], [nx, cy, 3], [nx, ny - 16, 0], [nx, ny + 10, 0], [nx, a0 + 4, 0]] + back(way("necro", 118)) + way("maw") + [[mx, my, 4]]
# Points used by the introduction: name -> x, y, height above the ground, absolute height.
CP = dict(anchor=(-34, 378), h0=(-36.6, 381.2), h1=(-31.2, 381.6), h2=(-39.0, 377.6), h3=(-29.2, 377.8), h4=(-34, 383.4), camA=(-33, 390), camB=(-35.5, 387), rimh=(176, -246), rimc=(171, -238), rimd=(174, -241), vh=(fx - 14, fy), vc=(fx - 3, fy + 3), mh=(300, 60), mc=(303, 72), oh=(nx, cy), oc=(nx + 3, cy + 11), ou=(mx, my), ouc=(mx - 22, my + 26), oud=(mx - 17, my + 20), f0=(-150, 190), f1=(-190, 150), g0=(-236, 74), g1=(-240, 70), n0=(nx - 8, ny + 46), n1=(nx - 4, ny + 38), r0=(262, 116), r1=(268, 108), w0=(-60, 330), w1=(-40, 250), k0=(60, -190), k1=(80, -200))
CINE = {k: [x, y, h(x, y)] for k, (x, y) in CP.items()}
json.dump(dict(statics=S, scatter=C, flames=flames, spawns=spawns, anchors=anchors, arenas=arenas, route=[[a, b, round(h(a, b), 2), g] for a, b, g in route], zones=[[int(q) for q in c] for c in (np.stack([grid(a, 128) for a in (frost, ravine, corrupt, fort)], -1).clip(0, 1) * 255).astype(int).reshape(-1, 4)], places=dict(maw=[mx, my, ZM], lake=[*LAKE, 62, 52], fort=[-292, 60, ZF], necro=[NECRO[0], NECRO[1] - 22, ZN], ravine=[300, 60, ZR]), cine=CINE), open(f"{OUT}/layout.json", "w"), default=lambda o: o.item())
print("statics", len(S), "scatter", {k: len(v) for k, v in C.items()}, "spawns", len(spawns), "route", len(route), "height", H.min(), H.max())
# Slope of the route, to be sure that it can be walked.
Q = np.array([[a, b] for a, b, _ in route]); worst = 0
for p, q in zip(Q, Q[1:]): t = np.linspace(0, 1, 12)[:, None]; w = p + (q - p) * t; worst = max(worst, at(slope, w[:, 0], w[:, 1]).max())
print("steepest slope on the route (deg)", math.degrees(math.atan(worst)), "length", np.linalg.norm(np.diff(Q, axis=0), axis=1).sum())
water_ = np.where(water > 0, 1., 0.)[..., None]; seam_ = sm(3, 1, SD)[..., None]; fr_, co_, lu_ = frost[..., None], corrupt[..., None], lush[..., None]
sh = np.clip(.55 + .5 * (g0 * -.6 + g1 * -.6) / np.sqrt(1 + slope ** 2), 0, 1)[..., None]; col = np.array([.55, .52, .33]) * np.ones((N, N, 1)); col = col * (1 - P_[..., None]) + np.array([.45, .33, .22]) * P_[..., None]; col = col * (1 - ash[..., None]) + np.array([.25, .15, .2]) * ash[..., None]; col = col * (1 - .5 * lu_) + np.array([.3, .5, .2]) * .5 * lu_; col = col * (1 - fr_) + np.array([.75, .82, .92]) * fr_; col = col * (1 - .7 * co_) + np.array([.5, .1, .2]) * .7 * co_; col = col * (1 - rock[..., None]) + np.array([.5, .5, .5]) * rock[..., None]; col = col * (1 - water_) + np.array([.15, .35, .6]) * water_; col = col * (1 - seam_) + np.array([1., .7, .2]) * seam_; im = Image.fromarray((np.clip(col * (.5 + sh), 0, 1) * 255).astype(np.uint8).transpose(1, 0, 2)).resize((1400, 1400)); d = ImageDraw.Draw(im); k = lambda x, y: ((x + HALF) / 2 / HALF * 1400, (y + HALF) / 2 / HALF * 1400)
for m, x, y, *_ in S: p = k(x, y); d.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=(240, 220, 120) if "Cable" not in m else (90, 160, 255))
for e, x, y, *_ in spawns: p = k(x, y); d.rectangle([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=(255, 40, 40))
for i, n, x, y, *_ in anchors: p = k(x, y); d.ellipse([p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7], outline=(80, 255, 255), width=3)
d.line([k(a, b) for a, b, _ in route], fill=(255, 255, 255)); [d.ellipse([k(a, b)[0] - 2, k(a, b)[1] - 2, k(a, b)[0] + 2, k(a, b)[1] + 2], fill=(30, 200, 30)) for n in C if n.startswith("LeafTree") for a, b, *_ in C[n]]; [d.line([k(a - 3 * math.cos(math.radians(w)), b - 3 * math.sin(math.radians(w))), k(a + 3 * math.cos(math.radians(w)), b + 3 * math.sin(math.radians(w)))], fill=(120, 60, 0), width=2) for a, b, _, _, w, _, _ in STITCH]; im.save(os.path.join(OUT, "..", "..", "Saved", "world.png"))

# --- Look-out points for the capture tool: camera and target, heights above the ground ---
CAM = dict(start=(-36, 402, 2.2, -10, 330, 4), lande=(12, 330, 3, 40, 240, 5), cross=(6, 160, 2.5, 0, 100, 4), road=(-120, 125, 3, -236, 60, 9), gate=(-205, 64, 2.2, -236, 60, 6), court=(-246, 60, 3, -330, 60, 6), vharn=(-290, 78, 3.5, -312, 58, 3), ravin=(170, 190, 2.5, 230, 165, 5), cables=(258, 118, 2.5, 302, 40, 6), matri=(300, 90, 3, 300, 50, 4), necro=(-108, -205, 2.5, -110, -300, 5), osric=(-118, -285, 3, -108, -330, 4), rim=(150, -210, 4, 212, -300, 5), maw=(190, -262, 2.5, 214, -310, 12), over=(-60, 330, 70, 60, -60, 0), over2=(-200, 220, 60, -290, 40, 0), over3=(330, -60, 60, 200, -320, 0), over4=(230, 250, 70, 300, 40, 0), lake=(34, 338, 2.6, 110, 300, 3), lake2=(150, 340, 3.2, 40, 296, 2), seam=(-40, 190, 3, -100, 212, 0), tree=(84, 318, 1.8, 104, 306, 9))
with open(os.path.join(OUT, "..", "..", "Saved", "cams_world.txt"), "w") as o:
    for n, (x, y, z, a, b, c) in CAM.items(): p = np.array([x, y, h(x, y) + z]); q = np.array([a, b, h(a, b) + c]); d = q - p; o.write(f"{n} {p[0]*100:.0f} {p[1]*100:.0f} {p[2]*100:.0f} {math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))):.1f} {math.degrees(math.atan2(d[1], d[0])):.1f} 80\n")
