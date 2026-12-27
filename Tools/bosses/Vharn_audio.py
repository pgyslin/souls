"""Iron, chain and bell of Vharn, made from noise and short resonances. Usage: python Tools/bosses/Vharn_audio.py"""
import numpy as np, wave, os
R = 48000; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ArtSource", "Audio", "wav"); rng = np.random.default_rng(21); PI = np.pi
T = lambda d: np.arange(int(d * R)) / R
def band(d, lo, hi): n = int(d * R); S = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / R); S *= 1 / (1 + (lo / np.maximum(f, 1)) ** 6) / (1 + (f / hi) ** 6); x = np.fft.irfft(S, n); return x / np.abs(x).max()
def put(a, x, t, k=1.): i = int(t * R); m = min(len(x), len(a) - i); a[i:i + m] += x[:m] * k if m > 0 else 0
def iron(f, d, bright=1., n=9):
    """Bar of iron: partials of a free bar, the high ones die first."""
    t = T(d * 6); q = ((np.arange(n) + 1.5) / 1.5) ** 2 * rng.uniform(.97, 1.03, n); return sum(np.sin(2 * PI * f * x * t + rng.uniform(0, 6)) * np.exp(-t * (1 + i * .55 / bright) / d) / (1 + i * .5) for i, x in enumerate(q) if f * x < 15000)
def boom(d, f0, f1): t = T(d * 4); return np.sin(2 * PI * np.cumsum(f1 + (f0 - f1) * np.exp(-t / .05)) / R) * np.exp(-t / d)
def hit(d, lo, hi): t = T(d * 6); return band(d * 6, lo, hi) * np.exp(-t / d)
def links(a, t0, d, n, k=.5, f=(700, 2600), shape=lambda q: q):
    for _ in range(n): put(a, iron(rng.uniform(*f), rng.uniform(.010, .035), 1.2, 5) + .5 * hit(.004, 2000, 9000)[:1].sum(), t0 + shape(rng.random()) * d, k * rng.uniform(.15, 1.))
def scrape(d, lo, hi, rate):
    n = int(d * R); g = np.zeros(n); p = 0.
    while p < d: put(g, np.exp(-T(.05) / .010), p, rng.uniform(.2, 1.)); p += rng.exponential(1 / rate)
    ring = sum(np.sin(2 * PI * f * T(d) + 3 * band(d, 2, 14)) for f in (830, 1410, 2270)) * .10; return (band(d, lo, hi) * (.2 + g) + ring * (.3 + g)) * np.sin(np.clip(T(d) / d, 0, 1) * PI) ** .5
def whoosh(d, lo, hi, peak=.55, p=2.2): t = T(d) / d; e = np.where(t < peak, (t / peak) ** p, ((1 - t) / (1 - peak)) ** 1.4); return (band(d, lo, hi) + .6 * band(d, lo * .3, lo)) * e
def bell(f, d, n=8): t = T(d); return sum(np.sin(2 * PI * f * q * t + .4 * np.sin(2 * PI * rng.uniform(.6, 2.) * t)) * np.exp(-t * (1 + q * .45) / (d * .38)) * w for q, w in ((.5, .7), (1, 1), (1.19, .6), (1.5, .45), (2, .6), (2.74, .35), (3.76, .22), (5.4, .12)))
def room(a, d=1., k=.22): h = band(d, 100, 3000) * np.exp(-T(d) / (d * .27)); m = len(a) + len(h); w = np.fft.irfft(np.fft.rfft(a, m) * np.fft.rfft(h, m), m)[:len(a)]; return a + w / (np.abs(w).max() + 1e-9) * k * np.abs(a).max()
def save(name, a, peak=.86):
    a = np.tanh(1.5 * a / np.abs(a).max()); n = int(.09 * R); a[-n:] *= np.linspace(1, 0, n); a = a - a.mean(); a = a / np.abs(a).max() * peak; w = wave.open(os.path.join(O, f"S_Vharn_{name}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((a * 32767).astype("<i2").tobytes()); w.close(); print(name, round(len(a) / R, 2))
z = lambda d: np.zeros(int(d * R))
for i in (1, 2): a = z(.8); put(a, whoosh(.6, 110, 700 + 150 * i), 0, 1.); links(a, .22, .4, 9, .18); save(f"Swing_{i}", a)
for i in (1, 2): a = z(1.9); put(a, boom(.20, 130, 38 + 4 * i), 0, 1.1); put(a, iron(88 + 9 * i, .32, .8), 0, .5); put(a, hit(.05, 200, 4200), 0, .9); links(a, .05, .7, 16, .22, shape=lambda q: q * q); save(f"Blow_{i}", room(a))
a = z(2.8); put(a, boom(.34, 120, 31), 0, 1.3); put(a, iron(61, .55, .9), 0, .8); put(a, hit(.09, 120, 3500), 0, 1.); links(a, .12, 1.4, 40, .26, shape=lambda q: q ** 1.6); put(a, bell(97, 2.6), .02, .30); save("Plant", room(a, 1.6, .3))
for i in (1, 2, 3): a = z(1.15); links(a, 0, .95, 46, .8, shape=lambda q: q ** (.8 + .2 * i)); put(a, scrape(1., 900, 5000, 60), 0, .3); save(f"Chain_{i}", room(a, .5, .12))
a = z(1.2); put(a, whoosh(.75, 90, 900, .22, 1.2), 0, 1.); links(a, .03, .8, 40, .35); save("Throw", a)
a = z(1.1); put(a, iron(196, .20, 1.1), 0, .8); put(a, hit(.02, 300, 6000), 0, .9); put(a, boom(.09, 120, 60), 0, .7); links(a, .03, .45, 14, .3); save("Catch", room(a, .6, .15))
a = z(.75); put(a, whoosh(.7, 80, 520, .5, 1.6), 0, 1.); links(a, .1, .5, 12, .10); save("Whir", a)
a = z(3.4); put(a, bell(110, 3.3), 0, 1.); put(a, hit(.03, 400, 5000), 0, .5); put(a, boom(.3, 90, 40), 0, .8); save("Bell", room(a, 1.6, .25))
a = z(1.6); t = T(1.5); put(a, sum(np.sin(2 * PI * f * t + .6 * np.sin(2 * PI * 5 * t)) for f in (220, 331, 442, 663)) * np.sin(np.clip(t / 1.5, 0, 1) * PI) ** 1.3, 0, .20); put(a, whoosh(1.3, 400, 3800, .25, 1.), 0, .6); put(a, boom(.2, 80, 42), 0, .6); save("Gold", a)
for i in (1, 2): a = z(.95); put(a, scrape(.9, 350, 3600, 70), 0, 1.); put(a, scrape(.9, 60, 240, 20), 0, .4); save(f"Scrape_{i}", a)
for i in (1, 2): a = z(.9); t = T(.8); put(a, scrape(.7, 250, 1500, 30), 0, .6); f = np.cumsum(170 + 40 * i + 60 * np.sin(PI * t / .8) + 9 * band(.8, 3, 20)) / R; put(a, np.sign(np.sin(2 * PI * f)) * np.resize(hit(.14, 200, 2000), len(t)) * 1.2, .02, .5); links(a, .1, .6, 8, .25); save(f"Creak_{i}", a)
for i in (1, 2, 3): a = z(.45); put(a, iron(300 + 70 * i, .05, 1.), 0, .7); put(a, hit(.012, 500, 7000), 0, .8); put(a, boom(.05, 160, 90), 0, .6); save(f"Hit_{i}", a)
a = z(3.2); t = T(3.); put(a, band(3., 60, 420) * np.interp(t, [0, .9, 1.6, 3], [0, 1, .5, 0]) ** 1.4 * (1 + .5 * band(3., 14, 34)), 0, 1.); put(a, scrape(1.2, 200, 1300, 25), .5, .35); links(a, .8, 1.6, 22, .22); put(a, bell(73, 2.4), .9, .22)
for q in rng.random(26): f0 = rng.uniform(500, 1500); d = T(.05); put(a, np.sin(2 * PI * (f0 * d + f0 * 6 * d * d)) * np.exp(-d / .012), .9 + q * 1.9, .10)
save("Wake", room(a, 1.4, .3))
a = z(2.6); put(a, iron(140, .4, 1.3), 0, .8); put(a, hit(.05, 400, 8000), 0, 1.); put(a, boom(.4, 110, 34), .02, 1.); put(a, bell(147, 2.4), .05, .5); put(a, whoosh(1.4, 500, 4500, .15, 1.), .05, .35); save("Split", room(a, 1.4, .3))
