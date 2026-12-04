"""Distribution des ombres, pas seulement leur moyenne : une teinte uniforme sur toute la surface
se voit, alors qu'une meme moyenne obtenue par un melange de pixels neutres et de pixels colores
ne se voit pas. C'est la difference entre « les ombres sont legerement chaudes » et « tout le
beton est mauve ».

Mesures par bande de luminance : chroma mediane et p90, ecart type de a* et b*, part des pixels
violets a deux seuils (chroma > 2 et > 5), et teinte moyenne ponderee.

Usage : python distribution_ombres.py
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
BANDES = [(2, 18), (18, 35), (35, 55), (55, 75), (75, 100)]


def charger(dossier):
    out = []
    for rac, _, fs in os.walk(dossier):
        for f in sorted(fs):
            if f.endswith('.png'):
                im = domaine.charger(os.path.join(rac, f))
                if im is not None and domaine.est_valide(im):
                    out.append(im)
    return out


def stats_bande(frames):
    """Par bande : statistiques agregees sur tous les pixels de toutes les images."""
    acc = [{'C': [], 'a': [], 'b': [], 'n': 0} for _ in BANDES]
    for im in frames:
        lab = domaine.lab(im)
        L = lab[..., 0]
        for i, (lo, hi) in enumerate(BANDES):
            m = (L >= lo) & (L < hi)
            if m.sum() < 500:
                continue
            a, b = lab[..., 1][m], lab[..., 2][m]
            acc[i]['C'].append(np.hypot(a, b))
            acc[i]['a'].append(a)
            acc[i]['b'].append(b)
    out = []
    for d in acc:
        if not d['C']:
            out.append(None)
            continue
        C = np.concatenate(d['C'])
        a = np.concatenate(d['a'])
        b = np.concatenate(d['b'])
        h = np.degrees(np.arctan2(b.mean(), a.mean())) % 360.0
        violet2 = ((h >= 285) & (h <= 340))
        # part des pixels dont la teinte est violette, a deux seuils de chroma
        hh = (np.degrees(np.arctan2(b, a)) + 360.0) % 360.0
        out.append({'C50': np.percentile(C, 50), 'C90': np.percentile(C, 90),
                    'sa': a.std(), 'sb': b.std(), 'h': h,
                    'v2': 100.0 * (((hh >= 285) & (hh <= 340)) & (C > 2)).mean(),
                    'v5': 100.0 * (((hh >= 285) & (hh <= 340)) & (C > 5)).mean()})
    return out


def main():
    refs = []
    _, _, f_ref = domaine.corpus(REF, limite=170, graine=1, hud=True)
    for f in f_ref:
        im = domaine.charger(f)
        if im is not None and domaine.est_valide(im):
            refs.append(im)
    images = charger(NU)
    corpus = [('reference', stats_bande(refs))]
    for nom, chemin in (('ancienne', ANCIENNE), ('actuelle', ACTUELLE)):
        table = cl.lire(chemin, 33)
        rendus = [(cl.echantillonner(im.astype(np.float64) / 255.0, table,
                                     entree_lineaire=False) * 255.0).clip(0, 255).astype(np.uint8)
                  for im in images]
        corpus.append((nom, stats_bande(rendus)))

    for nom, st in corpus:
        print('=== %s ===' % nom)
        print('  %-9s %6s %6s %6s %6s %6s %6s %6s'
              % ('bande', 'C50', 'C90', 'type a', 'type b', 'teinte', 'V>2 %', 'V>5 %'))
        for (lo, hi), s in zip(BANDES, st):
            if s is None:
                continue
            print('  L%2d-%3d   %6.1f %6.1f %6.1f %6.1f %6.0f %6.1f %6.1f'
                  % (lo, hi, s['C50'], s['C90'], s['sa'], s['sb'], s['h'], s['v2'], s['v5']))
    print()
    print('Lecture : « type a / type b » = dispersion de la teinte. Une valeur faible signifie que')
    print('TOUS les pixels de la bande partent dans la meme direction : c est ce qui se voit comme')
    print('un voile de couleur, meme si la moyenne est juste.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
