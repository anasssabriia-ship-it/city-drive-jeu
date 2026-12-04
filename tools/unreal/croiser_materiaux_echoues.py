"""Quels sont les meshes qui reference les 43 materiaux de vehicules qui echouent au cook,
et est-ce que CES meshes-la sont utilises par le trafic de Casa ?

Sans cette etape, on risque de reparer 43 assets que personne ne voit, ou a l'inverse de
laisser passer une voiture grise quelque part. On croise donc :
  liste des echecs (inventaire_materiaux_vehicules.txt)
  x refs dans les .uasset des meshes (Content/Vehicle + Content/Casa/Trafic)
  x meshes effectivement cites par CasaCirculation (liste du trafic).

Usage : python croiser_materiaux_echoues.py
"""
import os
import re
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
INVENTAIRE = os.path.join(ICI, 'inventaire_materiaux_vehicules.txt')
RACINES_MESH = [r'C:\dev\Casa\Content\Vehicle', r'C:\dev\Casa\Content\Casa\Trafic']
SOURCE_TRAFIC = r'C:\dev\Casa\Source\Casa\CasaCirculation.cpp'


def paquet(chemin_uasset):
    """/Game/Vehicle/…/MI_vehCar_vehicle02_15 à partir du chemin disque (sans extension)."""
    relatif = os.path.relpath(chemin_uasset, r'C:\dev\Casa\Content').replace('\\', '/')
    sans_ext = os.path.splitext(relatif)[0]
    return '/Game/' + sans_ext


def main():
    if not os.path.exists(INVENTAIRE):
        print('lancez d abord inventorier_materiaux_vehicules.py')
        return 1
    echecs = {}
    for ln in open(INVENTAIRE, encoding='utf8'):
        chemin, genre, base = ln.rstrip('\n').split('\t')
        # on retient le CHEMIN COMPLET : les noms courts prets portent a croiser de faux positifs
        echecs[paquet(chemin)] = base

    texte = open(SOURCE_TRAFIC, encoding='utf-8', errors='replace').read()
    utilises = set(re.findall(r'cs:(veh\w+)', texte))
    print('vehicules employs par le trafic :', ', '.join(sorted(utilises)) or '(aucun motif cs:)')

    trouves = {}
    for racine in RACINES_MESH:
        for dossier, _, fichiers in os.walk(racine):
            for f in fichiers:
                if not f.endswith('.uasset'):
                    continue
                nom_mesh = os.path.splitext(f)[0]
                if utilises and not any(u in nom_mesh for u in utilises):
                    continue
                chemin = os.path.join(dossier, f)
                try:
                    donn = open(chemin, 'rb').read()
                except OSError:
                    continue
                cites = []
                for p in echecs:
                    # les tables de noms stockent le chemin du paquet puis le nom de l'objet
                    cible = p.encode('latin1', 'replace')
                    if cible in donn:
                        cites.append(p)
                if cites:
                    trouves.setdefault(nom_mesh, set()).update(cites)

    total = set()
    for nom, cites in sorted(trouves.items()):
        print('  %-40s -> %d materiaux hors service' % (nom[:40], len(cites)))
        for c in sorted(cites)[:3]:
            print('        ', c)
        total |= cites
    print('\nbilan : %d meshes du trafic touches, %d materiaux hors service cites sur %d'
          % (len(trouves), len(total), len(echecs)))
    print('non cites par les meshes examines : %d' % len(set(echecs) - total))
    return 0


if __name__ == '__main__':
    sys.exit(main())
