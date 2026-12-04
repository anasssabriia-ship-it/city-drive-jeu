"""Analyse multi-scale de l'energie de contraste local.

L'axe latent n°1 nous separe des references par l'energie de gradient (mesure : p90 76 contre 52).
Deux causes possibles, qui ne se corrigent pas du tout de la meme facon :
  * detail de texture (hautes frequencies, faible amplitude)  -> mip bias, rugosite, normal scale ;
  * bords d'ombres et contours a forte amplitude              -> penombre du soleil, brume, flou.
On decompose donc le gradient par octave de flou (pyramide de Gaussian) et par niveau
d'amplitude, sur nos captures et sur les frames de reference.

Usage : python multispectre.py [dossier_nous] [dossier_refs] [nb_images]
"""
import glob
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import domaine

RACINE = r'C:\dev\game'
NOUS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RACINE, 'resultats_opencode', 'domaine_source')
REFS = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RACINE, 'comparaisons', 'domaine_gta6')
NB = int(sys.argv[3]) if len(sys.argv) > 3 else 6
OCTAVES = 5


def espectre(im):
    """(energie moyenne, p90) par octave : octave 0 = detail fin, 4 = grands contours."""
    L = domaine.lab(im)[..., 0].astype(np.float32)
    out = []
    for o in range(OCTAVES):
        x = cv2.GaussianBlur(L, (0, 0), 0.5 * (2 ** o))
        g = np.hypot(cv2.Sobel(x, cv2.CV_32F, 1, 0, ksize=3),
                     cv2.Sobel(x, cv2.CV_32F, 0, 1, ksize=3))
        out.append((float(g.mean()), float(np.percentile(g, 90))))
    return out


def amplitudes(im):
    """Repartition de l'energie par niveau d'amplitude du gradient (fin vs forts contours)."""
    L = domaine.lab(im)[..., 0].astype(np.float32)
    g = np.hypot(cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3),
                 cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3))
    seuils = [2, 5, 10, 20, 40]
    return [float((g >= s).mean() * 100.0) for s in seuils], float(g.max())


def charger(dossier, nb):
    fs = sorted(glob.glob(os.path.join(dossier, '**', '*.png'), recursive=True))
    if not fs:
        fs = sorted(glob.glob(os.path.join(dossier, '**', '*.jpg'), recursive=True))
    rng = np.random.default_rng(0)
    if len(fs) > nb:
        fs = list(rng.choice(fs, size=nb, replace=False))
    out = []
    for f in fs:
        im = domaine.charger(f, taille_max=640)
        if im is not None and domaine.est_valide(im):
            out.append(im)
    return out


def main():
    nous, refs = charger(NOUS, NB), charger(REFS, NB * 3)
    if not nous or not refs:
        print('corpus vide')
        return 1
    print('%d images nous, %d images reference (toutes ramenees a 640 de large)'
          % (len(nous), len(refs)))

    e_n = np.array([espectre(i) for i in nous])
    e_r = np.array([espectre(i) for i in refs])
    print('\n=== energie de gradient par octave (moyenne / p90) ===')
    print('%-8s %9s %9s %9s   %9s %9s %9s' % ('octave', 'nous moy', 'refs moy', 'rapport',
                                               'nous p90', 'refs p90', 'rapport'))
    for o in range(OCTAVES):
        nm, np9 = e_n[:, o, 0].mean(), e_n[:, o, 1].mean()
        rm, rp9 = e_r[:, o, 0].mean(), e_r[:, o, 1].mean()
        label = {0: '0,5 px', 1: '1 px', 2: '2 px', 3: '4 px', 4: '8 px'}[o]
        print('%-8s %9.2f %9.2f %9.2f   %9.2f %9.2f %9.2f'
              % (label, nm, rm, nm / max(rm, 1e-3), np9, rp9, np9 / max(rp9, 1e-3)))

    a_n = np.array([amplitudes(i)[0] for i in nous])
    a_r = np.array([amplitudes(i)[0] for i in refs])
    print('\n=== fraction de pixels par seuil d amplitude du gradient (%) ===')
    print('%-10s %9s %9s %9s' % ('seuil', 'nous', 'refs', 'rapport'))
    for i, s in enumerate([2, 5, 10, 20, 40]):
        nm, rm = a_n[:, i].mean(), a_r[:, i].mean()
        print('%-10s %9.2f %9.2f %9.2f' % ('>=%d' % s, nm, rm, nm / max(rm, 1e-3)))
    print('\nmax du gradient : nous %.0f, refs %.0f'
          % (np.mean([amplitudes(i)[1] for i in nous]), np.mean([amplitudes(i)[1] for i in refs])))

    # ou sont les forts contours : a l interieur des ombres ou sur les textures ?
    print('\n=== lecture ===')
    r_fin = e_n[:, 0, 1].mean() / max(e_r[:, 0, 1].mean(), 1e-3)
    r_large = e_n[:, -1, 1].mean() / max(e_r[:, -1, 1].mean(), 1e-3)
    if r_fin > r_large * 1.15:
        print('   sur-energie surtout dans les petites echelles -> detail de texture '
              '(mip bias, normal scale, rugosite).')
    elif r_large > r_fin * 1.15:
        print('   sur-energie surtout dans les grandes echelles -> contours et bords d ombres '
              '(penombre du soleil, brume, flou).')
    else:
        print('   sur-energie repartie sur toutes les echelles -> contraste global trop fort '
              '(etalonnage/exposition), pas un probleme de detail.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
