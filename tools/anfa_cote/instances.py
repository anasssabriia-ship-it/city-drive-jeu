"""Rochers sur la plage devant Anfa Place, comme sur la photo de l'utilisateur (2026-11-22) : groupes de 3 à 7 rochers
(SM_Rocher_Bloc / SM_Rocher_Dalle d'El Hank) tous les ~35 m le long de la nouvelle ligne d'eau (plage.json « eau »),
de 6 m côté sable à 10 m dans l'eau, enfoncés ; sorte tree_rochers_anfa. Rejouable (fin de murs_hauts.py).
    python tools/anfa_cote/instances.py"""
from pathlib import Path
import json, sys, math
import numpy as np
from shapely.geometry import LineString
ICI = Path(__file__).resolve().parent
sys.path.insert(0, r'C:\dev\game\tools\villas_reference'); from haies_taillees import lire
sys.path.insert(0, r'C:\dev\game\tools\complexe_balneaire_2'); from instances import ecrire
import importlib.util as _iu
_s = _iu.spec_from_file_location('elhank_inst', 'C:/dev/game/tools/el_hank/instances.py'); _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m); rot = _m.rot
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); SORTE = 'tree_rochers_anfa'
def appliquer(chemin=BIN):
    d = json.loads((ICI / 'plage.json').read_text()); rng = np.random.default_rng(2211)
    E = np.array(d['eau']); R = np.array(d['rive']); L = LineString(E); poses = {'SM_Rocher_Bloc': [], 'SM_Rocher_Dalle': []}
    for s in np.arange(10, L.length - 10, 35.0):
        s += rng.uniform(-8, 8); p = np.array(L.interpolate(s).coords[0]); q = np.array(L.interpolate(s + 1).coords[0])
        t = (q - p) / (np.linalg.norm(q - p) + 1e-9); n = np.array([-t[1], t[0]])
        i = np.argmin(np.hypot(*(R - p).T))
        if (R[i] - p) @ n > 0: n = -n                                  # n vers la mer
        for _ in range(rng.integers(3, 8)):
            c = p + n * rng.uniform(-6, 10) + t * rng.uniform(-7, 7); bloc = rng.random() < 0.65
            if bloc:
                k = rng.uniform(0.8, 2.0); h = 1.17 * k
                A = rot((0, 0, 1), rng.uniform(0, 6.283)) @ rot((1, 0, 0), rng.uniform(-0.3, 0.3)) @ np.diag([k, k * rng.uniform(0.8, 1.3), k * rng.uniform(1.0, 1.8)])
            else:
                k = rng.uniform(0.5, 1.0); h = 0.39 * k * 4
                A = rot((0, 0, 1), rng.uniform(0, 6.283)) @ rot((1, 0, 0), math.radians(rng.uniform(12, 35))) @ np.diag([k, k, k * rng.uniform(1.5, 3.0)])
            r = np.zeros(12, '<f4'); r[0:3] = A[:, 0]; r[3:6] = A[:, 1]; r[6:9] = A[:, 2]
            r[9:12] = (c[0] * 100, c[1] * 100, (-0.35 - rng.uniform(0.15, 0.5) * h) * 100)
            poses['SM_Rocher_Bloc' if bloc else 'SM_Rocher_Dalle'].append(r)
    tete, groupes = lire(chemin.read_bytes()); groupes = [([a, b], m) for (a, b), m in groupes if b != SORTE]
    for nom, rows in poses.items(): groupes.append(([nom, SORTE], np.array(rows, '<f4')))
    ecrire(chemin, tete, groupes); st = {k: len(v) for k, v in poses.items()}; print('rochers Anfa :', st); return st
if __name__ == '__main__': appliquer()
