"""Ou sont les pixels violets ? Sur une meme prise, marque en vert les pixels dont la teinte Lab
tombe entre 285 et 340 degres avec une chroma > 3, pour les deux LUT, et ventile leur part par
bande de luminance. Une part globale ne dit pas si le violet vient du ciel (hautes lumieres) ou
des ombres portees.

Usage : python localiser_violet.py [image.png]
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import controle_lut as cl
import domaine

RACINE = r'C:\dev\game'
IMAGE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    RACINE, 'resultats_opencode', 'domaine_nu', 'heure_140', 'serie_01.png')
ANCIENNE = os.path.join(RACINE, 'assets', 'lumiere', 'T_Casa_Lut_ajustee_avant_correction.png')
ACTUELLE = os.path.join(RACINE, 'assets', 'lumiere', 'T_Casa_Lut_ajustee.png')
SORTIE = os.path.join(RACINE, 'resultats_opencode', 'comparaison_luts')
BANDES = [(2, 18), (18, 35), (35, 55), (55, 75), (75, 100)]


def violet_mask(lab):
    h = (np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) + 360.0) % 360.0
    C = np.hypot(lab[..., 1], lab[..., 2])
    return (h >= 285) & (h <= 340) & (C > 3)


def main():
    os.makedirs(SORTIE, exist_ok=True)
    im = domaine.charger(IMAGE)
    if im is None:
        print('image illisible :', IMAGE)
        return 1
    base = os.path.splitext(os.path.basename(IMAGE))[0]
    print('image :', IMAGE)
    for nom, chemin in (('ancienne', ANCIENNE), ('actuelle', ACTUELLE)):
        table = cl.lire(chemin, 33)
        rendu = (cl.echantillonner(im.astype(np.float64) / 255.0, table,
                                   entree_lineaire=False) * 255.0).clip(0, 255).astype(np.uint8)
        lab = domaine.lab(rendu)
        m = violet_mask(lab)
        L = lab[..., 0]
        print('  %-9s violet global %5.1f %%  |  ' % (nom, 100 * m.mean()), end='')
        for lo, hi in BANDES:
            b = (L >= lo) & (L < hi)
            part = 100.0 * (m & b).sum() / max(1, b.sum())
            poids = 100.0 * b.mean()
            print('L%2d-%2d %4.1f%% (px %2.0f%%)  ' % (lo, hi, part, poids), end='')
        print()
        marque = rendu.copy()
        marque[m] = (0, 255, 0)
        p = os.path.join(SORTIE, 'violet_%s_%s.png' % (base, nom))
        Image.fromarray(np.hstack([rendu, marque])).save(p)
        print('     marque :', p)
    return 0


if __name__ == '__main__':
    sys.exit(main())
