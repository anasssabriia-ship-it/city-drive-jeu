"""Combien d'adoucissement faut-il pour rejoindre la reference sur le micro-contraste ?

Les cvars (grain, netteté du tonemapper, mip bias, qualite AA) ne bougent pas l'energie de
gradient a 0,5 px. Reste l'hypothese que l'ecart soit intrinseque : notre rendu natif est net,
les frames de reference sont des images video compressees (h264), donc lissees a petite echelle.

Ce script mesure SANS RIEN RECONSTRUIRE : il applique un flou gaussien croissant a nos captures
natives, refait la meme chaine de mesure (rogne, redimensionne a 640, descripteurs, octaves) et
donne, pour chaque niveau, le rapport d'energie par octave et la distance de domaine. Si un
niveau ramene les rapports a ~1,0, on saura exactement quelle douceur implementer cote materiau.

Usage : python simuler_adoucissement.py [dossier_captures]
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import domaine
import multispectre as ms

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
NOTRE = os.environ.get('DOMAINE_NOTRE',
                       os.path.join(RACINE, 'resultats_opencode', 'domaine_nu_avec_lut'))
SIGMAS = [0.0, 0.8, 1.2, 1.6, 2.2, 3.0]     # en pixels NATIFS (~1936 de large)


def couper(im, rogner=10):
    h, w = im.shape[:2]
    return im[rogner:h - rogner, rogner:w - rogner]


def capturer(dossier):
    fichiers = []
    for rac, _, fs in os.walk(dossier):
        fichiers += [os.path.join(rac, f) for f in sorted(fs) if f.endswith('.png')]
    images = []
    for f in fichiers:
        im = cv2.imread(f, cv2.IMREAD_COLOR)
        if im is None:
            continue
        im = couper(im)
        if not domaine.est_valide(domaine.charger(f)):
            continue
        images.append(im)
    return images


def reduire(im, taille_max=domaine.TAILLE_MAX):
    h, w = im.shape[:2]
    f = taille_max / max(h, w)
    im = cv2.resize(im, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def main():
    images = capturer(NOTRE)
    if not images:
        print('aucune capture dans', NOTRE)
        return 1
    h, w = images[0].shape[:2]
    print('%d captures natives %dx%d' % (len(images), w, h))

    _, n_ref, f_ref = domaine.corpus(REF, limite=140, graine=1, hud=True)
    spectres_ref = []
    for f in f_ref[:36]:
        im = domaine.charger(f)
        if im is not None and domaine.est_valide(im):
            spectres_ref.append(ms.espectre(im))
    ref = np.array(spectres_ref).mean(axis=0)

    print('%-8s %-10s %-26s %-26s %-9s' %
          ('sigma_nat', 'sigma_640', 'octaves (0,5/1/2 px) nous', 'references', 'distance'))
    for sigma in SIGMAS:
        spectres, nuages = [], []
        for im in images:
            doux = im if sigma == 0 else cv2.GaussianBlur(im, (0, 0), sigma)
            petit = reduire(doux)
            spectres.append(ms.espectre(petit))
            nuages.append(domaine.pixels_lab(petit))
        e = np.array(spectres).mean(axis=0)
        d = domaine.wasserstein_tranche(np.vstack(nuages), n_ref)
        print('%-8.1f %-10.2f %-26s %-26s %-9.3f' %
              (sigma, sigma * domaine.TAILLE_MAX / max(w, h),
               ' '.join('%.1f' % e[i, 1] for i in range(3)),
               ' '.join('%.1f' % ref[i, 1] for i in range(3)), d))
    return 0


if __name__ == '__main__':
    sys.exit(main())
