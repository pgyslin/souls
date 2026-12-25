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
# --- Life of the valley: camp, hamlet, chapel, beacons ---
def cloth(e, G, mat, dirt=.25):
    G = np.asarray(G, float); c = np.zeros((G.shape[0] * G.shape[1], 4)); c[:, 1] = .85; c[:, 3] = dirt; e.grid(G, mat, 0, 1, False, c); e.grid(G[:, ::-1] - [0, 0, .02], mat, 0, 1, False, c)
def Tent(e):
    """Ridge tent, open to the front."""
    for y in (-1.7, 1.7): [e.tube([(s * 1.75, y, -.4), (0, y, 2.35), (-s * .22, y, 2.65)], .045, "Wood", 7) for s in (-1, 1)]
    e.tube([(0, -2.0, 2.33), (0, 2.0, 2.33)], .045, "Wood", 7); u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(-1.75, 1.75, 17), indexing="ij"); z = 2.33 - 2.25 * np.abs(u) ** .93 - .10 * np.sin(np.abs(u) * PI) * (1 + .4 * np.cos(v * 3.4)); cloth(e, np.stack([u * 1.75, v * (1 + .05 * np.abs(u)), z + .02], -1), "ClothRag")
    u, w = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(0, 1, 9), indexing="ij"); cloth(e, np.stack([u * 1.7 * (1 - w * .98), 1.7 + .05 * np.sin(u * 9), .05 + 2.2 * w * np.ones_like(u)], -1), "ClothRag", .4)
    for s in (-1, 1): [e.tube([(s * 1.72, y, .1), (s * 2.35, y, -.15)], .012, "Leather", 5) for y in (-1.6, 0, 1.6)]
    e.block((.55, .35, .12), (.85, 1.9, .16), "ClothBrown", 4, bevel=.06); e.block((.55, 1.05, .25), (.6, .32, .16), "ClothWhite", 4, bevel=.07); e.block((-.9, 1.0, .28), (.6, .5, .5), "Plank", 14)
def Campfire(e):
    [e.block((C(a) * .72, S(a) * .72, .06), (.34, .26, .26), "Rock", math.degrees(a) + 90, e.r.uniform(-14, 14), 0, rough=.05, bevel=.07) for a in np.linspace(0, TAU, 12)[:-1]]
    for i in range(6): a = TAU * i / 6 + .3; e.tube([(C(a) * .52, S(a) * .52, .04), (C(a + 2.6) * .06, S(a + 2.6) * .06, .48)], .055, "Wood", 7)
    [e.block((*(e.r.normal(size=2) * .16), .08 + .1 * e.r.random()), (.13, .13, .11), "GlowEmber" if i % 3 else "Black", *e.r.uniform(0, 180, 3), rough=.02) for i in range(24)]
    for s in (-1, 1): e.tube([(s * .95, .1, -.2), (s * .82, .05, 1.35)], .028, "Rust", 7)
    e.tube([(-.95, .05, 1.32), (.95, .05, 1.32)], .022, "Rust", 7); e.lathe([(0, 0), (.16, .02), (.22, .12), (.21, .26), (.23, .28)], "DarkSteel", (0, .05, .82), 20); e.tube([(-.21, .05, 1.08), (0, .05, 1.31), (.21, .05, 1.08)], .010, "DarkSteel", 6)
def LogSeat(e): e.tube([(-1.05, 0, .25), (0, .03, .27), (1.05, 0, .24)], [.24, .22, .23], "Bark", 14); [e.lathe([(0, 0), (.225, 0)], "Plank", (s * 1.05, 0, .245), 14, rot(0, 90 * s)) for s in (-1, 1)]; [e.block((s * .6, 0, .02), (.24, .5, .2), "Rock", 10 * s, bevel=.06) for s in (-1, 1)]
def wheel(e, c, r, axis=0):
    a = np.linspace(0, TAU, 37); c = np.array(c, float); P = np.stack([a * 0, np.cos(a), np.sin(a)], 1); e.tube(c + P * r, .055, "Wood", 8); e.tube(c + P * (r + .055), .022, "Rust", 6); [e.tube([c, c + np.array([0, C(b), S(b)]) * r], .032, "Wood", 6) for b in np.linspace(0, TAU, 9)[:-1]]; e.tube([c - [.14, 0, 0], c + [.14, 0, 0]], .10, "Wood", 10)
def Cart(e):
    """Handcart with hay and sacks."""
    [e.block((-.55 + .275 * i, 0, .82), (.26, 2.5, .06), "Plank", rough=.008) for i in range(5)]
    for s in (-1, 1): wheel(e, (s * .92, .15, .62), .60); [e.block((s * .70, 0, .98 + .2 * j), (.05, 2.5, .17), "Plank", rough=.008) for j in range(3)]; e.tube([(s * .55, -1.2, .80), (s * .42, -2.6, .72)], .045, "Wood", 7); e.tube([(s * .55, 1.05, .8), (s * .55, 1.15, -.1)], .04, "Wood", 7)
    e.tube([(-.95, .15, .62), (.95, .15, .62)], .05, "Wood", 8); [e.block((0, 1.25, .98 + .2 * j), (1.4, .05, .17), "Plank", rough=.008) for j in range(3)]
    e.fuse(lambda q: [q.ball((x, y, z), r, "x") for x, y, z, r in ((-.2, .55, 1.12, (.45, .5, .38)), (.3, .2, 1.05, (.35, .45, .30)))], "ClothOchre", .06, 2, (.05, .16)); [e.ball((x, y, 1.02), (.24, .30, .22), "ClothRag", 14) for x, y in ((-.3, -.55), (.25, -.75))]
def Well(e):
    e.arc((0, 0), 1.05, -1, 1.85, 0, TAU, "Stone", bh=.30, bw=.55, depth=.25); e.arc((0, 0), .80, -1, 1.80, 0, TAU, "StoneDark", -1, bh=.30, bw=.5, depth=.2); [e.block((C(a) * .94, S(a) * .94, .90), (.36, .55, .14), "Stone", math.degrees(a), rough=.015) for a in np.linspace(0, TAU, 13)[:-1]]; e.lathe([(0, .30), (.82, .30)], "Black", n=20)
    for s in (-1, 1): e.block((s * .98, 0, 1.55), (.13, .13, 3.2), "Wood", rough=.01); e.tube([(s * .98, 0, 2.4), (s * .98, .72, 2.85)], .04, "Wood", 6); e.tube([(s * .98, 0, 2.4), (s * .98, -.72, 2.85)], .04, "Wood", 6)
    e.tube([(-1.25, 0, 2.05), (1.25, 0, 2.05)], .085, "Wood", 10); e.tube([(1.25, 0, 2.05), (1.32, 0, 2.05), (1.32, .28, 1.9), (1.50, .28, 1.9)], .02, "Rust", 6); e.tube([(.1, .07, 2.05), (.1, .07, 1.25)], .014, "Leather", 5); e.lathe([(0, 0), (.13, 0), (.17, .28), (.15, .28), (.12, .04)], "Plank", (.1, .07, .96), 16)
    for q in (-1, 1):
        for j in range(4): e.blocks([(-1.3 + .37 * i + .18 * (j % 2), q * (.90 - .25 * j), 2.72 + .17 * j) for i in range(8)], (.35, .40, .045), rot(0, 0, -34 * q).T[None].repeat(8, 0), "Roof", rough=.006, bevel=.01)
def Windmill(e):
    """Stone tower mill. The sails are a separate, turning mesh: WindmillSails at (0, -3.2, 9.6)."""
    r = lambda z: 3.0 - .085 * z
    for i, z in enumerate(np.arange(DEEP, 9.2, 2.2)): e.arc((0, 0), r(z + 1.1), z, 2.2, 0, TAU, "Wall", bh=.36, bw=.7, hole=(lambda u, v, a, b, R=r(z + 1.1), z=z: abs(u - R * 1.5 * PI) < .62 + a * .5 and v + z < 2.2) if z < 2.2 else slit([r(z + 1.1) * 1.5 * PI], .7, 1.7, .22) if i % 2 else None)
    e.lathe([(2.55, DEEP), (2.0, 9.2)], "StoneDark", n=24); e.block((0, -2.86, 1.05), (1.15, .10, 2.15), "Plank", 0, 0, -3); [e.block((0, -2.93, z), (1.15, .05, .12), "Rust", 0, 0, -3) for z in (.5, 1.6)]; e.block((0, -2.95, 2.3), (1.8, .5, .3), "Stone")
    for j in range(11): t = j / 11; rr = 2.75 * (1 - t) ** .75 + .08; n = max(5, int(TAU * rr / .5)); a = (np.arange(n) + .5 * (j % 2)) * TAU / n; e.blocks(np.stack([np.cos(a) * rr, np.sin(a) * rr, np.full(n, 9.35 + 2.9 * t)], 1), (.05, TAU * rr / n * 1.03, .52), [(rot(math.degrees(x)) @ rot(0, 48)).T for x in a], "Roof", rough=.006, bevel=.012)
    e.lathe([(2.7, 9.2), (1.9, 10.7), (0, 12.3)], "StoneDark", n=22); e.tube([(0, 0, 9.6), (0, -3.4, 9.6)], .17, "Wood", 12); e.tube([(0, 0, 12.2), (0, 0, 13.4)], [.05, .01], "Rust", 7)
def WindmillSails(e):
    e.lathe([(0, .12), (.34, .08), (.38, -.10), (.0, -.14)], "Rust", n=18, R=rot(0, 0, 90))
    for i in range(4):
        R = rot(0, 90 * i + 12); q = lambda P: np.asarray(P, float) @ R.T; L = 5.6; e.tube(q([(0, 0, 0), (0, 0, L)]), [.09, .045], "Wood", 8); [e.tube(q([(0, 0, z), (1.15, .16, z)]), .022, "Wood", 5) for z in np.arange(1.0, L, .46)]; e.tube(q([(1.15, .16, 1.0), (1.15, .16, L - .1)]), .025, "Wood", 5)
        u, v = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 15), indexing="ij"); top = [1., .72, 1., .45][i]; G = np.stack([u * 1.15, .16 * u + .05 * np.sin(v * 14) * u - .02, 1.0 + (L - 1.1) * v * (top - .10 * np.abs(np.sin(u * 8)) * (top < 1))], -1); cloth(e, (G.reshape(-1, 3) @ R.T).reshape(G.shape), "ClothRag")
def Chapel(e):
    """Small ruined chapel, open roof, altar at the back."""
    gable = lambda u: 4.6 + 3.0 * (1 - abs(u - 3.4) / 3.4) + .2 * S(u * 3)
    e.flat((-3.4, -5), (3.4, -5), DEEP, 7.8 - DEEP, "Wall", thick=.8, bw=.7, bh=.38, top=lambda u: gable(u) - DEEP * 0, hole=arch_hole(3.4, 1.9, 2.5)); archway(e, 0, 1.9, 0, 2.5, -5, 1.0, n=9); e.flat((3.4, 5), (-3.4, 5), DEEP, 7.8 - DEEP, "Wall", thick=.8, bw=.7, bh=.38, top=gable, hole=lambda u, v, a, b: (u - 3.4) ** 2 + (v + DEEP - 4.3) ** 2 < .95 ** 2)
    for s, k in ((1, 0.), (-1, 1.)): a, b = ((3.4, -5), (3.4, 5)) if s > 0 else ((-3.4, 5), (-3.4, -5)); e.flat(a, b, DEEP, 4.6 - DEEP, "Wall", thick=.8, bw=.7, bh=.38, top=lambda u, k=k: 4.6 - 2.4 * k * math.exp(-((u - 6.5) / 1.6) ** 2), hole=slit([2.2, 5., 7.8], 1.7, 3.5, .30)); [e.block((s * 3.95, y, 1.2), (.7, .8, 6.0), "Stone", rough=.02) for y in (-3.8, 0, 3.8)]
    for y in (-4.2, -2.4, -.6, 3.2): [e.tube([(s * 3.4, y, 4.5), (0, y, 7.3)], .11, "Wood", 7) for s in (-1, 1)]
    for s in (-1, 1):
        for j in range(9):
            for i in range(20):
                if (i > 9 and s > 0 and j < 8) or e.r.random() < .16: continue
                e.block((s * (3.75 - .40 * j), -4.8 + .5 * i, 4.35 + .33 * j), (.52, .48, .05), "Roof", 0, 40 * s, 0, rough=.008, bevel=.01)
    paving(e, -3, 3, -4.6, 4.6, .08, "Slab", .9, .08, .2); e.blocks([(0, 3.6, .35), (0, 3.6, .95)], [(1.8, .8, .8), (2.1, 1.0, .16)], None, "Stone", rough=.02); anchor(e, (0, 4.45, 2.0), 1.7, "Gold"); [e.lathe([(.05, 0), (.045, h), (0, h)], "ClothWhite", (x, 3.5, 1.03), 9) or e.ball((x, 3.5, 1.06 + h), (.018, .018, .035), "GlowGold", 8) for x, h in ((-.8, .22), (-.65, .14), (-.5, .30), (.55, .2), (.72, .26), (.85, .12))]
    for y in (-2.6, -1.2, .2): [e.block((s * 1.6, y, .48), (1.9, .38, .07), "Plank", 3 * s) or [e.block((s * 1.6 + x, y, .25), (.08, .34, .45), "Wood") for x in (-.8, .8)] for s in (-1, 1)]
    e.rocks((2.4, 2.2, .05), 1.3, 26, (.5, .34, .28), "Wall")
def Signpost(e):
    e.tube([(0, 0, -.5), (.02, 0, 1.3), (-.02, .02, 2.7)], [.085, .075, .06], "Wood", 9)
    for z, y, l, p in ((2.35, 12, 1.15, 4), (2.0, 172, 1.0, -5), (1.62, -52, .95, 3)): R = rot(y, p); [e.blocks([R @ np.array([l * .5, -.09, 0]) + [0, 0, z]], [(l, .045, .22)], R.T[None], "Plank", rough=.010), e.blocks([R @ np.array([l + .04, -.09, 0]) + [0, 0, z]], [(.155, .045, .155)], (R @ rot(0, 45)).T[None], "Plank")]
def Shrine(e):
    """Roadside altar with candles."""
    e.blocks([(0, 0, -.1), (0, .05, .35), (0, .05, .72)], [(1.7, 1.2, .5), (1.3, .85, .5), (1.5, 1.05, .14)], None, "Stone", rough=.02); [e.block((s * .55, .25, 1.45), (.2, .28, 1.35), "Stone", rough=.015) for s in (-1, 1)]; e.block((0, .42, 1.4), (1.0, .12, 1.3), "StoneDark"); [e.block((s * .40, .22, 2.32), (1.05, .72, .13), "Stone", 0, 27 * s, rough=.015) for s in (-1, 1)]; anchor(e, (0, .30, 1.50), .85, "Gold")
    for i in range(11): x, y, h = e.r.uniform(-.62, .62), e.r.uniform(-.38, -.02), e.r.uniform(.06, .24); e.lathe([(.032, 0), (.028, h), (0, h)], "ClothWhite", (x, y, .79), 8); e.ball((x, y, .82 + h), (.012, .012, .028), "GlowGold", 7)
def Beacon(e):
    """Signal beacon: stone drum, iron basket and logs, waiting for a flame."""
    e.arc((0, 0), 1.35, DEEP, 1.5 - DEEP, 0, TAU, "Stone", bh=.42, bw=.75); e.lathe([(1.1, DEEP), (1.1, 1.4), (0, 1.4)], "StoneDark", n=22); [e.block((C(a) * 1.25, S(a) * 1.25, 1.58), (.5, .78, .2), "Stone", math.degrees(a), rough=.015) for a in np.linspace(0, TAU, 12)[:-1]]
    for i in range(10): a = TAU * i / 10; e.tube([(C(a) * .5, S(a) * .5, 1.45), (C(a) * .85, S(a) * .85, 2.0), (C(a) * 1.0, S(a) * 1.0, 2.9), (C(a) * 1.12, S(a) * 1.12, 3.05)], [.04, .04, .035, .01], "Rust", 6)
    a = np.linspace(0, TAU, 33); [e.tube(np.stack([np.cos(a) * r, np.sin(a) * r, a * 0 + z], 1), .04, "Rust", 7) for r, z in ((.72, 1.8), (.95, 2.5), (1.0, 2.9))]
    for i in range(16): b = e.r.uniform(0, TAU); q = e.r.uniform(.1, .5); e.tube([(C(b) * q - S(b) * .7, S(b) * q + C(b) * .7, 1.75 + .07 * i), (C(b) * q + S(b) * .7, S(b) * q - C(b) * .7, 1.80 + .07 * i)], .075, "Bark" if i % 3 else "Wood", 8)
def BeaconFire(e):
    """Tongues of flame for a lit beacon."""
    for i in range(15): a = i * 2.4; r = .62 * math.sqrt(i / 15); h = 1.9 - 1.5 * r + e.r.uniform(-.2, .3); t = np.linspace(0, 1, 9); P = np.stack([C(a) * r * (1 - .5 * t) + .10 * np.sin(t * 7 + i), S(a) * r * (1 - .5 * t) + .10 * np.cos(t * 6 + i), h * t], 1); e.tube(P, np.interp(t, [0, .25, 1], [.10, .19, .004]), "GlowEmber" if i % 4 else "GlowGold", 8)
def Forge(e):
    """Open smithy: roof on posts, hearth, anvil, rack."""
    for x in (-2.6, 2.6): [e.block((x, y, 1.25), (.2, .2, 3.5 if y < 0 else 3.0), "Wood", rough=.012) for y in (-1.9, 1.9)]
    [e.tube([(-3.0, y, z), (3.0, y, z)], .10, "Wood", 8) for y, z in ((-1.9, 2.98), (1.9, 2.72))]; [e.blocks([(-3.0 + .43 * i + .2 * (j % 2), -2.35 + .52 * j, 3.17 - .037 * j) for i in range(15)], (.42, .60, .05), rot(0, 0, -4).T[None].repeat(15, 0), "Roof", rough=.008, bevel=.01) for j in range(10)]
    e.blocks([(-1.5, 1.2, .1), (-1.5, 1.2, .62)], [(1.7, 1.3, .9), (1.8, 1.4, .18)], None, "Brick", rough=.02); [e.block((-1.5 + x, 1.2 + y, .82), (w, d, .24), "Brick", rough=.02) for x, y, w, d in ((0, .6, 1.8, .22), (-.8, 0, .22, 1.2), (.8, 0, .22, 1.2))]; [e.block((-1.5 + e.r.normal() * .28, 1.1 + e.r.normal() * .2, .76 + .06 * e.r.random()), (.15, .15, .12), "GlowEmber" if i % 3 else "Black", *e.r.uniform(0, 180, 3), rough=.02) for i in range(40)]
    e.flat((-2.4, 1.95), (-.6, 1.95), 0, 2.4, "Brick", thick=.5); e.lathe([(.55, 0), (.30, .9), (.26, 2.6), (.32, 2.65)], "Brick", (-1.5, 1.75, 2.2), 14)
    e.tube([(.55, -.25, -.1), (.55, -.25, .52)], [.30, .26], "Wood", 14); e.block((.55, -.25, .60), (.28, .22, .16), "DarkSteel"); e.block((.55, -.25, .76), (.62, .22, .17), "DarkSteel", bevel=.03); e.tube([(.85, -.25, .78), (1.12, -.25, .81)], [.085, .01], "DarkSteel", 10)
    e.lathe([(0, 0), (.32, 0), (.36, .55), (.33, .55), (.30, .45), (0, .45)], "Plank", (1.6, .4, 0), 18); e.block((2.3, 1.2, 1.2), (.08, 1.4, .9), "Plank"); [e.tube([(2.22, .7 + .22 * i, 1.55), (2.20, .7 + .22 * i, .95)], [.018, .03], "Steel" if i % 2 else "Rust", 6) for i in range(5)]; [e.ball((-2.2 + .3 * i, -1.0 + .2 * (i % 2), .1), (.17, .16, .14), "Black", 9) for i in range(4)]
def Inn(e):
    """Roadside inn: stone ground floor, timbered upper floor, porch with a bar, lanterns and a hanging sign. The door faces -Y."""
    X, Y = 5.0, 3.6; door = lambda u, v, a, b: abs(u - 6.6) < .75 + a * .5 and v + DEEP < 2.45; win = lambda xs: (lambda u, v, a, b: any(abs(u - x) < .55 + a * .5 and 1.05 < v + DEEP < 2.2 for x in xs))
    e.flat((-X, -Y), (X, -Y), DEEP, 3.0 - DEEP, "Wall", thick=.7, bw=.62, bh=.36, depth=.25, hole=lambda *q: door(*q) or win([2.0])(*q)); e.flat((X, -Y), (X, Y), DEEP, 3.0 - DEEP, "Wall", thick=.7, bw=.62, bh=.36, hole=win([3.6])); e.flat((X, Y), (-X, Y), DEEP, 3.0 - DEEP, "Wall", thick=.7, bw=.62, bh=.36, hole=win([2.5, 7.5])); e.flat((-X, Y), (-X, -Y), DEEP, 3.0 - DEEP, "Wall", thick=.7, bw=.62, bh=.36, hole=win([3.6]))
    for x, y, w in ((-3.0, -Y, 0), (-2.5, Y, 0), (2.5, Y, 0), (X, 0, 90), (-X, 0, 90)): R = rot(w); x, y = x * (1.028 if w else 1), y * (1 if w else 1.04); e.block((x, y, 1.62), (1.15, .06, 1.15), "GlowGold", w); [e.block(np.array([x, y, 1.62]) + R @ np.array([d, 0, 0]), (.06, .16, 1.2), "Wood", w) for d in (-.56, 0, .56)]; [e.block((x, y, 1.62 + d), (1.2, .16, .06), "Wood", w) for d in (-.56, 0, .56)]
    e.block((1.6, -Y - .02, 1.2), (1.35, .12, 2.45), "Plank", rough=.01); [e.block((1.6, -Y - .10, z), (1.35, .04, .10), "Rust") for z in (.5, 1.9)]; e.ball((2.1, -Y - .14, 1.2), (.05, .05, .05), "Brass", 10); e.block((1.6, -Y - .1, 2.58), (2.0, .75, .3), "Wood", rough=.015)
    # Upper floor, wider than the walls below: plaster between beams.
    U, W = X + .35, Y + .35; e.block((0, 0, 4.2), (2 * U - .2, 2 * W - .2, 2.2), "ClothOchre", rough=.02, bevel=.04)
    for z in (3.12, 5.28): [e.block((0, q * W, z), (2 * U + .3, .24, .26), "Wood", rough=.015) for q in (-1, 1)]; [e.block((q * U, 0, z), (.24, 2 * W + .3, .26), "Wood", rough=.015) for q in (-1, 1)]
    for q in (-1, 1):
        for i in range(7): e.block((-U + 2 * U * i / 6, q * W, 4.2), (.2, .2, 2.0), "Wood", rough=.012)
        for i in range(5): e.block((q * U, -W + 2 * W * i / 4, 4.2), (.2, .2, 2.0), "Wood", rough=.012)
        for i in (0, 5): x = -U + 2 * U * (i + .5) / 6; s = 1 if i else -1; e.tube([(x - s * .8, q * W, 3.3), (x + s * .8, q * W, 5.1)], .08, "Wood", 6)
        for i in (1, 4): x = -U + 2 * U * (i + .5) / 6; e.block((x, q * W, 4.25), (.95, .12, 1.1), "GlowGold"); [e.block((x + d, q * (W + .06), 4.25), (.05, .08, 1.15), "Wood") for d in (-.48, 0, .48)]; [e.block((x, q * (W + .06), 4.25 + d), (1.02, .08, .05), "Wood") for d in (-.55, 0, .55)]; e.block((x, q * (W + .18), 3.62), (1.15, .3, .22), "Plank"); [e.ball((x - .4 + .2 * j, q * (W + .18), 3.78), (.12, .12, .10), "ClothGreen" if j % 2 else "ClothRed", 9) for j in range(5)]
    # Steep roof with worn tiles, gables and a chimney.
    ridge, run = 8.4, W + .75
    for s in (-1, 1):
        A = math.degrees(math.atan2(ridge - 5.2, run)); L = math.hypot(ridge - 5.2, run); n = 13
        e.block((0, s * run / 2, (ridge + 5.2) / 2 - .10), (2 * U + .7, L, .10), "Plank", 0, 0, -A * s)
        for j in range(n):
            t = (j + .4) / n; m = 23; e.blocks([(-U - .45 + (2 * U + .9) * (i + .5 * (j % 2)) / m, s * run * (1 - t), 5.2 + (ridge - 5.2) * t + .03 + .03 * S(i * 1.7 + j)) for i in range(m + 1)], ((2 * U + .9) / m * .97, L / n * 1.25, .06), rot(0, 0, -A * s).T[None].repeat(m + 1, 0), "Roof", rough=.010, bevel=.014)
        for k in range(12): h = (k + .5) / 12; e.block((s * (U - .02), 0, 5.35 + (ridge - 5.5) * h), (.16, 2 * run * (1 - h) * .92, (ridge - 5.5) / 12 + .02), "Plank", rough=.01)
        [e.tube([(s * (U + .42), q * (run + .08), 5.1), (s * (U + .42), 0, ridge + .12)], .10, "Wood", 7) for q in (-1, 1)]
    e.tube([(-U - .6, 0, ridge + .10), (0, 0, ridge - .02), (U + .6, 0, ridge + .10)], .13, "Wood", 8); e.blocks([(-3.2, 1.4, 5.6 + .42 * i) for i in range(10)], (1.15, 1.0, .41), None, "Brick", rough=.03); e.block((-3.2, 1.4, 9.85), (1.4, 1.25, .2), "Stone", rough=.02)
    # Porch, bar and what stands around it.
    for x in (-4.9, -1.0, 3.6): e.tube([(x, -Y - 2.5, -.8), (x, -Y - 2.5, 2.75)], .12, "Wood", 8); e.tube([(x, -Y - 2.5, 2.0), (x + (.6 if x < 3 else -.6), -Y - 2.5, 2.7)], .06, "Wood", 6)
    e.tube([(-5.2, -Y - 2.5, 2.8), (3.9, -Y - 2.5, 2.8)], .11, "Wood", 8); [e.blocks([(-5.1 + .47 * i + .2 * (j % 2), -Y - 2.85 + .5 * j, 2.86 + .085 * j) for i in range(20)], (.46, .58, .05), rot(0, 0, 9.6).T[None].repeat(20, 0), "Roof", rough=.008, bevel=.01) for j in range(6)]; paving(e, -5.2, 3.9, -Y - 2.7, -Y - .4, .10, "Plank", 1.0, .1, .10)
    [e.block((-3.0, -Y - 2.3, .22 + .24 * j), (3.0, .10, .23), "Plank", rough=.008) for j in range(4)]; e.block((-3.0, -Y - 2.2, 1.16), (3.4, .62, .10), "Wood", rough=.012, bevel=.02); [e.block((-3.0 + s * 1.5, -Y - 2.0, .55), (.12, .5, 1.1), "Wood") for s in (-1, 1)]
    for i, (x, y) in enumerate(((-4.2, -2.25), (-3.7, -2.05), (-2.1, -2.3), (-1.8, -2.1))): e.lathe([(0, 0), (.075, 0), (.08, .17), (.066, .17), (.06, .03), (0, .03)], "Plank" if i % 2 else "Brass", (x, -Y + y, 1.21), 14); e.tube([(x + .075, -Y + y, 1.24), (x + .13, -Y + y, 1.28), (x + .075, -Y + y, 1.35)], .012, "Rust", 6)
    for x, y, z in ((3.0, -.75, .1), (3.75, -.85, .1), (3.4, -.8, 1.12), (5.95, -1.2, -.2), (6.0, .1, -.2)): e.lathe([(0, 0), (.32, 0), (.39, .3), (.42, .5), (.39, .7), (.32, 1.0), (0, 1.0)], "Plank", (x, (-Y if x < 5 else 0) + y, z), 20); [e.lathe([(r - .01, h - .035), (r + .012, h - .03), (r + .012, h + .03), (r - .01, h + .035)], "Rust", (x, (-Y if x < 5 else 0) + y, z), 20) for r, h in ((.375, .18), (.424, .5), (.375, .82))]
    for x in (-4.9, 3.6): e.tube([(x, -Y - 2.6, 2.5), (x, -Y - 2.95, 2.55)], .025, "Rust", 6); e.lathe([(0, -.32), (.10, -.30), (.13, -.02), (.05, .06), (0, .08)], "GlowGold", (x, -Y - 2.95, 2.35), 12); [e.tube([(x + C(a) * .13, -Y - 2.95 + S(a) * .13, 2.02), (x + C(a) * .15, -Y - 2.95 + S(a) * .15, 2.34), (x, -Y - 2.95, 2.5)], .012, "DarkSteel", 5) for a in np.linspace(0, TAU, 7)[:-1]]
    # Sign: a flame in an iron ring, on a bracket over the road.
    e.tube([(4.6, -W, 4.6), (4.6, -W - 2.0, 4.75)], .06, "DarkSteel", 8); e.tube([(4.6, -W, 3.7), (4.6, -W - .8, 4.2), (4.6, -W - 1.5, 4.7)], .035, "DarkSteel", 7); [e.tube([(4.6, -W - y, 4.7), (4.6, -W - y, 4.3)], .015, "Rust", 5) for y in (.7, 1.7)]
    e.block((4.6, -W - 1.2, 3.75), (.10, 1.35, 1.05), "Plank", rough=.012, bevel=.03); a = np.linspace(0, TAU, 33)
    for s in (-1, 1): e.tube(np.stack([a * 0 + 4.6 + s * .07, -W - 1.2 + .40 * np.cos(a), 3.75 + .40 * np.sin(a)], 1), .028, "Brass", 7); [e.tube([(4.6 + s * .08, -W - 1.2 + d, 3.48), (4.6 + s * .09, -W - 1.2 + d * 1.5, 3.68), (4.6 + s * .08, -W - 1.2 + d * .3, 3.78 + h)], [.05, .065, .005], "GlowEmber", 8) for d, h in ((-.12, .12), (0, .28), (.12, .16))]
def Valve(e):
    """Hand wheel on a pipe that feeds the cables of the ravine."""
    e.tube([(0, .1, -1.0), (0, .1, .7), (0, .1, 1.0)], .24, "RustPlate", 18); e.lathe([(.36, 0), (.36, .1), (0, .1)], "Rust", (0, .1, .62), 20); e.tube([(-1.3, .1, .28), (1.3, .1, .28)], .17, "RustPlate", 16); [e.lathe([(.25, -.05), (.25, .05), (.1, .05)], "Rust", (x, .1, .28), 18, rot(0, 90)) for x in (-1.2, -.5, .5, 1.2)]
    e.tube([(0, .1, .95), (0, -.38, 1.15)], .06, "DarkSteel", 10); a = np.linspace(0, TAU, 41); c = np.array([0, -.40, 1.16]); e.tube(np.stack([c[0] + .42 * np.cos(a), a * 0 + c[1], c[2] + .42 * np.sin(a)], 1), .036, "ClothRed", 9); [e.tube([c, c + [.42 * C(b), 0, .42 * S(b)]], .024, "Rust", 7) for b in np.linspace(0, TAU, 6)[:-1]]; e.ball(c, (.08, .07, .08), "Rust", 12)
    for s in (-1, 1): e.tube([(s * 1.25, .1, .28), (s * 1.9, .2, .5), (s * 2.6, .1, -.4)], .07, "Cable", 9); e.lathe([(0, 0), (.09, 0), (.09, .05), (0, .07)], "GlowArc", (s * .5, -.10, .28), 12, rot(0, 0, 90))
def Watchtower(e):
    """Wooden lookout with a ladder."""
    P = [(-1.5, -1.5), (1.5, -1.5), (1.5, 1.5), (-1.5, 1.5)]
    for i, (x, y) in enumerate(P):
        e.tube([(x * 1.25, y * 1.25, -1.2), (x, y, 6.2), (x * .97, y * .97, 8.6)], .13, "Wood", 9); X, Y = P[(i + 1) % 4]
        for z0, z1 in ((.4, 3.1), (3.1, 5.8)): k0, k1 = 1.25 - .04 * z0, 1.25 - .04 * z1; e.tube([(x * k0, y * k0, z0), (X * k1, Y * k1, z1)], .06, "Wood", 6); e.tube([(x * k1, y * k1, z1), (X * k1, Y * k1, z1)], .07, "Wood", 6)
        for z in (6.75, 7.15): e.tube([(x, y, z), (X, Y, z)] if i else [(x, y, z), (-.5, y, z)], .05, "Wood", 6)
    [e.block((-1.75 + .27 * i, 0, 6.15), (.255, 3.7, .07), "Plank", rough=.01) for i in range(14)]; [e.blocks([(-2.1 + .42 * i, q * (1.95 - .42 * j), 8.35 + .28 * j) for i in range(11)], (.41, .52, .05), rot(0, 0, -33 * q).T[None].repeat(11, 0), "Roof", rough=.008, bevel=.01) for q in (-1, 1) for j in range(5)]
    for x in (-.28, .28): e.tube([(x + .9, -2.6, -.4), (x + .9, -1.75, 6.9)], .04, "Wood", 6)
    [e.tube([(.62, -2.55 + .121 * z, z), (1.18, -2.55 + .121 * z, z)], .025, "Wood", 5) for z in np.arange(.1, 6.4, .36)]; e.lathe([(.0, .3), (.18, .28), (.26, 0), (.23, 0), (.0, .22)], "Brass", (0, 0, 7.75), 16); banner(e, 0, -1.66, 6.6, 1.0, 2.6, "ClothOchre")
def StandingStone(e): e.fuse(lambda q: [q.ball((0, 0, .2), (.75, .45, 1.2), "x"), q.ball((.08, .02, 1.7), (.62, .38, 1.4), "x"), q.ball((.12, 0, 2.9), (.42, .30, .75), "x")], "Rock", .09, 2, (.08, .55)); [e.tube([(-.28 + .16 * i, -.44 + .02 * z, 1.1 + .35 * i), (-.05 + .10 * i, -.47, 1.35 + .33 * i), (-.18 + .16 * i, -.44, 1.62 + .30 * i)], .020, "GlowTime", 6) for i, z in ((0, 0), (1, 1), (2, 2))]
def WoodFence(e): [e.tube([(x, 0, -.5), (x + .03, .02, 1.15 + .1 * S(x * 5))], [.075, .06], "Wood", 7) for x in (-2, 0, 2)]; [e.tube([(-2.25, -.07, z), (0, -.07 + .02, z + d), (2.25, -.07, z - d)], .048, "Wood", 7) for z, d in ((.45, .04), (.9, -.05))]
def Scarecrow(e):
    e.tube([(0, 0, -.5), (0, 0, 2.1)], .05, "Wood", 7); e.tube([(-.85, 0, 1.55), (.85, 0, 1.6)], .04, "Wood", 7); u, v = np.meshgrid(np.linspace(0, TAU, 25), np.linspace(0, 1, 12), indexing="ij"); r = .20 + .16 * v; cloth(e, np.stack([np.cos(u) * r * 1.25, np.sin(u) * r * .8, 1.62 - v * (1.0 + .12 * np.sin(u * 5))], -1), "ClothBrown", .5)
    for s in (-1, 1): cloth(e, np.stack([s * (.15 + .6 * v), .10 * np.cos(u), 1.60 + .10 * np.sin(u) - .10 * v * (np.sin(u) < 0)], -1), "ClothBrown", .5)
    e.ball((0, 0, 1.90), (.15, .15, .18), "ClothRag", 14); e.lathe([(.36, 0), (.17, .04), (.12, .24), (0, .28)], "ClothOchre", (0, 0, 2.0), 18); [e.ball((s * .055, -.14, 1.93), (.022, .012, .022), "Black", 8) for s in (-1, 1)]
def Garden(e):
    """Vegetable rows."""
    for j in range(4):
        y = -1.35 + .9 * j; x = np.linspace(-2.2, 2.2, 14); e.tube(np.stack([x, y + .03 * np.sin(x * 4), x * 0 - .02], 1), .20, "Bark", 9)
        for i in range(9): p = np.array([-2 + .5 * i + e.r.normal() * .04, y, .16]); [e.tube([p, p + [C(b) * .09, S(b) * .09, .10], p + [C(b) * .17, S(b) * .17, .05]], [.03, .045, .004], "ClothGreen", 5) for b in np.linspace(0, TAU, 7)[:-1]]; j % 2 and e.ball(p + [0, 0, .05], (.075, .075, .07), "ClothOchre", 10)
def IronPiece(e): e.block((0, 0, .08), (.42, .16, .10), "Steel", 20, bevel=.03); e.block((.05, .02, .18), (.40, .15, .10), "Steel", -14, bevel=.03); e.tube([(-.2, -.06, .24), (.2, .06, .25)], .012, "Brass", 6)
def Medallion(e): a = np.linspace(0, TAU, 40); e.lathe([(0, .02), (.13, .02), (.15, .03), (.15, 0), (0, 0)], "Gold", (0, 0, .24), 30, rot(0, 0, 78)); anchor(e, (0, -.035, .245), .20, "Silver"); e.tube([(-.02, .02, .39), (-.14, .06, .34), (-.20, .02, .10), (-.05, .0, .02), (.15, .03, .02), (.18, .05, .22), (.02, .02, .39)], .007, "Gold", 5)
def CrowBody(e):
    """Faces +X. Pivot at the feet, real size in metres."""
    e.fuse(lambda q: [q.ball((0, 0, .17), (.115, .058, .062), "x"), q.ball((.09, 0, .215), (.055, .045, .055), "x"), q.ball((.13, 0, .25), (.042, .036, .038), "x")], "Black", .011, 2, (.002, .05)); e.tube([(.16, 0, .252), (.20, 0, .247), (.235, 0, .235)], [.016, .012, .001], "DarkSteel", 7); [e.ball((.150, s * .028, .262), (.006,) * 3, "GlowEmber", 6) for s in (-1, 1)]
    [e.tube([(-.08, .012 * i, .165), (-.16, .020 * i, .145), (-.235, .028 * i, .125)], [.020, .018, .003], "Black", 5) for i in (-1, 0, 1)]
    for s in (-1, 1): e.tube([(.01, s * .025, .12), (.0, s * .028, .06), (.012, s * .028, .005)], .006, "DarkSteel", 5); [e.tube([(.012, s * .028, .006), (.012 + .035 * C(b), s * .028 + .035 * S(b), .002)], [.005, .001], "DarkSteel", 4) for b in (-.6, 0, .6, PI)]
def CrowWing(e):
    """Right wing, spread towards -Y in Blender, pivot at the shoulder."""
    e.tube([(.02, 0, 0), (.045, -.13, .01), (.02, -.24, .0)], [.022, .016, .008], "Black", 6)
    for i in range(11): t = i / 10; o = np.array([.03 + .02 * S(t * 3), -.01 - .225 * t, 0]); d = np.array([-C(t * 1.25), -S(t * 1.25), 0]); L = .13 + .10 * t; w = np.array([-d[1], d[0], 0]) * .020; q = np.linspace(0, 1, 5); G = np.stack([[o + d * L * x + w * k * (1 - x ** 3) + [0, 0, -.006 * x - .002 * (i % 2)] for k in (-1, 0, 1)] for x in q]); cloth(e, G, "Black", 0)
import types
ALL = {n: f for n, f in list(globals().items()) if isinstance(f, types.FunctionType) and f.__module__ == "__main__" and n[0].isupper()}
NOCOL = {"WindmillSails", "BeaconFire", "CrowBody", "CrowWing", "IronPiece", "Medallion", "Garden", "Vortex", "CableSpan", "AnchorCore", "WorldShard", "CableFall"}
if __name__ == "__main__":
    from characters import COL
    import time; a = sys.argv[sys.argv.index("--") + 1:]; view = "--view" in a; names = [x for x in a if not x.startswith("--")] or list(ALL); clear(); obs = []; meta = {}
    part = next((x[7:] for x in a if x.startswith("--part=")), None)
    if part: i, n = map(int, part.split("/")); names = names[i::n]
    COL.update(Brick=(.24, .21, .18, 0, .9), BrickDark=(.11, .10, .10, 0, .9), StoneDark=(.10, .095, .095, 0, .9), Slab=(.28, .25, .22, 0, .85), Wall=(.24, .22, .19, 0, .9), Roof=(.08, .085, .11, 0, .6), Plank=(.15, .10, .06, 0, .8), Rock=(.17, .16, .15, 0, .95), Plate=(.12, .12, .13, .9, .5), RustPlate=(.18, .10, .06, .4, .7), Cable=(.02, .02, .022, 0, .5), Meat=(.13, .035, .04, 0, .45), FX=(.4, .1, .8, 0, 1))
    for n in names:
        t = time.time(); e = Env(sum(map(ord, n))); ALL[n](e); ob = e.build("SM_" + n, ao=0 if n in ("Vortex",) else .5 if len(np.concatenate(e.V)) < 60000 else 0); export_static(ob, f"{EXP}SM_{n}.fbx"); d = ob.dimensions; meta["SM_" + n] = dict(folder="/Game/Meshes/World", nanite=n not in ("Vortex", "CrowBody", "CrowWing"), collision="none" if n in NOCOL else "complex"); print(f"@@ {n} tris {ob['tris']} {d.x:.1f}x{d.y:.1f}x{d.z:.1f} {time.time() - t:.0f}s", flush=True); obs.append(ob)
        if view:
            for o in obs[:-1]: o.hide_render = True
            for o in bpy.data.objects:
                if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
            preview([ob], f"{ROOT}/Saved/env_{n}.png", (640, 520), ((-32, 14),), ob.matrix_world @ (sum((Vector(c) for c in ob.bound_box), Vector()) / 8), max(d) * 1.25, COL)
    f = f"{EXP}environment.json"; import json
    if part: f = f"{EXP}environment_{part[0]}.json"
    old = json.load(open(f)) if os.path.exists(f) else {}; old.update(meta); json.dump(old, open(f, "w"), indent=1)
