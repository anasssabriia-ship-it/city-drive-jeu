"""Zerktouni (2026-11-26) : textures des immeubles tirées des planches de l'utilisateur (assets/zerktouni/planches/<cle>.png).
La fiche tools/zerktouni/fiches/<cle>.py (python simple, sans bpy) donne :
  RETOUCHES : [(x0, y0, x1, y1, dx, dy), ...]  rectangle de la planche recopié décalé de (dx, dy) (palmiers, plantes,
              fils devant la façade : on recopie la même zone d'un étage voisin) ; appliquées dans l'ordre ;
  TEXTURES  : {nom: dict(rect=(x0, y0, x1, y1) | quad=((x, y) haut-gauche, haut-droit, bas-droit, bas-gauche),
                         l=largeur m, h=hauteur m, u_noeuds=[(src 0..1, dst 0..1), ...] (étirement horizontal par morceaux,
                         ex. élargir un mur aveugle), px_m=32)}
Chaque texture est redressée (homographie PIL QUAD), agrandie, légèrement accentuée -> assets/zerktouni/textures/<cle>/<nom>.jpg
    python tools/zerktouni/prep.py <cle>"""
import sys, os, importlib.util
import numpy as np
from PIL import Image, ImageFilter
R = 'C:/dev/game/'

import glob as _g; DOS = lambda c: 'assets/%s/' % _g.glob('C:/dev/game/assets/*/planches/%s.png' % c)[0].replace(chr(92), '/').split('/')[-3]   # (dossier de la planche : zerktouni, bourgonne...)
def fiche(cle):
    sp = importlib.util.spec_from_file_location('fiche_' + cle, R + 'tools/zerktouni/fiches/%s.py' % cle)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

def preparer(cle):
    F = fiche(cle); P = Image.open(R + DOS(cle) + 'planches/%s.png' % cle).convert('RGB'); A = np.asarray(P).copy()
    for (x0, y0, x1, y1, dx, dy) in getattr(F, 'RETOUCHES', []):
        A[y0 + dy:y1 + dy, x0 + dx:x1 + dx] = A[y0:y1, x0:x1].copy()
    P = Image.fromarray(A); out = R + DOS(cle) + 'textures/%s/' % cle; os.makedirs(out, exist_ok=True)
    P.save(out + '_planche_retouchee.jpg', quality=90)
    for nom, t in F.TEXTURES.items():
        pxm = t.get('px_m', 32); W = int(min(2048, max(64, t['l'] * pxm))); H = int(min(2048, max(64, t['h'] * pxm)))
        if 'rect' in t:
            x0, y0, x1, y1 = t['rect']; q = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
        else: q = t['quad']
        tl, tr, br, bl = q
        # PIL QUAD : coins source haut-gauche, bas-gauche, bas-droit, haut-droit ; sortie à 2x puis réduite (moins d'escalier)
        im = P.transform((W * 2, H * 2), Image.QUAD, data=(*tl, *bl, *br, *tr), resample=Image.BICUBIC)
        if 'u_noeuds' in t:                                     # étirement horizontal par morceaux (colonnes recopiées)
            k = np.array(t['u_noeuds'], float); a = np.asarray(im); xs = np.arange(W * 2) / (W * 2 - 1)
            src = np.interp(xs, k[:, 1], k[:, 0]); a = a[:, np.clip((src * (W * 2 - 1)).round().astype(int), 0, W * 2 - 1)]
            im = Image.fromarray(a)
        im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=2))
        im.save(out + nom + '.jpg', quality=92); print('TEXTURE', cle, nom, '%dx%d' % (W, H))

if __name__ == '__main__':
    for c in sys.argv[1:]: preparer(c)
