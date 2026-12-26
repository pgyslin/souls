"""Places the camp, the hamlet, the villagers, the wildlife and the objects of the side quests on the existing landscape.
Reads ArtSource/World/layout.json and terrain.npz, writes ArtSource/World/life.json, which ue_world.py adds to the map.
Run it again after a change here, then run ue_world.py. Units: metres. Yaw 0 looks along +X."""
import json, math, os
import numpy as np
from scipy.ndimage import map_coordinates, maximum_filter, minimum_filter, uniform_filter, label
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "World")
Z = np.load(f"{ROOT}/terrain.npz"); H, PATH, WATER = Z["H"], Z["path"], Z["water"]; D = json.load(open(f"{ROOT}/layout.json", encoding="utf-8")); HALF, STEP = 512, 1.6; rng = np.random.default_rng(12)
AX = np.arange(641) * STEP - HALF; GX, GY = np.meshgrid(AX, AX, indexing="ij"); gx, gy = np.gradient(H, STEP); SLOPE = np.hypot(gx, gy)
def h(x, y): return float(map_coordinates(H, [[(x + HALF) / STEP], [(y + HALF) / STEP]], order=1, mode="nearest")[0])
cell = lambda x, y: (int(round((x + HALF) / STEP)), int(round((y + HALF) / STEP)))
# Ground that can be reached on foot from the first anchor.
walk = uniform_filter(SLOPE, 3) < .62; lab, _ = label(walk); REACH = lab == lab[cell(-34, 372)]
road = np.array([[a, b] for a, b, *_ in D["route"]]); ROAD = np.min([np.hypot(GX - a, GY - b) for a, b in road], axis=0)
big = [s for s in D["statics"] if s[0] not in ("Brazier", "Lamp", "Crates", "Fence", "CableSpan", "WorldShard")]; STAT = np.min([np.hypot(GX - s[1], GY - s[2]) for s in big], axis=0)
taken = [(a[2], a[3], 12) for a in D["anchors"]] + [(a[2], a[3], a[5] + 6) for a in D["arenas"]]
def spot(x, y, r, search=40, road_min=0., road_max=1e9, stat=None, pad=0.):
    """Flattest reachable disc of radius r near a wish. Keeps clear of buildings and of other spots."""
    n = 2 * int(math.ceil(r / STEP)) + 1; rise = maximum_filter(H, n) - minimum_filter(H, n); ok = (np.hypot(GX - x, GY - y) < search) & REACH & (ROAD >= road_min) & (ROAD <= road_max) & (STAT > (r + 7 if stat is None else stat)) & (maximum_filter(WATER, n) < -.3)
    for a, b, c in taken: ok &= np.hypot(GX - a, GY - b) > c + r + pad
    assert ok.any(), ("no room", x, y, r); cost = np.where(ok, rise + .006 * np.hypot(GX - x, GY - y), 1e9); i = np.unravel_index(np.argmin(cost), cost.shape); p = (float(AX[i[0]]), float(AX[i[1]])); taken.append((*p, r)); print(f"spot {p[0]:.0f},{p[1]:.0f} r {r} rise {rise[i]:.1f} road {ROAD[i]:.0f}"); return p
statics, flames, spawns, anchors, npcs, finds, flocks, clear, sails, places = [], [], [], [], [], [], [], [], [], {}
face = lambda x, y, tx, ty: math.degrees(math.atan2(ty - y, tx - x))
def put(m, x, y, to=0., s=1., dz=0., pitch=0., roll=0.): statics.append([m, round(x, 2), round(y, 2), round(h(x, y) + dz, 2), pitch, round(to - 90, 1), roll, s])  # The front of a mesh is +Y in the map.
def flame(x, y, dz, c="ember", i=30, r=11, flick=True): flames.append([round(x, 2), round(y, 2), round(h(x, y) + dz, 2), c, i, r, flick])
def foe(e, x, y, w=0): spawns.append([e, round(x, 2), round(y, 2), round(h(x, y), 2), round(w, 1)])
def npc(i, x, y, w, turns=True): npcs.append([i, round(x, 2), round(y, 2), round(h(x, y), 2), round(w, 1), turns])
def find(q, i, mesh, prompt, x, y, beacon=False): finds.append([q, i, mesh, prompt, round(x, 2), round(y, 2), round(h(x, y), 2), beacon])
def crows(x, y, n=7, r=4., up=0.): flocks.append([round(x, 2), round(y, 2), round(h(x, y) + up, 2), n, r, up > 0])
def fire(x, y, w): put("Campfire", x, y, w); flame(x, y, .7, "ember", 45, 13)
def at(c, a, r): return c[0] + math.cos(math.radians(a)) * r, c[1] + math.sin(math.radians(a)) * r

# --- The Threshold: training camp a short walk from the first anchor. The way out leads to it.
L = (-34., 378.)
def way(a, b):
    """Shortest walkable way between two points, as a list of points."""
    import heapq
    s, e = cell(*a), cell(*b); best = {s: 0.}; back = {}; q = [(0., s)]
    while q:
        d, c = heapq.heappop(q)
        if c == e: break
        if d > best[c]: continue
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            n = (c[0] + i, c[1] + j)
            if not (0 <= n[0] < 641 and 0 <= n[1] < 641) or SLOPE[n] > .8: continue
            k = d + math.hypot(i, j) * STEP * (1 + 6 * SLOPE[n] ** 2 + (4 if STAT[n] < 4 else 0))
            if k < best.get(n, 1e9): best[n] = k; back[n] = c; heapq.heappush(q, (k, n))
    P = [e]
    while P[-1] != s: P.append(back[P[-1]])
    P = np.array([(AX[i], AX[j]) for i, j in P[::-1]]); return P
C = spot(-95, 372, 15, 60); W = way(C, L); length = np.hypot(*np.diff(W, axis=0).T).sum(); print("camp to anchor", round(length), "m, steepest", round(max(SLOPE[cell(*p)] for p in W), 2))
def low(x, y, r): return min(h(*at((x, y), a, r)) for a in range(0, 360, 45))
def build(m, x, y, to, r, s=1.):
    """Building of radius r, sunk to the lowest ground under it."""
    statics.append([m, round(x, 2), round(y, 2), round(low(x, y, r) - .05, 2), 0, round(to - 90, 1), 0, s])
def local(x, y, to, right, front):
    """Point given in the axes of a mesh that faces the direction `to`."""
    a, b = math.radians(to - 90), math.radians(to); return x + right * math.cos(a) + front * math.cos(b), y + right * math.sin(a) + front * math.sin(b)
def lamp(x, y, w=0): put("Lamp", x, y, w); flame(x, y, 2.6, "gold", 28, 11, False)
def open_ground(x, y, r, grass=0): clear.append([round(x, 2), round(y, 2), r, grass])
def anchor(i, n, x, y, w): anchors.append([i, n, round(x, 2), round(y, 2), round(h(x, y), 2), round(w, 1)])
def step(d): return W[int(np.searchsorted(np.concatenate([[0], np.cumsum(np.hypot(*np.diff(W, axis=0).T))]), d))]

ex, ey = step(16); out = face(*C, ex, ey); open_ground(*C, 18, 9); anchor("Seuil", "Le Seuil", *at(C, out + 180, 7), out)
fx, fy = at(C, out + 90, 3.5); fire(fx, fy, 0)
for a in (60, 180, 300): put("LogSeat", *at((fx, fy), a, 2.1), a + 180)
for a, r in ((118, 11.5), (152, 13), (212, 13)): x, y = at(C, out + a, r); build("Tent", x, y, face(x, y, *C), 1.6)
npc("Passeuse", *at(C, out - 25, 3), out + 180)
for a, r in ((-62, 9), (-84, 10.5), (-106, 9.5)): x, y = at(C, out + a, r); foe("Pantin", x, y, face(x, y, *C))
x, y = at(C, out - 135, 11); build("Cart", x, y, out + 60, 1.2); put("Crates", *at(C, out - 150, 10), 20)
for s in (-1, 1): lamp(*at((ex, ey), out + 90 * s, 3.2), out)
vx, vy = step(27); open_ground(vx, vy, 9, 7.5); foe("Veteran", *at((vx, vy), face(vx, vy, *step(33)) + 90, 2.5), face(vx, vy, *C))
for d in range(16, int(length), 3): open_ground(*step(d), 2.2, 1.3)
sx, sy = step(36); lamp(*at((sx, sy), face(sx, sy, *L) - 90, 3)); sx, sy = step(47); put("Signpost", *at((sx, sy), face(sx, sy, *L) + 90, 3), face(sx, sy, *C))
crows(*at(C, out + 180, 17)); places["seuil"] = [*C, out]

# --- Hamlet of the windmill, west of the road.
V = spot(-185, 240, 20, 60); inn = face(*V, *min(road.tolist(), key=lambda p: math.hypot(p[0] - V[0], p[1] - V[1]))); open_ground(*V, 23, 5)
wx, wy = at(V, inn + 150, 14); to = face(wx, wy, *V); build("Windmill", wx, wy, to, 3); px, py = local(wx, wy, to, 0, 3.2); sails.append([round(px, 2), round(py, 2), round(low(wx, wy, 3) - .05 + 9.6, 2), round(to - 90, 1)])
for a, r in ((65, 15), (225, 16), (285, 15)): x, y = at(V, inn + a, r); build("House", x, y, face(x, y, *V), 4)
build("Well", *V, inn, 1); anchor("Moulin", "Hameau du Moulin", *at(V, inn, 7), inn + 180)
x, y = at(V, inn + 100, 7.5); fire(x, y, 0); put("LogSeat", *at((x, y), 0, 2.1), 180); npc("Paysan", *at((x, y), 120, 1.7), 300, False)
x, y = at(V, inn + 185, 9); put("Garden", x, y, inn); put("Scarecrow", *at((x, y), 20, 3), inn); crows(x, y, 6, 3)
for i in range(5): x, y = at(V, inn + 165 + i * 11, 12.5); put("WoodFence", x, y, inn + 165 + i * 11)
build("Cart", *at(V, inn - 35, 10), inn + 70, 1.2)
for s in (-1, 1): lamp(*at(V, inn + 18 * s, 17))
# The inn of the Last Fire, with its keeper behind the bar.
ix, iy = at(V, inn + 107, 24); to = face(ix, iy, *V); iz = min(h(*local(ix, iy, to, 0, 6.2)) - .1, low(ix, iy, 5) + 1.6); statics.append(["Inn", round(ix, 2), round(iy, 2), round(iz, 2), 0, round(to - 90, 1), 0, 1.]); places["inn"] = [ix, iy, to]; open_ground(ix, iy, 11, 9.5)
px, py = local(ix, iy, to, 1.5, 7.6); npc("Tavernier", px, py, to)
for r, f, d in ((4.9, 6.6, 2.2), (-3.6, 6.6, 2.2)): x, y = local(ix, iy, to, r, f); flames.append([round(x, 2), round(y, 2), round(iz + d, 2), "gold", 26, 10, False])
# --- Roadside forge.
F = spot(-75, 135, 8, 45, 9, 30); to = face(*F, *min(road.tolist(), key=lambda p: math.hypot(p[0] - F[0], p[1] - F[1]))); open_ground(*F, 10, 4); build("Forge", *F, to, 2.2)
npc("Forgeron", *local(*F, to, .55, 1.15), to + 180, False); flame(*local(*F, to, -.6, -.6), 1.2, "ember", 45, 12); put("Crates", *local(*F, to, 3.6, .5), to); lamp(*local(*F, to, -4, 3))
# --- Watchman and the three beacons.
T = spot(75, 165, 8, 55, 9, 40); to = face(*T, *min(road.tolist(), key=lambda p: math.hypot(p[0] - T[0], p[1] - T[1]))); open_ground(*T, 10, 3); build("Watchtower", *T, to, 1.8); npc("Veilleur", *local(*T, to, 2.6, 3.4), to); x, y = local(*T, to, -2.8, 3.6); fire(x, y, 0); build("Tent", *local(*T, to, -6, -1), to, 1.6)
for i, (x, y) in enumerate(((-300, 200), (265, 265), (45, -230))):
    b = spot(x, y, 5, 70, 14); open_ground(*b, 7, 3); find("Balises", i, "Beacon", "Allumer la balise", *b, True); places[f"beacon{i}"] = [*b, 0]
    for a in (40, 160, 280): put("StandingStone", *at(b, a, 5), a, .8)
# --- Chapel of the gravedigger, on the way to the necropolis.
K = spot(-50, -175, 9, 55, 8, 45); to = face(*K, *min(road.tolist(), key=lambda p: math.hypot(p[0] - K[0], p[1] - K[1]))); open_ground(*K, 11, 4); build("Chapel", *K, to, 3.5); npc("Fossoyeuse", *local(*K, to, 0, 6.8), to + 180, False); lamp(*local(*K, to, 3.2, 6)); crows(*local(*K, to, -5, 7))
for r, f in ((-4.5, 8), (-6.5, 8), (4.8, 9), (6.8, 9)): put(("Tomb1", "Tomb2")[f - 8], *local(*K, to, r, f), to)
# --- Dens and camps.
G = spot(-335, 320, 10, 60, 50); open_ground(*G, 12, 5); foe("Meneuse", *G, face(*G, *V)); places["den"] = [*G, face(*G, *V)]
for a in range(0, 360, 60): x, y = at(G, a + 25, 9.5); put("StandingStone", x, y, a, 1.25)
for a in (70, 190, 310): foe("Molosse", *at(G, a, 5), a)
for x, y in ((-255, 285), (-135, 255), (-290, 150)):
    p = spot(x, y, 5, 55, 14); places[f"pack{len(places)}"] = [*p, 0]
    for a in (0, 120, 240): foe("Molosse", *at(p, a, 3), a)
Q = spot(-300, -170, 14, 90, 40); to = face(*Q, -104, -204); open_ground(*Q, 16, 6); places["aldric"] = [*Q, to]; fire(*Q, 0); foe("Aldric", *at(Q, to, 4), to)
for a in (110, 180, 250): x, y = at(Q, to + a, 10); build("Tent", x, y, face(x, y, *Q), 1.6)
for a in (60, -60): foe("Soldat", *at(Q, to + a, 8), to)
foe("Arbaletrier", *at(Q, to + 150, 7), to); build("Cart", *at(Q, to - 100, 9), to, 1.2); crows(*at(Q, to + 180, 17))
N = spot(285, 215, 9, 70, 25); open_ground(*N, 10, 0); places["nest"] = [*N, 0]
for a in (0, 90, 180, 270): foe("Tisseuse", *at(N, a, 4.5), a)
for a in (45, 165, 285): put("Coil", *at(N, a, 9), a, .8)
R = spot(-250, -330, 9, 70, 30); open_ground(*R, 11, 4); fire(*R, 0); places["wanderers"] = [*R, 0]
for a in (0, 90, 200): foe("Husk", *at(R, a, 3.2), a + 180)
build("Tent", *at(R, 145, 8), 325, 1.6)
# --- Wildlife, shrines and signs.
for x, y in ((-340, 250), (-150, 330), (-230, 160), (330, 300), (-340, -90), (-270, -290), (20, -350), (150, 352)):
    p = spot(x, y, 6, 80, 22)
    for a in (0, 130, 250): foe("Cerf", *at(p, a, 4.5), a * 1.7)
for x, y in ((14, 300), (-150, 112), (110, 150), (-25, -60), (100, -145)):
    p = spot(x, y, 2, 40, 6.5, 14); to = face(*p, *min(road.tolist(), key=lambda q: math.hypot(q[0] - p[0], q[1] - p[1]))); put("Shrine", *p, to); flame(*local(*p, to, 0, .5), 1.1, "gold", 14, 7)
p = spot(-12, 140, 1.5, 30, 4, 10); put("Signpost", *p, 90)
for x, y in ((-215, 72), (200, 180), (-104, -230)): crows(x, y, 9, 14, 38)
# --- Lost objects.
for i, (x, y) in enumerate(((62, 340), (-66, 296), (74, 262), (-150, 188))): find("Acier", i, "IronPiece", "Ramasser l'acier ancien", *spot(x, y, 1, 25, 4, stat=2.5))
for i, (x, y) in enumerate(((-150, -225), (-60, -245), (-125, -180), (-75, -270), (-165, -270))): find("Medaillons", i, "Medallion", "Ramasser le médaillon", *spot(x, y, 1, 30, 4, stat=2.5))
# --- Valves of the ravine: they stay in the world, and go dark once closed.
for i, (x, y) in enumerate(((190, 165), (225, 130), (262, 100))): b = spot(x, y, 2.5, 45, 4, 30); find("Vannes", i, "Valve", "Fermer la vanne", *b, True); places[f"valve{i}"] = [*b, 0]
json.dump(dict(statics=statics, flames=flames, spawns=spawns, anchors=anchors, npcs=npcs, finds=finds, flocks=flocks, clear=clear, sails=sails, places={k: [round(float(q), 1) for q in v] for k, v in places.items()}), open(f"{ROOT}/life.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
lost = [s for s in spawns + [[n[0], *n[1:]] for n in npcs] if not REACH[cell(s[1], s[2])]]; print(len(statics), "statics", len(spawns), "enemies", "on steep ground:", [(s[0], s[1], s[2]) for s in lost]); print(places)
