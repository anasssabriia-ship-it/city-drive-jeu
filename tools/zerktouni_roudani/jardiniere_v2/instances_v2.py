"""Jardinière v2 (2026-12-04) : plantes de plantes.json (plan.py) posées en instances dans C:/dev/Casa/Donnees/instances.bin,
sorte « tree_zr_jardiniere » (rejouable : la sorte est refaite à chaque passage ; sauvegarde *.bak-20261204-jardiniere-v2).
Dans #2 / #3, plantations et mobilier déjà posés (tree_* sauf la sorte, tree_pit, bin, bench) retirés.
  haie / boule -> SM_ClotureJardin_HaieBombee ; ficus -> SM_I_kzn2d9 ; arbre -> tree_0 (SM_I_19bz6yn, SM_I_1ilhfe1, SM_I_1oxj1n)
Échelles de plantes.json = facteurs sur le maillage natif ; tree_0 : facteur x 0,0095 (échelle des arbres de rue du jeu).
    python tools/zerktouni_roudani/jardiniere_v2/instances_v2.py"""
from pathlib import Path
import json, math, shutil, sys
import numpy as np, shapely
from shapely.geometry import Polygon
ICI = Path(__file__).parent
sys.path.insert(0, r'C:\dev\game\tools\villas_reference'); from haies_taillees import lire
sys.path.insert(0, r'C:\dev\game\tools\complexe_balneaire_2'); from instances import ecrire
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); SORTE = 'tree_zr_jardiniere'
MAILLAGES = dict(haie=['SM_ClotureJardin_HaieBombee'], boule=['SM_ClotureJardin_HaieBombee'], tete=['SM_ClotureJardin_HaieBombee'], ficus=['SM_I_kzn2d9'],
                 arbre=['SM_I_19bz6yn', 'SM_I_1ilhfe1', 'SM_I_1oxj1n'])
ECH = dict(haie=1.0, boule=1.0, tete=1.0, ficus=1.0, arbre=0.0095)

def ligne(x, y, z, yaw, sx, sy, sz):
    t = math.radians(yaw); c, s = math.cos(t), math.sin(t)
    r = np.zeros(12, '<f4'); r[0], r[1] = sx * c, sx * s; r[3], r[4] = -sy * s, sy * c; r[8] = sz
    r[9:12] = (x * 100, y * 100, z * 100); return r

if __name__ == '__main__':
    sv = BIN.with_name(BIN.name + '.bak-20261204-jardiniere-v2')
    if not sv.exists(): shutil.copy2(BIN, sv)
    PL = json.load(open(ICI / 'plantes.json')); ANN = json.load(open(ICI / 'annotations.json', encoding='utf-8'))['annotations']
    Z = shapely.union_all([Polygon(a['points']).buffer(0) for a in ANN if a['num'] in (2, 3)]).buffer(0.3); shapely.prepare(Z)
    tete, G = lire(BIN.read_bytes()); out = []; retires = 0
    for (a, b), m in G:
        if b == SORTE: continue
        if len(m) and (b.startswith('tree') or b in ('tree_pit', 'bin', 'bench')):
            k = shapely.contains_xy(Z, m[:, 9] / 100, m[:, 10] / 100); retires += int(k.sum()); m = m[~k]
        out.append(([a, b], m))
    nouveaux = {}
    for k, rows in PL.items():
        for x, y, z, yaw, sx, sy, sz in rows:
            e = ECH[k]; r = ligne(x, y, z, yaw, sx * e, sy * e, sz * e)
            for nom in MAILLAGES[k]: nouveaux.setdefault(nom, []).append(r)
    for nom, rows in nouveaux.items(): out.append(([nom, SORTE], np.array(rows, '<f4')))
    ecrire(BIN, tete, out)
    print('jardinière v2 :', {k: len(v) for k, v in PL.items()}, 'retirés dans #2 / #3 :', retires)
