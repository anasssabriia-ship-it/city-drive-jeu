"""Part de pixels violets et dispersion des teintes sur les DEUX corpus reels (LUT coupee /
LUT installee) et sur la reference. Evite de conclure a partir d'un rejeu : c'est le rendu reel
qui compte pour le « trop violet ».

Usage : python verifier_violet_reel.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import domaine

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
CORPUS = [
    ('reference', None),
    ('sans LUT', os.path.join(RACINE, 'resultats_opencode', 'domaine_nu')),
    ('avec LUT', os.path.join(RACINE, 'resultats_opencode', 'domaine_nu_avec_lut')),
]
BANDES = [(2, 18), (18, 35), (35, 55)]


def charger(chemins):
    if chemins is None:
        _, _, fichiers = domaine.corpus(REF, limite=170, graine=1, hud=True)
    else:
        fichiers = []
        for rac, _, fs in os.walk(chemins):
            fichiers += [os.path.join(rac, f) for f in sorted(fs) if f.endswith('.png')]
    out = []
    for f in fichiers:
        im = domaine.charger(f)
        if im is not None and domaine.est_valide(im):
            out.append(im)
    return out


def mesurer(images):
    violet, bandes, teintes = [], [[] for _ in BANDES], []
    for im in images:
        lab = domaine.lab(im)
        L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
        C = np.hypot(a, b)
        h = (np.degrees(np.arctan2(b, a)) + 360.0) % 360.0
        v = (h >= 285) & (h <= 340) & (C > 3)
        violet.append(100.0 * v.mean())
        for i, (lo, hi) in enumerate(BANDES):
            m = (L >= lo) & (L < hi)
            if m.sum() > 500:
                bandes[i].append((100.0 * v[m].mean(), C[m].mean(),
                                  float(a[m].std()), float(b[m].std())))
        teintes.append(domaine.decrire(im))
    m = domaine.moyenne(teintes)
    return {'violet': float(np.mean(violet)),
            'bandes': [tuple(np.mean(x, axis=0)) if x else (float('nan'),) * 4
                       for x in bandes],
            'L': m['L_moy'], 'C95': m['C_p95'], 'sat': m['satHSV_moy'],
            'a': m['a_moy'], 'b': m['b_moy']}


def main():
    resultats = [(nom, mesurer(charger(chemins))) for nom, chemins in CORPUS]
    print('%-11s %8s %8s %8s %8s %8s %8s' %
          ('corpus', 'violets%', 'L*', 'C_p95', 'sat', 'a*', 'b*'))
    for nom, r in resultats:
        print('%-11s %8.1f %8.1f %8.1f %8.2f %+8.2f %+8.2f' %
              (nom, r['violet'], r['L'], r['C95'], r['sat'], r['a'], r['b']))
    print('\nbandes : part violette % / chroma / ecart-type a*,b*')
    for i, (lo, hi) in enumerate(BANDES):
        print('  L* %2d-%2d  ' % (lo, hi) + ' | '.join(
            '%s %4.1f%% C%4.1f s%4.1f/%4.1f' % (nom, *r['bandes'][i])
            for nom, r in resultats))
    return 0


if __name__ == '__main__':
    sys.exit(main())
