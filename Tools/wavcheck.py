"""Loudness per second of recorded game sound. Usage: wavcheck.py volume file..."""
import sys, numpy as np
from scipy.io import wavfile
for f in sys.argv[2:]:
    r, a = wavfile.read(f); a = a.astype(float) / 32768 / float(sys.argv[1]); a = a.reshape(len(a), -1).mean(1)
    n = len(a) // r; print(f, r, n, "s  peak %.2f" % np.abs(a).max()); print(" ".join("%d" % (20 * np.log10(np.sqrt((a[i*r:(i+1)*r]**2).mean()) + 1e-6)) for i in range(n)))
