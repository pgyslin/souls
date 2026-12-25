"""Buildings, machines and ruins of the Val Cousu. Usage: environment.py [--view] [name ...] (metres, front towards -Y)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from envkit import *
S, C = math.sin, math.cos; TAU = 2 * PI; DEEP = -1.8
def merlons(e, a, b, z, off, mat="Brick", gap=1.9):
    a, b = np.array([*a, 0.]), np.array([*b, 0.]); d = b - a; L = np.linalg.norm(d); d /= L; o = np.array([-d[1], d[0], 0]); n = int(L / gap); R = np.stack([d, o, [0, 0, 1]])
    for q in (-1, 1):
        for i in range(n):
            if e.r.random() < .12: continue
            for j in range(2): e.blocks([a + d * ((i + .5) * L / n) + o * q * off + [0, 0, z + .25 + .5 * j]], [(1.05 - .04 * j, .42, .49)], R[None], mat)
        e.blocks([a + d * ((i + .5) * L / (2 * n)) + o * q * off + [0, 0, z - .16] for i in range(2 * n)], (L / (2 * n) - .02, .55, .3), np.repeat(R[None], 2 * n, 0), "Stone")
def paving(e, x0, x1, y0, y1, z, mat="Slab", s=1.1, gap=0., th=.35):
    c, z_ = [], []; y = y0
    while y < y1 - .1:
        h = min(s * e.r.uniform(.75, 1.2), y1 - y); x = x0
        while x < x1 - .1:
            w = min(s * e.r.uniform(.8, 1.7), x1 - x)
            if e.r.random() >= gap: c.append((x + w / 2, y + h / 2, z - th / 2 + e.r.uniform(-.02, .02))); z_.append((w - .025, h - .025, th))
            x += w
        y += h
    e.blocks(c, z_, None, mat, jit=.004, tilt=.35, bevel=.025)
def slit(xs, z0, z1, hw=.16): return lambda u, v, a, b: any(abs(u - x) < hw + a * .55 and z0 < v < z1 for x in xs)
def WallStraight(e): e.flat((-5, 0), (5, 0), DEEP, 7 - DEEP, thick=1.7, hole=lambda u, v, a, b: abs(u - 5) < .2 + a * .4 and 4.4 < v < 6.2); paving(e, -5, 5, -.85, .85, 7.05); merlons(e, (-5, 0), (5, 0), 7, .72); [e.block((x, y, .4), (.9, .7, 4.4), "Stone", pitch=0) for x in (-4.6, 4.6) for y in (-1.05, 1.05)]
def WallBroken(e):
    top = lambda u: 8.6 - 5.6 * math.exp(-((u - 6.4) / 2.0) ** 2) + .8 * S(u * 2.1); e.flat((-5, 0), (5, 0), DEEP, 8.6, thick=1.7, top=top); [e.rocks((1.4 + x, y, 0), 2.4, 46, (.8, .5, .42)) for x, y in ((0, -1.9), (.4, 1.9))]
def Tower(e, broken=False):
    r = 4.2; H = 13; top = (lambda u: 11.5 - 7 * max(0, S(u / r + .6)) ** 2 + .6 * S(u * 1.7)) if broken else None
    e.arc((0, 0), r, DEEP, H - DEEP, 0, TAU, hole=slit([r * (i + .5) * TAU / 6 for i in range(6)], 6.5, 8.3), top=top); e.arc((0, 0), r - .75, DEEP, H - DEEP - .6, 0, TAU, "BrickDark", -1, top=top); e.lathe([(r - .3, DEEP), (r - .35, (3 if broken else H - .3))], "StoneDark", n=28); e.arc((0, 0), r + .35, DEEP, 1.3 - DEEP, 0, TAU, "Stone", bh=.6, bw=1.2)
    if broken: a = np.linspace(-1.9, .7, 5); [e.rocks((C(x) * 5.2, S(x) * 5.2, 0), 2.2, 40, (.85, .5, .42)) for x in a]; return
    for i in range(22): a = TAU * i / 22; R = rot(math.degrees(a)).T[None]; q = np.array([C(a), S(a), 0]); e.blocks([q * (r + .15) + [0, 0, H - .5]], [(1.0, .42, .7)], R, "Stone"); e.blocks([q * (r + .32) + [0, 0, H + .1], q * (r + .32) + [0, 0, H + .55]], [(.5, 1.18, .5), (.5, 1.18, .5)], np.repeat(R, 2, 0), "Brick"); 
    for i in range(11): a = TAU * i / 11; q = np.array([C(a), S(a), 0]); e.blocks([q * (r + .32) + [0, 0, H + 1.05 + .45 * j] for j in range(2)], (.48, 1.15, .44), np.repeat(rot(math.degrees(a)).T[None], 2, 0), "Brick")
    e.lathe([(0, H + .2), (r, H + .2)], "Slab", n=28)
    for j in range(17):  # Slate roof, row by row.
        t = j / 17; rr = 3.9 * (1 - t) + .05; n = max(5, int(TAU * rr / .55)); a = (np.arange(n) + .5 * (j % 2)) * TAU / n; sl = math.degrees(math.atan2(6.4, 3.9)); e.blocks(np.stack([np.cos(a) * rr, np.sin(a) * rr, np.full(n, H + 1.9 + 6.4 * t)], 1), (.06, TAU * rr / n * 1.02 + .02, .62), [(rot(math.degrees(x)) @ rot(0, 90 - sl - 6)).T for x in a], "Roof", rough=.006, bevel=.012)
    e.lathe([(3.7, H + 1.7), (.0, H + 8.2)], "StoneDark", n=24); e.tube([(0, 0, H + 8), (0, 0, H + 10.2)], [.07, .01], "DarkSteel")
def TowerBroken(e): Tower(e, True)
def archway(e, x0, w, z0, h, y, depth, mat="Stone", n=11):
    """Voussoirs over an opening of width w whose straight part ends at h."""
    for i in range(n): a = PI * (i + .5) / n; r = w / 2 + .32; e.block((x0 + C(a) * r, y, z0 + h + S(a) * r), (.66, depth, PI * r / n - .02), mat, 0, -math.degrees(a), jit=.01)
    for q in (-1, 1): e.blocks([(x0 + q * (w / 2 + .32), y, z0 + .3 + .6 * j) for j in range(int(h / .6))], (.68, depth, .58), None, mat)
def arch_hole(x0, w, h): return lambda u, v, a, b: abs(u - x0) < w / 2 + .35 + a * .6 and (v + DEEP < h or (abs(u - x0) - a * .4) ** 2 + (v + DEEP - h) ** 2 < (w / 2 + .5) ** 2)
def Gate(e):
    e.flat((-8, 0), (8, 0), DEEP, 11 - DEEP, thick=3.4, hole=arch_hole(8, 5, 4)); archway(e, 0, 5, 0, 4, 0, 3.7); merlons(e, (-8, 0), (8, 0), 11, 1.55); paving(e, -8, 8, -1.6, 1.6, 11.05); paving(e, -2.6, 2.6, -2.4, 2.4, .06)
    for x in (-1, 1): e.arc((x * 7.2, -1.2), 2.3, DEEP, 13.5 - DEEP, 0, TAU, hole=slit([2.3 * 4.7], 7, 8.6)); e.lathe([(1.9, DEEP), (1.9, 13.3)], "StoneDark", (x * 7.2, -1.2, 0), 20); [e.blocks([(x * 7.2 + C(a) * 2.45, -1.2 + S(a) * 2.45, 13.7 + .45 * j) for j in range(1 + i % 2 * 2)], (.5, .95, .45), np.repeat(rot(math.degrees(a)).T[None], 1 + i % 2 * 2, 0)) for i, a in enumerate(np.linspace(0, TAU, 17)[:-1])]
    for i in range(9): x = -2.2 + .55 * i; e.tube([(x, -.6, 4.4), (x, -.6, 4.55), (x, -.6, 7.2)], [.0, .07, .055], "Rust", 8)
    for z in (5.0, 5.7, 6.4): e.tube([(-2.6, -.6, z), (2.6, -.6, z)], .05, "Rust", 8)
    for x in (-3.9, 3.9): banner(e, x, -1.95, 9.8, 1.5, 4.6)
def banner(e, x, y, z, w, h, mat="ClothRed"):
    u, v = np.meshgrid(np.linspace(-.5, .5, 13), np.linspace(0, 1, 26), indexing="ij"); cut = 1 - .13 * np.abs(np.sin(u * 9)) - .1 * (np.abs(u) < .1); G = np.stack([x + u * w * (1 - .06 * v), y - .06 - .09 * np.sin(u * 8 + v * 3) * v, z - v * h * cut], -1); c = np.zeros((13 * 26, 4)); c[:, 1] = .85; c[:, 3] = (v ** 1.5 * .25).ravel(); e.grid(G, mat, 0, 1, False, c); e.tube([(x - w * .6, y - .05, z), (x + w * .6, y - .05, z)], .045, "Brass", 8)
def Keep(e):
    top = lambda u: 19 - DEEP - 5.5 * math.exp(-((u - 25) / 4.) ** 2) + .5 * S(u * 1.3) * (u > 18)
    e.flat((-15, 0), (15, 0), DEEP, 19 - DEEP, thick=3.2, top=top, hole=lambda u, v, a, b: arch_hole(15, 6, 6.5)(u, v, a, b) or slit([4, 26], 11, 14.5, .4)(u, v, a, b)); archway(e, 0, 6, 0, 6.5, 0, 3.6, n=13); archway(e, 0, 7.6, 0, 6.6, -1.3, .8, "StoneDark", 15)
    for x in (-13.5, -7.5, 7.5, 13.5): [e.blocks([(x, -2.0 + .11 * j * (1 if j < 13 else 1.0) * .5, DEEP + .5 + .9 * j)], [(1.7, 2.6 - .11 * j, .88)], None, "Stone", rough=.03) for j in range(18 if x < 10 else 9)]
    for s in (-1, 1):  # Bronze doors, forced open.
        for i in range(5): e.block((s * (3.0 + .06 * i), -1.5 - .55 * i, 3.2), (.12, .53, 6.4), "Wood", s * 6, bevel=.02); 
        for z in (1, 3, 5): e.tube([(s * 3.1, -1.2, z), (s * 3.35, -4.1, z)], .07, "Brass", 8)
    e.block((0, .9, 4), (6.4, .5, 10), "Black", bevel=.02); e.rocks((9.5, -3.5, 0), 3.2, 70, (1.0, .6, .5))
    for x in (-5.6, 5.6): banner(e, x, -1.75, 14, 2.0, 7)
    c = np.array([0, -1.9, 12.8]); gear(e, c, 2.1, .4, "Brass", 24); e.ball(c + [0, -.35, 0], (.75, .3, .75), "GlowGold"); anchor(e, c + np.array([0, -.5, -.1]), 3.6, "Gold")
def gear(e, c, r, d, mat, teeth=20, axis="y"):
    a = np.linspace(0, TAU, teeth * 8 + 1); R = r * (1 + .11 * (np.sin(a * teeth) > 0)); G = []
    for y, q in ((d / 2, .42), (d / 2, .50), (d * .3, .52), (d * .3, .78), (d / 2, .80), (d / 2, 1), (-d / 2, 1), (-d / 2, .80), (-d * .3, .78), (-d * .3, .52), (-d / 2, .50), (-d / 2, .42), (d / 2, .42)): G.append(np.stack([np.cos(a) * R * q, np.full_like(a, y), np.sin(a) * R * q], -1))
    G = np.array(G); G = G if axis == "y" else G[..., [0, 2, 1]] * [1, -1, 1]; e.grid(G + np.asarray(c), mat, .7, .5, axis == "y")
    for i in range(6): b = TAU * i / 6; p = np.array([C(b), 0, S(b)]) if axis == "y" else np.array([C(b), S(b), 0]); e.tube([np.asarray(c) + p * r * .1, np.asarray(c) + p * r * .5], r * .07, mat, 8)
    e.ball(c, (r * .2, d * .7, r * .2) if axis == "y" else (r * .2, r * .2, d * .7), mat)
def anchor(e, c, h, mat, chain=0):
    c = np.asarray(c, float); k = h / 10; e.tube([c + [0, 0, -4.4 * k], c + [0, 0, 4.0 * k]], [.42 * k, .34 * k], mat, 14); t = np.linspace(-1, 1, 41); A = np.stack([t * 3.4 * k, t * 0, (-4.6 + 2.9 * np.abs(t) ** 2.1) * k], 1); e.tube(c + A, np.interp(np.abs(t), [0, 1], [.52, .26]) * k, mat, 14); e.tube([c + [-1.7 * k, 0, 2.9 * k], c + [1.7 * k, 0, 2.9 * k]], .24 * k, mat, 12)
    for s in (-1, 1): e.ball(c + [s * 1.75 * k, 0, 2.9 * k], (.36 * k,) * 3, mat, 14); G = [[c + A[-1 if s > 0 else 0] + np.array([s * (x * w), y, z]) * k for x, y in ((-1, 0), (0, .5), (1, 0), (0, -.5), (-1, 0))] for z, w in ((-1.1, .1), (-.4, .95), (.3, .55), (1.5, .02))]; e.grid(G, mat, .8, 1, True)
    a = np.linspace(0, TAU, 33); e.tube(c + np.stack([np.cos(a) * .85, a * 0, 4.7 + np.sin(a) * .85], 1) * k, .2 * k, mat, 10)
    for i in range(chain): a = np.linspace(0, TAU, 17); q = np.stack([np.cos(a) * .5, a * 0, np.sin(a) * .85], 1) if i % 2 else np.stack([a * 0, np.cos(a) * .5, np.sin(a) * .85], 1); e.tube(c + np.array([.35 * i * S(i * .3), .3 * i, 5.9 + 1.25 * i - .06 * i * i]) * k + q * k, .15 * k, mat, 8)
def Stairs(e): 
    for i in range(12): paving(e, -3, 3, .4 * i, .4 * i + .46, .2 * (i + 1), "Slab", 1.2, th=.6)
    for x in (-3.3, 3.3): [e.block((x, .4 * i + .2, .1 + .2 * i), (.55, .42, 1.6), "Brick") for i in range(12)]
    e.block((0, 2.6, .4), (6, 4.6, 1.2), "StoneDark", bevel=.02)
def Pillar(e, h=7.):
    e.blocks([(0, 0, -.5), (0, 0, .2), (0, 0, .55)], [(1.9, 1.9, 1.2), (1.9, 1.9, .4), (1.6, 1.6, .3)], None, "Stone"); n = int((h - .7) / .8)
    for i in range(n): 
        a = np.linspace(0, TAU, 65); r = .58 * (1 - .012 * i) * (1 - .06 * np.abs(np.sin(a * 8))); ox, oy = e.r.normal(size=2) * .02; z = .7 + .8 * i; e.grid(np.array([np.stack([np.cos(a) * r * q + ox, np.sin(a) * r * q + oy, np.full(65, z + dz)], -1) for dz, q in ((0, .0), (0, .95), (.03, 1), (.77, 1), (.79, .95), (.79, 0))]), "Stone", .6, .5, True)
    if h > 6: e.blocks([(0, 0, .7 + .8 * n + .15), (0, 0, .7 + .8 * n + .5)], [(1.5, 1.5, .35), (1.9, 1.9, .4)], None, "Stone")
def PillarBroken(e): Pillar(e, 3.6); e.rocks((.4, -1.2, 0), 1.3, 14, (.7, .5, .5), "Stone"); [e.tube([(1.2 + .8 * i, -1.6 - .5 * i, .5), (1.9 + .8 * i, -1.95 - .5 * i, .5)], .52, "Stone", 20) for i in range(2)]
def ArchRuin(e):
    e.flat((-4, 0), (4, 0), DEEP, 8 - DEEP, thick=1.3, hole=arch_hole(4, 3.6, 3.4), top=lambda u: 9.4 - .13 * (u - 3) ** 2 + .5 * S(u * 3) - 3 * max(0, u - 6)); archway(e, 0, 3.6, 0, 3.4, 0, 1.5); e.rocks((3.6, -1.4, 0), 1.6, 26, (.8, .5, .42))
def Plaza(e): paving(e, -5, 5, -5, 5, .12, gap=.07); [e.rocks((x, y, .05), .8, 6, (.4, .3, .2), up=.05) for x, y in e.r.uniform(-4, 4, (3, 2))]
def disc(e, R, mat, inlay=None, z=.14):
    r = 1.6
    e.lathe([(0, z), (1.6, z), (1.6, z - .4)], inlay or mat, n=32)
    while r < R - .1:
        h = min(e.r.uniform(1.1, 1.6), R - r); n = max(8, int(TAU * (r + h / 2) / e.r.uniform(1.3, 1.9))); a = (np.arange(n) + e.r.random()) * TAU / n; k = e.r.random(n) > .03 + .05 * (r > R * .8); e.blocks(np.stack([np.cos(a) * (r + h / 2), np.sin(a) * (r + h / 2), np.full(n, z - .2) + e.r.uniform(-.02, .02, n)], 1)[k], (h - .03, TAU * (r + h / 2) / n - .03, .4), np.array([rot(math.degrees(x)).T for x in a])[k], mat if int(r) % 7 else (inlay or mat), jit=.005, tilt=.3, bevel=.03); r += h
def PlazaRound(e): disc(e, 21, "Slab", "StoneDark"); a = np.linspace(0, TAU, 121); [e.tube(np.stack([np.cos(a) * r, np.sin(a) * r, a * 0 + .15], 1), .06, "Brass", 6) for r in (6.2, 13.1)]; anchor(e, (0, 0, 0), .1, "Brass")
def PlazaTomb(e): disc(e, 23, "StoneDark", "Stone"); a = np.linspace(0, TAU, 121); [e.tube(np.stack([np.cos(a) * r, np.sin(a) * r, a * 0 + .15], 1), .035, "GlowVoid", 6) for r in (5.2, 14.4)]; [e.tube([(C(b) * 5.2, S(b) * 5.2, .15), (C(b) * 14.4, S(b) * 14.4, .15)], .03, "GlowVoid", 6) for b in np.linspace(0, TAU, 8)[:-1]]
def PlazaMetal(e):
    r = 0; e.lathe([(0, .05), (24, .05), (24.3, -.1), (24.3, -2.5)], "RustPlate", n=72, uvk=.5)
    for k in range(8): r0, r1 = 1.8 + 2.8 * k, 4.5 + 2.8 * k; n = 8 + 6 * k; [e.lathe([(r0, .02), (r0 + .05, .14), (r1 - .05, .14), (r1, .02)], "Plate" if e.r.random() > .3 else "RustPlate", n=max(2, 48 // n), a0=TAU * i / n + .05 / r1, a1=TAU * (i + 1) / n - .05 / r1, uvk=.5) for i in range(n) if e.r.random() > .05]
    e.lathe([(0, .3), (1.2, .3), (1.6, .12)], "Brass", n=32); a = np.linspace(0, TAU, 121); e.tube(np.stack([np.cos(a) * 12.9, np.sin(a) * 12.9, a * 0 + .1], 1), .05, "GlowArc", 6)
def House(e):
    t = lambda k: lambda u: 6.6 - 3.4 * abs(S(u * .5 + k)) * (k > 0) + .3 * S(u * 2)
    for i, (a, b) in enumerate((((-4.5, -3.5), (4.5, -3.5)), ((4.5, -3.5), (4.5, 3.5)), ((4.5, 3.5), (-4.5, 3.5)), ((-4.5, 3.5), (-4.5, -3.5)))): e.flat(a, b, DEEP, 6.6, "Wall", thick=.8, depth=.3, bw=.6, bh=.36, top=t(i), hole=(lambda u, v, a, b: abs(u - 4.5) < .8 + a * .5 and v < 4.2) if i == 0 else slit([3.5], 3.2, 4.4, .45))
    for i in range(6): e.tube([(-4.4 + 1.7 * i, -3.6, 4.6), (-4.4 + 1.7 * i + .2, 0, 6.5 - .3 * i), (-4.2 + 1.7 * i, 1.5 - .5 * i, 5.8 - .4 * i)], .14, "Wood", 7)
    e.rocks((2.5, 1, 0), 2.2, 40, (.6, .4, .34), "Wall"); paving(e, -4, 4, -3, 3, .08, "Plank", 1.0, .1, .12)
def Brazier(e): 
    for i in range(3): a = TAU * i / 3; e.tube([(C(a) * .55, S(a) * .55, 0), (C(a) * .2, S(a) * .2, .7), (C(a) * .45, S(a) * .45, 1.25)], .035, "DarkSteel", 8)
    e.lathe([(.05, .85), (.35, .92), (.5, 1.15), (.54, 1.3), (.5, 1.28), (.4, 1.12), (0, 1.05)], "Rust", n=24); [e.block((*(e.r.normal(size=2) * .16), 1.2 + .05 * e.r.random()), (.16, .16, .14), "GlowEmber" if i % 3 else "Black", *e.r.uniform(0, 180, 3), rough=.02) for i in range(26)]; a = np.linspace(0, TAU, 30); e.tube(np.stack([np.cos(a) * .53, np.sin(a) * .53, a * 0 + 1.29], 1), .025, "DarkSteel", 8); [e.tube([(C(b) * .53, S(b) * .53, 1.28), (C(b) * .58, S(b) * .58, 1.5)], [.03, .003], "DarkSteel", 6) for b in np.linspace(0, TAU, 7)[:-1]]
def Crates(e):
    for x, y, z, s, w in ((0, 0, 0, 1.1, 8), (1.25, .2, 0, .95, -14), (.5, .1, 1.1, .9, 25)):
        R = rot(w); 
        for ax in (0, 1):
            for q in (-1, 1):
                for j in range(4): p = np.zeros(3); p[ax] = q * s / 2; p[2] = (j - 1.5) * s / 4; d = np.array([s, s, s / 4 - .012]); d[ax] = .045; e.blocks([R @ p + [x, y, z + s / 2]], [d], R.T[None], "Plank", bevel=.008, jit=.004, rough=.004)
        for q in (-1, 1):
            for r in (-1, 1): e.blocks([R @ np.array([q * s / 2, r * s / 2, 0]) + [x, y, z + s / 2]], [(.09, .09, s + .02)], R.T[None], "Rust", bevel=.01, rough=.003, jit=0)
        e.blocks([R @ np.array([0, (j - 1.5) * s / 4, s / 2]) + [x, y, z + s / 2] for j in range(4)], (s, s / 4 - .012, .045), np.repeat(R.T[None], 4, 0), "Plank", bevel=.008, rough=.004)
    for x, y in ((-1.1, .3), (-1.0, -.6)): e.lathe([(0, 0), (.3, 0), (.37, .3), (.39, .5), (.37, .7), (.3, 1.0), (0, 1.0)], "Plank", (x, y, 0), 18); [e.lathe([(r - .01, z - .035), (r + .012, z - .03), (r + .012, z + .03), (r - .01, z + .035)], "Rust", (x, y, 0), 18) for r, z in ((.35, .18), (.392, .5), (.35, .82))]
def Rubble(e): e.rocks((0, 0, -.1), 2.4, 90, (.85, .55, .45)); e.rocks((0, 0, -.1), 3.2, 80, (.35, .25, .2))
# --- Machines ---
def AnchorDevice(e):
    e.lathe([(0, .30), (1.0, .30), (1.05, .22), (1.45, .20), (1.5, .10), (1.9, .08), (1.95, -.6)], "StoneDark", n=48, uvk=.7); a = np.linspace(0, TAU, 60); [e.tube(np.stack([np.cos(a) * r, np.sin(a) * r, a * 0 + z], 1), w, m, 8) for r, z, w, m in ((1.02, .30, .05, "Brass"), (1.47, .19, .04, "Brass"), (1.25, .215, .022, "GlowGold"))]
    for i in range(3):
        b = TAU * i / 3 + .52; d = np.array([C(b), S(b), 0]); z = np.array([0, 0, 1.]); P = [d * 1.2 + z * .1, d * 1.45 + z * .9, d * 1.35 + z * 2.0, d * .95 + z * 3.0, d * .50 + z * 3.45]; Q = CubicSpline(np.arange(5), P)(np.linspace(0, 4, 26)); e.tube(Q, np.interp(np.linspace(0, 1, 26), [0, .1, .6, 1], [.20, .16, .10, .015]), "DarkSteel", 10, .8); e.tube(Q[2:22] - d * .13, .022, "GlowGold", 6); [e.lathe([(.12, -.05), (.18, -.03), (.18, .03), (.12, .05)], "Brass", Q[j], 14) for j in (4, 9, 14)]
    e.lathe([(0, .55), (.28, .52), (.34, .42), (.42, .30)], "Brass", n=24); e.ball((0, 0, .55), (.16, .16, .10), "GlowGold")
def AnchorCore(e): anchor(e, (0, 0, 0), .9, "Gold"); [e.tube(np.stack([np.cos(a) * r, np.sin(a) * r * C(t), np.sin(a) * r * S(t)], 1), .013, m, 8) for a in [np.linspace(0, TAU, 50)] for r, t, m in ((.52, .3, "Brass"), (.58, 1.3, "Brass"), (.46, 2.2, "GlowGold"))]; e.ball((0, 0, -.02), (.09,) * 3, "GlowGold")
def Pylon(e):
    H = 24; w = lambda z: 2.4 * (1 - z / H) ** 1.2 + .45; K = [0, 3.2, 6.2, 9, 11.6, 14, 16.2, 18.2, 20, 21.8, H]
    for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1)): e.tube([(sx * w(z), sy * w(z), z) for z in [DEEP] * 0 + K], .16, "RustPlate", 6); e.block((sx * w(0), sy * w(0), -.6), (1.4, 1.4, 1.8), "Stone")
    for i in range(len(K) - 1):
        a, b = K[i], K[i + 1]; A, B = w(a), w(b)
        for q in range(4): c, s = C(q * PI / 2), S(q * PI / 2); f = lambda x, k, z: (c * x * k - s * k, s * x * k + c * k, z); e.tube([f(-1, A, a), f(1, B, b)], .07, "Rust", 5); e.tube([f(1, A, a), f(-1, B, b)], .07, "Rust", 5); e.tube([f(-1, B, b), f(1, B, b)], .08, "RustPlate", 5)
    for z, l in ((17.5, 6), (21.5, 4.5)):
        for s in (-1, 1): e.tube([(0, 0, z + .8), (s * l, 0, z)], .12, "RustPlate", 6); e.tube([(0, 0, z - .4), (s * l, 0, z)], .1, "Rust", 6); e.lathe([(.05, -1.5)] + [(.07 + .15 * (j % 2), -1.4 + .1 * j) for j in range(12)] + [(.05, 0)], "Brass", (s * l, 0, z), 14); e.ball((s * l, 0, z - 1.6), (.16,) * 3, "GlowArc", 12)
    e.lathe([(.5, H), (.9, H + .3), (.9, H + .7), (.3, H + 1.2), (.12, H + 3), (0, H + 3.4)], "Brass", n=20); e.ball((0, 0, H + 1.6), (.55,) * 3, "GlowArc", 18)
def CableSpan(e):
    for i in range(9): y, z = e.r.normal(size=2) * .18; e.tube(cable((-20, y * .4, z * .4), (20, y * .3, z * .3), 5 + .5 * e.r.normal(), 40) + np.stack([np.zeros(40), y * 2 * np.sin(np.linspace(0, PI, 40)), np.zeros(40)], 1), e.r.uniform(.05, .13), "Cable", 7)
    P = cable((-20, 0, 0), (20, 0, 0), 5, 15); [e.lathe([(.25, -.12), (.33, -.1), (.33, .1), (.25, .12)], "Brass", P[i], 12, rot(0, 90)) for i in range(1, 14, 2)]
def CableFall(e):
    for i in range(16): x = (i - 8) * .28; e.tube(CubicSpline(np.arange(5), [(x, .8, 0), (x, -.3, .3), (x * 1.2, -.9, -2.5), (x * 1.3 + e.r.normal() * .4, -.8, -7), (x * 1.6 + e.r.normal() * .8, -1.6, -11 - 2 * e.r.random())])(np.linspace(0, 4, 34)), e.r.uniform(.07, .17), "Cable", 8)
def Pipe(e):
    e.tube([(-6, 0, 1.3), (6, 0, 1.3)], 1.15, "RustPlate", 32); [e.lathe([(1.12, -.18), (1.4, -.15), (1.4, .15), (1.12, .18)], "Plate", (x, 0, 1.3), 32, rot(0, 90)) for x in (-5.8, -2, 2, 5.8)]; [e.ball((x, C(a) * 1.32, 1.3 + S(a) * 1.32), (.18, .07, .07), "Brass", 8) for x in (-5.8, -2, 2, 5.8) for a in np.linspace(0, TAU, 13)[:-1]]; [e.block((x, 0, -.4), (.7, 2.4, 1.6), "Stone") for x in (-4, 4)]; e.tube([(-.6, -1.0, 1.9), (-.6, -1.7, 2.3), (-.6, -1.75, 3.1)], .14, "Copper", 10); e.lathe([(.5, 0), (.56, .05), (.5, .1), (.45, .05), (.5, 0)], "Brass", (-.6, -1.75, 3.1), 20)
def PipeEnd(e): e.lathe([(1.15, 0), (1.15, 5), (1.4, 5.02), (1.4, 5.35), (1.0, 5.35), (1.0, 1)], "RustPlate", (0, 0, 1.6), 32, rot(90, 0) @ rot(0, 90)); e.lathe([(0, 0), (1, 0)], "GlowEmber", (0, 3.6, 1.6), 24, rot(0, 0, 90))
def Machine(e):
    e.block((0, 0, 1.9), (7, 4, 4.2), "RustPlate", bevel=.12); e.block((0, 0, -.6), (8, 5, 1.6), "StoneDark"); [e.block((x, -2.05, 1.9), (.25, .25, 4.3), "DarkSteel", bevel=.03) for x in (-3.4, -1.1, 1.1, 3.4)]; [e.block((0, -2.05, z), (7.1, .22, .22), "DarkSteel", bevel=.03) for z in (.25, 3.7)]
    e.lathe([(1.0, 0), (1.05, .35), (.9, .4), (.85, .1), (0, .1)], "Brass", (0, -2.0, 1.95), 32, rot(0, 0, -90)); e.lathe([(0, 0), (.86, 0)], "GlowArc", (0, -2.15, 1.95), 32, rot(0, 0, -90)); [e.block((C(a) * .45, -2.22, 1.95 + S(a) * .45), (.85, .06, .16), "DarkSteel", 0, -math.degrees(a), bevel=.02) for a in np.linspace(0, TAU, 9)[:-1]]
    for x in (-2.25, 2.25): [e.block((x, -2.05, .8 + .32 * i), (1.6, .12, .16), "DarkSteel", roll=30, bevel=.02) for i in range(9)]; e.block((x, -1.98, 2.0), (1.5, .06, 2.8), "GlowEmber", bevel=.02)
    for x, h, r in ((-2.4, 4.8, .6), (.2, 3.4, .45), (2.2, 6.0, .7)): e.lathe([(r, 0), (r, h), (r * 1.25, h + .05), (r * 1.25, h + .4), (r * .9, h + .4), (r * .9, h - 1)], "RustPlate", (x, .4, 3.9), 24); e.lathe([(r + .01, 1), (r + .1, 1.05), (r + .1, 1.3), (r + .01, 1.35)], "Brass", (x, .4, 3.9), 24)
    [e.tube(CubicSpline(np.arange(4), [(3.4, -1.2 + .6 * i, 3), (4.4, -1.2 + .6 * i, 3.2), (4.8, -1.4 + .6 * i, 1.5), (5.4, -1.7 + .7 * i, -.6)])(np.linspace(0, 3, 16)), .14, "Cable", 8) for i in range(5)]
def GiantGear(e): gear(e, (0, 0, 3.4), 7.2, 1.3, "RustPlate", 22); gear(e, (0, -.1, 3.4), 4.2, 1.5, "Brass", 16)
def Coil(e):
    e.lathe([(0, .8), (2.2, .8), (2.6, .4), (2.8, -1.4)], "StoneDark", n=32); e.lathe([(1.5, .8), (1.7, 1.0), (1.5, 1.4), (.9, 1.6), (.8, 8.2), (1.3, 8.5)], "Plate", n=32); a = np.linspace(0, TAU * 22, 700); e.tube(np.stack([np.cos(a) * 1.02, np.sin(a) * 1.02, 1.8 + a / a[-1] * 6.2], 1), .10, "Copper", 7, .8)
    b = np.linspace(0, TAU, 60); [e.tube(np.stack([np.cos(b) * r, np.sin(b) * r, b * 0 + z], 1), w, "Brass", 14) for r, z, w in ((1.7, 8.8, .35), (1.2, 9.4, .22))]; e.ball((0, 0, 9.9), (.8,) * 3, "GlowArc", 24); [e.tube(CubicSpline(np.arange(4), [(C(q) * 2.0, S(q) * 2, .9), (C(q) * 1.9, S(q) * 1.9, 3), (C(q) * 1.6, S(q) * 1.6, 6), (C(q) * 1.4, S(q) * 1.4, 8.6)])(np.linspace(0, 3, 16)), .11, "Cable", 8) for q in np.linspace(0, TAU, 7)[:-1]]
def Hull(e):  # Broken rib cage of a ship that crossed between worlds.
    for i in range(11):
        t = i / 10; r = 6.5 * S(PI * (.18 + .70 * t)) + .8; x = -15 + 3 * i; a = np.linspace(-.25 if i % 3 else .3, PI + (.25 if i % 2 else -.5), 30); e.tube(np.stack([np.full(30, x), np.cos(a) * r, 5.2 - np.sin(a) * (r + .6)], 1), .24, "RustPlate", 6)
        if i < 10: r2 = 6.5 * S(PI * (.18 + .70 * (i + 1) / 10)) + .8; [e.grid([[(x + 3 * u, C(b) * (r + (r2 - r) * u - .1), 5.2 - S(b) * (r + (r2 - r) * u + .5)) for u in np.linspace(.02, .98, 4)] for b in np.linspace(b0, b0 + .24, 4)], "RustPlate" if e.r.random() > .4 else "Plate", .5, .4) for b0 in np.arange(-.2, PI + .1, .26) if e.r.random() > .22]
    e.tube([(-16, 0, -1.2), (0, 0, -1.9), (16.5, 0, -.8), (18.5, 0, 2.5), (19.5, 0, 7)], .45, "DarkSteel", 8); e.tube([(2, 0, 0), (1, .6, 9), (-1, 1.5, 17)], [.4, .32, .15], "Wood", 10); e.tube([(-3.5, 1.4, 11.5), (5.5, -.2, 12.6)], .15, "Wood", 8); u, v = np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 1, 20), indexing="ij"); G = np.stack([-3.3 + 8.4 * u, 1.3 - 1.6 * u - .7 * np.sin(v * 3 + u * 5) * v, 11.4 + 1.0 * u - v * (5.5 - 3.6 * np.abs(np.sin(u * 7)))], -1); c = np.zeros((320, 4)); c[:, 1] = .8; c[:, 3] = v.ravel() * .6; e.grid(G, "ClothRag", 0, 1, False, c)
def GiantAnchor(e): anchor(e, (0, 0, 15), 46, "RustPlate", 6); e.rocks((0, 0, -.5), 9, 120, (3, 2, 1.8), "StoneDark", .35)
def Lamp(e): e.lathe([(.32, -.5), (.32, .15), (.2, .22), (.08, .4), (.06, 3.4), (.12, 3.45), (.12, 3.55)], "DarkSteel", n=14); a = np.linspace(0, PI, 14); e.tube(np.stack([.45 - np.cos(a) * .45, a * 0, 3.5 + np.sin(a) * .5], 1), .045, "DarkSteel", 8); e.lathe([(.05, .12), (.22, .02), (.24, -.05), (.2, -.05)], "Brass", (.9, 0, 3.45), 16); e.ball((.9, 0, 3.24), (.15, .15, .2), "GlowGold", 14); [e.tube([(.9 + C(b) * .2, S(b) * .2, 3.4), (.9 + C(b) * .18, S(b) * .18, 3.0)], .012, "Brass", 5) for b in np.linspace(0, TAU, 7)[:-1]]
def Monolith(e):
    e.blocks([(0, 0, 4.2)], [(2.6, 1.0, 12)], rot(0, 3, 2).T[None], "Black", bevel=.12, rough=0, wear=0); 
    for i in range(16): z = .8 + .55 * i; x = e.r.uniform(-.9, .4); w = e.r.uniform(.3, 1.0); q = .052 * (z - 4.2); [e.tube([(x + q, y - .035 * (z - 4.2), z), (min(x + w, 1.1) + q, y - .035 * (z - 4.2), z), (min(x + w, 1.1) + q, y - .035 * (z - 4.2), z + .22)], .022, "GlowTime", 5) for y in (-.52, .52)]
def Observatory(e):
    r = 7; e.arc((0, 0), r, DEEP, 6 - DEEP, .5, TAU - .4, "Wall", bw=.8, hole=slit([10, 20, 30], 3.2, 5.6, .7)); e.arc((0, 0), r - .8, DEEP, 6 - DEEP, .5, TAU - .4, "BrickDark", -1); a = np.linspace(0, TAU, 80); e.tube(np.stack([np.cos(a) * r, np.sin(a) * r, a * 0 + 6.1], 1), .4, "Brass", 10)
    for i in range(14):
        b = TAU * i / 14
        if i in (0, 1): continue
        t = np.linspace(0, PI / 2 * .93, 18); e.tube(np.stack([np.cos(t) * r * C(b), np.cos(t) * r * S(b), 6.2 + np.sin(t) * r], 1), .13, "Brass", 8)
        if e.r.random() > .35: e.grid([[(C(q) * r * C(p) * .985, C(q) * r * S(p) * .985, 6.2 + S(q) * r * .985) for p in np.linspace(b, b + TAU / 14, 5)] for q in np.linspace(.02, e.r.uniform(.5, 1.3), 12)], "Copper", .5, .5, True)
    e.lathe([(1.4, 0), (1.5, .3), (.9, .8), (.7, 2.5), (1.0, 2.8)], "Brass", n=24); R = rot(20, 40); e.lathe([(.55, -2.2), (.6, -2), (.75, 1), (.95, 1.1), (.95, 5), (1.1, 5.1), (1.1, 5.5), (.9, 5.5), (.9, 4.5)], "Brass", (0, 0, 4.2), 24, R.T); e.lathe([(0, 5.1), (.9, 5.1)], "GlowArc", (0, 0, 4.2), 24, R.T); disc(e, 6.2, "Slab"); e.rocks((5.5, 2, 0), 2.4, 40, (.8, .5, .4), "Wall")
# --- Necropolis ---
def Tomb1(e): e.blocks([(0, 0, -.3), (0, 0, .15)], [(1.5, .9, .8), (1.2, .6, .25)], None, "Stone"); e.block((0, .05, 1.1), (.95, .24, 1.8), "Stone", 0, 2, -3, rough=.02); [e.block((s * .0, -.09, 1.5 - .0), (.12 if s else .5, .06, .6 if s else .12), "StoneDark", 0, 2, -3, bevel=.015) for s in (0, 1)]
def Tomb2(e): e.blocks([(0, 0, -.2), (0, 0, .4), (0, 0, .85)], [(1.6, 2.7, .7), (1.3, 2.4, .8), (1.5, 2.6, .18)], None, "Stone", rough=.02); [e.block((s * .67, y, .42), (.1, .18, .74), "StoneDark", bevel=.02) for s in (-1, 1) for y in (-1.05, -.35, .35, 1.05)]; e.fuse(lambda t: [t.ball((0, .85, 1.08), (.17, .2, .16), "x"), t.ball((0, .35, 1.02), (.28, .42, .17), "x"), t.ball((0, -.5, .98), (.24, .75, .13), "x"), t.ball((0, .3, 1.17), (.12, .1, .09), "x")], "Stone", .03, 2, (.004, .3))
def Tomb3(e): e.block((0, 0, -.2), (1.3, 1.0, .9), "Stone"); e.block((.12, .1, .75), (.8, .22, 1.2), "Stone", 8, 9, 7, rough=.03); e.block((-.5, -.8, .1), (.6, .5, .18), "Stone", 40, 12, 20, rough=.03)
def Mausoleum(e):
    for a, b, i in (((-3, -3.5), (3, -3.5), 0), ((3, -3.5), (3, 3.5), 1), ((3, 3.5), (-3, 3.5), 2), ((-3, 3.5), (-3, -3.5), 3)): e.flat(a, b, DEEP, 4.6 - DEEP, "BrickDark", thick=.9, hole=arch_hole(3, 1.6, 2.2) if i == 0 else None, bh=.5, bw=1.1)
    archway(e, 0, 1.6, 0, 2.2, -3.5, 1.1); [e.block((x, y, 2.2), (.6, .6, 5.4), "Stone") for x in (-3.2, 3.2) for y in (-3.7, 3.7)]; e.block((0, 0, 4.75), (7.4, 8.4, .4), "Stone")
    for i in range(10): t = i / 10; [e.blocks([(s * (3.7 - 3.5 * t), (j - 3.5) * 1.05, 5.0 + 2.1 * t) for j in range(8)], (.55, 1.03, .1), np.repeat((rot(0, s * 31)).T[None], 8, 0), "Roof", bevel=.015) for s in (-1, 1)]
    for y in (-3.95, 3.95): e.add([(-3.6, y, 4.9), (3.6, y, 4.9), (0, y, 7.0)], [[0, 1, 2]] if y < 0 else [[0, 2, 1]], "Stone")
    e.block((0, 0, 7.15), (.35, 8.4, .3), "Stone"); e.ball((0, -4.0, 5.7), (.45, .15, .45), "GlowVoid", 14); e.block((0, 1.8, .6), (1.4, 2.6, 1.2), "StoneDark"); [e.tube([(x, -4.15, 0), (x, -4.15, 0)], .0, "Rust") for x in ()]
def Obelisk(e): e.blocks([(0, 0, -.3), (0, 0, .6), (0, 0, 1.2)], [(3.4, 3.4, 1.4), (2.6, 2.6, .8), (2.2, 2.2, .5)], None, "Stone"); e.grid([[(sx * w, sy * w, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))] for z, w in ((1.4, .85), (6, .72), (10.5, .55), (11.8, .02))], "StoneDark", .5, .6); [e.tube([(-.4, y * (.88 - .03 * z), 2 + z), (.4 * e.r.random(), y * (.88 - .03 * z), 2 + z), (.4, y * (.88 - .03 * z), 2.25 + z)], .025, "GlowVoid", 5) for z in np.arange(0, 7.5, .6) for y in (-1, 1)]
def KingStatue(e):
    e.blocks([(0, 0, -.2), (0, 0, 1.0)], [(4.6, 4.6, 1.6), (3.8, 3.8, 1.2)], None, "Stone")
    def f(t):
        t.lathe([(0, 1.5), (1.55, 1.5), (1.35, 3), (1.0, 5), (.85, 6), (0, 6)], "x", n=30); [t.tube([(C(a) * 1.5, S(a) * 1.5, 1.6), (C(a) * 1.2, S(a) * 1.2, 3.6), (C(a) * .85, S(a) * .85, 5.6)], [.2, .14, .08], "x", 8) for a in np.linspace(0, TAU, 17)[:-1]]; t.ball((0, 0, 6.4), (1.05, .7, 1.0), "x"); t.ball((0, .0, 7.15), (1.25, .55, .45), "x"); t.ball((0, -.15, 8.2), (.42, .5, .58), "x"); t.tube([(0, 0, 7.2), (0, -.1, 7.9)], .32, "x")
        for s in (-1, 1): t.tube([(s * 1.05, 0, 7.1), (s * 1.35, -.5, 5.7), (s * .35, -1.35, 5.5)], [.42, .33, .24], "x", 12); t.tube([(s * 1.3, -.5, 5.7), (s * .8, -1.1, 4.4)], [.3, .1], "x", 10)
        t.tube([(0, -1.4, 1.6), (0, -1.4, 5.8)], [.13, .16], "x", 10); t.ball((0, -1.4, 6.0), (.28, .28, .34), "x"); [t.tube([(C(a) * .38, -.12 + S(a) * .42, 8.5), (C(a) * .46, -.12 + S(a) * .5, 9.2 - .15 * (i % 2))], [.11, .03], "x", 6) for i, a in enumerate(np.linspace(0, TAU, 9)[:-1])]; t.ball((0, -.42, 7.75), (.24, .22, .4), "x")
    e.fuse(f, "Stone", .045, 1, (.012, .5)); [e.ball((s * .17, -.60, 8.28), (.06, .05, .05), "GlowVoid", 8) for s in (-1, 1)]
def Fence(e): [e.tube([(-2.4 + .3 * i, 0, 0), (-2.4 + .3 * i, 0, 1.7), (-2.4 + .3 * i, 0, 1.78), (-2.4 + .3 * i, 0, 2.05)], [.022, .022, .05, .002], "Rust", 6) for i in range(17) if i not in (5, 11)]; [e.tube([(-2.5, 0, z), (2.5, 0, z)], .03, "Rust", 6) for z in (.35, 1.55)]; [e.blocks([(x, 0, -.2 + .55 * j) for j in range(5)], (.6, .6, .54), None, "BrickDark") for x in (-2.6,)]; e.ball((-2.6, 0, 2.5), (.24,) * 3, "Stone", 14)
def Throne(e):
    [e.block((0, .5 * i, .25 + .5 * i), (9 - 1.6 * i, 7 - 1.4 * i, .5), "StoneDark") for i in range(3)]; e.block((0, 1.9, 2.3), (2.4, 1.8, 1.4), "Stone"); e.block((0, 2.7, 5.0), (2.8, .6, 5.6), "Stone"); [e.block((s * 1.3, 1.8, 2.9), (.5, 1.9, 1.6), "Stone") for s in (-1, 1)]
    for i in range(9): a = PI * (.08 + .84 * i / 8); e.tube([(C(a) * 1.0, 2.7, 7.4 + S(a) * .4), (C(a) * (3.4 + .7 * (i % 2)), 2.9, 7.6 + S(a) * (3.4 + .7 * (i % 2)))], [.2, .02], "Gold", 8, .7)
    [e.ball((s * 1.3, .8, 3.8), (.26, .3, .32), "Bone", 14) for s in (-1, 1)]; e.ball((0, 2.35, 6.6), (.4, .15, .5), "GlowVoid", 16); banner(e, -3.6, 2.6, 7.5, 1.4, 5, "ClothPurple"); banner(e, 3.6, 2.6, 7.5, 1.4, 5, "ClothPurple"); [e.tube([(s * 3.6, 2.8, 0), (s * 3.6, 2.8, 8)], .1, "DarkSteel", 8) for s in (-1, 1)]
def Crypt(e):
    e.flat((-5, 0), (5, 0), DEEP, 6 - DEEP, "BrickDark", thick=2.2, hole=lambda u, v, a, b: abs((u % 2.5) - 1.25) < .75 + a * .2 and any(abs(v + DEEP - z) < .45 for z in (1.1, 2.9, 4.7)), fill=False); e.block((0, .3, 2.5), (10, 1.2, 8), "StoneDark", bevel=.02)
    for i in range(4):
        for z in (1.1, 2.9, 4.7):
            if e.r.random() > .25: x = -3.75 + 2.5 * i; e.ball((x - .45, -.75, z - .22), (.14, .17, .16), "Bone", 12); [e.tube([(x - .3, -.8 + .1 * j, z - .33), (x + .65, -.75 + .1 * j, z - .33)], .035, "Bone", 6) for j in range(3)]
    e.blocks([(x + .5, 0, 6.2) for x in np.arange(-5, 5, 1)], (.98, 2.5, .4), None, "Stone")
# --- The maw ---
def flesh_col(V, N, c): f = np.abs(np.sin(V[:, 0] * 1.1 + np.sin(V[:, 2] * 1.3) * 1.4) * np.sin(V[:, 1] * 1.2 + V[:, 2] * .9 + np.sin(V[:, 0] * 1.4))); c[:, 2] = np.clip(1 - f / .03, 0, 1)
def RibArch(e): t = np.linspace(0, 1, 40); P = np.stack([9 * np.cos(PI * t * .62), t * 0 + .8 * np.sin(t * 5), 15 * np.sin(PI * t * .56) - 2], 1); e.fuse(lambda q: q.tube(P, np.interp(t, [0, .1, .6, 1], [1.3, 1.0, .7, .06]), "x", 14), "Bone", .13, 2, (.13, 1.2)); e.fuse(lambda q: [q.ball((9, 0, -.8), (2.4, 2.2, 1.9), "x"), q.tube(P[:9], np.linspace(1.6, .9, 9), "x", 12)], "Meat", .16, 3, (.3, 1.4), flesh_col)
def Tooth(e): e.fuse(lambda q: q.tube([(0, 0, -1.5), (0, .1, 1.5), (0, .6, 4), (0, 1.6, 6.5)], [1.0, .9, .55, .04], "x", 14), "Bone", .09, 2, (.10, .9)); e.fuse(lambda q: [q.ball((C(a) * .9, S(a) * .9, -.3), (.8, .8, .7), "x") for a in np.linspace(0, TAU, 8)], "Meat", .10, 3, (.16, .8), flesh_col)
def FleshMound(e): r = e.r.uniform(-1, 1, (14, 2)); e.fuse(lambda q: [q.ball((x * 3, y * 3, -.4), (1.5 + .8 * abs(x), 1.4, 1.0 + 1.3 * (1 - x * x)), "x") for x, y in r], "Meat", .15, 3, (.32, 1.5), flesh_col, .7); [e.ball((x * 2.6, y * 2.6 - .4, 1.0 + 1.0 * (1 - x * x)), (.32,) * 3, "GlowBlood" if i % 2 else "GlowVoid", 12) for i, (x, y) in enumerate(r[:5])]
def Tentacle(e): t = np.linspace(0, 1, 50); P = np.stack([2.6 * np.sin(t * 4.2) * t, 1.8 * np.cos(t * 5) * t, 11 * t ** .8 - 1.5 - 1.6 * t ** 5], 1); e.fuse(lambda q: q.tube(P, np.interp(t, [0, .2, 1], [1.25, .8, .06]), "x", 14), "Meat", .12, 2, (.2, 1.), flesh_col); [e.tube([P[i], P[i] + np.array([.0, -1.0 * (1 - t[i]) - .3, .35])], [.2 * (1 - t[i]) + .05, .005], "Bone", 7) for i in range(6, 46, 4)]
def EyePod(e): e.fuse(lambda q: [q.tube([(0, 0, -1), (.2, .2, 1.2), (0, .1, 2.6)], [.9, .42, .5], "x", 12), q.ball((0, .25, 3.3), (1.0, .8, .95), "x")], "Meat", .08, 3, (.12, .7), flesh_col); e.ball((0, -.25, 3.35), (.68, .62, .68), "Bone", 24); e.ball((0, -.72, 3.35), (.34, .2, .34), "GlowBlood", 20); e.ball((0, -.90, 3.35), (.08, .05, .26), "Black", 12)
def WorldShard(e):
    e.fuse(lambda q: [q.ball((x, y, z), (a, b, c), "x") for x, y, z, a, b, c in ((0, 0, -4, 13, 10, 4), (-4, 2, -9, 7, 6, 6), (4, -1, -12, 4, 4, 7), (-1, 0, -17, 2.5, 2, 6))], "Rock", .55, 1, (1.6, 6)); 
    for x, y, h, w in ((-5, 1, 14, 3), (1, 3, 20, 3.6), (6, -2, 10, 3), (-1, -4, 7, 4), (3.5, 5, 13, 2.6)): e.flat((x - w / 2, y - w / 2), (x + w / 2, y - w / 2), -1, h, "Brick", thick=.7, bw=1.6, bh=.9, top=lambda u, h=h: h - 2.5 * abs(S(u * 2)), hole=slit([w / 2], h * .5, h * .62, .4)); e.flat((x + w / 2, y + w / 2), (x - w / 2, y + w / 2), -1, h * .9, "Brick", thick=.7, bw=1.6, bh=.9); [e.flat((x + s * w / 2, y - s * w / 2), (x + s * w / 2, y + s * w / 2), -1, h * .8, "Brick", thick=.7, bw=1.6, bh=.9) for s in (-1, 1)]
    e.ball((0, 0, -9), (1.8, 1.8, 3), "GlowVoid", 14)
def Vortex(e):
    for k in range(7):
        a = np.linspace(0, 5.5, 90); R = 30 + 125 * (a / 5.5) ** 1.3; G = [[(C(x + k * TAU / 7) * r * q, S(x + k * TAU / 7) * r * q, -30 * (1 - i / 89) ** 2 + 6 * S(k)) for q in np.linspace(.84, 1.12, 5)] for i, (x, r) in enumerate(zip(a, R))]; G = np.array(G); n = 90 * 5; uv = np.stack(np.meshgrid(np.linspace(0, 1, 90), 1 - np.abs(np.linspace(-1, 1, 5)), indexing="ij"), -1).reshape(-1, 2); i = np.arange(n).reshape(90, 5); e.add(G, np.stack([i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()], 1), "FX", None, uv)
import types
ALL = {n: f for n, f in list(globals().items()) if isinstance(f, types.FunctionType) and f.__module__ == "__main__" and n[0].isupper()}
NOCOL = {"Vortex", "CableSpan", "AnchorCore", "WorldShard", "CableFall"}
if __name__ == "__main__":
    from characters import COL
    import time; a = sys.argv[sys.argv.index("--") + 1:]; view = "--view" in a; names = [x for x in a if not x.startswith("--")] or list(ALL); clear(); obs = []; meta = {}
    part = next((x[7:] for x in a if x.startswith("--part=")), None)
    if part: i, n = map(int, part.split("/")); names = names[i::n]
    COL.update(Brick=(.24, .21, .18, 0, .9), BrickDark=(.11, .10, .10, 0, .9), StoneDark=(.10, .095, .095, 0, .9), Slab=(.28, .25, .22, 0, .85), Wall=(.24, .22, .19, 0, .9), Roof=(.08, .085, .11, 0, .6), Plank=(.15, .10, .06, 0, .8), Rock=(.17, .16, .15, 0, .95), Plate=(.12, .12, .13, .9, .5), RustPlate=(.18, .10, .06, .4, .7), Cable=(.02, .02, .022, 0, .5), Meat=(.13, .035, .04, 0, .45), FX=(.4, .1, .8, 0, 1))
    for n in names:
        t = time.time(); e = Env(sum(map(ord, n))); ALL[n](e); ob = e.build("SM_" + n, ao=0 if n in ("Vortex",) else .5 if len(np.concatenate(e.V)) < 60000 else 0); export_static(ob, f"{EXP}SM_{n}.fbx"); d = ob.dimensions; meta["SM_" + n] = dict(folder="/Game/Meshes/World", nanite=n != "Vortex", collision="none" if n in NOCOL else "complex"); print(f"@@ {n} tris {ob['tris']} {d.x:.1f}x{d.y:.1f}x{d.z:.1f} {time.time() - t:.0f}s", flush=True); obs.append(ob)
        if view:
            for o in obs[:-1]: o.hide_render = True
            for o in bpy.data.objects:
                if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
            preview([ob], f"{ROOT}/Saved/env_{n}.png", (640, 520), ((-32, 14),), ob.matrix_world @ (sum((Vector(c) for c in ob.bound_box), Vector()) / 8), max(d) * 1.25, COL)
    f = f"{EXP}environment.json"; import json
    if part: f = f"{EXP}environment_{part[0]}.json"
    old = json.load(open(f)) if os.path.exists(f) else {}; old.update(meta); json.dump(old, open(f, "w"), indent=1)
