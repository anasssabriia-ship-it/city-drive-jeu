"""Rangée vitrée (photo de l'utilisateur, 2026-12-03, « change les noms des magasins ») : les trois enseignes de la photo
sont repeintes avec des noms inventés, même fond, même style : Cash Plus -> « Flouss Plus » (orange, italique),
AXA -> « AMANA » (bleu, assurances), Café Carrion -> « Café Atlas » (bleu, tasse gardée).
    python tools/rangee_vitree/enseignes.py -> assets/zerktouni/planches/rangee_vitree.png"""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
SRC = 'C:/dev/game/assets/zerktouni/source_photos/rangee_vitree_origine.png'
OUT = 'C:/dev/game/assets/zerktouni/planches/rangee_vitree.png'
K = 6                                                   # on dessine à x6 puis on réduit (bords nets)
im = Image.open(SRC).convert('RGB')
def enseigne(box, texte, police, taille, garder=None, decal=0):
    x0, y0, x1, y1 = box; z = im.crop(box); a = np.asarray(z).reshape(-1, 3).astype(int)
    lum = a.mean(1); fond = tuple(int(v) for v in np.median(a[lum < np.percentile(lum, 60)], 0))   # couleur du fond (sans les lettres)
    g = Image.new('RGB', ((x1 - x0) * K, (y1 - y0) * K), fond); d = ImageDraw.Draw(g)
    if garder:                                          # partie de l'enseigne d'origine gardée (tasse du café)
        gx0, gx1 = garder; part = z.crop((gx0 - x0, 0, gx1 - x0, y1 - y0)).resize(((gx1 - gx0) * K, (y1 - y0) * K), Image.LANCZOS); g.paste(part, ((gx0 - x0) * K, 0)); d.rectangle([(gx0 - x0) * K, 0, (gx1 - x0) * K, 2 * K], fill=fond)   # (liseré clair du haut de l'ancienne enseigne)
        larg = (gx0 - x0) * K
    else: larg = g.size[0]
    f = ImageFont.truetype('C:/Windows/Fonts/' + police, taille * K); bb = d.textbbox((0, 0), texte, font=f)
    tx = (larg - (bb[2] - bb[0])) // 2 - bb[0] + decal * K; ty = (g.size[1] - (bb[3] - bb[1])) // 2 - bb[1]
    d.text((tx, ty), texte, font=f, fill=(250, 250, 250))
    # bord intérieur légèrement plus sombre (comme le caisson de la photo), puis réduction
    im.paste(g.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0)); print('ENSEIGNE', texte, fond)
enseigne((834, 914, 990, 948), 'Flouss Plus', 'arialbi.ttf', 19)
enseigne((1081, 916, 1162, 949), 'AMANA', 'arialbd.ttf', 17)
enseigne((1180, 916, 1385, 949), 'Café Atlas', 'arialbd.ttf', 18, garder=(1333, 1372), decal=4)
im.save(OUT); im.crop((820, 900, 1400, 960)).resize((1740, 180), Image.LANCZOS).save(OUT.replace('.png', '_enseignes.jpg'), quality=92)
