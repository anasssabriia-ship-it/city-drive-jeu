"""Echantillonne des frames de la video de reference (GTA 6) et ne garde que les vues
exploitables (pas de bande noire, pas d'ecran de chargement, pas d'image unie).

Usage : python extraire_references.py <video.mp4> <dossier_sortie> <nb_frames_essayees>
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import domaine

video = sys.argv[1] if len(sys.argv) > 1 else r'C:\dev\game\comparaisons\etude_video_20261116\video.mp4'
sortie = sys.argv[2] if len(sys.argv) > 2 else r'C:\dev\game\comparaisons\domaine_gta6'
essaiees = int(sys.argv[3]) if len(sys.argv) > 3 else 500

os.makedirs(sortie, exist_ok=True)
cap = cv2.VideoCapture(video)
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
duree = total / cap.get(cv2.CAP_PROP_FPS)
print('video %s : %d frames, %.0f s, %dx%d' % (os.path.basename(video), total, duree,
                                               cap.get(3), cap.get(4)))
gardees = 0
for k, pos in enumerate(np.linspace(0, total - 1, essaiees, dtype=int)):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(pos))
    ok, im = cap.read()
    if not ok or im is None:
        continue
    rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    if not domaine.est_valide(rgb):
        continue
    nom = 'ref_%04d_s%d.png' % (int(pos / cap.get(cv2.CAP_PROP_FPS)), int(pos))
    cv2.imwrite(os.path.join(sortie, nom), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR),
                [cv2.IMWRITE_PNG_COMPRESSION, 3])
    gardees += 1
    if k % 25 == 0:
        print('  %d/%d essayees, %d gardees' % (k, essaiees, gardees))
cap.release()
print('OK %s : %d frames gardees sur %d essayees' % (sortie, gardees, essaiees))
