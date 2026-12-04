"""Boucle de verification complete : nouvelle campagne de captures dans le jeu pakage,
puis mesure de la distance de domaine et comparaison avec la mesure precedente.

Usage : python verifier_domaine.py [heures] [vues_par_heure]
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))

RACINE = r'C:\dev\game'
PY = sys.executable
ETAT = os.path.join(RACINE, 'resultats_opencode', 'domaine_ajustement.json')
CLES = ['L_moy', 'L_ecart', 'L_noir', 'L_blanc', 'C_moy', 'C_p95', 'satHSV_moy',
        'a_moy', 'b_moy', 'a_ecart', 'b_ecart', 'gradient_p90']


def lire_etat():
    if not os.path.exists(ETAT):
        return None
    return json.load(open(ETAT, encoding='utf8'))


def main():
    heures = sys.argv[1] if len(sys.argv) > 1 else '9.0,11.5,14.0,16.5'
    vues = sys.argv[2] if len(sys.argv) > 2 else '4'
    avant = lire_etat()
    print('=== 1. nouvelle campagne de captures (%s, %s vues/heure) ===' % (heures, vues))
    subprocess.run([PY, os.path.join(os.path.dirname(__file__), 'balayage_domaine.py'),
                    heures, vues, '70'], check=False)
    print('\n=== 2. mesure ===')
    r = subprocess.run([PY, os.path.join(os.path.dirname(__file__), 'comparer_domaine.py')],
                       capture_output=True, text=True, check=False)
    print(r.stdout[-4000:] or r.stderr[-2000:])
    apres = lire_etat()
    if avant and apres:
        print('\n=== comparaison avec la mesure precedente ===')
        print('%-14s %10s %10s %10s' % ('mesure', 'avant', 'apres', 'reference'))
        for c in CLES:
            print('%-14s %10.2f %10.2f %10.2f' % (c, avant['actuel'][c], apres['actuel'][c],
                                                   apres['reference'][c]))
        print('%-14s %10.3f %10.3f' % ('distance', avant['distance_actuelle'],
                                       apres['distance_actuelle']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
