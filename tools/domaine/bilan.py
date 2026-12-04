"""Bilan complet du domaine : mesure, controle latent, graphiques et mise a jour du comparatif.
Chaine les outils dans le bon ordre et resume les chiffres a retenir.

Usage : python bilan.py [--lut]   (--lut recuit aussi la LUT du materiau avant tout)
"""
import os
import subprocess
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def lancer(script, *args):
    print('\n$ ' + ' '.join([script] + list(args)), flush=True)
    r = subprocess.run([PY, os.path.join(ICI, script)] + list(args),
                       capture_output=True, text=True, check=False)
    sortie = (r.stdout or '') + (('\n' + r.stderr) if r.returncode else '')
    print(sortie[-5000:])
    return r.returncode


def main():
    if '--lut' in sys.argv:
        lancer('cuire_lut_materiau.py', '0.8', '0.7', '0.6')
    lancer('comparer_domaine.py')
    lancer('espace_domaine.py', '--points', '90')
    lancer('meilleure_heure.py')
    lancer('rapport_domaine.py', '--force', '0.8', '0.7', '0.6')
    return 0


if __name__ == '__main__':
    sys.exit(main())
