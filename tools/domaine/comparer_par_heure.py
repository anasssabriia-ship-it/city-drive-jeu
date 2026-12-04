"""Comparaison honnete par conditions d'eclairage : pour chaque capture du jeu, on ne la
juge pas contre la moyenne de toutes les frames de reference (qui melent midi, crepuscule,
interieur, plage) mais contre les frames de reference d'eclairage comparable.

Deux corpus peuvent etre compares (avant / apres une correction). L'appariement entre les deux
se fait PAR DOSSIER D'HEURE et PAR LUMINANCE, jamais par index : une image rejetee par le tri de
validite decalait toutes les suivantes, et la comparaison annoncait alors des ecarts qui
n'existaient pas (l'ancienne version affichait L* +7,97 sur la premiere capture simplement parce
qu'elle comparait 11 h 30 a une prise de 16 h 30).

Usage : python comparer_par_heure.py [corpus_avant] [corpus_apres]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import domaine

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
CLES = ['L_moy', 'L_ecart', 'L_noir', 'L_blanc', 'C_moy', 'C_p95', 'satHSV_moy',
        'a_moy', 'b_moy', 'gradient_p90']


def charger_stats(dossier):
    """[ (fichier, description, L* moyen, dossier d'heure) ] pour un dossier de captures."""
    out = []
    for rac, _, fs in os.walk(dossier):
        for f in sorted(fs):
            if not f.endswith(('.png', '.jpg')):
                continue
            p = os.path.join(rac, f)
            im = domaine.charger(p)
            if im is None or not domaine.est_valide(im):
                continue
            d = domaine.decrire(im)
            out.append((p, d, d['L_moy'], os.path.basename(rac)))
    return out


def apparier(source, cible):
    """Pour chaque capture 'apres', la capture 'avant' la plus proche, dans la meme heure.

    La contrainte d'heure est essentielle : deux prises de 11 h 30 et de 16 h 30 n'ont pas le
    meme eclairage, et les comparer revient a mesurer la course du soleil. Si une heure manque
    d'un cote, on se rabat sur la luminance seule et on le signale.
    """
    par_heure = {}
    for s in source:
        par_heure.setdefault(s[3], []).append(s)
    paires, sans_heure = [], 0
    for c in cible:
        candidats = par_heure.get(c[3])
        if not candidats:
            candidats = source
            sans_heure += 1
        paires.append((min(candidats, key=lambda s: abs(s[2] - c[2])), c))
    return paires, sans_heure


def main():
    avant = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        RACINE, 'resultats_opencode', 'domaine_nu')
    apres = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        RACINE, 'resultats_opencode', 'domaine_nu_avec_lut')
    _, _, f_ref = domaine.corpus(REF, limite=170, graine=1, hud=True)
    stats_ref, lum_ref = [], []
    for f in f_ref:
        im = domaine.charger(f)
        if im is None or not domaine.est_valide(im):
            continue
        m = domaine.masque_hud(im)
        d = domaine.decrire(im, m)
        stats_ref.append(d)
        lum_ref.append(float(d['L_moy']))
    source, cible = charger_stats(avant), charger_stats(apres)
    if not source or not cible:
        print('corpus vide :', avant, 'ou', apres)
        return 1
    paires, sans_heure = apparier(source, cible)
    k = max(3, min(24, len(stats_ref) // 8))
    print('%d captures avant, %d captures apres, %d frames de reference '
          '(appariement : %d plus proches par luminance%s)'
          % (len(source), len(cible), len(stats_ref), k,
             ', %d sans heure commune' % sans_heure if sans_heure else ''))

    lignes = []
    for s, c in paires:
        ordre = np.argsort([abs(x - s[2]) for x in lum_ref])[:k]
        but = {cle: float(np.mean([stats_ref[j][cle] for j in ordre])) for cle in CLES}
        lignes.append({'avant': s[1], 'but': but, 'apres': c[1], 'nom': c[3] + '/' +
                       os.path.basename(c[0])})

    print('\n%-14s %9s %9s %9s %9s' % ('mesure', 'avant', 'but apparie', 'apres', 'reste'))
    for cle in CLES:
        av = float(np.mean([x['avant'][cle] for x in lignes]))
        but = float(np.mean([x['but'][cle] for x in lignes]))
        ap = float(np.mean([x['apres'][cle] for x in lignes]))
        reste = ap - but
        marque = ' OK' if abs(reste) < max(1.0, 0.15 * abs(but)) else ''
        print('%-14s %9.2f %9.2f %9.2f %+9.2f%s' % (cle, av, but, ap, reste, marque))

    print('\npar heure (L* et C_p95) :')
    print('%-12s %4s %8s %8s %8s | %8s %8s %8s'
          % ('heure', 'n', 'L avant', 'L but', 'L apres', 'C95 avant', 'C95 but', 'C95 apres'))
    heures = sorted(set(x['nom'].split('/')[0] for x in lignes))
    for h in heures:
        sel = [x for x in lignes if x['nom'].startswith(h + '/')]
        m = lambda cle, src: float(np.mean([x[src][cle] for x in sel]))
        print('%-12s %4d %8.1f %8.1f %8.1f | %8.1f %8.1f %8.1f'
              % (h, len(sel), m('L_moy', 'avant'), m('L_moy', 'but'), m('L_moy', 'apres'),
                 m('C_p95', 'avant'), m('C_p95', 'but'), m('C_p95', 'apres')))

    # Ecart type des restes : sans lui, une moyenne juste peut cacher des prises tres fausses.
    print('\ndispersion des restes (ecart type) :')
    for cle in CLES:
        r = [x['apres'][cle] - x['but'][cle] for x in lignes]
        print('   %-13s %+7.2f  (type %.2f)' % (cle, float(np.mean(r)), float(np.std(r))))
    return 0


if __name__ == '__main__':
    sys.exit(main())
