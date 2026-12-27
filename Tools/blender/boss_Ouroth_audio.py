"""Ouroth: sounds. Usage: python boss_Ouroth_audio.py"""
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
def save(name, a, peak=.86): a = np.tanh(1.4 * a / np.abs(a).max()); n = int(.10 * R); a[-n:] *= np.linspace(1, 0, n); a = a - a.mean(); a = a / np.abs(a).max() * peak; w = wave.open(os.path.join(O, "S_Ouroth_" + name + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((a * 32767).astype("<i2").tobytes()); w.close(); print(name, round(len(a) / R, 2), "s rms", round(float(np.sqrt((a ** 2).mean())), 3))

def low(d, f0, f1): t = ax(d); return np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / R)
def rocks(d, n, k=1.): a = np.zeros(int(d * R)); [put(a, band(int(.12 * R), 200, 2600) * np.exp(-ax(.12) / .02), rng.random() ** 1.6 * (d - .15), k * rng.random()) for _ in range(n)]; return a
def beast(d, f, shape, grit=.5):
    """Many throats at once: slow glottal pulses, broken by noise, with the voices of the swallowed above."""
    t = ax(d); a = np.zeros(len(t))
    for q in (1, 1.007, .498, 1.51, 2.02): ph = np.cumsum(f * q * (1 + .16 * np.interp(t / d, (0, .3, 1), (-.6, 1, -1)) + .03 * np.sin(2 * np.pi * 7 * t * q)) / R) + .02 * np.cumsum(rng.standard_normal(len(t))) / R * 40; p = ph % 1; a += (np.exp(-p * 9) - .11) * (1 if q < 1.2 else .55)
    a = a * (1 - grit + grit * (1 + band(len(t), 15, 60)) * .7); S = np.fft.rfft(a); fr = np.fft.rfftfreq(len(a), 1 / R); S *= sum(k / (1 + ((fr - c) / w) ** 2) for c, w, k in ((240, 110, 1.), (620, 160, .9), (1250, 260, .5), (2500, 500, .28))); a = np.fft.irfft(S, len(a)); a /= np.abs(a).max(); return np.interp(t / d, *shape) * (a + .22 * band(len(t), 300, 4200))
a = np.zeros(int(4.4 * R)); put(a, beast(3.9, 46, ((0, .06, .25, .7, 1), (0, .8, 1, .85, 0)))); put(a, choir(3.4, 98, AH), .3, .30); put(a, choir(3., 147, OH), .5, .18); put(a, low(3.6, 62, 30) * np.exp(-ax(3.6) / 1.8), 0, .5); save("Roar", room(a, 2.2, .35))
a = np.zeros(int(1.3 * R)); put(a, boom(.22, 95, 32)); put(a, band(int(.5 * R), 60, 500) * np.exp(-ax(.5) / .09), 0, .6); put(a, rocks(.9, 14), .04, .35); save("Step", a)
a = np.zeros(int(3. * R)); put(a, boom(.6, 130, 25), 0, 1.3); put(a, band(int(1.6 * R), 40, 900) * np.exp(-ax(1.6) / .22), 0, .9); put(a, rocks(2.2, 60), .05, .55); put(a, bell(46, 2.4), .02, .18); save("Slam", room(a, 1.6, .3))
a = np.zeros(int(1.5 * R)); t = ax(1.1); put(a, band(len(t), 120, 1800) * np.interp(t, (0, .22, .36, 1.1), (0, .25, 1, 0)) ** 1.5); put(a, rip(.5, 60), .34, .5); put(a, boom(.18, 80, 40), .36, .5); save("Claw", a)
a = np.zeros(int(2. * R)); put(a, boom(.3, 110, 34), .05, 1.); [put(a, band(int(.07 * R), 700, 6000) * np.exp(-ax(.07) / .008), .05 + i * .021, .9 - i * .08) for i in range(7)]; put(a, beast(1.4, 58, ((0, .1, 1), (0, .8, 0))), .15, .4); put(a, rocks(1., 22), .08, .4); save("Bite", room(a, 1., .25))
a = np.zeros(int(2.2 * R)); t = ax(1.8); put(a, band(len(t), 60, 900) * np.interp(t, (0, .4, .7, 1.8), (0, .5, 1, 0))); put(a, rip(1.2, 50), .3, .22); put(a, rocks(1.5, 40), .3, .4); put(a, low(1.8, 70, 34) * np.interp(t, (0, .5, 1.8), (0, 1, 0)), 0, .5); save("Sweep", a)
a = np.zeros(int(1.7 * R)); t = ax(1.3); put(a, band(len(t), 150, 1400) * np.interp(t, (0, .2, .32, 1.3), (0, .4, 1, 0)) ** 1.4); put(a, bell(131, 1.4), .24, .35); put(a, bell(196, 1.2), .26, .22); put(a, beast(.9, 62, ((0, .2, 1), (0, 1, 0))), .1, .4); save("Throw", a)
a = np.zeros(int(2.2 * R)); put(a, boom(.4, 160, 30), 0, 1.2); put(a, band(int(1.2 * R), 80, 1800) * np.exp(-ax(1.2) / .16), 0, .8); put(a, rocks(1.6, 40), .03, .6); put(a, bell(87, 1.8), .01, .3); save("Land", room(a, 1.2, .25))
a = np.zeros(int(2.8 * R)); put(a, boom(.45, 120, 28), 0, 1.2); put(a, rocks(2.4, 120), 0, 1.); put(a, band(int(1.8 * R), 100, 2400) * np.exp(-ax(1.8) / .3), 0, .6); save("Tower", room(a, 1.2, .2))
a = np.zeros(int(5. * R)); t = ax(4.6); put(a, band(len(t), 180, 1500) * np.interp(t, (0, 1.2, 3.9, 4.1, 4.6), (0, .5, 1, .1, 0))); put(a, beast(4.1, 34, ((0, .3, .96, 1), (0, .5, 1, 0)), .7), 0, .5); put(a, choir(4., 74, OH), .1, .3); put(a, low(4.1, 36, 88) * np.interp(ax(4.1), (0, 3.9, 4.1), (0, 1, 0)), 0, .45); save("Inhale", a)
a = np.zeros(int(1.6 * R)); put(a, band(int(.05 * R), 900, 9000) * np.exp(-ax(.05) / .005), 0, 1.2); [put(a, bell(f, 1.3), .003, .35) for f in (311, 466, 702)]; put(a, boom(.12, 220, 60), 0, .7); put(a, rip(.4, 40), .02, .4); save("Snap", room(a, 1.1, .3))
a = np.zeros(int(1.9 * R)); t = ax(1.6); st = np.zeros(len(t)); k = 0
while k < 1.5: put(st, band(int(.03 * R), 300, 3200) * np.exp(-ax(.03) / .006), k, .4 + k * .4); k += .018 + .05 * rng.random() * (1.6 - k)
put(a, st); put(a, low(1.6, 90, 190) * np.interp(t, (0, 1.4, 1.6), (0, .5, 0))); put(a, bell(220, 1.4), .1, .1); save("Strain", a)
a = np.zeros(int(3.2 * R)); put(a, rip(1.6, 160), 0, 1.2); put(a, boom(.7, 150, 24), .12, 1.2); put(a, band(int(2.2 * R), 90, 3500) * np.exp(-ax(2.2) / .4), .1, .8); [put(a, bell(f, 2.2), .12 + .02 * i, .25) for i, f in enumerate((98, 147, 233, 349))]; put(a, choir(2.4, 196, AH), .3, .3); save("Tear", room(a, 2., .35))
