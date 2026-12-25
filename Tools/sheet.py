"""Tiles images into one contact sheet. Usage: sheet.py out.jpg cols width img..."""
import sys
from PIL import Image
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ims = [Image.open(p).convert("RGB") for p in sys.argv[4:]]
ims = [i.resize((w, int(i.height * w / i.width))) for i in ims]; h = max(i.height for i in ims); rows = -(-len(ims) // cols)
s = Image.new("RGB", (w * cols, h * rows))
for n, i in enumerate(ims): s.paste(i, (n % cols * w, n // cols * h))
s.save(out, quality=88)
