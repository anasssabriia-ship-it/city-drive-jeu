"""Balaye des reglages d'execution (cvars) juge sur le contraste local ET la distance de domaine.

Le diagnostic multi-scale (multispectre.py) montre que notre sur-energie est dans les
micro-details (octave 0,5 px : 1,9 fois la reference ; pixels a gradient >=40 : 27,8 % contre
14,8 %). Ce ne sont donc pas les bords d'ombres mais le detail de texture et l'anti-aliasing :
cela se regle par cvars, sans reconstruction.

Usage : python balayer_cvars.py [vues] [heures,...]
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
import multispectre as ms

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
BASE = os.path.join(RACINE, 'resultats_opencode', 'domaine_cvars')
LANCER = r'C:\dev\game\tools\unreal\lancer_jeu.ps1'
SERIE = r'C:\dev\game\tools\unreal\capture_serie.ps1'

CANDIDATS = {
    'reference_de_parti': [],
    'sans_grain_sharpen': ['r.FilmGrain=0', 'r.Tonemapper.Sharpen=0'],
    'mipbias1': ['r.Streaming.MipBias=1'],
    'mipbias2': ['r.Streaming.MipBias=2'],
    'aa2': ['sg.AntiAliasingQuality=2'],
    'mipbias1_sans_grain': ['r.Streaming.MipBias=1', 'r.FilmGrain=0',
                            'r.Tonemapper.Sharpen=0'],
}
# Essai de TEMOIN (variables a effet visible) : sans lui, six resultats identiques a 0,1 pres
# peuvent aussi bien signifier « ces cvars ne changent rien » que « les cvars n'arrivent jamais
# au jeu ». On peut imposer ses propres candidats en JSON dans CANDIDATS_CVARS.
if os.environ.get('CANDIDATS_CVARS'):
    CANDIDATS = json.loads(os.environ['CANDIDATS_CVARS'])


def ps(cmd):
    # encoding/errors : les sous-processus PowerShell renvoient de l'ANSI (accents), ce qui
    # faisait planter les threads de lecture de stdout en UTF-8 strict (UnicodeDecodeError 0xae).
    return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', cmd],
                          capture_output=True, text=True, encoding='utf-8', errors='replace')


def cvars_arrives(cvars):
    """Les cvars ont-ils REELLEMENT ete transmis ? Le 18/11 un balayage entier a produit six
    resultats identiques a 0,1 pres sans que rien ne le signale : la ligne de commande du jeu ne
    contenait aucun des cvars demandes. On lit donc la trace ecrite par lancer_jeu.ps1, et on
    refuse de conclure quand elle ne contient pas ce qu'on a demande."""
    trace = os.path.join(os.path.dirname(LANCER), 'dernier_lancement.txt')
    if not cvars:
        return True
    if not os.path.exists(trace):
        return False
    ligne = open(trace, encoding='utf8', errors='replace').read()
    return all(c in ligne for c in cvars)


def mesurer(dossier, n_ref):
    fichiers = []
    for rac, _, fs in os.walk(dossier):
        fichiers += [os.path.join(rac, f) for f in sorted(fs) if f.endswith('.png')]
    decs, nuages, spectra = [], [], []
    for f in fichiers:
        im = domaine.charger(f)
        if im is None or not domaine.est_valide(im):
            continue
        decs.append(domaine.decrire(im))
        nuages.append(domaine.pixels_lab(im))
        spectra.append(ms.espectre(im))
    if not decs:
        return None
    m = domaine.moyenne(decs)
    e = np.array(spectra)
    return {'distance': domaine.wasserstein_tranche(np.vstack(nuages), n_ref),
            'grad_moy': m['gradient_moy'], 'grad_p90': m['gradient_p90'],
            'octave0': float(e[:, 0, 1].mean()), 'L_moy': m['L_moy'],
            'C_p95': m['C_p95'], 'n': len(decs)}


def main():
    vues = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    heures = (sys.argv[2].split(',') if len(sys.argv) > 2 else ['14.0'])
    _, n_ref, f_ref = domaine.corpus(REF, limite=140, graine=1, hud=True)
    cible = None
    for im in [domaine.charger(f, taille_max=640) for f in f_ref[:36]]:
        if im is not None and domaine.est_valide(im):
            v = np.array(ms.espectre(im))
            if cible is None:
                cible = np.zeros_like(v)
            cible += v
    cible /= max(len(f_ref[:36]), 1)
    print('references : octave 0 p90 %.1f | gradient attendu ~%.1f'
          % (cible[0, 1], float(np.mean([domaine.decrire(domaine.charger(f))['gradient_moy']
                                         for f in f_ref[:30]
                                         if domaine.charger(f) is not None]))))
    for nom, cvars in CANDIDATS.items():
        dossier = os.path.join(BASE, nom)
        # sans ce nettoyage, les images d'un essai precedent restent dans le dossier et
        # contaminent la moyenne de l'essai courant.
        ps("Remove-Item -Recurse -Force '%s' -ErrorAction SilentlyContinue" % dossier)
        ecrire_heure(heures[0])
        ps('& "%s" -Cvars %s' % (LANCER, ' '.join("'%s'" % c for c in cvars)) if cvars
           else '& "%s"' % LANCER)
        transmis = cvars_arrives(cvars)
        if not transmis:
            print('%-20s : ATTENTION, cvars NON transmis au jeu (voir dernier_lancement.txt) '
                  '— mesure sans valeur' % nom, flush=True)
        time.sleep(60)
        ps("powershell -NoProfile -ExecutionPolicy Bypass -File '%s' -Images %d -PasMs 3000 "
           "-Dossier '%s'" % (SERIE, vues, dossier))
        ps('Get-Process Casa -ErrorAction SilentlyContinue | Stop-Process -Force')
        time.sleep(4)
        r = mesurer(dossier, n_ref)
        if not r:
            print('%-20s : aucune image valide' % nom)
            continue
        print('%-20s %-34s | distance %.3f  grad_moy %.1f  oct0_p90 %.1f (refs %.1f)  '
              'L* %.1f  C_p95 %.1f  [%d img]'
              % (nom, ','.join(cvars) or 'aucun', r['distance'], r['grad_moy'],
                 r['octave0'], cible[0, 1], r['L_moy'], r['C_p95'], r['n']), flush=True)
        if not transmis:
            print('%-20s    => a ne pas retenir : les cvars ne sont pas arrives au jeu' % nom,
                  flush=True)
    return 0


def ecrire_heure(h):
    for p in (r'C:\dev\Casa\Donnees\lumiere.ini',
              r'C:\dev\Casa-builds\Windows\Casa\Donnees\lumiere.ini'):
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf8').read()
        open(p, 'w', encoding='utf8').write(re.sub(r'(?m)^Heure=.*$', 'Heure=%s' % h, s))


if __name__ == '__main__':
    import re
    sys.exit(main())
