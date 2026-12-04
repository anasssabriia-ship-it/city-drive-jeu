"""Découpe la carte HD (v_0c17e0000000ad, 7,68 px/m) autour des annotations de l'utilisateur et dessine les traits numérotés.
   python tools/zerktouni_roudani/vues_carte.py <dossier_sortie>"""
import json, sys, os
from PIL import Image, ImageDraw, ImageFont
C = 'C:/dev/game/resultats_codex/carte_interactive_casa/'
HD = C + 'v_0c17e0000000ad/'; GEN = C + 'v_a4923aeb9aad24/'
A = json.load(open('C:/dev/game/tools/zerktouni_roudani/annotations.json', encoding='utf-8'))['annotations']
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def mosaique(x0, y0, x1, y1, ppm=4.0):
    X0, Y0, W, H = -9300.0, -2900.0, 250.0, 140.625
    img = Image.new('RGB', (int((x1 - x0) * ppm), int((y1 - y0) * ppm)), (40, 40, 40))
    for i in range(int((x0 - X0) // W), int((x1 - X0) // W) + 1):
        for j in range(int((y0 - Y0) // H), int((y1 - Y0) // H) + 1):
            p = HD + '%d_%d.jpg' % (i, j)
            if not os.path.exists(p): continue
            t = Image.open(p).resize((int(W * ppm), int(H * ppm)))
            img.paste(t, (int((X0 + i * W - x0) * ppm), int((Y0 + j * H - y0) * ppm)))
    return img
F = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 22)
GROUPES = {'g4_5_6': (-640, 20, -530, 110), 'g7': (-250, -140, -180, -75), 'g8_9_22': (-560, 375, -430, 525),
           'g10_11': (-520, 620, -410, 730), 'g12_13': (-470, 890, -270, 1030), 'g14_15_16': (-540, 945, -430, 1130),
           'g17_18': (-510, 1115, -280, 1260), 'g19_20': (-350, 1170, -160, 1470), 'g21': (120, 1960, 230, 2075),
           'ensemble': (-660, -150, 240, 2090)}
for nom, (x0, y0, x1, y1) in GROUPES.items():
    ppm = 0.8 if nom == 'ensemble' else 5.0
    im = mosaique(x0, y0, x1, y1, ppm); d = ImageDraw.Draw(im)
    for a in A:
        pts = [((x - x0) * ppm, (y - y0) * ppm) for x, y in a['points']]
        if a.get('ferme'): pts = pts + pts[:1]
        d.line(pts, fill=(255, 60, 60), width=3 if nom != 'ensemble' else 2)
        cx, cy = pts[0]
        if -20 < cx < im.width + 20 and -20 < cy < im.height + 20:
            d.text((cx + 4, cy - 26), str(a['num']), font=F, fill=(255, 255, 0), stroke_width=3, stroke_fill=(0, 0, 0))
    im.save(f'{OUT}/{nom}.jpg', quality=88); print(nom, im.size)
