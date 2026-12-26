"""Edits the trailer from the frames shot by -SutureFilm: python Tools/trailer.py wide|tall fr|en [first last] ; python Tools/trailer.py sound
Frames in Saved/Film (3414x1920, 30 per second), result in Saved/Trailer. The cuts fall on the bars of Music_Boss (160 beats per minute)."""
import sys, os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); OUT = "Saved/Trailer"; os.makedirs(OUT, exist_ok=True); FPS, LEN = 30, 30.0
# start, shot, first frame, centre of the vertical picture (from, to), sounds (file, delay, gain)
CUTS = [(0, "w1", 0, (.56, .60), ()), (3, "w2", 0, (.60, .58), ()), (6, "w4", 0, (.53, .53), ()), (7.5, "w3", 0, (.55, .55), ()),
    (9, "h_chev", 6, (.48, .58), (("Chev", 0, .8),)), (9.75, "h_forg", 6, (.50, .60), (("Forg", 0, 1.2),)), (10.5, "h_sorc", 0, (.55, .60), (("Sorc_B", 0, .7),)),
    (12, "h_mois", 6, (.45, .54), (("Mois", 0, .8),)), (12.75, "h_guer", 8, (.42, .50), (("Guer_B", 0, .7),)), (13.5, "h_tiss", 6, (.5, .5), (("Tiss_B", 0, .8),)),
    (15, "h_forg2", 6, (.44, .38), (("Forg_A", 0, .7),)), (15.75, "h_cler", 6, (.42, .40), (("Cler_B", 0, .7),)), (16.5, "h_chro", 6, (.55, .55), (("Chro_B", 0, .8),)),
    (18, "b1", 106, (.50, .48), (("SwingHeavy", 0, .6), ("Impact", 0, .9))), (19.5, "b2", 100, (.50, .52), (("Growl", 0, 2.2),)), (21, "b3", 132, (.52, .50), (("Impact", 0, .9),)), (22.5, "b4", 44, (.54, .54), (("Roar", 0, 1.1),)),
    (24, "l2", 0, (.38, .62), (("Impact", 0, .6),)), (25.5, "l1", 0, (.50, .50), (("Impact", 0, .6),))]
# start, end, style, French, English
TEXT = [(.35, 2.85, "line", "Ouroth dévore les mondes.", "Ouroth devours worlds."), (3.2, 5.85, "line", "Leurs restes se recousent.", "Their remains are sewn together."), (6.2, 8.85, "line", "Vous êtes à l'intérieur.", "You are inside."),
    (9, 18, "head", "Onze classes", "Eleven classes"), (9, 9.75, "name", "Chevalier", "Knight"), (9.75, 10.5, "name", "Forge-Âme", "Soulforger"), (10.5, 12, "name", "Sorcier", "Sorcerer"), (12, 12.75, "name", "Moissonneur d'Échos", "Echo Reaper"), (12.75, 13.5, "name", "Guerrier", "Warrior"), (13.5, 15, "name", "Tisse-Faille", "Riftweaver"), (15, 15.75, "name", "Forge-Âme", "Soulforger"), (15.75, 16.5, "name", "Clerc", "Cleric"), (16.5, 18, "name", "Chronarque", "Chronarch"),
    (18, 19.5, "boss", "Vharn|Chevalier de l'Ancre", "Vharn|Knight of the Anchor"), (19.5, 21, "boss", "La Matriarche|des Câbles", "The Matriarch|of Cables"), (21, 22.5, "boss", "Osric|Le Roi Cousu", "Osric|The Sewn King"), (22.5, 24, "boss", "Ouroth|Le Dévoreur d'Univers", "Ouroth|Devourer of Universes"),
    (24, 26.7, "line", "Jusqu'à 4 joueurs en coopération", "Up to 4 players in co-op"), (27.4, 30, "end", "Tuez Ouroth de l'intérieur.", "Kill Ouroth from within.")]
F = lambda size, w=600: (lambda f: (f.set_variation_by_axes([w]), f)[1])(ImageFont.truetype("Content/UI/Fonts/Cinzel.ttf", size))
CREAM, GOLD = (244, 232, 208), (232, 178, 92)

def sound():
    ins, fl, tags = ["-ss", "87.0", "-t", "30", "-i", "ArtSource/Audio/raw/Music_Boss.mp3"], ["[0]volume=0.95,afade=t=in:d=0.04,afade=t=out:st=28.6:d=1.4[a0]"], ["[a0]"]
    ev = [(t + d, f, g) for t, _, _, _, s in CUTS for f, d, g in s] + [(0, "Crows", 1.5), (7.5, "Implode", 1.5), (27, "Banner", 1.0), (27, "Explosion", .5)]
    for i, (t, f, g) in enumerate(ev, 1): ins += ["-i", f"ArtSource/Audio/raw/{f}.mp3"]; fl.append(f"[{i}]aresample=48000,aformat=channel_layouts=stereo,volume={g * .75},adelay={int(t * 1000)}:all=1[a{i}]"); tags.append(f"[a{i}]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fl) + ";" + "".join(tags) + f"amix=inputs={len(tags)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st=28.8:d=1.2", "-ar", "48000", "-t", "30", f"{OUT}/sound.wav"], check=True)

def stitch(d, x0, x1, y, k, s):
    """The gold thread sewn under a title, drawn from left to right."""
    x = x0 + (x1 - x0) * k; d.line((x0, y, x, y), fill=GOLD + (255,), width=max(2, int(2 * s))); n = max(2, int((x1 - x0) / (34 * s)))
    for i in range(n):
        c = x0 + (x1 - x0) * (i + .5) / n
        if c < x: d.line((c - 5 * s, y + 8 * s, c + 5 * s, y - 8 * s), fill=GOLD + (255,), width=max(2, int(3 * s)))

def main(tall, en, first=0, last=None):
    W, H = (1080, 1920) if tall else (1920, 1080); S = 1.; logo = Image.open("ArtSource/UI/T_UI_Logo.png").convert("RGBA"); logo = logo.crop(logo.getbbox())
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.sqrt(((xx / W - .5) * 1.1) ** 2 + ((yy / H - .5) * 1.1) ** 2); vig = (1 - .32 * np.clip((r - .30) / .5, 0, 1) ** 1.6)[..., None]
    foot = np.clip((yy / H - .58) / .42, 0, 1)[..., None] * .38
    name = f"{OUT}/SUTURE_{'9x16' if tall else '16x9'}_{'EN' if en else 'FR'}.mp4"; still = last is not None
    enc = None if still else subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{OUT}/sound.wav", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", name], stdin=subprocess.PIPE)
    def width(d, s, f, tr): return sum(d.textlength(c, f) + tr for c in s) - tr
    def spaced(d, x, y, s, f, tr, col):
        for c in s: d.text((x, y), c, font=f, fill=col, anchor="ls"); x += d.textlength(c, f) + tr
    def fit(d, s, size, tr, mx, w=600):
        while width(d, s, F(size, w), tr * size) > mx: size -= 2
        return F(size, w), size
    for n in ([first] if still else range(int(LEN * FPS))):
        t = n / FPS + 1e-6; i = max(j for j, c in enumerate(CUTS) if c[0] <= t); t0, shot, f0, (c0, c1), _ = CUTS[i]; t1 = CUTS[i + 1][0] if i + 1 < len(CUTS) else LEN; e = (t - t0) / (t1 - t0); k = min(f0 + int((t - t0) * FPS + .01), LAST[shot])
        im = Image.open(f"Saved/Film/{shot}_{k:04d}.png").convert("RGB"); w, h = im.size; z = 1 + (.045 * np.exp(-(t - t0) * 9) if t0 >= 9 else 0)
        if tall: cw = h * W / H / z; ch = h / z; cx = min(max((c0 + (c1 - c0) * e) * w, cw / 2), w - cw / 2)
        else: cw, ch, cx = w / z, h / z, w / 2
        im = im.resize((W, H), Image.LANCZOS, box=(max(0, cx - cw / 2), h / 2 - ch / 2, min(w, cx + cw / 2), h / 2 + ch / 2)); a = np.asarray(im).astype(np.float32) / 255
        a = np.clip(a, 0, 1); a = a * .82 + .18 * (a * a * (3 - 2 * a)); g = a.mean(2, keepdims=True); a = g + (a - g) * 1.06; a = a * vig
        q = min(1, t / .5); a = a * q; fl = (t - t0) * FPS  # Opening from black, then one bright frame on the main accents.
        if t0 in (9, 18, 24, 25.5) and fl < 3: a = a + (1 - a) * (.55, .28, .10)[int(fl)]
        if t0 == 7.5 and t1 - t < .12: a = a * .15
        dark = np.clip((t - 26.8) / .5, 0, 1); a = a * (1 - .62 * dark) * (1 - np.clip((t - 29.3) / .65, 0, 1)); a = a * (1 - foot * (0 if t > 27 else 1))
        T = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(T); L = []
        for b, z_, st, fr, eg in TEXT:
            if not b <= t < z_: continue
            s = eg if en else fr; al = min(1, (t - b) / (.30 if st in ("line", "end") else .10), (z_ - t) / .22 if st in ("line", "head") else 1); mx = W * (.86 if tall else .80); X = Image.new("RGBA", (W, H), (0, 0, 0, 0)); x = ImageDraw.Draw(X); grow = min(1, (t - b) / .55); grow = 1 - (1 - grow) ** 3
            if st == "line":
                f, sz = fit(x, s, 72, .03, W * (1.55 if tall else .8)); tr = sz * (.03 + .02 * (t - b) / (z_ - b)); rows = [s]; y = H * (.74 if tall else .84)
                if tall and width(x, s, f, sz * .05) > mx:
                    ws = s.split(" "); j = min(range(1, len(ws)), key=lambda j: abs(len(" ".join(ws[:j])) - len(" ".join(ws[j:])))); rows = [" ".join(ws[:j]), " ".join(ws[j:])]; f, sz = fit(x, max(rows, key=len), 84, .05, mx); tr = sz * .035
                for q_, row in enumerate(rows): wd = width(x, row, f, tr); spaced(x, (W - wd) / 2, y + q_ * sz * 1.25, row, f, tr, CREAM + (255,))
                wd = min(width(x, rows[0], f, tr), mx) * .8; stitch(x, (W - wd) / 2, (W + wd) / 2, y + (len(rows) - 1) * sz * 1.25 + sz * .75, grow, 1.3 if tall else 1.)
            elif st == "head":
                f = F(58 if tall else 46); tr = 10; s = s.upper(); wd = width(x, s, f, tr); y = H * .15 if tall else H * .115; spaced(x, (W - wd) / 2, y, s, f, tr, CREAM + (255,)); stitch(x, (W - wd) / 2, (W + wd) / 2, y + 30, grow, 1.)
            elif st == "name":
                f, sz = fit(x, s, 84 if tall else 72, .04, mx); wd = width(x, s, f, sz * .04); y = H * .79 if tall else H * .88; spaced(x, (W - wd) / 2 if tall else W * .07, y, s, f, sz * .04, CREAM + (255,))
            elif st == "boss":
                p, sub = s.split("|"); p = p.upper(); f, sz = fit(x, p, 150 if tall else 132, .05, mx); wd = width(x, p, f, sz * .05); y = H * .76 if tall else H * .84; x0 = (W - wd) / 2 if tall else W * .07; spaced(x, x0, y, p, f, sz * .05, CREAM + (255,)); stitch(x, x0, x0 + wd, y + 34, grow, 1.2); f2, s2 = fit(x, sub, 58 if tall else 48, .03, mx, 500); w2 = width(x, sub, f2, s2 * .03); spaced(x, (W - w2) / 2 if tall else x0, y + 104, sub, f2, s2 * .03, GOLD + (255,))
            else:
                f, sz = fit(x, s, 60 if tall else 50, .05, mx, 500); wd = width(x, s, f, sz * .05); spaced(x, (W - wd) / 2, H * (.62 if tall else .70), s, f, sz * .05, CREAM + (255,))
            if al < 1: X.putalpha(X.getchannel("A").point(lambda v: int(v * max(0, al))))
            T.alpha_composite(X)
        if t >= 27:
            u = min(1, (t - 27) / .35); lw = int(W * (.88 if tall else .60) * (1.10 - .10 * (1 - (1 - u) ** 3) + .012 * (t - 27))); g_ = logo.resize((lw, lw * logo.height // logo.width), Image.LANCZOS); g_.putalpha(g_.getchannel("A").point(lambda v: int(v * u))); T.alpha_composite(g_, ((W - lw) // 2, int(H * (.47 if tall else .45) - g_.height / 2)))
        if t > 29.3: T.putalpha(T.getchannel("A").point(lambda v, m=max(0, 1 - (t - 29.3) / .65): int(v * m)))
        A = T.getchannel("A")
        if A.getbbox():
            sh = np.asarray(A.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(5)).resize((W, H))).astype(np.float32)[..., None] / 255; a = a * (1 - .75 * np.clip(sh * 1.5, 0, 1)); m = np.asarray(A).astype(np.float32)[..., None] / 255; a = a * (1 - m) + np.asarray(T.convert("RGB")).astype(np.float32) / 255 * m
        o = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
        if still: Image.fromarray(o).save(f"Saved/tmp/tr/st_{'t' if tall else 'w'}{'e' if en else 'f'}_{n:04d}.jpg", quality=90)
        else: enc.stdin.write(o.tobytes())
    if enc: enc.stdin.close(); print(name, enc.wait())

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "sound": sound(); sys.exit()
    LAST = {}
    for f in os.listdir("Saved/Film"): s, n = f[:-4].rsplit("_", 1); LAST[s] = max(LAST.get(s, 0), int(n))
    for s in LAST:
        if s[0] in "lh": LAST[s] -= 1  # The actors leave on the last frame.
    if len(a) > 2: [main(a[0] == "tall", a[1] == "en", int(x), 1) for x in a[2:]]
    else: main(a[0] == "tall", a[1] == "en")
