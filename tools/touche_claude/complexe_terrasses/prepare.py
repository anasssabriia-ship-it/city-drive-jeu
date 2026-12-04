"""Prepare the work folder for the Claude touch-up of complexe_terrasses.
Copies the Codex V2.3 textures/annotations (read-only source) and writes retinted textures
sampled on reference.png (warmer dark stone, warm forecourt stone, brown ashlar, grained wood).
Usage: python3 prepare.py <work_dir>   (build output goes to <work_dir>/complexe_terrasses)"""
import sys, shutil, json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT/'assets/all_new_models_v23/complexe_terrasses'
W = Path(sys.argv[1])/'complexe_terrasses'; T = W/'textures'; T.mkdir(parents=True, exist_ok=True)
for f in (SRC/'textures').iterdir():
    if f.suffix in ('.jpg', '.png'): shutil.copy2(f, T/f.name)
shutil.copy2(SRC/'facade_annotations.json', W/'facade_annotations.json')
rng = np.random.default_rng(29)

def panels(rgb, rows, cols, joint=.7, var=6, size=512):
    """Stone cladding: per-panel tone variation + darker joints."""
    rgb = np.array(rgb, float); arr = np.zeros((size, size, 3))
    ys = np.linspace(0, size, rows+1).astype(int); xs = np.linspace(0, size, cols+1).astype(int)
    for i in range(rows):
        off = (size//cols//2) * (i % 2)
        for j in range(cols+1):
            x0, x1 = xs[j]-off if j else 0, (xs[j+1]-off if j < cols else size)
            x0, x1 = max(0, x0), max(0, x1)
            arr[ys[i]:ys[i+1], x0:x1] = rgb + rng.normal(0, var, 3)
    arr += rng.normal(0, 3, (size, size, 1))
    for y in ys: arr[max(0, y-2):y+2] = rgb*joint
    for i in range(rows):
        off = (size//cols//2) * (i % 2)
        for x in xs:
            xx = (x - off) % size; arr[ys[i]:ys[i+1], max(0, xx-2):xx+2] = rgb*joint
    return Image.fromarray(np.clip(arr, 0, 255).astype('uint8'))

# Colours sampled on reference.png (dark wall ~ (43,36,30) in shadow, lit ~ (66,62,55)).
panels((60, 54, 47), 3, 2, .72, 4).save(T/'pierre_sombre.jpg', quality=94)
panels((178, 158, 134), 4, 2, .80, 5).save(T/'pierre_claire.jpg', quality=94)
panels((205, 188, 166), 4, 4, .86, 4).save(T/'dallage.jpg', quality=94)
panels((126, 86, 52), 8, 3, .55, 14).save(T/'pierre_brune.jpg', quality=94)
panels((196, 182, 160), 2, 2, .85, 4).save(T/'jardiniere.jpg', quality=94)
# Warm timber with grain along U (slats are long along their local X).
h = w = 512; base = np.array((152, 92, 48), float)
grain = np.sin(np.arange(h)[:, None, None]*.9 + rng.normal(0, .3, (h, 1, 1)))*7 + rng.normal(0, 4, (h, w, 1))
streak = (rng.normal(0, 1, (1, w, 1)).repeat(h, 0))*0
Image.fromarray(np.clip(base + grain + streak, 0, 255).astype('uint8')).save(T/'bois.jpg', quality=94)
print('prepared', W)
