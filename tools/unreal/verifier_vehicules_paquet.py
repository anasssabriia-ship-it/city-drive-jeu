"""Verifie l'impact reel des Material Function vehicules qui echouent au cook.

Le cook annonce « Default Material will be used in game » pour les MI_* du pack Vehicle.
Avant de reparer quoi que ce soit, on mesure la difference entre le rendu EDITEUR et le rendu
PAQUET sur le meme vehicule, en comparant les pixels de la voiture :
  * si les deux rendus se ressemblent, laresterie est cosmetique (avertissements seulement) ;
  * si le paquet sort du gris plat (materiau par defaut rugosite/metallic 0.5, couleur 0.5),
    on a une vraie perte visuelle a reparer.

L'analyse proprement dite porte sur la variance chromatique des pixels de la zone vehicule :
un materiau par defaut donne une region quasi monochrome, un paint correct donne du contraste
(reflets, normal map, clear coat).

Usage : python verifier_vehicules_paquet.py <image1> [<image2> ...]
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                'domaine'))
import domaine


def zone_vehicule(im):
    """Boite heuristique : les voitures du jeu sont au centre-bas de l'ecran en vue exterieure."""
    h, w = im.shape[:2]
    return im[int(h * 0.45):int(h * 0.75), int(w * 0.20):int(w * 0.55)]


def stats_region(reg):
    L = domaine.lab(reg[..., ::-1])          # BGR -> RGB pour lab
    l, a, b = L[..., 0], L[..., 1], L[..., 2]
    c = np.hypot(a, b)
    return {'L_moy': float(l.mean()), 'L_ecart': float(l.std()),
            'chroma_moy': float(c.mean()), 'chroma_p95': float(np.percentile(c, 95)),
            'couleurs_uniques': int(len(np.unique((np.round(L / 4)).reshape(-1, 3), axis=0))),
            'ratio_couleurs': float(len(np.unique((np.round(L / 4)).reshape(-1, 3), axis=0)))
            / (reg.shape[0] * reg.shape[1])}


def main():
    fichiers = sys.argv[1:]
    if not fichiers:
        print('donner au moins une capture du paquet (et une de editeur pour comparer)')
        return 1
    print('%-46s %7s %8s %9s %9s %9s' % ('image', 'L*', 'ecartL*', 'chroma', 'chroma95', 'nuances'))
    for f in fichiers:
        im = cv2.imread(f)
        if im is None:
            print('%-46s illisible' % os.path.basename(f))
            continue
        reg = zone_vehicule(im)
        s = stats_region(reg)
        print('%-46s %7.1f %8.1f %9.2f %9.2f %9d'
              % (os.path.basename(f)[:46], s['L_moy'], s['L_ecart'], s['chroma_moy'],
                 s['chroma_p95'], s['couleurs_uniques']))
    print('\nUn materiau par defaut (gris plat) donne : chroma moyenne < 2, ecart-type de L* < 6,'
          '\n et tres peu de nuances distinctes. Un paint correct : chroma > 5 et des nuances riches.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
