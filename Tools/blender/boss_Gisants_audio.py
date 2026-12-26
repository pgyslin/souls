"""Stone sounds of Les Gisants, made from noise and short resonances. Usage: python Tools/blender/boss_Gisants_audio.py"""
import numpy as np, wave, os
R = 48000; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ArtSource", "Audio", "wav"); rng = np.random.default_rng(12)
def band(n, lo, hi, seed=None):
    """Noise between two frequencies, in hertz."""
    g = rng if seed is None else np.random.default_rng(seed); S = np.fft.rfft(g.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / R); S *= 1 / (1 + (lo / np.maximum(f, 1)) ** 6) / (1 + (f / hi) ** 6); x = np.fft.irfft(S, n); return x / np.abs(x).max()
def put(a, x, t, k=1.): i = int(t * R); m = min(len(x), len(a) - i); a[i:i + m] += x[:m] * k if m > 0 else 0
def knock(f, d, bright=1.):
    """One stone against another: a click and three short modes that do not agree."""
    n = int(d * 5 * R); t = np.arange(n) / R; x = sum(np.sin(2 * np.pi * f * q * t + rng.uniform(0, 6)) * np.exp(-t / (d * w)) * a for q, w, a in ((1, 1, 1), (1.73, .6, .6), (2.89, .35, .4 * bright), (4.6, .2, .25 * bright))); c = band(n, 900, 7000 * bright + 500) * np.exp(-t / .006) * .9; return x * .5 + c
def boom(d, f0, f1): n = int(d * 3 * R); t = np.arange(n) / R; f = f1 + (f0 - f1) * np.exp(-t / .05); return np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-t / d)
def scrape(d, lo, hi, rate):
    """Block dragged on a floor: rough noise cut by the grains that catch."""
    n = int(d * R); t = np.arange(n) / R; g = np.zeros(n); p = 0.
    while p < d: put(g, np.exp(-np.arange(int(.05 * R)) / R / .012), p, rng.uniform(.3, 1.)); p += rng.exponential(1 / rate)
    return (band(n, lo, hi) * (.25 + g) + .5 * band(n, 40, 160) * (.5 + .5 * band(n, 2, 9))) * np.sin(np.clip(t / d, 0, 1) * np.pi) ** .5
def debris(a, t0, d, n, f=(500, 2600), k=.3):
    for _ in range(n): q = rng.random() ** 1.8; put(a, knock(rng.uniform(*f), rng.uniform(.008, .03)), t0 + q * d, k * rng.uniform(.2, 1.) * (1 - .7 * q))
def room(a, d=.9, k=.22): n = int(d * R); t = np.arange(n) / R; h = band(n, 120, 3200) * np.exp(-t / (d * .28)); m = len(a) + n; w = np.fft.irfft(np.fft.rfft(a, m) * np.fft.rfft(h, m), m)[:len(a)]; return a + w / (np.abs(w).max() + 1e-9) * k * np.abs(a).max()
def tone(d, fs, vib=0.): n = int(d * R); t = np.arange(n) / R; return sum(np.sin(2 * np.pi * f * t + vib * np.sin(2 * np.pi * (4.1 + i * .3) * t)) / (i + 1) ** .7 for i, f in enumerate(fs))
def save(name, a, peak=.86):
    a = np.tanh(1.5 * a / np.abs(a).max()); n = int(.012 * R); a[-n * 8:] *= np.linspace(1, 0, n * 8); a = a - a.mean(); a = a / np.abs(a).max() * peak; w = wave.open(os.path.join(O, name + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((a * 32767).astype("<i2").tobytes()); w.close(); print(name, round(len(a) / R, 2), "s rms", round(float(np.sqrt((a ** 2).mean())), 3))
z = lambda d: np.zeros(int(d * R))
a = z(1.6); put(a, boom(.16, 130, 46), 0, 1.); put(a, knock(210, .05), 0, .9); put(a, knock(330, .04), .018, .7); put(a, band(int(.25 * R), 300, 5000) * np.exp(-np.arange(int(.25 * R)) / R / .05), 0, .8); debris(a, .05, 1., 46); save("S_Gisant_Break", room(a))
a = z(1.7); put(a, scrape(.42, 120, 2200, 60), 0, .7); put(a, boom(.20, 105, 38), .14, 1.); put(a, knock(150, .07), .15, .9); debris(a, .2, 1.1, 30); save("S_Gisant_Stele", room(a))
a = z(3.2); put(a, tone(3.2, (98, 146.8, 196.4, 293.1, 441), .5) * np.interp(np.arange(len(a)) / R, [0, 1.1, 1.5, 3.2], [0, 1, .9, 0]) ** 1.5, 0, .30); put(a, scrape(1.4, 150, 1500, 25), 0, .35); put(a, boom(.4, 80, 36), 1.12, .9); put(a, knock(240, .08), 1.12, .5); debris(a, 1.15, 1.2, 24, k=.2); save("S_Gisant_Heir", room(a, 1.4, .4))
a = z(2.8); put(a, scrape(1.1, 100, 1300, 22), 0, .8); put(a, boom(.18, 95, 42), .78, .9); put(a, knock(170, .06), .78, .8); n = int(1.9 * R); t = np.arange(n) / R; put(a, tone(1.9, (110, 131, 164.5, 220), 1.1) * np.sin(np.clip(t / 1.9, 0, 1) * np.pi) ** 2 * (1 + .25 * band(n, 3, 11)), .7, .22); save("S_Gisant_Grief", room(a, 1.6, .45))
a = z(2.6); put(a, scrape(2.4, 90, 1700, 34), 0, 1.); debris(a, .3, 2., 20, k=.25); save("S_Gisant_Rise", room(a, 1.2, .3))
a = z(.55); put(a, boom(.07, 120, 60), 0, .8); put(a, knock(260, .03), .0, .6); put(a, scrape(.25, 200, 2500, 80), .02, .25); save("S_Gisant_Step", room(a, .4, .12))
