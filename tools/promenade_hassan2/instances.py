"""Instances de la promenade Hassan II (2026-11-21), sur C:/dev/Casa/Donnees/instances.bin — rejouable, appelé à la fin de
tools/villas_reference/murs_hauts.py :
  - « tout au long de la route il n'y a que des palmiers » : les ficus (tree_0) à moins de 40 m du bord de la promenade
    côté boulevard deviennent le palmier de leurs voisins (tree_1, 4 pièces), même place, taille du palmier de référence ±10 % ;
  - bordure de la promenade (kit_bordure_promenade) posée au nouveau niveau du dallage (promenade.json surface_y - 0,14) ;
  - garde-corps de la photo (garde_corps.py, SM_GardeCorps_Corniche, modules de ~2 m, sorte kit_garde_corps_corniche) le
    long de la ligne de assets/railings.json qui borde la promenade ; l'ancien (sorte garde_corps) retiré sur ce tronçon.
    python tools/promenade_hassan2/instances.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import LineString
ICI = Path(__file__).resolve().parent
sys.path.insert(0, r'C:\dev\game\tools\villas_reference'); from haies_taillees import lire
sys.path.insert(0, r'C:\dev\game\tools\complexe_balneaire_2'); from instances import ecrire
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); PROM = Path(r'C:\dev\game\tools\promenade.json')

def appliquer(chemin=BIN):
    d = json.loads(PROM.read_text()); bande = LineString(d['paving_road_edge']).buffer(40); shapely.prepare(bande)
    tete, groupes = lire(chemin.read_bytes()); st = {}
    # palmier de référence : les 4 pièces tree_1 d'un même palmier
    t1 = [(a, m) for (a, b), m in groupes if b == 'tree_1' and len(m)]
    ref = t1[0][1][0, 9:12]; pieces = []
    for a, m in t1:
        i = np.argmin(np.linalg.norm(m[:, 9:12] - ref, axis=1))
        if np.linalg.norm(m[i, 9:12] - ref) < 1: pieces.append((a, m[i].copy()))
    nouveaux, ajout = [], {}
    for (a, b), m in groupes:
        if b == 'tree_0' and len(m):
            ici = shapely.contains_xy(bande, m[:, 9] / 100, m[:, 10] / 100)
            if a == 'SM_I_19bz6yn':                                     # une pièce par ficus : elle donne la position
                rng = np.random.default_rng(2111)
                for r in m[ici]:
                    f = rng.uniform(0.9, 1.1); yaw = rng.uniform(0, 2 * np.pi); c, s_ = np.cos(yaw), np.sin(yaw)
                    Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
                    for a2, p in pieces:
                        q = p.copy(); q[:9] = (Rz @ p[:9].reshape(3, 3).T).T.ravel() * f
                        q[9:12] = r[9:12] + Rz @ (p[9:12] - ref) * f; ajout.setdefault(a2, []).append(q)
                st['ficus -> palmiers'] = int(ici.sum())
            m = m[~ici]
        elif b == 'kit_bordure_promenade' and len(m):
            m = m.copy(); m[:, 11] = d.get('surface_y', 0.3) * 100 - 14; st['bordure (z cm)'] = float(m[0, 11])
        nouveaux.append(([a, b], m))
    for a, rows in ajout.items(): nouveaux.append(([a, 'tree_1'], np.array(rows, '<f4')))
    # garde-corps
    nouveaux = [g for g in nouveaux if g[0][1] != 'kit_garde_corps_corniche']
    cols = np.array(d['columns']); ligne = None
    for fl in json.loads(Path('C:/dev/game/assets/railings.json').read_text())['lines']:
        q = np.array(fl, float).reshape(-1, 3) / 100
        zs = np.interp(q[:, 0], cols[:, 0], cols[:, 1]); ok = (np.abs(q[:, 2] - zs) < 8) & (q[:, 0] > cols[0, 0] - 2) & (q[:, 0] < cols[-1, 0] + 2)
        if ok.mean() > 0.3: ligne = q[ok][:, [0, 2]]; break
    if ligne is not None:
        zone = LineString(ligne).buffer(3.0); shapely.prepare(zone)
        for k, ((a, b), m) in enumerate(nouveaux):
            if b == 'garde_corps' and len(m):
                ici = shapely.contains_xy(zone, m[:, 9] / 100, m[:, 10] / 100)
                if ici.any(): st['ancien garde-corps retiré'] = st.get('ancien garde-corps retiré', 0) + int(ici.sum()); nouveaux[k] = ([a, b], m[~ici])
        G = []
        L_ = LineString(ligne); n = int(round(L_.length / 2.0))           # modules réguliers de ~2 m le long de la ligne
        for i in range(n):
            p0 = np.array(L_.interpolate(i * L_.length / n).coords[0]); p1 = np.array(L_.interpolate((i + 1) * L_.length / n).coords[0])
            seg = p1 - p0; Ls = np.linalg.norm(seg)
            if Ls < 0.05: continue
            dv = seg / Ls; nm = np.array([-dv[1], dv[0]])               # Z x X : doit pointer vers la mer (z du jeu plus petit)
            if nm[1] < 0: dv, nm = -dv, -nm                             # (2026-11-21, utilisateur : penché à l envers -> retourné)
            c = (p0 + p1) / 2; sx = Ls / 2.0 * 1.01
            r = np.zeros(12, '<f4'); r[0:3] = (dv[0] * sx, dv[1] * sx, 0); r[3:6] = (nm[0], nm[1], 0); r[8] = 1
            r[9:12] = (c[0] * 100, c[1] * 100, 0); G.append(r)
        nouveaux.append((['SM_GardeCorps_Corniche', 'kit_garde_corps_corniche'], np.array(G, '<f4'))); st['garde-corps (modules)'] = len(G)
    ecrire(chemin, tete, nouveaux); print('promenade Hassan II :', st); return st

if __name__ == '__main__': appliquer()
