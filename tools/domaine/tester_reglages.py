"""Test a blanc : combine les reglages utilisateur du paquet (Gta4, Lut) et mesure le domaine
obtenu pour chacune. Aucune reconstruction necessaire, ce sont des cles d'ini lues au lancement.

Usage : python tester_reglages.py [images_par_combinaison]
"""
import itertools
import os
import re
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import domaine

RACINE = r'C:\dev\game'
INI = os.path.join(RACINE.replace('game', 'Casa-builds'),
                   'Windows', 'Casa', 'Saved', 'Config', 'Windows', 'GameUserSettings.ini')
INI = r'C:\dev\Casa-builds\Windows\Casa\Saved\Config\Windows\GameUserSettings.ini'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
SORTIE = os.path.join(RACINE, 'resultats_opencode', 'domaine_reglages')
LANCER = r'& "C:\dev\Casa\..\..\dev\game\tools\unreal\lancer_jeu.ps1"'
LANCER = r'& "C:\dev\game\tools\unreal\lancer_jeu.ps1"'
PS = r'C:\dev\game\tools\unreal\capture_serie.ps1'


def ecrire(**cles):
    s = open(INI, encoding='utf8', errors='replace').read()
    for k, v in cles.items():
        s = re.sub(r'(?m)^%s=.*$' % k, '%s=%s' % (k, v), s)
    open(INI, 'w', encoding='utf8').write(s)
    return s[s.find('[Casa]'):s.find('[Casa]') + 130]


def ps(cmd):
    return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', cmd],
                          capture_output=True, text=True)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    _, n_ref, f_ref = domaine.corpus(REF, limite=120, graine=1, hud=True)
    combos = list(itertools.product([False, True], [False, True]))
    resultat = {}
    for gta4, lut in combos:
        nom = 'gta4_%d_lut_%d' % (int(gta4), int(lut))
        dossier = os.path.join(SORTIE, nom)
        os.makedirs(dossier, exist_ok=True)
        cfg = ecrire(Gta4=str(gta4), Lut=str(lut))
        ps(LANCER)
        time.sleep(60)
        ps("powershell -NoProfile -ExecutionPolicy Bypass -File '%s' -Images %d -PasMs 2800 -Dossier '%s'"
           % (PS, n, dossier))
        ps('Get-Process Casa -ErrorAction SilentlyContinue | Stop-Process -Force')
        time.sleep(5)
        decs, nuage, gardes = [], [], []
        for f in sorted(os.listdir(dossier)):
            im = domaine.charger(os.path.join(dossier, f))
            if im is None or not domaine.est_valide(im):
                continue
            decs.append(domaine.decrire(im))
            nuage.append(domaine.pixels_lab(im))
            gardes.append(os.path.join(dossier, f))
        if not decs:
            print('%s : aucune image valide' % nom)
            continue
        m = domaine.moyenne(decs)
        d = domaine.wasserstein_tranche(np.vstack(nuage), n_ref)
        resultat[nom] = (d, m, len(decs))
        print('%s : %d images | distance %.3f | L_moy %.1f L_noir %.1f C_p95 %.1f sat %.2f b_moy %.1f'
              % (nom, len(decs), d, m['L_moy'], m['L_noir'], m['C_p95'], m['satHSV_moy'], m['b_moy']))
    if resultat:
        best = min(resultat, key=lambda k: resultat[k][0])
        print('\nmeilleure combinaison :', best, 'distance %.3f' % resultat[best][0])
        print('(reference : L_moy 42,7 · L_noir 4,7 · C_p95 24,1 · sat 0,27 · b_moy 1,1)')
    ecrire(Gta4=True, Lut=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
