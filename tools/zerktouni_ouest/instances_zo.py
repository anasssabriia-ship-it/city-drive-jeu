"""Zerktouni ouest (2026-12-04 soir) sur instances.bin (sauvegarde *.bak-20261204-zerktouni-ouest ; rejouable : sorte
« tree_zr_ouest » refaite) : dans les îlots des tracés (zone vidée moins trottoirs, 0,3 m), plantations et mobilier déjà posés
retirés (tree_* hors sortes de jardins, tree_pit, bin, bench, busstop, barrier) ; arbres de plantes.json (placer_zo.py :
#9, #12, #13, cimetière) posés = arbre de rue tree_0 (SM_I_19bz6yn / 1ilhfe1 / 1oxj1n).
    python tools/zerktouni_ouest/instances_zo.py"""
from pathlib import Path
import json, math, shutil, sys
import numpy as np, shapely
from shapely.geometry import shape
J = Path('C:/dev/game'); ICI = J / 'tools/zerktouni_ouest'
sys.path.insert(0, str(J / 'tools/villas_reference')); from haies_taillees import lire
sys.path.insert(0, str(J / 'tools/complexe_balneaire_2')); from instances import ecrire
sys.path.insert(0, str(J / 'tools/zerktouni_roudani/jardiniere_v2')); from instances_v2 import ligne
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); SORTE = 'tree_zr_ouest'; GARDER = ('tree_zr_jardiniere', SORTE)
sv = BIN.with_name(BIN.name + '.bak-20261204-zerktouni-ouest')
if not sv.exists(): shutil.copy2(BIN, sv)
V = shape(json.load(open(J / 'comparaisons/zerktouni_ouest_20261204/zerktouni_ouest.json'))['vider']).buffer(0)
IL = shapely.union_all([shape(g) for g in json.load(open(J / 'comparaisons/zerktouni_ouest_20261204/ilots.json'))])
Z = V.intersection(IL).buffer(-0.3); shapely.prepare(Z)
tete, G = lire(BIN.read_bytes()); out = []; n = 0
for (a, b), m in G:
    if b == SORTE: continue
    if len(m) and b not in GARDER and (b.startswith('tree') or b in ('bin', 'bench', 'busstop', 'barrier')):
        k = shapely.contains_xy(Z, m[:, 9] / 100, m[:, 10] / 100); n += int(k.sum()); m = m[~k]
    out.append(([a, b], m))
PL = json.load(open(ICI / 'plantes.json')); rows = [ligne(x, y, z, yaw, sx * 0.0095, sy * 0.0095, sz * 0.0095) for x, y, z, yaw, sx, sy, sz in PL['arbre']]
for nom in ('SM_I_19bz6yn', 'SM_I_1ilhfe1', 'SM_I_1oxj1n'): out.append(([nom, SORTE], np.array(rows, '<f4')))
ecrire(BIN, tete, out); print('Zerktouni ouest : retirés', n, '; arbres posés', len(rows))
