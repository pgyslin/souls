"""Draws the pictures of the interface with the headless Edge browser: icons, buttons of the gamepad and mouse, logo.
Icons come from game-icons.net (CC BY 3.0). Their SVG files are kept in ArtSource/UI/icons, one per cell, named after the author.
Usage: python Tools/make_ui.py [icons.zip]   The archive is only needed to add an icon.
Writes ArtSource/UI/T_UI_*.png and Source/Suture/SutureIcons.inl"""
import os, re, subprocess, sys, zipfile, tempfile, glob
import numpy as np
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); O = os.path.join(R, "ArtSource", "UI"); EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
# Name used by the game, then name of the drawing. Rows of the class and skill tables come first.
ICONS = """Chevalier templar-shield|Guerrier croc-sword|Voleur hooded-assassin|Pisteur high-shot|Sorcier crystal-wand|Clerc flanged-mace|Gunslinger revolver|TisseFaille sewing-needle|ForgeAme gauntlet|Moissonneur reaper-scythe|Chronarque clockwork
Chev_A shield-bash|Chev_B anchor|Guer_A spinning-sword|Guer_B earth-crack|Vole_A two-shadows|Vole_B thrown-daggers|Pist_A wolf-trap|Pist_B striking-arrows|Sorc_A star-swirl|Sorc_B falling-star|Cler_A healing|Cler_B sunbeams
Guns_A gunshot|Guns_B time-bomb|Tiss_A magic-portal|Tiss_B black-hole-bolas|Forg_A fire-breath|Forg_B burning-embers|Mois_A soul|Mois_B screaming|Chro_A stopwatch|Chro_B time-trap
Flask health-potion|Shard crystal-cluster|Quest scroll-unfurled|Vitality heart-organ|Endurance lungs|Power fist|Will third-eye|Facile feather|Normal crossed-swords|Dur death-skull|Screen tv|Sound sound-on|Game gamepad|Eye eye-of-horus|Keys keyboard
Fire campfire|Compass compass|Talk conversation|Seal1 anchor|Seal2 spider-face|Seal3 crowned-skull|Seal4 swallower|Party three-friends|Film film-spool|Exit exit-door|Lock padlock|Knobs settings-knobs|Relic star-medal|Book open-book|Map treasure-map|Thread yarn|Swords axe-sword|Light broadsword|Heavy anvil-impact
Seal5 crown|Seal6 tombstone|Seal7 crowned-heart|Seal8 crab-claw|Seal9 trident|Seal10 lion""".replace("\n", "|").split("|")
ICONS = [i.split() for i in ICONS]; COLS, CELL = 9, 224
if len(sys.argv) > 1:
    z = zipfile.ZipFile(sys.argv[1])
    for _, n in ICONS:
        f = next(x for x in z.namelist() if x.endswith("/" + n + ".svg")); open(f"{O}/icons/{f.split('/')[1]}--{n}.svg", "wb").write(z.read(f))
SVG = {os.path.basename(f)[:-4].split("--")[1]: open(f, encoding="utf-8").read() for f in glob.glob(O + "/icons/*.svg")}

def shoot(html, w, h, out, scale=1):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        p = t.replace("\\", "/") + "/a.html"; open(p, "w", encoding="utf-8").write(html)
        subprocess.run([EDGE, "--headless", "--disable-gpu", f"--user-data-dir={t}/edge", "--default-background-color=00000000", "--allow-file-access-from-files", "--virtual-time-budget=3000", f"--force-device-scale-factor={scale}", f"--screenshot={out}", f"--window-size={w},{h}", "file:///" + p], capture_output=True, timeout=90)
    im = Image.open(out).convert("RGBA"); print(os.path.basename(out), im.size); return im

rows = -(-len(ICONS) // COLS); cells = ""
for i, (_, n) in enumerate(ICONS):
    s = re.sub(r'<path d="M0 0h512v512H0z"/>', "", SVG[n]); s = s.replace("<svg ", f'<svg style="position:absolute;left:{i % COLS * CELL + 14}px;top:{i // COLS * CELL + 14}px" width="{CELL - 28}" height="{CELL - 28}" ', 1); cells += s
im = shoot(f"<body style='margin:0;background:transparent'>{cells}</body>", 2048, 2048, O + "/T_UI_Icons.png")
a = np.array(im); a[..., :3] = 255; Image.fromarray(a).save(O + "/T_UI_Icons.png")  # White everywhere: the game gives the colour, and small sizes keep clean edges.
with open(R + "/Source/Suture/SutureIcons.inl", "w", encoding="utf-8", newline="\n") as f:
    f.write("// Written by Tools/make_ui.py: cells of T_UI_Icons, from left to right and from top to bottom.\n"); f.write(f"constexpr int32 GIconCols = {COLS};\nconstexpr float GIconCell = {CELL}.f / 2048.f;\n")
    f.write("static const TCHAR* GIconNames[] = { " + ", ".join(f'TEXT("{n}")' for n, _ in ICONS) + " };\n")

# --- Buttons of the gamepad and of the mouse, 8 x 5 cells. The order is that of GGlyphs in SutureStyle.cpp.
B = "#e9dfc8"; K = "#17151a"; F = "font-family='Arial' font-weight='700' text-anchor='middle'"
def disc(t, c): return f"<circle cx='64' cy='64' r='52' fill='{K}' stroke='{c}' stroke-width='7'/><text x='64' y='86' font-size='62' fill='{c}' {F}>{t}</text>"
def shape(s, c): return f"<circle cx='64' cy='64' r='52' fill='{K}' stroke='#8d8a94' stroke-width='5'/><g fill='none' stroke='{c}' stroke-width='8' stroke-linejoin='round' stroke-linecap='round'>{s}</g>"
def tab(t, trig=False): d = "M20 98 V58 Q20 22 56 22 H72 Q108 22 108 58 V98 Z" if trig else "M12 92 V60 Q12 38 38 38 H90 Q116 38 116 60 V92 Z"; return f"<path d='{d}' fill='{K}' stroke='{B}' stroke-width='6' stroke-linejoin='round'/><text x='64' y='{82 if trig else 82}' font-size='{42}' fill='{B}' {F}>{t}</text>"
def stick(t, press=False, ring=True): return f"<circle cx='64' cy='64' r='50' fill='{K}' stroke='{B}' stroke-width='5'/><circle cx='64' cy='64' r='34' fill='{'#e9dfc8' if press else '#2b2830'}' stroke='{B}' stroke-width='4'/><text x='64' y='80' font-size='44' fill='{K if press else B}' {F}>{t}</text>" + ("" if press else f"<g fill='{B}'><path d='M64 4 l8 9 h-16z'/><path d='M64 124 l8 -9 h-16z'/><path d='M4 64 l9 8 v-16z'/><path d='M124 64 l-9 8 v-16z'/></g>")
def cross(d):
    p = {"U": (50, 14, 28, 36), "D": (50, 78, 28, 36), "L": (14, 50, 36, 28), "R": (78, 50, 36, 28)}; q = p.get(d)
    return f"<path d='M50 14 H78 V50 H114 V78 H78 V114 H50 V78 H14 V50 H50 Z' fill='{K}' stroke='{B}' stroke-width='6' stroke-linejoin='round'/>" + (f"<rect x='{q[0]}' y='{q[1]}' width='{q[2]}' height='{q[3]}' fill='{B}'/>" if q else "")
def small(s): return f"<rect x='14' y='34' width='100' height='60' rx='30' fill='{K}' stroke='{B}' stroke-width='6'/><g fill='none' stroke='{B}' stroke-width='6' stroke-linecap='round'>{s}</g>"
def mouse(on="", extra=""):
    p = {"L": "M34 58 V44 Q34 14 61 14 V58 Z", "R": "M94 58 V44 Q94 14 67 14 V58 Z", "M": "M57 24 h14 v28 h-14 Z", "4": "M22 58 h12 v16 h-12 Z", "5": "M22 78 h12 v16 h-12 Z"}
    return f"<path d='M34 44 Q34 14 64 14 Q94 14 94 44 V84 Q94 114 64 114 Q34 114 34 84 Z' fill='{K}' stroke='{B}' stroke-width='6'/><path d='M34 60 H94 M64 14 V60' stroke='{B}' stroke-width='4'/>" + "".join(f"<path d='{p[c]}' fill='#ff9c3d'/>" for c in on) + extra
UP = "<path d='M64 20 l14 16 h-28z' fill='#ff9c3d'/>"; DN = "<path d='M64 56 l14 -16 h-28z' fill='#ff9c3d'/>"
G = [disc("A", "#7bd05a"), disc("B", "#ef5b4c"), disc("X", "#5aa8f0"), disc("Y", "#f2c53d"), tab("LB"), tab("RB"), tab("LT", True), tab("RT", True),
    shape("<path d='M42 42 L86 86 M86 42 L42 86'/>", "#8fb4ee"), shape("<circle cx='64' cy='64' r='25'/>", "#f0706e"), shape("<rect x='42' y='42' width='44' height='44'/>", "#e59ad0"), shape("<path d='M64 36 L90 82 H38 Z'/>", "#5fd0b0"), tab("L1"), tab("R1"), tab("L2", True), tab("R2", True),
    stick("L"), stick("R"), stick("L", True), stick("R", True), cross("U"), cross("D"), cross("L"), cross("R"),
    small("<path d='M46 52 H82 M46 64 H82 M46 76 H82'/>"), small("<rect x='42' y='50' width='24' height='20'/><path d='M58 78 H84 V60'/>"), mouse("L"), mouse("R"), mouse("M"), mouse("4"), mouse("5"), mouse("", UP),
    mouse("", DN), mouse("", f"<g fill='#ff9c3d'><path d='M64 0 l7 9 h-14z'/><path d='M64 128 l7 -9 h-14z'/><path d='M14 66 l9 7 v-14z'/><path d='M114 66 l-9 7 v-14z'/></g>"), cross("")]
g = "".join(f"<svg style='position:absolute;left:{i % 8 * 128}px;top:{i // 8 * 128}px' width='128' height='128'>{s}</svg>" for i, s in enumerate(G))
def bleed(im):
    """Colour under the transparent border, so that small sizes have no dark rim."""
    a = np.array(im).astype(np.float32); c, w = a[..., :3] * a[..., 3:] / 255, a[..., 3:] / 255
    for _ in range(3): 
        for ax in (0, 1): c = c + np.roll(c, 1, ax) * .5 + np.roll(c, -1, ax) * .5; w = w + np.roll(w, 1, ax) * .5 + np.roll(w, -1, ax) * .5
    q = c / np.maximum(w, 1e-4); m = a[..., 3:] / 255; a[..., :3] = a[..., :3] * m + np.where(w > 1e-4, q, 30) * (1 - m); return Image.fromarray(a.clip(0, 255).astype(np.uint8))
bleed(shoot(f"<body style='margin:0;background:transparent'>{g}</body>", 1024, 1024, O + "/T_UI_Glyphs.png")).save(O + "/T_UI_Glyphs.png")

# --- Logo: the word is cut in two and sewn back with gold thread.
W, H = 1536, 448; font = "file:///" + os.path.abspath(R + "/Content/UI/Fonts/Cinzel.ttf").replace("\\", "/")
cut = lambda x: 246 - (x - W / 2) * .055; st = ""
for i in range(15):
    x = 150 + i * 88; y = cut(x); k = 1 if i % 2 else -1
    st += f"<g transform='rotate({-3 + k * 5} {x} {y})'><ellipse cx='{x - 9 * k}' cy='{y - 31}' rx='4.6' ry='4' fill='#0a0608'/><ellipse cx='{x + 9 * k}' cy='{y + 31}' rx='4.6' ry='4' fill='#0a0608'/><path d='M{x - 9 * k} {y - 31} C{x - 14 * k} {y - 8} {x + 14 * k} {y + 8} {x + 9 * k} {y + 31}' stroke='#3a1c06' stroke-width='11' fill='none' stroke-linecap='round'/><path d='M{x - 9 * k} {y - 31} C{x - 14 * k} {y - 8} {x + 14 * k} {y + 8} {x + 9 * k} {y + 31}' stroke='url(#t)' stroke-width='7' fill='none' stroke-linecap='round'/></g>"
word = f"<text x='{W / 2}' y='322' font-size='262' font-family='Cz' font-weight='600' text-anchor='middle' textLength='1290' fill='url(#g)' filter='url(#e)'>SUTURE</text>"
logo = f"""<style>@font-face{{font-family:Cz;src:url('{font}');font-weight:400 900}}body{{margin:0;background:transparent}}</style><svg width='{W}' height='{H}'><defs>
<linearGradient id='g' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#fff6df'/><stop offset='.42' stop-color='#d9c9a4'/><stop offset='.6' stop-color='#8d7650'/><stop offset='1' stop-color='#e6d3a8'/></linearGradient>
<linearGradient id='t' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#ffe2a0'/><stop offset='.5' stop-color='#ff9a35'/><stop offset='1' stop-color='#b85210'/></linearGradient>
<filter id='e' x='-10%' y='-20%' width='120%' height='150%'><feDropShadow dx='0' dy='5' stdDeviation='7' flood-color='#000' flood-opacity='.85'/></filter>
<filter id='b' x='-20%' y='-200%' width='140%' height='500%'><feGaussianBlur stdDeviation='9'/></filter>
<clipPath id='u'><path d='M0 0 H{W} V{cut(W) - 4} L0 {cut(0) - 4} Z'/></clipPath><clipPath id='d'><path d='M0 {H} H{W} V{cut(W) + 4} L0 {cut(0) + 4} Z'/></clipPath></defs>
<path d='M110 {cut(110)} L{W - 110} {cut(W - 110)}' stroke='#ff8a2a' stroke-width='13' opacity='.75' filter='url(#b)'/>
<g clip-path='url(#u)'><g transform='translate(-7 -3)'>{word}</g></g><g clip-path='url(#d)'><g transform='translate(7 4)'>{word}</g></g>
<path d='M112 {cut(112)} L{W - 112} {cut(W - 112)}' stroke='#12070a' stroke-width='7'/>{st}
<g transform='translate({W - 118} {cut(W - 118)}) rotate(-3)'><path d='M0 0 L92 -5 L116 0 L92 5 Z' fill='#f4ead2' stroke='#4b3a22' stroke-width='1.5'/><ellipse cx='12' cy='0' rx='9' ry='2' fill='#1a1010'/></g></svg>"""
bleed(shoot(logo, W, H, O + "/T_UI_Logo.png")).save(O + "/T_UI_Logo.png")
