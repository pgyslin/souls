"""Turns ArtSource/Audio/raw/*.mp3 into clean 48 kHz wav files in ArtSource/Audio/wav: silence cut, level set, loops closed."""
import subprocess, glob, os, sys, numpy as np, wave
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "Audio"); os.makedirs(R + "/wav", exist_ok=True); SR = 48000
PEAK = dict(Swing=.45, SwingHeavy=.55, Dodge=.4, Effort=.4, Throw=.4, Drink=.45, Steam=.5, Charge=.4, Ambience=.30)
for f in sorted(glob.glob(R + "/raw/*.mp3")):
    n = os.path.basename(f)[:-4]; music = n.startswith("Music") or n == "Ambience"; voice = n.startswith("Intro_"); ch = 2 if music else 1
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, ch).copy()
    e = np.abs(x).max(1); p = e.max(); on = np.nonzero(e > p * (.02 if music else .006))[0]; a, b = max(0, on[0] - (0 if music else 120)), min(len(x), on[-1] + int(.05 * SR)); x = x[a:b]
    if n in ("Music_Boss", "Music_Menu", "Music_Explore", "Music_Final", "Ambience"):  # Fold the tail over the head so that the loop has no gap.
        k = int(SR * (2.5 if n != "Ambience" else 1)); t = np.linspace(0, 1, k)[:, None]; h = x[:k] * np.sqrt(t) + x[-k:] * np.sqrt(1 - t); x = np.concatenate([h, x[k:-k]])
    else: k = min(len(x) // 4, int(.03 * SR)); x[-k:] *= np.linspace(1, 0, k)[:, None]
    if not music: x = np.tanh(x / np.quantile(np.abs(x), .985) * .8)  # Tame lone spikes so that short sounds keep some body.
    x = x / np.abs(x).max() * PEAK.get(n, .85 if voice else .62 if music else .8)
    w = wave.open(f"{R}/wav/S_{n}.wav", "wb"); w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()
    print(f"{n:14s} {len(x)/SR:6.2f}s peak {p:.2f} rms {np.sqrt((x**2).mean()):.3f}")
