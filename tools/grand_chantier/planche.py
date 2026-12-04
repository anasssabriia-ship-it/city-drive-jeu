"""Planche de captures : python tools/grand_chantier/planche.py sortie.jpg img1.jpg img2.jpg ..."""
import sys, os
from PIL import Image, ImageDraw
fs = sys.argv[2:]; W, H = 640, 360; im = Image.new('RGB', (W * 2, H * ((len(fs) + 1) // 2)))
for i, f in enumerate(fs):
    t = Image.open(f).resize((W, H)); ImageDraw.Draw(t).text((8, 8), os.path.basename(f), fill='yellow'); im.paste(t, ((i % 2) * W, (i // 2) * H))
im.save(sys.argv[1], quality=88)
