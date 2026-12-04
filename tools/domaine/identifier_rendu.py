"""Quelle table le jeu applique-t-il vraiment ? Rejoue chaque PNG du dossier sur le corpus nu
et compare aux marginales de la capture reelle faite avec la LUT installee.

Usage : python identifier_rendu.py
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
LUM = os.path.join(RACINE, 'assets', 'lumiere')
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
    nu, reel = charger(NU), charger(REEL)
    cible = decrire(reel)
    print('capture reelle : ' + ' '.join('%s %.2f' % (k, cible[k]) for k in CLES))
    print()
    for f in sorted(os.listdir(LUM)):
        if not f.endswith('.png'):
            continue
        table = cl.lire(os.path.join(LUM, f), 33)
        rendu = [(cl.echantillonner(im.astype(np.float64) / 255.0, table,
                                    entree_lineaire=False) * 255.0).clip(0, 255).astype(np.uint8)
                 for im in nu]
        m = decrire(rendu)
        ecart = sum(abs(m[k] - cible[k]) for k in CLES)
        print('%-40s ecart %6.2f | ' % (f, ecart) +
              ' '.join('%s %.2f' % (k, m[k]) for k in CLES))
    return 0


if __name__ == '__main__':
    sys.exit(main())
