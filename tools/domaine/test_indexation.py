"""Experience decisive : dans quel espace le HLSL indexe-t-il reellement la LUT ?

On capture deux fois LE MEME cadrage (personnage immobile, spawn identique a chaque lancement) :
une fois LUT coupee (nu), une fois LUT appliquee (calibree). Puis on test quelle hypothese
d'index reproduit le mieux la capture calibree :
  display : index = couleur display de l'image nu            (cuisson actuelle)
  lineaire : index = decode_srgb(display)                    (le materiau remplace le tonemapper)
  teted : index = encode/decode avec un gamma cherche (1.0 a 3.0)
C'est la fin des suppositions : la reponse vient du rendu, pas du raisonnement.

Usage : python test_indexation.py
"""
import json
import os
import subprocess
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import controle_lut as cl
import domaine

RACINE = r'C:\dev\game'
STRIP = os.path.join(RACINE, 'assets', 'lumiere', 'T_Casa_Lut_ajustee.png')
DOSSIER = os.path.join(RACINE, 'resultats_opencode', 'domaine_indexation')
INI = r'C:\dev\Casa-builds\Windows\Casa\Saved\Config\Windows\GameUserSettings.ini'
LANCER = r'C:\dev\game\tools\unreal\lancer_jeu.ps1'
STATIQUE = r'C:\dev\game\tools\unreal\capture_statique.ps1'


def set_lut(valeur):
    s = open(INI, encoding='utf8', errors='replace').read()
    import re
    s2 = re.sub(r'(?m)^Lut=.*$', 'Lut=%s' % valeur, s)
    open(INI, 'w', encoding='utf8').write(s2)


def ps(cmd):
    return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', cmd],
                          capture_output=True, text=True)


def capture(sortie):
    for _ in range(3):
        ps('powershell -NoProfile -ExecutionPolicy Bypass -File "%s" -Sortie "%s"' % (STATIQUE, sortie))
        if os.path.exists(sortie):
            im = cv2.imread(sortie)
            if im is not None and im.shape[1] > 640:
                return im
        time.sleep(10)
    return None


def main():
    os.makedirs(DOSSIER, exist_ok=True)
    nu = os.path.join(DOSSIER, 'nu.png')
    cal = os.path.join(DOSSIER, 'calibre.png')
    set_lut('False')
    ps('& "%s"' % LANCER)
    time.sleep(75)
    img_nu = capture(nu)
    ps('Get-Process Casa -ErrorAction SilentlyContinue | Stop-Process -Force')
    time.sleep(5)
    set_lut('True')
    ps('& "%s"' % LANCER)
    time.sleep(75)
    img_cal = capture(cal)
    ps('Get-Process Casa -ErrorAction SilentlyContinue | Stop-Process -Force')
    if img_nu is None or img_cal is None:
        print('captures manquantes')
        return 1
    if img_nu.shape != img_cal.shape:
        img_cal = cv2.resize(img_cal, (img_nu.shape[1], img_nu.shape[0]))

    table = cl.lire(STRIP, 33)
    a = img_nu[..., ::-1].astype(np.float64) / 255.0     # BGR -> RGB
    b = img_cal[..., ::-1].astype(np.float64) / 255.0
    # rogner les bords (cadre de fenetre)
    a = a[10:-10, 10:-10]
    b = b[10:-10, 10:-10]

    print('=== hypotheses d indexation (erreur moyenne sur 300 k pixels) ===')
    rng = np.random.default_rng(0)
    idx = rng.choice(a.reshape(-1, 3).shape[0], size=min(300000, a.shape[0] * a.shape[1]),
                     replace=False)
    av = a.reshape(-1, 3)[idx]
    bv = b.reshape(-1, 3)[idx]
    for nom, f in (('display (index = couleur display)', lambda x: x),
                   ('lineaire (index = decode sRGB)', lambda x: np.where(
                       x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)),
                   ('lineaire partiel gamma 1,5', lambda x: x ** 1.5),
                   ('lineaire partiel gamma 2,2', lambda x: x ** 2.2)):
        entree = f(a)
        pred = np.clip(cl.echantillonner(entree, table, entree_lineaire=False), 0, 1)
        pred_pixels = pred.reshape(-1, 3)[idx]
        e = np.abs(pred_pixels - bv).mean()
        emax = np.abs(pred_pixels - bv).max()
        print('  %-34s erreur moyenne %.4f  max %.4f' % (nom, e, emax))
    # comparaison avec la transformation analytique (celle qui a servi a cuire)
    etat = os.path.join(RACINE, 'resultats_opencode', 'domaine_ajustement.json')
    if os.path.exists(etat):
        j = json.load(open(etat, encoding='utf8'))
        print('\nparametres de la LUT cuite : pente L %.3f decalage %+.2f releveur noir %.2f'
              % (j['pente_l'], j['decalage_l'], j['releveur_noir']))
    print('\nmesures brutes : L* nu %.2f | L* calibre %.2f'
          % (domaine.lab((a * 255).astype(np.uint8))[..., 0].mean(),
             domaine.lab((b * 255).astype(np.uint8))[..., 0].mean()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
