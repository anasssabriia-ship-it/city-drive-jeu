"""Compare, sur le MEME corpus nu, le rejeu de la LUT installee et la capture reelle faite avec
cette LUT. Sert a dire si l'ecart vient de la table ou de son application dans le shader.

Usage : python verifier_installation.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import controle_lut as cl
import domaine

RACINE = r'C:\dev\game'
NU = os.path.join(RACINE, 'resultats_opencode', 'domaine_nu')
REEL = os.path.join(RACINE, 'resultats_opencode', 'domaine_nu_avec_lut')
LUT = os.path.join(RACINE, 'assets', 'lumiere', 'T_Casa_Lut_ajustee.png')
CLES = ('L_moy', 'L_noir', 'L_blanc', 'a_moy', 'b_moy', 'C_moy', 'C_p95', 'satHSV_moy')


def charger(dossier):
    out = []
    for rac, _, fs in os.walk(dossier):
        for f in sorted(fs):
            if not f.endswith('.png'):
                continue
            im = domaine.charger(os.path.join(rac, f))
            if im is not None and domaine.est_valide(im):
                out.append(im)
    return out


def decrire(images):
    return domaine.moyenne([domaine.decrire(im) for im in images])


def main():
    nu = charger(NU)
    reel = charger(REEL)
    table = cl.lire(LUT, 33)
    rejoue = [(cl.echantillonner(im.astype(np.float64) / 255.0, table,
                                 entree_lineaire=False) * 255.0).clip(0, 255).astype(np.uint8)
              for im in nu]
    print('%d images nues, %d images reelles avec LUT' % (len(nu), len(reel)))
    print('%-20s %9s %9s %9s' % ('mesure', 'nu', 'rejeu', 'reel'))
    a, b, c = decrire(nu), decrire(rejoue), decrire(reel)
    for k in CLES:
        print('%-20s %9.2f %9.2f %9.2f' % (k, a[k], b[k], c[k]))
    # La LUT est un strip 1089x33 : la case d'entree noire est en x=0, y=16.
    strip = cl.charger_strip(LUT) if hasattr(cl, 'charger_strip') else None
    if strip is not None:
        print('\nLUT, pixels d entree noirs (x=0..2, y=16) :',
              (strip[16, :3] * 255).round(1).tolist())
    return 0


if __name__ == '__main__':
    sys.exit(main())
