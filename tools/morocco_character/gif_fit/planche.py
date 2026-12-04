"""Planche GIF / modèle (12 images) : python3 planche.py <dossier>"""
import sys, json
from PIL import Image, ImageDraw
D = sys.argv[1]
g = Image.open('/home/videtics/Téléchargements/Footballeur marocain en mouvement.gif'); fr = []
try:
    while True: fr.append(g.convert('RGB').copy()); g.seek(g.tell() + 1)
except EOFError: pass
errs = json.load(open(f'{D}/erreurs.json'))
W, H = 356, 350; o = Image.new('RGB', (6 * W * 2, 2 * H), (255, 255, 255)); d = ImageDraw.Draw(o)
for i in range(12):
    x, y = (i % 6) * 2 * W, (i // 6) * H
    o.paste(fr[i], (x, y)); m = Image.open(f'{D}/model_{i:02d}.png').convert('RGB'); o.paste(m, (x + W, y))
    d.text((x + W + 5, y + 5), f'{i} err {errs[i]["mean"]}', fill=(255, 0, 0))
o = o.resize((o.width // 2, o.height // 2)); o.save(f'{D}/planche.jpg', quality=88)
