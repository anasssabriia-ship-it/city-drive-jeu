"""Teinte des ombres : reference contre les deux LUT, en teinte Lab moyenne (ponderee par la
chroma). Sert a distinguer un bleu froid (270-285) d'un violet/magenta (285-340) : les deux se
ressemblent en a*/b* moyens mais pas a l'oeil.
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
BANDES = [(2, 18), (18, 35)]


def charger(dossier):
    out = []
    for rac, _, fs in os.walk(dossier):
        for f in sorted(fs):
            if f.endswith('.png'):
                im = domaine.charger(os.path.join(rac, f))
                if im is not None and domaine.est_valide(im):
                    out.append(im)
    return out


def teinte_ponderee(frames):
    res = []
    for lo, hi in BANDES:
        sx, sy, poids = 0.0, 0.0, 0.0
        for im in frames:
            lab = domaine.lab(im)
            L = lab[..., 0]
            m = (L >= lo) & (L < hi)
            if m.sum() < 500:
                continue
            a, b = lab[..., 1][m], lab[..., 2][m]
            C = np.hypot(a, b)
            h = np.arctan2(b, a)
            sx += (np.cos(h) * C).sum()
            sy += (np.sin(h) * C).sum()
            poids += C.sum()
        h = np.degrees(np.arctan2(sy, sx)) % 360.0
        res.append((h, poids / max(1, len(frames)) / 1000.0))
    return res


def main():
    refs = []
    _, _, f_ref = domaine.corpus(REF, limite=170, graine=1, hud=True)
    for f in f_ref:
        im = domaine.charger(f)
        if im is not None and domaine.est_valide(im):
            refs.append(im)
    images = charger(NU)
    lignes = [('reference', teinte_ponderee(refs))]
    for nom, chemin in (('ancienne LUT', ANCIENNE), ('actuelle', ACTUELLE)):
        table = cl.lire(chemin, 33)
        rendus = [(cl.echantillonner(im.astype(np.float64) / 255.0, table,
                                     entree_lineaire=False) * 255.0).clip(0, 255).astype(np.uint8)
                  for im in images]
        lignes.append((nom, teinte_ponderee(rendus)))
    print('teinte Lab moyenne des ombres (0 rouge, 90 jaune, 180 vert, 270 bleu, 300 violet)')
    print('%-14s %16s %16s' % ('corpus', 'L* 2-18', 'L* 18-35'))
    for nom, vals in lignes:
        print('%-14s %16.1f %16.1f' % (nom, vals[0][0], vals[1][0]))
    print()
    noms = {**{d: n for d, n in zip(range(250, 291), ['bleu'] * 41)}}
    print('Lecture : 270-285 = bleu froid, 285-340 = violet/magenta. Un ecart de 30 degres dans')
    print('cette zone se voit immediatement sur du beton ou de l asphalte a l ombre.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
