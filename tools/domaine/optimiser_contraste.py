"""Recherche les reglages moteur qui rapprochent le domaine : une grille de valeurs sur
quelques cles de lumiere.ini, mesure la distance de domaine pour chaque combinaison, et
garde la meilleure. Aucune reconstruction necessaire (le paquet relit Donnees/lumiere.ini).

Usage : python optimiser_contraste.py [cles=v1,v2;...]
"""
import itertools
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
INI = [r'C:\dev\Casa\Donnees\lumiere.ini',
       r'C:\dev\Casa-builds\Windows\Casa\Donnees\lumiere.ini']
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
SORTIE = os.path.join(RACINE, 'resultats_opencode', 'domaine_optimisation')
PS_LANCER = r'& "C:\dev\game\tools\unreal\lancer_jeu.ps1"'
PS_SERIE = r'C:\dev\game\tools\unreal\capture_serie.ps1'
OBJET_DISTANCE = True        # minimise la distance de domaine (la penite reste affichee)

GRILLE = {
    'Ambiance': [1.9, 2.6],
    'AngleSoleil': [0.5, 2.0, 5.0],
    'Occlusion': [0.85, 0.45],
    'Exposition': [1.85, 2.4],
}
CIBLES = ['L_ecart', 'gradient_p90', 'L_blanc', 'L_noir', 'C_p95', 'satHSV_moy']


def critere(m, d, p):
    return d if OBJET_DISTANCE else p


def ecrire_ini(**valeurs):
    """Remplace les cles existantes et ajoute celles qui manquent (AngleSoleil, Contraste...)."""
    for p in INI:
        if not os.path.exists(p):
            continue
        lignes = open(p, encoding='utf8').read().splitlines()
        vues = set()
        out = []
        for ln in lignes:
            cle = ln.split('=')[0].strip()
            if cle in valeurs:
                out.append('%s=%s' % (cle, valeurs[cle]))
                vues.add(cle)
            else:
                out.append(ln)
        for cle, v in valeurs.items():
            if cle not in vues:
                out.append('%s=%s' % (cle, v))
        open(p, 'w', encoding='utf8').write('\n'.join(out) + '\n')


def ps(cmd):
    return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', cmd],
                          capture_output=True, text=True)


def mesurer(dossier, n_ref):
    decs, nuages = [], []
    for f in sorted(os.listdir(dossier)):
        im = domaine.charger(os.path.join(dossier, f))
        if im is None or not domaine.est_valide(im):
            continue
        decs.append(domaine.decrire(im))
        nuages.append(domaine.pixels_lab(im))
    if not decs:
        return None
    return domaine.moyenne(decs), domaine.wasserstein_tranche(np.vstack(nuages), n_ref), len(decs)


def main():
    vues = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    _, n_ref, f_ref = domaine.corpus(REF, limite=120, graine=1, hud=True)
    m_ref = domaine.moyenne([domaine.decrire(domaine.charger(f), domaine.masque_hud(domaine.charger(f)))
                             for f in f_ref[:35]])
    courant = {k: GRILLE[k][0] for k in sorted(GRILLE)}
    memoire = {}

    def evaluer(regl):
        cle = tuple(sorted(regl.items()))
        if cle in memoire:
            return memoire[cle]
        nom = '_'.join('%s%s' % (k.lower(), str(v).replace('.', '')) for k, v in regl.items())
        dossier = os.path.join(SORTIE, nom)
        os.makedirs(dossier, exist_ok=True)
        ecrire_ini(**regl)
        ps(PS_LANCER)
        time.sleep(55)
        ps("powershell -NoProfile -ExecutionPolicy Bypass -File '%s' -Images %d -PasMs 3000 -Dossier '%s'"
           % (PS_SERIE, vues, dossier))
        ps('Get-Process Casa -ErrorAction SilentlyContinue | Stop-Process -Force')
        time.sleep(4)
        r = mesurer(dossier, n_ref)
        if not r:
            memoire[cle] = None
            return None
        m, d, n = r
        penite = sum(abs(m[c] - m_ref[c]) / max(abs(m_ref[c]), 1.0) for c in CIBLES) / len(CIBLES)
        print('%-56s dist %.3f penite %.3f | L_ecart %.1f (%.1f) grad_p90 %.0f (%.0f) '
              'blanc %.1f (%.1f) noir %.1f (%.1f) C_p95 %.1f (%.1f)'
              % (nom, d, penite, m['L_ecart'], m_ref['L_ecart'], m['gradient_p90'],
                 m_ref['gradient_p90'], m['L_blanc'], m_ref['L_blanc'], m['L_noir'],
                 m_ref['L_noir'], m['C_p95'], m_ref['C_p95']), flush=True)
        memoire[cle] = (d, penite, m)
        return memoire[cle]

    # descente de coordonnees : une cle a la fois, on garde ce qui mesure le mieux
    for cle, valeurs in GRILLE.items():
        meilleur = evaluer(courant)
        for v in valeurs[1:]:
            essai = dict(courant)
            essai[cle] = v
            r = evaluer(essai)
            if r and meilleur and critere(r[2], r[0], r[1]) < critere(meilleur[2], *meilleur[:2]):
                courant, meilleur = essai, r
    r = evaluer(courant)
    print('\nreglages retenus :', courant)
    print('  distance %.3f, penite %.3f' % (r[0], r[1]))
    ecrire_ini(**courant)
    json.dump({'reglages': courant, 'distance': r[0], 'penite': r[1],
               'moyennes': {k: r[2][k] for k in domaine.CLES_SCALAIRES},
               'reference': {k: m_ref[k] for k in domaine.CLES_SCALAIRES}},
              open(os.path.join(SORTIE, 'meilleur.json'), 'w', encoding='utf8'),
              indent=1, ensure_ascii=False)
    return 0


CLES = domaine.CLES_SCALAIRES
if __name__ == '__main__':
    sys.exit(main())
