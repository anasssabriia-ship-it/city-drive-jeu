"""Bilan final du domaine : mesure l'etat du paquet (avec LUT), puis regenerate rapports et
graphiques. A lancer apres corpus_sans_lut.py --avec-lut.

Usage : python bilan_domaine.py [corpus]
"""
import os
import subprocess
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
RACINE = r'C:\dev\game'


def run(args, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run([PY] + args, cwd=ICI, env=e, check=False)


def main():
    corpus = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        RACINE, 'resultats_opencode', 'domaine_nu_avec_lut')
    env = {'DOMAINE_NOTRE': corpus}
    run([os.path.join(ICI, 'comparer_domaine.py')], env)
    run([os.path.join(ICI, 'rapport_domaine.py'), '--force', '0.85', '0.7', '0.7'], env)
    run([os.path.join(ICI, 'espace_domaine.py'), '--points', '90', '--force', '0.85', '0.7', '0.7'], env)
    return 0


if __name__ == '__main__':
    sys.exit(main())
