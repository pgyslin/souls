"""Synthesizes the sounds of the interface: thread, needle, cloth and small bells. Writes ArtSource/Audio/wav/S_Ui_*.wav"""
import numpy as np, wave, os
SR = 48000; R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "Audio", "wav"); rng = np.random.default_rng(7)
def t(d): return np.arange(int(SR * d)) / SR
def env(n, a, d): x = np.arange(n) / SR; return np.minimum(1, x / a) * np.exp(-x / d)
def band(x, lo, hi):
    f = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / SR); f *= 1 / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4); return np.fft.irfft(f, len(x))
def noise(d, lo, hi): return (lambda v: v / np.abs(v).max())(band(rng.standard_normal(int(SR * d)), lo, hi))
def bell(d, f, parts=((1, 1), (2.76, .45), (5.4, .22), (8.9, .1)), dec=.35): x = t(d); return sum(a * np.sin(2 * np.pi * f * k * x + i) * np.exp(-x * (1 + k * .5) / dec) for i, (k, a) in enumerate(parts))
def mix(d, *q):
    o = np.zeros(int(SR * d))
    for at, x in q: i = int(at * SR); n = min(len(x), len(o) - i); o[i:i + n] += x[:n]
    return o
def cloth(d, lo=1500, hi=6000): n = noise(d, lo, hi); x = np.linspace(0, 1, len(n)); return n * np.sin(np.pi * x) ** 1.5 * (.7 + .3 * np.sin(x * 60))
def pluck(f, d, bright=.5):
    """String: a short burst turning in a loop."""
    n = int(SR / f); b = rng.uniform(-1, 1, n); o = np.empty(int(SR * d))
    for i in range(len(o)): j = i % n; o[i] = b[j]; b[j] = .996 * (bright * b[j] + (1 - bright) * b[(j + 1) % n])
    return o
def thump(f, d): x = t(d); return np.sin(2 * np.pi * (f * x + f * .06 * (1 - np.exp(-x * 40)))) * env(len(x), .002, d * .28)
S = {
    "Hover": (.10, mix(.09, (0, noise(.05, 2500, 8000) * env(int(SR * .05), .001, .008) * .7), (0, pluck(740, .08) * env(int(SR * .08), .001, .02) * .35))),
    "Click": (.42, mix(.45, (0, noise(.04, 1800, 7000) * env(int(SR * .04), .0005, .006)), (.004, thump(118, .22) * .9), (.02, bell(.42, 1244, dec=.09) * .20), (.01, pluck(311, .35, .4) * .25))),
    "Back": (.34, mix(.34, (0, cloth(.16) * .5), (.03, thump(92, .22) * .8), (.03, pluck(233, .28, .35) * .28))),
    "Tab": (.34, mix(.32, (0, cloth(.2, 900, 5000)), (.10, pluck(554, .2, .5) * .22))),
    "Tick": (.20, mix(.06, (0, noise(.03, 3000, 9000) * env(int(SR * .03), .0005, .004)), (0, thump(420, .05) * .5))),
    "Deny": (.38, mix(.3, (0, thump(150, .14)), (.09, thump(112, .2)), (0, noise(.05, 300, 1500) * env(int(SR * .05), .001, .012) * .4))),
    "Bind": (.50, mix(.8, (0, cloth(.18, 2000, 8000) * .5), (.12, noise(.03, 1500, 7000) * env(int(SR * .03), .0005, .006)), (.12, thump(120, .2) * .7), (.14, bell(.65, 880, dec=.22) * .35), (.22, bell(.55, 1318, dec=.2) * .28))),
    "Start": (.72, mix(2.6, (0, cloth(.5, 700, 5000) * .4), (.10, thump(55, 1.1) * 1.1), (.12, bell(2.4, 220, dec=1.1) * .5), (.16, bell(2.2, 329.6, dec=.9) * .32), (.34, bell(2.0, 440, dec=.9) * .24), (.55, bell(1.9, 659.3, dec=.7) * .16))),
    "Level": (.62, mix(1.8, (0, bell(1.6, 440, dec=.6) * .5), (.09, bell(1.6, 554.4, dec=.6) * .42), (.18, bell(1.6, 659.3, dec=.7) * .4), (.30, bell(1.4, 880, dec=.7) * .3), (0, cloth(.4, 1200, 7000) * .3), (0, thump(82, .5) * .6))),
    "Ready": (.30, mix(.7, (0, bell(.65, 988, dec=.18) * .5), (.05, bell(.6, 1480, dec=.16) * .3), (0, noise(.03, 3000, 9000) * env(int(SR * .03), .0005, .005) * .3))),
    "Quest": (.55, mix(1.9, (0, cloth(.45, 900, 6000) * .45), (.18, bell(1.6, 392, dec=.55) * .42), (.34, bell(1.5, 587.3, dec=.6) * .36), (.34, thump(98, .4) * .5))),
    "Low": (.50, mix(.62, (0, thump(58, .3)), (.17, thump(52, .36) * .75))),
}
for n, (peak, x) in S.items():
    k = int(.008 * SR); x = x - x.mean(); x[-k:] *= np.linspace(1, 0, k); x[:16] *= np.linspace(0, 1, 16); x = np.tanh(x / np.abs(x).max() * 1.2); x *= peak / np.abs(x).max()
    w = wave.open(f"{R}/S_Ui_{n}.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close(); print(f"{n:6s} {len(x) / SR:.2f}s peak {np.abs(x).max():.2f} rms {np.sqrt((x ** 2).mean()):.3f}")
