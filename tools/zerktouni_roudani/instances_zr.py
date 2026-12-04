"""Zerktouni -> Roudani (2026-12-04), sur instances.bin (à lancer APRÈS tools/grand_chantier/instances_gc.py, qui repart de la
sauvegarde) : dans les jardinières du Bd Zerktouni, le jardin du tracé 12 et les îlots 4 / 5 (polygones + 0,3 m), les
plantations et le mobilier de trottoir qui n'ont plus leur place (fosses d'arbres, palmiers / arbres de rue, poubelles,
bancs, abribus, barrières) sont retirés ; lampadaires, panneaux et feux gardés.
    python tools/zerktouni_roudani/instances_zr.py"""
import sys, json
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import shape
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/villas_reference')); sys.path.insert(0, str(J / 'tools/grand_chantier'))
from haies_taillees import lire
from instances_gc import ecrire
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); ICI = J / 'tools/zerktouni_roudani'
RETIRER = ('tree_pit', 'tree_0', 'tree_1', 'bin', 'bench', 'busstop', 'barrier')
tp = json.load(open(ICI / 'terre_pleins.json')); ja = json.load(open(ICI / 'jardins.json'))
Z = shapely.union_all([shape(p) for p in tp['polys']] + [shape(ja['jardin_12']['poly'])] +
                      [shapely.Polygon(v['ring']) for v in json.load(open(J / 'tools/grand_chantier/ilots_1_2_geo.json')).values()]).buffer(0.3)
tete, G = lire(BIN.read_bytes()); out = []; n = 0
for noms, m in G:
    if noms[1] in RETIRER:
        k = shapely.contains_xy(Z, m[:, 9] / 100, m[:, 10] / 100); n += int(k.sum()); m = m[~k]
    out.append((noms, m))
ecrire(BIN, tete, out); print('instances retirées des jardinières :', n)
