"""Les gris restent-ils gris ? Mesure des pixels quasi neutres, sur les references et sur deux
LUT rejouees.

Pourquoi cette mesure : une correction qui aligne le a*/b* MOYEN par bande peut le faire en
deplacant des surfaces qui n'ont aucune raison d'etre colorees (beton, asphalte, facades
blanches). La moyenne est juste, mais tout le monde est teinte — c'est exactement l'impression
« trop violet ». Ici on ne regarde que les pixels les plus neutres de chaque image (20 % les
moins colores) et on demande : leur chroma reste-t-elle faible, et vers quelle teinte partent-ils ?

Usage : python mesurer_neutres.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import controle_lut as cl
import domaine

RACINE = r'C:\dev\game'
NU = os.path.join(RACINE, 'resultats_opencode', 'domaine_nu')
ANCIENNE = os.path.join(RACINE, 'assets', 'lumiere', 'T_Casa_Lut_ajustee_avant_correction.png')
ACTUELLE = os.path.join(RACINE, 'assets', 'lumiere', 'T_Casa_Lut_ajustee.png')
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]


def hue(lab):
    return (np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) + 360.0) % 360.0


def neutres(lab, part=0.20):
    """Pixels les moins colores de l'image, avec leur chroma et leur teinte."""
    C = np.hypot(lab[..., 1], lab[..., 2])
    seuil = np.percentile(C, 100.0 * part)
    m = C <= seuil
    return C[m], hue(lab)[m], lab[..., 1][m], lab[..., 2][m]


def mesurer(frames):
    acc = {'C': [], 'h': [], 'a': [], 'b': []}
    for im in frames:
        lab = domaine.lab(im)
        C, h, a, b = neutres(lab)
        acc['C'].append(C.mean())
        acc['a'].append(a.mean())
        acc['b'].append(b.mean())
        # teinte circulaire moyenne (moyenne des vecteurs unitaires, pas des angles)
        acc['h'].append(np.degrees(np.arctan2(np.sin(np.radians(h)).mean(),
                                              np.cos(np.radians(h)).mean())) % 360.0)
    return {k: float(np.mean(v)) for k, v in acc.items()}


def main():
    _, _, f_ref = domaine.corpus(REF, limite=170, graine=1, hud=True)
    refs = []
    for f in f_ref:
        im = domaine.charger(f)
        if im is not None and domaine.est_valide(im):
            refs.append(im)
    images = []
    for rac, _, fs in os.walk(NU):
        for f in sorted(fs):
            if f.endswith('.png'):
                im = domaine.charger(os.path.join(rac, f))
                if im is not None and domaine.est_valide(im):
                    images.append(im)

    lignes = [('reference', mesurer(refs))]
    for nom, chemin in (('ancienne LUT', ANCIENNE), ('actuelle', ACTUELLE)):
        table = cl.lire(chemin, 33)
        rendus = [(cl.echantillonner(im.astype(np.float64) / 255.0, table,
                                     entree_lineaire=False) * 255.0).clip(0, 255).astype(np.uint8)
                  for im in images]
        lignes.append((nom, mesurer(rendus)))

    print('pixels quasi neutres (20 % les moins colores de chaque image)')
    print('%-14s %8s %8s %8s %8s' % ('corpus', 'chroma', 'teinte', 'a*', 'b*'))
    for nom, m in lignes:
        print('%-14s %8.2f %8.1f %+8.2f %+8.2f' % (nom, m['C'], m['h'], m['a'], m['b']))
    print()
    print('Lecture : teinte > 270 = bleu, 285-340 = violet/magenta. Si la chroma des neutres monte')
    print('et que leur teinte part vers 300, la LUT teinte des surfaces qui devraient rester grises.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
