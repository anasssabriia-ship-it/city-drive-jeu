"""Quel réglage d'heure de notre jeu se rapproche le plus du domaine des references ?

Parcours resultats_opencode/domaine_actuel/heure_XX/, calcule la distance de domaine et les
marginales pour chaque heure, et designe la meilleure.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import domaine

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
BASE = os.path.join(RACINE, 'resultats_opencode', 'domaine_actuel')
CLES = ['L_moy', 'L_ecart', 'L_noir', 'C_moy', 'C_p95', 'satHSV_moy', 'a_moy', 'b_moy']


def main():
    d_ref, n_ref, f_ref = domaine.corpus(REF, limite=150, graine=1, hud=True)
    if len(f_ref) < 5:
        print('corpus de reference vide')
        return 1
    sous = sorted(d for d in os.listdir(BASE) if os.path.isdir(os.path.join(BASE, d)))
    if not sous:
        fichiers = [os.path.join(BASE, f) for f in os.listdir(BASE) if f.endswith('.png')]
        sous = {'captures': fichiers}
        liste = [(k, v) for k, v in sous.items()]
    else:
        liste = []
        for d in sous:
            liste.append((d, [os.path.join(BASE, d, f) for f in sorted(os.listdir(os.path.join(BASE, d)))
                              if f.endswith('.png')]))
    print('references : %d images' % len(f_ref))
    entetes = ['heure'] + CLES + ['distance']
    print(' | '.join('%-11s' % e for e in entetes))
    resultats = []
    for nom, fichiers in liste:
        decs, nuage, gardes = [], [], []
        for f in fichiers:
            im = domaine.charger(f)
            if im is None or not domaine.est_valide(im):
                continue
            decs.append(domaine.decrire(im))
            gardes.append(f)
        if len(decs) < 2:
            print('%-11s : trop peu d’images valides (%d)' % (nom, len(decs)))
            continue
        m = domaine.moyenne(decs)
        n = np.vstack([domaine.pixels_lab(domaine.charger(f)) for f in gardes[:10]])
        dist = domaine.wasserstein_tranche(n, n_ref)
        resultats.append((dist, nom, m, len(decs)))
        valeurs = ['%-11s' % nom] + ['%-11.2f' % m[c] for c in CLES] + ['%-11.3f' % dist]
        print(' | '.join(valeurs))
    if resultats:
        resultats.sort()
        d, nom, m, n = resultats[0]
        m_ref = domaine.moyenne(d_ref)
        print('\nmeilleure heure : %s (distance %.3f, %d images valides)' % (nom, d, n))
        print('%-12s %8s %8s %8s' % ('', 'mesure', 'reference', 'ecart'))
        for c in CLES:
            print('%-12s %8.2f %8.2f %+8.2f' % (c, m[c], m_ref[c], m[c] - m_ref[c]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
