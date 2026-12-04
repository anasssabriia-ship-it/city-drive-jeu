"""Analyse hors editeur des MaterialFunctions de vehicupes : le cook echoue sur
« Missing Material Function » et sur (Function DynamicVehicleDamage|SafeNormalize)
« If input A must be a primitive type ». On lit les tables de noms des .uasset pour
trouver les referencing casses (paquets absents du disque) sans demarrer Unreal.

Usage : python analyser_functions_vehicules.py
"""
import os
import re
import sys

RACINES = [r'C:\dev\Casa\Content', r'C:\Program Files\Epic Games\UE_5.8\Engine\Content']
CIBLES = [r'C:\dev\Casa\Content\Vehicle\Material\MaterialFunction\VehicleImperfection.uasset',
          r'C:\dev\Casa\Content\Vehicle\Material\MaterialFunction\VehicleEmissive.uasset',
          r'C:\dev\Casa\Content\Vehicle\Material\MaterialFunction\DynamicVehicleDamage.uasset',
          r'C:\dev\Casa\Content\Vehicle\Material\M_Veh_CarPaint.uasset',
          r'C:\dev\Casa\Content\Vehicle\Material\M_Veh_Opaque.uasset',
          r'C:\dev\Casa\Content\Vehicle\Material\M_Veh_FullTexture.uasset']


import json


def paquets_disponibles():
    """Ensemble des noms de paquets /Game/... reelslement presents sur le disque."""
    disponibles = set()
    for racine in RACINES[:1]:
        base = os.path.join(racine)
        for dossier, _, fichiers in os.walk(base):
            for f in fichiers:
                if not f.endswith(('.uasset', '.umap')):
                    continue
                plein = os.path.join(dossier, f)
                relatif = os.path.relpath(plein, base).replace('\\', '/')
                nom = os.path.splitext(relatif)[0]
                # /Game/Chemins/Machin : le paquet est /Game/<chemin>/<nom>.<nom>
                disponibles.add('/Game/' + nom)
                disponibles.add('/Game/' + nom.split('/')[-1])
    return disponibles


def references(chemin):
    """Chasse les noms de paquets /Game et /Engine cites dans la table de noms du paquet."""
    d = open(chemin, 'rb').read()
    noms = set()
    for m in re.finditer(rb'/Game/[ -~]{3,140}?[\x00]', d):
        noms.add(m.group()[:-1].decode('latin1'))
    for m in re.finditer(rb'/Engine/[ -~]{3,140}?[\x00]', d):
        noms.add(m.group()[:-1].decode('latin1'))
    for m in re.finditer(rb'/Plugin/[ -~]{3,140}?[\x00]', d):
        noms.add(m.group()[:-1].decode('latin1'))
    return noms


def main():
    dispos = paquets_disponibles()
    print('%d paquets /Game disponibles' % len(dispos))
    for c in CIBLES:
        if not os.path.exists(c):
            print('MANQUE (fichier):', c)
            continue
        refs = references(c)
        cassees = []
        for r in sorted(refs):
            if r in ('/Game', '/Engine'):
                continue
            # on ne garde ce qui ressemble a un paquet (au moins un / apres la tete)
            tete = r.split('/')
            if len(tete) < 3:
                continue
            chem = r.split('.')[0]
            if r.startswith('/Game/'):
                if chem not in dispos and r not in dispos:
                    cassees.append(r)
            elif r.startswith('/Engine/'):
                if not os.path.exists(os.path.join(RACINES[1], chem.replace('/Engine/', '')) + '.uasset'):
                    cassees.append(r)
        print('== %s : %d references, %d suspectes' % (os.path.basename(c), len(refs), len(cassees)))
        for r in cassees[:18]:
            print('    ?', r)
    return 0


if __name__ == '__main__':
    sys.exit(main())
