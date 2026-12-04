"""Rochers le long du rivage d'El Hank (rivage.json), 2026-11-21 — sur C:/dev/Casa/Donnees/instances.bin, rejouable
(appelé à la fin de tools/villas_reference/murs_hauts.py) :
deux rangées côté mer (0-3 m et 3-7 m du rivage), un rocher tous les ~2,2 m par rangée ; 60 % blocs (SM_Rocher_Bloc,
3,3 m de long à l'échelle 1, échelle 0,9-2,2), 40 % dalles inclinées (SM_Rocher_Dalle, 5,6 m, échelle 0,6-1,2, penchées de
10 à 35°) ; enfoncés de 20 à 60 % de leur hauteur ; orientation au hasard. Sorte tree_rochers_elhank (vus de loin,
sans collision).    python tools/el_hank/instances.py"""
from pathlib import Path
import json, sys, math
import numpy as np
from shapely.geometry import Polygon, LineString, Point
ICI = Path(__file__).resolve().parent
sys.path.insert(0, r'C:\dev\game\tools\villas_reference'); from haies_taillees import lire
sys.path.insert(0, r'C:\dev\game\tools\complexe_balneaire_2'); from instances import ecrire
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); SORTE = 'tree_rochers_elhank'
H_BLOC, H_DALLE = 1.17, 0.39

def rot(axe, a):
    x, y, z = axe; c, s = math.cos(a), math.sin(a); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])

def appliquer(chemin=BIN):
    d = json.loads((ICI / 'rivage.json').read_text()); T = Polygon(d['terre']); rng = np.random.default_rng(1121)
    poses = {'SM_Rocher_Bloc': [], 'SM_Rocher_Dalle': []}
    for l in d['lignes']:
        L = LineString(l)
        for s in np.arange(0, L.length, 2.2):
            p = np.array(L.interpolate(s).coords[0]); q = np.array(L.interpolate(min(s + 1, L.length)).coords[0])
            t = q - p; t /= np.linalg.norm(t) + 1e-9; n = np.array([-t[1], t[0]])
            if T.contains(Point(*(p + n * 2))): n = -n                  # vers la mer
            for rang, (d0, d1) in enumerate(((0.0, 3.0), (3.0, 7.0))):
                if rang == 1 and rng.random() < 0.35: continue
                c = p + n * rng.uniform(d0, d1) + t * rng.uniform(-1, 1)
                bloc = rng.random() < 0.6
                if bloc:
                    k = rng.uniform(0.9, 2.2) * (0.8 if rang else 1.0); h = H_BLOC * k
                    R = rot((0, 0, 1), rng.uniform(0, 2 * math.pi)) @ rot((1, 0, 0), rng.uniform(-0.25, 0.25))
                    S = np.diag([k, k * rng.uniform(0.8, 1.3), k * rng.uniform(0.9, 1.6)])
                else:
                    k = rng.uniform(0.6, 1.2); h = H_DALLE * k * 4
                    R = rot((0, 0, 1), rng.uniform(0, 2 * math.pi)) @ rot((1, 0, 0), math.radians(rng.uniform(10, 35)))
                    S = np.diag([k, k, k * rng.uniform(1.5, 3.0)])
                A = R @ S                                               # colonnes = axes locaux transformés
                r = np.zeros(12, '<f4'); r[0:3] = A[:, 0]; r[3:6] = A[:, 1]; r[6:9] = A[:, 2]
                r[9:12] = (c[0] * 100, c[1] * 100, -rng.uniform(0.2, 0.6) * h * 100)
                poses['SM_Rocher_Bloc' if bloc else 'SM_Rocher_Dalle'].append(r)
    tete, groupes = lire(chemin.read_bytes())
    groupes = [([a, b], m) for (a, b), m in groupes if b != SORTE]
    for nom, rows in poses.items(): groupes.append(([nom, SORTE], np.array(rows, '<f4')))
    ecrire(chemin, tete, groupes); st = {k: len(v) for k, v in poses.items()}; print('rochers El Hank :', st); return st

if __name__ == '__main__': appliquer()
