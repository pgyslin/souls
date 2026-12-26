"""Sword and shield of Theodoric. The shield keeps the scanned relief of the crowned king; three broken pieces of it fly away in phase 2. Usage: boss_Theodoric_arms.py [--draft]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arsenal import *
from boss_Theodoric import heal, blur, read, thin, WORK, King
P_ = np.load(f"{SCANS}theodoric_parts.npz")

def sword(k):
    """Royal longsword of bronze: broad hollow blade with a fuller that will glow, guard with lily ends, crowned pommel."""
    n0 = len(k.P); k.blade(.115, 1.22, lambda t: .0370 * (1 - .40 * t) * min(1, max(0, (1 - t) / .14)) ** .80, lambda t: .0078 * (1 - .40 * t), fuller=.30, fl=(.02, .72), nick=.14, mat="Blade", edge=.22, n=110)
    for p in k.P[n0:]: x = np.abs(p["V"][:, 0]); p["a"][1] = np.maximum(p["a"][1], .9 * np.exp(-(x / .0075) ** 2) * smooth(1.10, .90, p["V"][:, 2]) + .35 * smooth(.6, 1.22, p["V"][:, 2]) * np.exp(-(x / .02) ** 2))
    k.blade(.100, .175, lambda t: .0400 * (1 - .18 * t), lambda t: .0098, "Trim", 10, fl=(2, 3), edge=.10)
    c = lambda x: .092 + .040 * abs(x / .155) ** 2.2; k.bar([(x, 0, c(x)) for x in np.linspace(-.155, .155, 11)], .027, .026, "Metal", lambda t: 1.15 - .45 * abs(t) ** .8, 70)
    for e in (-1, 1):
        q = A(e * .158, 0, .134); k.turned([(.0002, .040), (.007, .030), (.0125, .015), (.0100, .002), (.0150, -.004), (.0135, -.011), (.007, -.014)], "Trim", 24, q, (e * .7, 0, .7)); k.gem((0, e * .0200, .095), (0, e, 0), .0115, "Gem", 10)
        for s_ in (-1, 1): k.tube(curve([q, q + A(e * .012, 0, .010) + A(0, s_ * .010, 0), q + A(e * .020, s_ * .022, .006), q + A(e * .014, s_ * .028, -.006)], 14), np.linspace(.0050, .0016, 14), "Trim", "root", 8)
    k.grip(-.105, .078, .0150, mat="Leather", turns=17); k.turned([(.010, -.110), (.0165, -.115), (.0145, -.123)], "Trim", 24)
    k.turned([(.0140, -.122), (.0290, -.134), (.0335, -.152), (.0290, -.170), (.0150, -.182), (.0002, -.184)], "Metal", 40)
    for a in np.linspace(0, 2 * PI, 7)[:-1]: d = A(math.cos(a), math.sin(a), 0); k.turned([(.0002, .0185), (.0050, .0140), (.0065, .0050), (.0055, -.004)], "Trim", 12, A(0, 0, -.170) + d * .0270, unit(d * .5 + A(0, 0, -1)))
def outline():
    """Edges of the scanned shield, row by row, on the side of the hook as well."""
    R = P_["shield"]; u, z = np.linspace(-.20, .20, R.shape[0]), np.linspace(.24, 1.04, R.shape[1]); ok = ~np.isnan(R); lo, hi = np.full(len(z), np.nan), np.full(len(z), np.nan); m = R.shape[0] // 2
    for j in range(len(z)):
        if not ok[m - 6:m + 6, j].any(): continue
        c = np.nonzero(ok[:, j])[0]; lo[j] = u[c[0]]; i = m
        while i < len(u) - 1 and ok[i:i + 6, j].any(): i += 1
        hi[j] = u[i]
    g = (z > .46) & (z < .955) & ~np.isnan(lo); zl, a, b = z[g], lo[g], hi[g]; t = np.linspace(.345, .46, 24)[:-1]; e = ((t - .345) / (.46 - .345)) ** .62; tip = (a[0] + b[0]) / 2 + .0; sm = lambda q, n=11: np.convolve(np.pad(q, n // 2, mode="edge"), np.ones(n) / n, "valid"); return np.r_[t, zl], np.r_[tip + (a[0] - tip) * e, sm(a)], np.r_[tip + (b[0] - tip) * e, sm(b)]
def shield(k):
    R = P_["shield"]; zs, lo, hi = outline(); Z0, Z1 = zs[0], .952; s_ = 1.46; med = np.nanmedian(R); gu, gz = np.linspace(-.20, .20, R.shape[0])[:, None], np.linspace(.24, 1.04, R.shape[1]); R = heal(R, (R > med + .040) | (R < med - .050) | (gu < np.interp(gz, zs, lo) + .012) | (gu > np.interp(gz, zs, hi) - .012), loop=False, n=700); R = np.where(np.arange(R.shape[1])[None] / (R.shape[1] - 1) * .8 + .24 > .93, blur(R, 30, False), R); cz = .715; D = lambda u, z: read(R, (u + .2) / .4 * (R.shape[0] - 1), (z - .24) / .8 * (R.shape[1] - 1), False)
    flat = blur(R, 160, False)
    def S(u, v, o=0.):
        z = lerp(Z1, Z0 + .002, np.asarray(v, float)); a, b = np.interp(z, zs, lo), np.interp(z, zs, hi); x = a[None] + (b - a)[None] * np.asarray(u, float)[:, None]; zz = z[None] + .012 * np.sin((x + .2) / .4 * PI) * smooth(.80, .95, z)[None]; mid_ = (np.interp(.7, zs, lo) + np.interp(.7, zs, hi)) / 2; y = .112 + (D(x, zz) - med) * s_ - 1.05 * (x - mid_) ** 2 * s_ + o; return np.stack(np.broadcast_arrays(-(x - mid_) * s_, y, (zz - cz) * s_), -1)
    p = k.sheet(S, "Metal", "root", band=.022, trim="Trim", bandh=.0030, roll=.0050, size=.0026, thick=.0110, back="full", lining="Metal2", dents=.0004, out=A(0, -.6, 0), probe=80); p["keep"] = 38000; net = k.last; k.rivets("u", .013, .060, .0062, "Rivet", "root"); k.last = net; k.rivets("U", .013, .060, .0062, "Rivet", "root"); k.last = net
    G = S(np.linspace(0, 1, 60), np.linspace(0, 1, 90)).reshape(-1, 3); bk = lambda x, z: float(G[((G[:, 0] - x) ** 2 + (G[:, 2] - z) ** 2).argmin()][1]) - .013
    k.lines = []
    for i, P in enumerate(([(.02, .30), (.16, .36), (.30, .34), (.44, .44), (.52, .40)], [(.98, .52), (.80, .50), (.66, .43), (.52, .40)], [(.52, .40), (.46, .54), (.55, .66), (.47, .80)])): k.last = net; King.crack(k, S, P, "root", .0052, seed=70 + i)
    k.last = net; k.holds(bk)
def side(c):
    """Which broken piece a point of the shield belongs to."""
    x, z = c[:, 0], c[:, 2]; return np.where(z > .20 - .10 * np.sign(x) * np.minimum(np.abs(x), .1) + .02 * np.sin(x * 40), 0, np.where(x > .015 * np.sin(z * 30), 1, 2))
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; clear(); meta = {}; obs = []
    B = dict(Metal=(.16, .085, .038, 1, .36), Metal2=(.10, .055, .028, 1, .42), Trim=(.62, .38, .13, 1, .30), Blade=(.42, .27, .13, 1, .25), Crack=(.01, .006, .004, 0, .9), Suture=(.9, .62, .2, 1, .25), Leather=(.09, .05, .025, 0, .5))
    for i, (part, fn) in enumerate((("Weapon", sword), ("Shield", shield))):
        k = Gear("Theodoric", part); fn(k); k.P = [p for p in k.P if not (len(np.unique(p["M"])) <= 2 and {k.mats[m].split("_")[-1] for m in np.unique(p["M"])} & {"CrackOpen", "CrackLip"})]; thin(k, dict(holds=.6)); ob = k.finish_arm("--draft" not in a); n = f"SM_Theodoric_{part}"; left = part == "Shield"; V = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3); Q = V * ([1, -1, -1] if left else [-1, -1, 1]) + ([.098, .016, 0] if left else [-.098, -.016, 0]); put = lambda o, q: (o.data.vertices.foreach_set("co", q.astype(np.float32).ravel()), o.data.update())
        ob.name = n; put(ob, Q); export_static(ob, f"{ROOT}/ArtSource/Export/{n}.fbx"); meta[n] = dict(folder="/Game/Meshes/Weapons", nanite=True, collision="none"); print("@@", n, np.round(np.ptp(V, 0), 2)); put(ob, V)
        if left:
            fc = np.empty(len(ob.data.polygons) * 3, np.float32); ob.data.polygons.foreach_get("center", fc); w = side(fc.reshape(-1, 3))
            for j in range(3):
                me = ob.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if w[f.index] != j], context="FACES"); bm.to_mesh(me); bm.free(); m = f"SM_Theodoric_Shard{j + 1}"; o = bpy.data.objects.new(m, me); bpy.context.collection.objects.link(o); export_static(o, f"{ROOT}/ArtSource/Export/{m}.fbx"); meta[m] = dict(folder="/Game/Meshes/Weapons", nanite=True, collision="none"); print("@@", m, len(me.polygons)); bpy.data.objects.remove(o)
        put(ob, V + [i * 1.0 - .5, 0, 0]); obs.append(ob)
    json.dump(meta, open(f"{ROOT}/ArtSource/Export/Theodoric.json", "w"), indent=1)
    look(obs, f"{WORK}arms.jpg", ((180, 5, (0, 0, .25), 1.75), (0, 5, (0, 0, .25), 1.75), (165, 6, (.5, 0, 0), 1.05)), colors=B, size=(1000, 900))
