# Mosaïque des vues verticales de tour_vue_haut.py : garde le centre de chaque vue (pas entre vues), réduit.
# Usage : python mosaique_vue_haut.py dossier [echelle]
import glob, os, re, sys
from PIL import Image
D = sys.argv[1]; K = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
vues = {}
for f in glob.glob(os.path.join(D, '*_haut_r*_c*.png')):
    r, c = map(int, re.search(r'_r(\d+)_c(\d+)', f).groups()); vues[r, c] = f
R, C = max(r for r, _ in vues) + 1, max(c for _, c in vues) + 1
w0, h0 = Image.open(next(iter(vues.values()))).size
pxm = w0 / (2 * 400.0)                     # FOV 90 à 400 m : largeur = 800 m
pc, pr = 3013 + 900, 400                   # longueur couverte, écart entre rangs (m)
cw, ch = round(pc / (C - 1) * pxm), round(pr * pxm)
M = Image.new('RGB', (int(cw * C * K), int(ch * R * K)))
for (r, c), f in vues.items():
    im = Image.open(f).convert('RGB')
    x0, y0 = (w0 - cw) // 2, (h0 - ch) // 2
    M.paste(im.crop((x0, y0, x0 + cw, y0 + ch)).resize((int(cw * K), int(ch * K))), (int(c * cw * K), int(r * ch * K)))
M.save(os.path.join(D, 'mosaique.jpg'), quality=88); print('mosaique', M.size)
