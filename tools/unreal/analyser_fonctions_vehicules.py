"""Analyse hors editeur des MaterialFunction de vehicupes qui font echouer la cuisson.

Le cook rapporte, pour la hierarchie M_Veh_CarPaint / M_Veh_Opaque / M_Veh_FullTexture :
  * (Function VehicleImperfection) Missing Material Function
  * (Function VehicleEmissive) Missing Material Function
  * (Function DynamicVehicleDamage|SafeNormalize) (Node If) If input A must be a primitive type
On liste donc les paquets cites par ces assets (table des noms, brute) et on verifie lesquels
existent reellement sur le disque, projet + moteur. Un appei vers une fonction absente explique
le « Missing Material Function » ; le reste est une erreur de graphe.

Usage : python analyser_fonctions_vehicules.py
"""
import os
import re
import sys

PROJET = r'C:\dev\Casa\Content'
MOTEUR = r'C:\Program Files\Epic Games\UE_5.8\Engine\Content'
CIBLES = [
    os.path.join(PROJET, 'Vehicle', 'Material', 'MaterialFunction', n + '.uasset')
    for n in ('VehicleImperfection', 'VehicleEmissive', 'DynamicVehicleDamage')
] + [
    os.path.join(PROJET, 'Vehicle', 'Material', n + '.uasset')
    for n in ('M_Veh_CarPaint', 'M_Veh_Opaque', 'M_Veh_FullTexture', 'M_Veh_Glass')
]


def paquets_disponibles(racine, tete):
    out = set()
    for dossier, _, fichiers in os.walk(racine):
        for f in fichiers:
            if not f.endswith(('.uasset', '.umap')):
                continue
            relatif = os.path.relpath(os.path.join(dossier, f), racine)
            nom = os.path.splitext(relatif)[0].replace('\\', '/')
            out.add('%s/%s' % (tete, nom))
    return out


def noms_bruts(chemin):
    """Chasse les chaines ASCII et UTF-16 de la table des noms d'un paquet."""
    d = open(chemin, 'rb').read()
    trouves = set()
    for m in re.finditer(rb'(/(?:Game|Engine|Plugin|Script)/[ -~]{2,140}?)[\x00]', d):
        trouves.add(m.group(1).decode('latin1'))
    for m in re.finditer(rb'((?:[\x20-\x7e]\x00){3,})', d):
        s = m.group(1).decode('utf-16-le')
        if s.startswith(('/Game/', '/Engine/', '/Plugin/')):
            trouves.add(s)
    return trouves


def main():
    dispos = paquets_disponibles(PROJET, '/Game') | paquets_disponibles(MOTEUR, '/Engine')
    print('%d paquets presents sur le disque' % len(dispos))
    for c in CIBLES:
        if not os.path.exists(c):
            print('ABSENT :', c)
            continue
        refs = noms_bruts(c)
        manquants = []
        for r in sorted(refs):
            tete = r.split('/')
            if len(tete) < 3 or r in ('/Game', '/Engine', '/Script'):
                continue
            if r.startswith('/Script/'):
                continue
            chemin = r.split('.')[0]
            if chemin not in dispos and r not in dispos:
                manquants.append(r)
        fonctions = [r for r in sorted(refs)
                     if 'MaterialFunction' in r or 'Function' in r]
        print('== %s : %d refs, %d absentes' % (os.path.basename(c), len(refs), len(manquants)))
        for m in manquants[:20]:
            print('    ABSENT', m)
        for m in fonctions[:12]:
            print('    fonction', m)
    return 0


if __name__ == '__main__':
    sys.exit(main())
