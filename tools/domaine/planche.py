"""Planche contact : un apercu rapide d'un dossier d'images (controle qualite du corpus).

Usage : python planche.py <dossier_ou_fichiers> <sortie.png> [nb]
"""
import glob
import os
import sys

import cv2
import numpy as np

motif = sys.argv[1] if len(sys.argv) > 1 else r'C:\dev\game\comparaisons\domaine_gta6'
sortie = sys.argv[2] if len(sys.argv) > 2 else r'C:\dev\game\resultats_opencode\preuves\planche_ref.png'
nb = int(sys.argv[3]) if len(sys.argv) > 3 else 12

fichiers = sorted(glob.glob(os.path.join(motif, '*.png')) + glob.glob(os.path.join(motif, '*.jpg')))
if not fichiers:
    fichiers = sorted(fichiers)
if len(fichiers) > nb:
    idx = np.linspace(0, len(fichiers) - 1, nb, dtype=int)
    fichiers = [fichiers[i] for i in idx]

CASE = 320
lignes = []
for i in range(0, len(fichiers), 4):
    rang = []
    for f in fichiers[i:i + 4]:
        im = cv2.imread(f)
        if im is None:
            continue
        h = int(CASE * im.shape[0] / im.shape[1])
        rang.append(cv2.resize(im, (CASE, h)))
    hmax = max(x.shape[0] for x in rang)
    toiles = []
    for x in rang:
        toiles.append(cv2.copyMakeBorder(x, 0, hmax - x.shape[0], 0, 0,
                                         cv2.BORDER_CONSTANT, value=(20, 24, 30)))
    while len(toiles) < 4:
        toiles.append(np.zeros((hmax, CASE, 3), np.uint8) + (20, 24, 30))
    lignes.append(np.hstack(toiles))
hmax = max(l.shape[0] for l in lignes)
lignes = [cv2.copyMakeBorder(l, 0, hmax - l.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(20, 24, 30))
          for l in lignes]
planche = np.vstack(lignes)
os.makedirs(os.path.dirname(sortie), exist_ok=True)
cv2.imwrite(sortie, planche, [cv2.IMWRITE_PNG_COMPRESSION, 4])
print('planche', sortie, planche.shape[1], 'x', planche.shape[0], '-', len(fichiers), 'images')
