"""Balaye l'exposition moteur, jugee sur le rendu REEL (la LUT deja installee).

Pourquoi : la LUT ne peut rien pour les pixels deja ecremes AVANT elle. Le materiau calcule
c = (Scene + Halo) / View.PreExposure puis echantillonne la LUT avec c : des que c depasse 1,
l'echantillonneur sort du strip et retombe sur la derniere case — d'ou nos blancs a 95,7 et une
chroma p95 a 38 quand la reference est a 89 et 24. On cherche donc l'exposition qui laisse le
signal dans la plage de la LUT, puis on recalibrera la LUT sur ce nouvel etat.

Usage : python balayer_exposition.py [heures,...] [vues]
"""
import json
import os
import re
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import domaine

RACINE = r'C:\dev\game'
INI_LUMIERE = [r'C:\dev\Casa\Donnees\lumiere.ini',
               r'C:\dev\Casa-builds\Windows\Casa\Donnees\lumiere.ini']
INI_UTILISATEUR = [r'C:\dev\Casa-builds\Windows\Casa\Saved\Config\Windows\GameUserSettings.ini',
                   r'C:\dev\Casa\Saved\Config\WindowsEditor\GameUserSettings.ini']
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
BASE = os.path.join(RACINE, 'resultats_opencode', 'domaine_expositions')
LANCER = r'C:\dev\game\tools\unreal\lancer_jeu.ps1'
SERIE = r'C:\dev\game\tools\unreal\capture_serie.ps1'
VALEURS = [1.85, 1.6, 1.4, 1.2]


def set_ini(fichier, cle, valeur):
    if not os.path.exists(fichier):
        return
    s = open(fichier, encoding='utf8', errors='replace').read()
    if re.search(r'(?m)^%s=' % cle, s):
        s = re.sub(r'(?m)^%s=.*$' % cle, '%s=%s' % (cle, valeur), s)
    else:
        s = s.replace('[Casa]', '[Casa]\n%s=%s' % (cle, valeur))
    open(fichier, 'w', encoding='utf8').write(s)


def ps(cmd):
    return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', cmd],
                          capture_output=True, text=True, encoding='utf-8', errors='replace')


def ecreteratio(dossier):
    """Fraction de pixels a la limite haute (ecremes) et a la limite basse."""
    pres = []
    for rac, _, fs in os.walk(dossier):
        for f in fs:
            if not f.endswith('.png'):
                continue
            im = domaine.charger(os.path.join(rac, f))
            if im is None or not domaine.est_valide(im):
                continue
            v = im.astype(np.float32)
            pres.append(float(((v.min(axis=2) >= 250)).mean()))
    return float(np.mean(pres)) if pres else float('nan')


def main():
    heures = (sys.argv[1].split(',') if len(sys.argv) > 1 else ['14.0', '16.5'])
    vues = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    _, n_ref, f_ref = domaine.corpus(REF, limite=140, graine=1, hud=True)
    m_ref = domaine.moyenne([domaine.decrire(domaine.charger(f), domaine.masque_hud(domaine.charger(f)))
                             for f in f_ref[:40]])
    set_ini(INI_UTILISATEUR[0], 'Lut', 'True')
    resultats = []
    for expo in VALEURS:
        for p in INI_LUMIERE:
            set_ini(p, 'Exposition', expo)
        dossier = os.path.join(BASE, 'expo_%s' % str(expo).replace('.', ''))
        subprocess.run(['powershell', '-NoProfile', '-Command',
                        "Remove-Item -Recurse -Force '%s' -ErrorAction SilentlyContinue" % dossier],
                       check=False)
        for h in heures:
            for p in INI_LUMIERE:
                set_ini(p, 'Heure', h)
            ps('& "%s"' % LANCER)
            time.sleep(60)
            ps("powershell -NoProfile -ExecutionPolicy Bypass -File '%s' -Images %d -PasMs 3000 "
               "-Dossier '%s/%s'" % (SERIE, vues, dossier, str(h).replace('.', '')))
            ps('Get-Process Casa -ErrorAction SilentlyContinue | Stop-Process -Force')
            time.sleep(4)
        decs, nuages = [], []
        for rac, _, fs in os.walk(dossier):
            for f in sorted(fs):
                if not f.endswith('.png'):
                    continue
                im = domaine.charger(os.path.join(rac, f))
                if im is None or not domaine.est_valide(im):
                    continue
                decs.append(domaine.decrire(im))
                nuages.append(domaine.pixels_lab(im))
        if not decs:
            print('expo %.2f : aucune image' % expo)
            continue
        m = domaine.moyenne(decs)
        d = domaine.wasserstein_tranche(np.vstack(nuages), n_ref)
        ecreme = ecreteratio(dossier)
        resultats.append((d, expo, m, ecreme))
        print('expo %.2f | distance %.3f | L* %.1f (%.1f) | blanc %.1f (%.1f) | C_p95 %.1f (%.1f) '
              '| a* %.1f (%.1f) | b* %.1f (%.1f) | pixels ecremes %.3f'
              % (expo, d, m['L_moy'], m_ref['L_moy'], m['L_blanc'], m_ref['L_blanc'],
                 m['C_p95'], m_ref['C_p95'], m['a_moy'], m_ref['a_moy'], m['b_moy'], m_ref['b_moy'],
                 ecreme), flush=True)
    resultats.sort(key=lambda x: x[0])
    d, expo, m, ecreme = resultats[0]
    print('\nexposition retenue (distance seule) : %.2f -> %.3f, ecremage %.3f' % (expo, d, ecreme))
    for p in INI_LUMIERE:
        set_ini(p, 'Exposition', expo)
    json.dump({'exposition': expo, 'distance': d, 'ecreme': ecreme,
               'moyennes': {k: m[k] for k in domaine.CLES_SCALAIRES},
               'essai_complet': [{'expo': r[1], 'distance': r[0], 'ecreme': r[3]} for r in resultats]},
              open(os.path.join(BASE, 'meilleure.json'), 'w', encoding='utf8'),
              indent=1, ensure_ascii=False)
    return 0


if __name__ == '__main__':
    sys.exit(main())
