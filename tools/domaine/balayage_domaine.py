# balaie le domaine visuel : plusieurs heures de la journee x plusieurs positions dans la ville.
# Chaque etat : ecrit lumiere.ini, lance le jeu, marche quelques secondes, capture par PrintWindow.
import json
import os
import subprocess
import sys
import time

PS = r'C:\dev\game\tools\unreal\capture_serie.ps1'
LANCER = r'& "C:\dev\game\tools\unreal\lancer_jeu.ps1"'
ARRET = "Get-Process Casa -ErrorAction SilentlyContinue | Stop-Process -Force"
INI = [r'C:\dev\Casa\Donnees\lumiere.ini',
       r'C:\dev\Casa-builds\Windows\Casa\Donnees\lumiere.ini']
SORTIE = r'C:\dev\game\resultats_opencode\domaine_actuel'

HEURES = [float(x) for x in (sys.argv[1].split(',') if len(sys.argv) > 1 else
                             ['9.0', '11.5', '14.0', '16.5', '19.0', '21.5'])]
VUES = int(sys.argv[2]) if len(sys.argv) > 2 else 4
ATTENTE_JEU = int(sys.argv[3]) if len(sys.argv) > 3 else 70


def ecrire_ini(**valeurs):
    """Remplace les cles existantes et ajoute celles qui manquent."""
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
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', cmd],
                   check=False)


os.makedirs(SORTIE, exist_ok=True)
for h in HEURES:
    ecrire_ini(Heure=h)
    ps(LANCER)
    time.sleep(ATTENTE_JEU)
    nom = 'heure_%04d' % int(h * 10)
    ps("powershell -NoProfile -ExecutionPolicy Bypass -File '%s' -Images %d -PasMs 3200 -Dossier '%s\\%s'"
       % (PS, VUES, SORTIE, nom))
    ps(ARRET)
    time.sleep(6)
    print('fait', nom, flush=True)

ecrire_ini(Heure=16.5)
print('balayage termine :', SORTIE)
