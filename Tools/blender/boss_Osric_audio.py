"""Sounds of Osric: funeral bells, a voice made of seven voices, torn thread, the weight of the mace. Usage: python Tools/blender/boss_Osric_audio.py"""
import numpy as np, wave, os
R = 48000; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ArtSource", "Audio", "wav"); rng = np.random.default_rng(7)
def band(n, lo, hi): S = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / R); S *= 1 / (1 + (lo / np.maximum(f, 1)) ** 6) / (1 + (f / hi) ** 6); x = np.fft.irfft(S, n); return x / np.abs(x).max()
def put(a, x, t=0., k=1.): i = int(t * R); m = min(len(x), len(a) - i); a[i:i + m] += x[:m] * k if m > 0 else 0
def ax(d): return np.arange(int(d * R)) / R
def env(t, xs, ys): return np.interp(t, xs, ys)
def bell(f, d, k=1.):
    """Church bell: hum, prime, minor third, fifth, octave, and a short iron click."""
    t = ax(d); x = sum(a * np.sin(2 * np.pi * f * q * t + rng.uniform(0, 6)) * (1 + .15 * np.sin(2 * np.pi * (.7 + q * .3) * t)) * np.exp(-t / (d * w)) for q, a, w in ((.5, .7, .42), (1, 1, .30), (1.19, .75, .24), (1.5, .45, .18), (2, .6, .16), (2.52, .3, .10), (3.01, .25, .07), (4.1, .16, .05), (5.4, .10, .03))); x[:int(.02 * R)] += band(int(.02 * R), 900, 6000) * np.linspace(1, 0, int(.02 * R)) * 1.2; return x * k
def boom(d, f0, f1): t = ax(d * 3); return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / .05)) / R) * np.exp(-t / d)
def voice(d, f0, vowel, breath=.25, wob=5.):
    """Sung breath: a pulse with its harmonics shaped by three formants."""
    t = ax(d); f = f0 * (1 + .012 * np.sin(2 * np.pi * wob * t + rng.uniform(0, 6)) + .008 * band(len(t), .3, 3)); p = 2 * np.pi * np.cumsum(f) / R; x = np.zeros(len(t))
    for h in range(1, int(3600 / f0)): g = h * f0; x += sum(a * np.exp(-((g - c) / w) ** 2) for c, w, a in vowel) * np.sin(h * p + h * 1.7) / h ** .35
    x /= np.abs(x).max(); return x + breath * band(len(t), 500, 3800)
OH = ((430, 110, 1.), (780, 130, .7), (2500, 260, .16)); AH = ((700, 130, 1.), (1150, 160, .7), (2600, 300, .25)); OU = ((310, 90, 1.), (640, 110, .45), (2300, 240, .08))
def choir(d, f, vowel, breath=.25): a = np.zeros(int(d * R)); [put(a, voice(d - o, f * q, vowel, breath, 4 + i * .4), o, .5) for i, (q, o) in enumerate(((1, 0), (1.006, .05), (1.189, .02), (1.498, .09), (.5, .0), (.749, .11), (2.004, .06)))]; return a
def rip(d, n=70):
    """Threads that break one after the other."""
    a = np.zeros(int(d * R))
    for i in range(n): m = int(rng.uniform(.002, .010) * R); put(a, band(m, 1200, 9000) * np.linspace(1, 0, m) ** 2, (rng.random() ** .8) * (d - .02), rng.uniform(.2, 1.))
    return a
def room(a, d=1.2, k=.3): n = int(d * R); t = np.arange(n) / R; h = band(n, 120, 3000) * np.exp(-t / (d * .28)); m = len(a) + n; w = np.fft.irfft(np.fft.rfft(a, m) * np.fft.rfft(h, m), m)[:len(a)]; return a + w / (np.abs(w).max() + 1e-9) * k * np.abs(a).max()
def save(name, a, peak=.86): a = np.tanh(1.4 * a / np.abs(a).max()); n = int(.10 * R); a[-n:] *= np.linspace(1, 0, n); a = a - a.mean(); a = a / np.abs(a).max() * peak; w = wave.open(os.path.join(O, "S_Osric_" + name + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((a * 32767).astype("<i2").tobytes()); w.close(); print(name, round(len(a) / R, 2), "s rms", round(float(np.sqrt((a ** 2).mean())), 3))
z = lambda d: np.zeros(int(d * R)); g = lambda d, *p: env(ax(d), *p)
a = z(3.6); put(a, bell(98, 3.6)); put(a, boom(.2, 90, 45), 0, .5); save("Bell", room(a, 1.6, .3))
a = z(2.0); x = band(int(1.0 * R), 180, 900) * g(1., [0, .55, .62, 1], [0, 1, .5, 0]) ** 1.6; put(a, x, 0, .8); put(a, choir(1.4, 110, OU, .3) * g(1.4, [0, .5, 1.4], [0, 1, 0]), .1, .5); save("Ghost", room(a, 1.6, .4))
a = z(1.5); put(a, choir(1.1, 82, OH, .5) * g(1.1, [0, .15, 1.1], [0, 1, 0]), 0, .5); put(a, boom(.18, 95, 40), .05, .9); put(a, band(int(.5 * R), 200, 2400) * np.exp(-ax(.5) / .10), .05, .5); save("Echo", room(a, 1.3, .35))
a = z(1.9); put(a, boom(.26, 120, 36), 0, 1.2); put(a, bell(131, 1.8), 0, .45); put(a, band(int(.35 * R), 200, 5000) * np.exp(-ax(.35) / .06), 0, .9); [put(a, band(int(.04 * R), 500, 4000) * np.exp(-ax(.04) / .010), .08 + .7 * rng.random() ** 1.5, .35 * rng.random()) for _ in range(26)]; save("Blow", room(a, 1.1, .25))
a = z(.95); put(a, band(int(.8 * R), 90, 700) * g(.8, [0, .38, .8], [0, 1, 0]) ** 2.2); put(a, band(int(.6 * R), 700, 2600) * g(.6, [0, .3, .6], [0, 1, 0]) ** 3, .10, .35); save("Swing", a)
a = z(4.2); put(a, rip(1.9, 210), 0, .55); put(a, choir(3.9, 73, AH, .4) * g(3.9, [0, 1.2, 1.72, 1.8, 3.9], [0, .35, .55, 1.3, 0]), .1, .9); put(a, boom(.34, 110, 32), 1.80, 1.3); put(a, rip(.8, 90), 1.75, .7); put(a, bell(73, 2.3), 1.82, .6); save("Unravel", room(a, 1.8, .4))
a = z(2.6); put(a, band(int(2.4 * R), 40, 420) * g(2.4, [0, .9, 2.4], [0, 1, 0]) * (1 + .6 * band(int(2.4 * R), 5, 22))); [put(a, band(int(.05 * R), 200, 1600) * np.exp(-ax(.05) / .014), .2 + 1.9 * rng.random(), .6 * rng.random()) for _ in range(40)]; put(a, choir(2., 65, OU, .4) * g(2., [0, 1, 2.], [0, 1, 0]), .4, .35); save("Grave", room(a, 1.3, .3))
a = z(1.5); put(a, band(int(1.2 * R), 300, 2400) * g(1.2, [0, .8, .86, 1.2], [0, 1, .2, 0]) ** 2.2, 0, .7); put(a, choir(1.2, 123, OH, .3) * g(1.2, [0, .8, 1.2], [0, 1, 0]) ** 1.5, 0, .5); put(a, boom(.14, 100, 45), .82, .9); save("Open", room(a, 1.2, .35))
a = z(3.6); [put(a, bell(f, 1.6), i * .24, .42 + .06 * i) for i, f in enumerate((98, 110, 116.5, 131, 146.8, 164.8, 196))]; put(a, choir(1.9, 98, AH, .2) * g(1.9, [0, 1.6, 1.9], [0, 1, 0]) ** 2, 0, .55); save("Seven", room(a, 1.6, .3))
a = z(1.5); put(a, rip(.5, 50), 0, .3); put(a, band(int(1.3 * R), 150, 1500) * g(1.3, [0, .16, 1.3], [0, 1, 0]) ** 2, 0, .8); put(a, choir(1.3, 92, OU, .5) * g(1.3, [0, .2, 1.3], [0, 1, 0]), 0, .5); save("Fade", room(a, 1.6, .45))
a = z(6.0); [put(a, choir(5.6 - i * .3, f, OH, .12) * g(5.6 - i * .3, [0, .8, 2.6, 5.6 - i * .3], [0, 1, .7, 0]), i * .3, .5) for i, f in enumerate((98, 73.4))]; put(a, bell(98, 5.2), .6, .5); save("Rest", room(a, 2.4, .5))
