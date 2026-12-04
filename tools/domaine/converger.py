"""Boucle de convergence complete vers le domaine de reference :

  1. captures du rendu SANS LUT (Lut=False, puis remise a True)  -> resultats_opencode/domaine_nu
  2. ajustement de la transformation sur ce domaine nu           -> assets/lumiere/T_Casa_Lut_ajustee.png
  3. installation dans T_Casa_Lut (Lut=True)                     -> projet + ini
  4. reconstruction du paquet                                    -> C:\dev\Casa-builds
  5. verification : captures avec LUT, distance de domaine, rapports

a lancer tant que la distance baisse encore d'au moins quelques pour cent.
"""
import os
import subprocess
import sys

RACINE = r'C:\dev\game'
ICI = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
EDITEUR = r'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
PROJET = r'C:\dev\Casa\Casa.uproject'
NU = os.path.join(RACINE, 'resultats_opencode', 'domaine_nu')
# par defaut : les forces du module (0.60 / 0.70 / 0.75 + teinte 0.70), celles que le rapport
# a retenues. Forcer FORCES=... dans l'environnement pour une experience.
FORCES = os.environ.get('FORCES', '').split()


def run(cmd, shell=False):
    print('$', cmd if isinstance(cmd, str) else ' '.join(cmd), flush=True)
    # errors='replace' : les sous-processus PowerShell renvoient de l'ANSI (accents), ce qui
    # faisait planter les threads de lecture stdout en UTF-8 strict.
    return subprocess.run(cmd, shell=shell, check=False, encoding='utf-8', errors='replace')


def editeur(script):
    run([EDITEUR, PROJET, '-ExecCmds=py ' + script.replace('\\', '/'),
         '-nosplash', '-nop4', '-unattended',
         '-abslog=C:\\dev\\game\\tools\\unreal\\convergence.log'])
    log = open(r'C:\dev\game\tools\unreal\convergence.log', encoding='utf8', errors='replace').read()
    for ligne in log.splitlines():
        if 'LogPython' in ligne and ('[' in ligne):
            print('   ', ligne.split('LogPython: ')[-1][:150])


def main():
    etape = sys.argv[1] if len(sys.argv) > 1 else 'tout'

    if etape in ('tout', 'nu'):
        run([PY, os.path.join(ICI, 'corpus_sans_lut.py'), '4', '11.5,14.0,16.5'])

    if etape in ('tout', 'cuite'):
        env = dict(os.environ, DOMAINE_NOTRE=NU)
        subprocess.run([PY, os.path.join(ICI, 'cuire_lut_materiau.py')] + FORCES,
                       env=env, check=False)

    if etape in ('tout', 'installe'):
        editeur(r'C:\dev\game\tools\unreal\installer_et_diag.py')

    if etape in ('tout', 'build'):
        run('powershell -NoProfile -ExecutionPolicy Bypass -File '
            '"C:\\dev\\game\\tools\\unreal\\construire_windows.ps1" '
            '-Sortie "C:\\dev\\Casa-builds" -Projet "C:\\dev\\Casa\\Casa.uproject"', shell=True)

    if etape in ('tout', 'verif'):
        env = dict(os.environ)
        env.pop('DOMAINE_NOTRE', None)
        env['DOMAINE_NOTRE'] = os.path.join(RACINE, 'resultats_opencode', 'domaine_nu_avec_lut')
        run([PY, os.path.join(ICI, 'corpus_sans_lut.py'), '--avec-lut', '4', '11.5,14.0,16.5'])
        for script in ('comparer_domaine.py', 'comparer_par_heure.py'):
            subprocess.run([PY, os.path.join(ICI, script)], env=env, check=False)
        subprocess.run([PY, os.path.join(ICI, 'rapport_domaine.py'), '--force'] + FORCES,
                       env=env, check=False)
        # espace_domaine compare maintenant les deux corpus REELS : aucun transfert simule,
        # donc aucun --force a transmettre (les forces ne servent qu'au rapport Lab).
        subprocess.run([PY, os.path.join(ICI, 'espace_domaine.py')],
                       env=env, check=False)
        subprocess.run([PY, os.path.join(ICI, 'multispectre.py')], env=env, check=False)
    return 0


if __name__ == '__main__':
    sys.exit(main())
