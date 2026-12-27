"""Vharn, knight of the anchor: drowned plate, torn sea cloak, closed helm sewn with gold, and a real ship anchor with its chain.
Usage: boss_Vharn.py [--draft] [--arm] [--pose] [--export] [--head --hand --feet --close]. Slots that the rules drive: Suture (gold staples), Crack (light behind the splits), Eye."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arsenal import *
from heroes import *
WORK = f"{ROOT}/Saved/Agents/Vharn/work/"; VIEWS = {}
Q_ = lambda V: V * [-1, -1, 1] + [-.098, -.016, 0]  # From the bench to the right hand of the game.
import forge, types
def _load(f):  # The previews also find the clips of this boss.
    d = json.load(f); return {**d, **json.load(open(f"{ROOT}/ArtSource/Anims/Vharn.json"))} if str(getattr(f, "name", "")).endswith("attacks.json") else d
forge.json = types.SimpleNamespace(load=_load, dump=json.dump, dumps=json.dumps, loads=json.loads)
def shell_prop():
    """Barnacle: a fluted cone with an open mouth."""
    if "barnacle" not in forge._props:
        n = 9; pr = [(1.05, -.30), (.95, .10), (.46, .86), (.34, .82), (.02, .42)]; V, F = lathe(pr, n); V = np.array(V, float); a = np.arctan2(V[:, 1], V[:, 0]); r = np.hypot(V[:, 0], V[:, 1]); k = 1 + .05 * np.cos(a * 7) * (r > .4); V[:, 0] *= k; V[:, 1] *= k; forge._props["barnacle"] = bake(mesh_ob(V, F))
    return forge._props["barnacle"]
def barnacles(k, V, N, n, w, r=(.004, .011), seed=1, clusters=4, spread=.05, C=None):
    """Colonies on points of a surface: big ones in the middle, small ones around."""
    rng = np.random.default_rng(seed); C = V[rng.integers(0, len(V), clusters)] if C is None else np.array(C, float); P, M, S = [], [], []
    for i in range(n * 6):
        if len(P) >= n: break
        c = C[rng.integers(0, len(C))]; q = c + rng.normal(size=3) * spread * .5; j = np.linalg.norm(V - q, axis=1).argmin(); p = V[j]; d = np.linalg.norm(p - c) / spread; s_ = lerp(r[1], r[0], min(1, d * .8 + rng.random() * .5))
        if any(np.linalg.norm(p - o) < (s_ + t) * .72 for o, t in zip(P, S)): continue
        P.append(p); M.append(unit(N[j] + rng.normal(size=3) * .16)); S.append(s_)
    for p, m, s_ in zip(P, M, S): k.stamp(shell_prop(), [p], [m], "Shell", w, scale=s_, spin=rng.random() * 6); k.P[-1]["small"] = True
def normals(p):
    V, L, T = p["V"], p["L"], p["T"]; st = np.concatenate([[0], np.cumsum(T)[:-1]]).astype(int); a, b, c = V[L[st]], V[L[st + 1]], V[L[st + 2]]; fn = np.cross(b - a, c - a); N = np.zeros_like(V); np.add.at(N, L, np.repeat(fn, T, 0)); return unit(N)
HARD = ("Suture", "Crack", "Black", "Shell", "Weed", "Rope", "Thread", "Hem", "ClothA", "ClothB", "ClothC", "Leather", "Leather2", "Mail", "Eye", "Trim", "Rivet")
def corrode(k, amp=.0011, pit=.0022, rust=.50, low=0.):
    """Years under water: soft swelling, pits, and rust that spreads by patches. The noise depends on the place only, so that touching pieces stay together."""
    hard = [i for i, m in enumerate(k.mats) if m.split("_")[-1] in HARD]
    for p in k.P:
        if p.get("small") or np.isin(np.asarray(p["M"]), hard).all(): continue
        V = p["V"]; N = normals(p); f = noise3(V, .070, 31) + .55 * noise3(V, .021, 32) + .25 * noise3(V, .008, 34); c = smooth(rust - .14, rust + .16, f + low * smooth(1.0, .2, V[:, 2])); d = amp * (fbm(V, .040, 3) + .6 * noise3(V, .009, 8)) - pit * c * np.clip(noise3(V, .0075, 33) * 1.3, 0, 1) + .0007 * c
        soft = N if len(V) > 200000 else k.spread(p, N, 2); p["V"] = V + unit(soft) * d[:, None]; p["a"][0] = np.clip(p["a"][0] * (1 - .55 * c), 0, 1); p["a"][3] = np.maximum(p["a"][3], c)  # The material turns this into rust.
def thin(k, rates):
    """Collapses the edges that carry no detail."""
    from boss_Theodoric import thin as t; t(k, rates)

# --- The anchor: ring behind the hands, stock across, flukes 1.2 m away ---
def forged(k, P, w, h, mat="Iron", n=140, m=36, sq=.60, seed=1, rough=.0022, cap=(1, 1), side=(0, 1, 0), hammer=.0016):
    """Heavy forged bar: rounded square section along a curve; w along `side`, h across; both follow t in 0..1. Hammer marks and scale are in the shape."""
    P = curve(np.array(P, float), n); T = unit(np.gradient(P, axis=0)); B = unit(A(*side) - T * (T @ A(*side))[:, None]); N = np.cross(T, B); t = np.linspace(0, 1, n); a = np.linspace(0, 2 * PI, m + 1); pw = lambda x: np.sign(x) * np.abs(x) ** sq; W, H = np.array([w(x) for x in t]), np.array([h(x) for x in t])
    C = P[:, None] + B[:, None] * (pw(np.cos(a))[None] * W[:, None])[..., None] + N[:, None] * (pw(np.sin(a))[None] * H[:, None])[..., None]; O = unit(C - P[:, None]); C = C + O * (rough * fbm(C, .030, seed) + hammer * np.minimum(0, noise3(C, .034, seed + 5) + .1))[..., None]
    C[:, -1] = C[:, 0]; rows = [C]
    if cap[0]: rows.insert(0, np.stack([P[0] + (C[0] - P[0]) * q - T[0] * min(W[0], H[0]) * o for q, o in ((.02, .30), (.55, .28), (.86, .16))]))
    if cap[1]: rows.append(np.stack([P[-1] + (C[-1] - P[-1]) * q + T[-1] * min(W[-1], H[-1]) * o for q, o in ((.86, .16), (.55, .28), (.02, .30))]))
    G = np.concatenate(rows); nn, mm = G.shape[:2]; I = np.arange(nn * mm).reshape(nn, mm); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); V = G.reshape(-1, 3); q = V[Q]; cc = G.mean(1); out = (np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * (q.mean(1) - np.repeat(cc[:-1], mm - 1, 0))).sum()
    if out < 0: Q = Q[:, ::-1]
    al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(cc, axis=0), axis=1))]); UV = np.stack(np.broadcast_arrays(al[:, None], a[None] * float(np.mean(W + H)) / 2), -1).reshape(-1, 2); wr = np.broadcast_to((np.abs(np.sin(2 * a)) ** 6)[None] * .8, (nn, mm)); k.add(V, Q.ravel(), np.full(len(Q), 4), UV[Q.ravel()], mat, "root", wear=np.array(wr).ravel(), sharp=50., weark=.7); return C
def rope(k, z0, z1, r, th=.0062, mat="Rope", flat=1., lean=0.):
    """Rope wound tight around the shank."""
    n = int((z1 - z0) / (th * 1.86)); a = np.linspace(0, n * 2 * PI, n * 20); z = np.linspace(z0, z1, len(a)); rng = np.random.default_rng(3); j = np.interp(a, np.linspace(0, a[-1], n * 2), rng.normal(size=n * 2)) * .0006; q = lambda x: np.sign(x) * np.abs(x) ** .80; P = np.stack([q(np.cos(a)) * (r + j), q(np.sin(a)) * (r * flat + j), z], 1)
    for i in range(3): b = a * 7 + i * 2 * PI / 3; O = unit(P * [1, 1, 0]); k.tube(P + (O * np.cos(b)[:, None] + UP * np.sin(b)[:, None]) * th * .42, th * .60, mat, "root", 6)
def anchor(k):
    L0, CR = -.275, 1.225
    sh = lambda t: (lambda z: float(np.interp(z, [L0, -.24, .06, .12, .40, .95, 1.14, CR], [.0190, .0175, .0180, .036, .0340, .0420, .054, .060])))(L0 + (CR - L0) * t)
    S = forged(k, [(0, 0, z) for z in np.linspace(L0, CR, 9)], lambda t: sh(t) * .92, sh, n=300, m=44, seed=2)
    # Arms: thick at the crown, drawn thin at the bills.
    R = lambda e: curve([(0, 0, CR - .010), (e * .13, 0, CR - .012), (e * .265, 0, CR - .072), (e * .375, 0, CR - .185), (e * .440, 0, CR - .345)], 80); AR = {}
    for e in (-1, 1): AR[e] = R(e); forged(k, AR[e], lambda t: lerp(.054, .024, t ** 1.2), lambda t: lerp(.062, .020, t ** 1.1), n=170, m=36, seed=4 + e, cap=(0, 1))
    forged(k, [(0, 0, CR - .050), (0, 0, CR + .012), (0, 0, CR + .062)], lambda t: lerp(.062, .030, t ** 2), lambda t: lerp(.095, .040, t ** 1.6), n=60, m=36, seed=9)  # The crown, a blunt beak.
    # Palms: broad forged shields on the inside of the arms, with a bent bill.
    for e in (-1, 1):
        P = AR[e]; i0, i1 = 40, 79; T = unit(P[i1] - P[i0]); inn = unit(np.cross(T, (0, 1, 0)) * -e); inn = inn if inn[0] * e < 0 else -inn; base = P[i0] + T * .000; ln = np.linalg.norm(P[i1] - P[i0]) + .075
        def palm(u, v, o=0., T=T, inn=inn, base=base, ln=ln, e=e):
            v = np.asarray(v, float); u = np.asarray(u, float)[:, None] * 2 - 1; wd = .118 * np.interp(v, [0, .10, .30, .55, .80, .94, 1], [.62, .90, 1., .86, .50, .20, .015]); x = u * wd[None]; return base + T * (v[None] * ln + .018 * (1 - np.abs(u)) * (1 - v[None]) ** 3)[..., None] + A(0, 1, 0) * x[..., None] + inn * (.026 + .012 * (1 - u ** 2) * (1 - v[None]) + o + .030 * v[None] ** 3 * -1 - .020 * u ** 2)[..., None]
        k.sheet(palm, "Iron", "root", roll=.0060, size=.0042, thick=.0165, back="full", dents=.0010, out=base - inn * .3, relief=lambda u, v, e_, G: .0016 * fbm(G, .028, 6) + .0050 * np.exp(-((u - .5) / .06) ** 2) * smooth(1, .7, v)); P2, N2 = k.pick([.5, .30, .70, .5], [.16, .30, .30, .52]); k.stamp(PROP("stud"), P2, N2, "Iron", "root", scale=.0125)
    # Stock: iron bar through the shank, a ball at each end, key and collar.
    forged(k, [(0, y, .125) for y in np.linspace(-.250, .250, 7)], lambda t: .0195 - .005 * abs(2 * t - 1), lambda t: .0195 - .005 * abs(2 * t - 1), n=110, m=24, sq=.9, seed=6, side=(1, 0, 0))
    for e in (-1, 1): k.turned([(.0002, .036), (.014, .034), (.026, .024), (.032, .008), (.031, -.008), (.024, -.022), (.017, -.030), (.014, -.036)], "Iron", 28, (0, e * .262, .125), (0, e, 0)); k.turned([(.019, -.012), (.0255, -.010), (.0265, 0), (.0255, .010), (.019, .012)], "Iron", 24, (0, e * .052, .125), (0, e, 0))
    forged(k, [(0, 0, z) for z in (.080, .125, .172)], lambda t: .040, lambda t: .046, n=40, m=40, seed=7); [k.turned([(.030, z - .006), (.0445, z - .005), (.047, z), (.0445, z + .005), (.030, z + .006)], "Iron", 32) for z in (.078, .176)]
    # Handle: rope on the shank, two iron collars, and the great ring.
    rope(k, -.232, .060, .0215); [k.turned([(.012, z - .009), (.0255, z - .008), (.0280, z), (.0255, z + .008), (.012, z + .009)], "Iron", 28) for z in (-.242, .066)]
    k.turned([(.0002, .021), (.016, .020), (.029, .012), (.031, 0), (.029, -.012), (.016, -.020), (.0002, -.021)], "Iron", 30, (0, 0, -.290), (0, 1, 0)); a = np.linspace(0, 2 * PI, 65)[:-1]; k.tube(np.stack([np.sin(a) * .058, .010 * np.sin(a * 2) * 0, -.338 + np.cos(a) * .058], 1), .0115, "Iron", "root", 14, closed=True)
    # The shank broke once: he sewed it. The light behind the split belongs to the rules.
    rng = np.random.default_rng(5); th = np.linspace(-.3, 2 * PI - .3, 80); hz = .560 + .030 * np.sin(th) + np.convolve(rng.normal(size=84), np.ones(3) / 3, "same")[2:-2] * .008; hz[-1] = hz[0]; V, F = [], []
    rr = lambda z: sh((z - L0) / (CR - L0)); pt = lambda th_, z, o: (lambda c: A(np.sign(math.sin(th_)) * abs(math.sin(th_)) ** .60 * (rr(z) + o), np.sign(math.cos(th_)) * abs(math.cos(th_)) ** .60 * (rr(z) * .92 + o), z))(0)
    band = lambda o, wd: np.array([[pt(t_, z + x * wd, o_) for x, o_ in ((-1.6, -.004), (-1, .0030), (-.45, o), (.45, o), (1, .0030), (1.6, -.004))] for t_, z in zip(th, hz)])
    G = band(-.0010, .0125); nn, mm = G.shape[:2]; I = np.arange(nn * mm).reshape(nn, mm); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); Vv = G.reshape(-1, 3); q = Vv[Q]
    if (np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * (q.mean(1) * [1, 1, 0])).sum() < 0: Q = Q[:, ::-1]
    col = np.arange(len(Q)) % (mm - 1); k.add(Vv, Q.ravel(), np.full(len(Q), 4), (Vv[Q.ravel()][:, [0, 2]]), np.where(col == 2, k.slot("Crack"), k.slot("Iron")), "root", sharp=40.); k.P[-1]["small"] = True
    for i in range(9):
        t_ = th[0] + (i + .5) / 9 * 2 * PI; z = float(np.interp(t_, th, hz)); x = .012 * (-1) ** i; pts = [pt(t_ - x * 2, z - .034, .001), pt(t_ - x * 1.7, z - .031, .0085), pt(t_, z, .0115), pt(t_ + x * 1.7, z + .031, .0085), pt(t_ + x * 2, z + .034, .001)]; k.tube(curve(pts, 16), .0042, "Suture", "root", 8); k.P[-1]["small"] = True
    # A length of chain wound on the shank, its end hanging loose; shells near the crown; weed on one arm.
    n = 60; a = np.linspace(0, 3.2 * 2 * PI, 400); z = np.linspace(.235, .455, 400) + .010 * np.sin(a * 2); sq_ = lambda x: np.sign(x) * np.abs(x) ** .66; C = np.stack([sq_(np.cos(a)) * (.0345 + .0060), sq_(np.sin(a)) * (.032 + .0060), z], 1); C = np.concatenate([C, curve([C[-1], C[-1] + (.012, .010, .050), C[-1] + (.010, .016, .120), C[-1] + (.006, .010, .165)], 50)]); links_(k, C, .0125)
    V = np.concatenate([p["V"] for p in k.P if len(p["V"]) > 3000 and k.mats[int(np.asarray(p["M"]).flat[0])].endswith("Iron")]); N = np.concatenate([normals(p) for p in k.P if len(p["V"]) > 3000 and k.mats[int(np.asarray(p["M"]).flat[0])].endswith("Iron")])
    barnacles(k, V, N, 62, "root", (.0040, .0125), 3, C=[(.03, .05, 1.17), (-.10, .05, 1.20), (.16, -.05, 1.19), (-.33, -.02, 1.09), (.03, -.04, .93), (-.42, .06, .95)], spread=.085)
def links_(k, C, r, mat="Iron", w="root"):
    """Heavy links along a dense line."""
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); n = max(3, int(L[-1] / (r * 2.45))); P = np.stack([np.interp(np.linspace(0, L[-1], n), L, C[:, i]) for i in range(3)], 1); T = unit(np.gradient(P, axis=0)); O = unit(P * [1, 1, 0] + 1e-5); N0 = unit(np.cross(T, O)); N1 = np.cross(T, N0); N = np.where((np.arange(n) % 2 == 0)[:, None], N0 + N1 * .55, N1 * .9 - N0 * .55); k.stamp(PROP("link"), P, N, mat, w, scale=r, X=T, sharp=80.); k.P[-1]["small"] = True; return P
def link(k):
    """One link of the long chain, 10 cm; the rules lay many of them between the hand and the anchor."""
    a = np.linspace(0, 2 * PI, 49)[:-1]; x = np.cos(a); P = np.stack([np.sin(a) * .026, 0 * a, np.sign(x) * np.maximum(np.abs(x) - 0, 0) * .026 + np.where(np.abs(x) > .02, np.sign(x), 0) * .021 * smooth(.0, .3, np.abs(x))], 1); k.tube(P, .0088 + .0012 * np.abs(np.cos(a)) ** 4, "Iron", "root", 10, closed=True)
def arms_out(a):
    clear(); meta = {}; obs = []; draft = "--draft" in a
    for part, fn in (("Anchor", anchor), ("Link", link)):
        k = Gear("Vharn", part); fn(k)
        if part == "Anchor": corrode(k, .0010, .0030, .42)
        thin(k, dict(anchor=.26, forged=.30, rope=.40, links_=1.)); ob = k.finish_arm(not draft); n = f"SM_Vharn_{part}"; V = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3).copy(); ob.name = n; ob.data.calc_loop_triangles(); print("@@", n, "size", np.round(np.ptp(V, 0), 3), "tris", len(ob.data.loop_triangles))
        if part == "Anchor": put(ob, Q_(V))
        if "--export" in a: export_static(ob, f"{ROOT}/ArtSource/Export/{n}.fbx"); meta[n] = dict(folder="/Game/Meshes/Weapons", nanite=part == "Anchor", collision="none")
        put(ob, V + ([.75, 0, 0] if part == "Link" else [0, 0, 0])); obs.append(ob)
    if "--export" in a: json.dump(meta, open(f"{ROOT}/ArtSource/Export/Vharn.json", "w"), indent=1)
    look(obs, f"{WORK}arm.jpg", ((0, 5, (0, 0, .47), 1.85), (62, 12, (0, 0, .47), 1.85), (25, 8, (.05, 0, 1.05), .75), (20, 8, (0, 0, .30), .75), (20, 8, (0, 0, -.10), .62)), colors=B, size=(800, 1000))
# --- The knight ---
def ribbon(k, P, width, mat, w, seed=1, torn=.3, wave=.006, N=(0, -1, 0)):
    """Strip that hangs along a line: weed or torn cloth."""
    P = curve(P, 40); T = unit(np.gradient(P, axis=0)); rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 3); t = np.linspace(0, 1, 40); N0 = unit(np.cross(np.cross(T, np.broadcast_to(A(*N), P.shape)), T)); X0 = np.cross(T, N0); q = .7 * np.sin(t * 5 + ph[0]) * t; X = X0 * np.cos(q)[:, None] + N0 * np.sin(q)[:, None]; N1 = np.cross(X, T); wd = width / 2 * (.55 + .45 * smooth(0, .2, t)) * smooth(1.04, .72, t) ** .6 * (1 + .14 * np.sin(t * 17 + ph[1]))
    G = np.stack([P + X * (x * wd)[:, None] + N1 * (wave * np.sin(t * 13 + ph[2] + x * 1.7) * t ** .5)[:, None] for x in np.linspace(-1, 1, 5)], 0); k.cloth(G, mat, w, edges="", hem=0, size=.012, thick=.0016, wr=.0008, dirt=lambda u, v: .3 + 0 * u * v)
def weeds(k, V, w, n, seed=1, ln=(.08, .22), wd=(.008, .018), out=.010):
    """Weed caught on the armour, hanging straight down."""
    rng = np.random.default_rng(seed)
    for i in range(n):
        p = V[rng.integers(0, len(V))]; o = unit(p * [1, 1, 0] + 1e-4); L_ = rng.uniform(*ln); x = np.cross(o, UP) * rng.normal() * .02; ribbon(k, [p - o * .003 + UP * .008, p + o * out, p + o * out - UP * L_ * .45 + x * .5, p + o * (out * .8) - UP * L_ + x], rng.uniform(*wd), "Weed", w, seed + i * 7, N=o)
def helm(k):
    """Closed helm: a tall barrel with a jaw like a ship's bow, one narrow sight, and the wound sewn across it from the crown to the jaw."""
    z = A(1.488, 1.520, 1.560, 1.605, 1.650, 1.695, 1.735, 1.772, 1.802, 1.826, 1.840, 1.846); y = np.full(12, -.016); fr = A(.150, .146, .146, .150, .152, .147, .138, .124, .102, .070, .036, .003); bk = A(.128, .116, .112, .116, .124, .128, .127, .119, .101, .073, .040, .003); sd = A(.136, .122, .114, .114, .117, .118, .116, .108, .091, .064, .034, .003)
    L = Loft(np.stack([z * 0, y, z], 1), F_, np.stack([fr, bk, sd, sd], 1), sq=.93, keel=A(.030, .034, .036, .036, .032, .024, .015, .009, .006, .004, .002, 0), kw=.16, side=(1, 0, 0)); v = lambda q: k.zv(L, q); w = "head"
    k.sheet(surf(L(np.linspace(0, 2 * PI, 33), np.linspace(.06, .97, 20), -.014)), "Black", w, closed=True, edges="", back=None, size=.012, roll=0)
    band = lambda u: np.exp(-((np.asarray(u) - .5) / .30) ** 4)
    cut = [(.093, 0, 1.815), (.052, 0, 1.768), (.066, 0, 1.722), (.036, 0, 1.690), (.030, 0, 1.655), (.052, 0, 1.612), (.024, 0, 1.568), (.036, 0, 1.532)]
    # Skull, brow plate and jaw overlap like the planks of a hull.
    k.sheet(L.patch(-PI, PI, v(1.728), 1., .0030), "Metal", w, closed=True, edges="v", roll=.0030, size=.0036, thick=.0030, relief=lambda u, vv, e, G: .0100 * np.exp(-(np.abs(G[..., 0]) / .0085) ** 2) * smooth(1.735, 1.775, G[..., 2])); skull = k.P[-1]; k.rivets("v", .013, .030, .0040, "Rivet", w)
    k.sheet(L.patch(-100 * DEG, 100 * DEG, lambda u: v(1.694) + .012 * (1 - band(u)), lambda u: v(1.742), .0074), "Metal", w, edges="uUvV", roll=.0040, size=.0036, thick=.0034, back="full"); brow_ = k.P[-1]; k.rivets("V", .010, .034, .0036, "Rivet", w)
    k.sheet(L.patch(80 * DEG, 280 * DEG, v(1.494), v(1.738), .0010), "Metal", w, edges="uUv", roll=.0032, size=.0050, thick=.0028)
    hs = [(.5 + e * (.075 + i * .036) - .0065, .5 + e * (.075 + i * .036) + .0065, a_, a_ + .055) for e in (-1, 1) for i in range(5) for a_ in ((.30 + .015 * i, .43 + .015 * i, .56 + .015 * i) if i < 4 else (.50,))]
    k.sheet(L.patch(-96 * DEG, 96 * DEG, v(1.490), lambda u: v(1.677) - .016 * (1 - band(u)), .0060), "Metal", w, edges="uUvV", roll=.0044, size=.0033, thick=.0036, holes=hs, back="full", dents=.0004); jaw = k.P[-1]; k.rivets("U", .012, .036, .0036, "Rivet", w); k.rivets("u", .012, .036, .0036, "Rivet", w)
    for e in (-1, 1): k.sheet(L.patch(lambda t, e=e: (e * 90 - 13) * DEG, lambda t, e=e: (e * 90 + 13) * DEG, v(1.500), v(1.760), .0112), "Metal2", w, roll=.0026, size=.0060, thick=.0030); k.rivets("u", .009, .030, .0032, "Rivet", w); k.rivets("U", .009, .030, .0032, "Rivet", w); q = L([e * 90 * DEG], [v(1.690)], .012)[0, 0]; k.turned([(.0002, .0105), (.012, .0100), (.0205, .006), (.0225, 0), (.0225, -.004)], "Metal", q, (e, 0, 0), w, .003)
    # One gold suture.
    tr = k.bvh([skull, brow_, jaw]); P = []
    for x, _, zz in curve(np.array(cut, float), 90):
        h = tr.ray_cast(Vector((x, -.5, zz)), Vector((0, 1, 0)), .6)
        if h[0] is None or h[0][1] > -.02: continue
        P.append((np.array(h[0]), np.array(h[1]) * (-1 if h[1][1] > 0 else 1)))
    C = np.array([p for p, _ in P]); M = unit(np.array([n for _, n in P])); sm = lambda a: np.stack([np.convolve(np.pad(a[:, c], 3, mode="edge"), np.ones(7) / 7, "valid") for c in range(3)], 1); M = unit(sm(M)); gap = np.abs(C[:, 2] - 1.686) < .010; rng = np.random.default_rng(4); jg = np.convolve(rng.normal(size=len(C) + 2), [.25, .5, .25], "valid") * .0032; T = unit(np.gradient(sm(C), axis=0)); X = unit(np.cross(M, T)); C = C + X * jg[:, None]; t = np.linspace(0, 1, len(C)); wd = .0052 * np.sin(np.clip(t, .03, .97) * PI) ** .4
    for a_, b_ in ((0, int(np.argmax(gap)) or len(C)), (len(C) - int(np.argmax(gap[::-1])), len(C))):
        if b_ - a_ < 6: continue
        pr = ((-2.1, -.0006), (-1.25, .0030), (-.75, .0016), (.75, .0016), (1.25, .0030), (2.1, -.0006)); G = np.stack([C[a_:b_] + X[a_:b_] * (x * wd[a_:b_])[:, None] + M[a_:b_] * o for x, o in pr], 1); nn, mm = G.shape[:2]; I = np.arange(nn * mm).reshape(nn, mm); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); Vv = G.reshape(-1, 3); q = Vv[Q]
        if (np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) @ M.mean(0)).sum() < 0: Q = Q[:, ::-1]
        col = np.arange(len(Q)) % (mm - 1); k.add(Vv, Q.ravel(), np.full(len(Q), 4), Vv[Q.ravel()][:, [0, 2]], np.where(col == 2, k.slot("Crack"), k.slot("Metal")), w, sharp=40.); k.P[-1]["small"] = True
    for i, q in enumerate(np.linspace(.05, .96, 13)):
        j = int(q * (len(C) - 1)); c, n_, x_ = C[j], M[j], unit(X[j] + T[j] * rng.uniform(-.3, .3)); h_ = .0150 * rng.uniform(.85, 1.15); e_ = np.linspace(-1, 1, 11); k.tube(np.array([c + x_ * h_ * e + n_ * (.0056 * (1 - e ** 6) - .0016 * (abs(e) > .95)) for e in e_]), .0024, "Suture", w, 8); k.P[-1]["small"] = True
    for e in (-1, 1): c = L([e * 21 * DEG], [v(1.686)], -.010)[0, 0]; k.turned([(.0002, .0022), (.0050, .0016), (.0066, -.001)], "Eye", c, F_, w, .002); k.P[-1]["small"] = True
    return L
def knight():
    k = Kit("Vharn"); T = k.torso_loft(chest=1.13, waist=1.08); k.undersuit((["ClothC", "Mail", "Leather2"], lambda V: np.where((np.abs(V[:, 0]) > .440) | ((np.abs(V[:, 0]) > .36) & (V[:, 2] < 1.035)), -1, np.where(V[:, 2] > 1.56, -1, np.where(np.abs(V[:, 0]) > .435, 2, np.where((V[:, 2] > 1.30) | (np.abs(V[:, 0]) > .24), 1, np.where(V[:, 2] < .93, 2, 0)))))), .005); k.gloves("Leather2", .085); M = "Metal"
    k.cuirass(T, mat=M, flutes=False, plackart=True, shoulder=False, keel=.024); k.fauld(mat=M, zs=(1.062, 1.014, .966, .918), flare=.030, last=0, r0=.010); k.tasset(.925, .640, -58, 82, off=.066, mat=M, flutes=0, point=.020, band=0); k.legs(mat=M, wing=.050, boss=True, flutes=False); k.sabatons(mat=M, wide=.006, tall=.004); k.gorget(mat=M, n=2, flare=.075, top=1.560)
    k.pauldron(1.42, mat=M, side="l", n=5, flutes=False, haute=.085); domes = k.coat("pauldron", .008); q = len(k.P); k.pauldron(1.24, mat=M, side="r", n=5, flutes=False); k.arms(mat=M, flutes=False, wing=.054); k.gauntlets(mat=M, cuff=.030); k.padded("Mail"); q = len(k.P); H = helm(k)
    for p in k.P[q:]: p["V"] = A(0, -.012, 1.560) + (p["V"] - A(0, -.012, 1.560)) * .895
    k.coif([(1.630, -.010, .088, .095, .083), (1.600, -.006, .092, .104, .088), (1.560, -.004, .120, .124, .114), (1.520, -.002, .166, .150, .160), (1.470, -.002, .205, .176, .200)])
    # Drowned cloth from the hips.
    hips = k.bvh([p for p in k.P if p["by"] in ("cuirass", "legs")]); E = k.envelope(-.006); w0 = k.skirtw(.97, .930, .70)
    G = k.drapery(E, .960, .44, off=.002, spread=.026, folds=19, amp=(.003, .028), nu=420, nv=74, seed=5, start=.30, vary=.7, tree=hips, gap=.012); k.cloth(G, "ClothC", w0, closed=True, edges="", hem=0, wr=.0026, torn=rags(3, .50, 30, True), fray=300, size=.0056, dirt=mud(.20, .60, 3)); b = k.bvh([p for p in k.P if p["by"] in ("cuirass", "fauld", "knight", "tasset", "cloth")])
    # Chains: two turns around the waist, one across the chest, the end around the left forearm.
    wr = k.bvh([p for p in k.P if p["by"] in ("cuirass", "fauld")])
    for z, r, tl in ((1.075, .0150, .05), (1.040, .0150, -.06)): P, N = k.hoop(wr, (0, -.012, z), n=361, off=.0060, tilt=lambda d, tl=tl: A(0, 0, tl * d[0]), wide=.014); k.chain(np.concatenate([P[20:], P[:21]])[::6], r, "Rust", k.CW, hook=False)
    pl = k.bvh([p for p in k.P if p["by"] in ("cuirass", "gorget")]); k.chain(k.laid(pl, curve([(.170, -.150, 1.455), (.090, -.250, 1.360), (-.020, -.260, 1.255), (-.120, -.220, 1.150), (-.175, -.130, 1.085)], 60), lift=.014), .0150, "Rust", k.CW, hook=False)
    P, N = k.hoop(b, (0, -.012, 1.045), n=361, off=.010, wide=.02)
    for a_, d_ in ((42, .30), (52, .22), (318, .26)): p = P[a_]; n_ = unit(N[a_] * [1, 1, 0]); k.chain([p, p + n_ * .030 - UP * .07, p + n_ * .034 - UP * d_ * .6, p + n_ * .030 - UP * d_], .0125, "Rust", w0, hook=False)
    W = k.fore; a_ = np.linspace(0, 2 * PI * 3.6, 200); vv = np.linspace(.30, .86, 200); C = np.array([W([x % (2 * PI)], [y], .0290)[0, 0] for x, y in zip(a_, vv)]); links_(k, C, .0125, "Rust", {"lowerarm_l": 1.})
    # The sea cloak: heavy canvas, gathered on two rings, torn by the years; a roll of rope at its top.
    tr = k.bvh([p for p in k.P if p["by"] in ("cuirass", "gorget", "fauld", "legs", "knight", "pauldron", "cloth")]); G, pins = k.cloak(z=1.470, length=1.30, tree=tr, pin=(.150, .100, 1.520), corner=(.240, .150, 1.430), seed=8, spread=.16, folds=12, amp=(.012, .078), nu=380, nv=150); cw = k.capew(); hol = moth(14, 5, .30, .95); k.cloth(G, "ClothA", cw, edges="", hem=0, wr=.0034, torn=rags(12, .42, 15), tear=lambda u, v, G_: hol(u, v, G_), fray=420, size=.0062, thick=.0050, dirt=mud(.14, .70, 6)); cl = k.P[-1]
    for u_, v_, u2, v2, m_, s_ in ((.30, .34, .42, .45, "ClothB", 4), (.60, .30, .70, .41, "ClothC", 6)): patch(k, u_, u2, v_, v2, m_, cw, s_)
    top = G[:, 0]; k.roll(top[6:-6:4] + UP * .010, .024, "Rope", k.CW, 40)
    for p in pins: k.chain(k.laid(pl, curve([p + (0, -.02, .004), (p[0] * .92, -.10, 1.480), (p[0] * .62, -.205, 1.410)], 30), lift=.010), .0095, "Rust", k.CW, hook=False)
    corrode(k, .0011, .0024, .44, .22)
    # What the sea left: shells and weed.
    def pts(by, f): V = np.concatenate([p["V"] for p in k.P if p["by"] in by and len(p["V"]) > 400]); N = np.concatenate([normals(p) for p in k.P if p["by"] in by and len(p["V"]) > 400]); g = f(V) & ((N * (V - A(0, -.01, 0))).sum(1) > 0); return V[g], N[g]
    V, N = pts(("pauldron",), lambda V: (V[:, 0] > .16) & (V[:, 2] > 1.40)); barnacles(k, V, N, 48, {"clavicle_l": .55, "upperarm_l": .45}, (.0042, .0130), 3, 4, .070); weeds(k, V[V[:, 2] < 1.46], {"clavicle_l": .4, "upperarm_l": .6}, 5, 11)
    V, N = pts(("legs",), lambda V: (V[:, 0] < -.05) & (V[:, 2] < .42) & (V[:, 2] > .14)); barnacles(k, V, N, 26, "calf_r", (.0040, .0110), 6, 3, .070); V, N = pts(("helm",), lambda V: (V[:, 0] < -.055) & (V[:, 2] > 1.60) & (V[:, 1] < .06)); barnacles(k, V, N, 26, "head", (.0034, .0090), 9, 2, .050); V, N = pts(("helm",), lambda V: (np.abs(V[:, 0]) > .06) & (V[:, 2] > 1.70) & (V[:, 2] < 1.76)); weeds(k, V, "head", 5, 5, (.10, .24), (.007, .014))
    V, N = pts(("cuirass",), lambda V: (V[:, 1] < -.05) & (V[:, 2] < 1.16) & (V[:, 2] > 1.10)); barnacles(k, V, N, 22, k.CW, (.0036, .0090), 12, 2, .055); weeds(k, np.array([P[i] for i in (60, 75, 300, 330, 20, 200)]), w0, 9, 3, (.18, .42), (.012, .024), .036)
    k.battle(("cuirass", "pauldron", "arms", "legs", "fauld"), 34, 40, seed=8, ln=(.03, .080), wd=(.0009, .0019), size=(.018, .050), deep=(.0020, .0056), gate=lambda c_, n_: n_[1] < .30); return k
def make(a):
    k = knight(); tr = k.slot("Trim"); m2 = k.slot("Metal2")
    for p in k.P: p["M"] = np.where(np.asarray(p["M"]) == tr, m2, p["M"])  # No gold but the stitches.
    k.cull(); k.settle(); k.tuck_in("A_Idle_Vharn"); by = {}
    for p in k.P: by[p["by"]] = by.get(p["by"], 0) + int((np.asarray(p["T"]) - 2).sum())
    print("@@ before", sorted(by.items(), key=lambda x: -x[1])[:24]); thin(k, dict(knight=.14, gloves=.10, gauntlets=.17, sabatons=.20, sole=.2, undersuit=.13, cuirass=.15, legs=.15, fauld=.25, helm=.24, pauldron=.26, arms=.20, gorget=.25, coif=.5, padded=.25, tasset=.25, tongue=.12, patch=.2, chain=.40, links_=.40, gash=.30, roll=.45, barnacles=.6)); ob = k.finish(ao="--draft" not in a)
    for f, v, s in (("full", FULL, (700, 1000)), ("head", HEAD, (700, 700)), ("close", CLOSE, (800, 800)), ("hand", HAND, (600, 600)), ("feet", FEET, (600, 600))):
        if f == "full" or "--" + f in a: look([ob], f"{WORK}m_{f}.jpg", v, colors=B, size=s)
    if "--export" in a: k.export()
    if "--pose" in a:
        q = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", q); put(ob, k.pose("A_Idle_Vharn")); look([ob], f"{WORK}m_pose.jpg", ((-14, 4), (60, 6), (166, 6)), colors=B, size=(800, 1000)); put(ob, q)
def put(ob, V): ob.data.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); ob.data.update()
sys.path.insert(0, ROOT + "/Tools"); B = tints("Vharn"); B.update(Crack=(1, .5, .12, 0, .5), Suture=(.95, .62, .2, 1, .3), Eye=(1, .55, .15, 0, .4))
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--arm" in a: arms_out(a)
    else: make(a)
