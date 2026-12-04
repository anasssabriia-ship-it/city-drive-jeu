"""Instances du complexe balnéaire (2026-11-21), sur C:/dev/Casa/Donnees/instances.bin (rejouable : appelé à la fin de
tools/villas_reference/murs_hauts.py) :
  - zone vidée : arbres, massifs, palmiers (sortes tree_* / median_*) et pièces de kit posées dans la zone ;
  - palmiers dattiers (groupe tree_8, 7 pièces, échelle = hauteur / 12 comme le 16/11) : ceux du modèle de Codex
    (palmiers_batiment.json, regroupés par position) + ceux du jardin (plan.json) ;
  - haie bombée le long des bords, côté villas (plan.json).
    python tools/complexe_balneaire_2/instances.py"""
from pathlib import Path
import json, sys, struct
import numpy as np, shapely
from shapely.geometry import Polygon
ICI = Path(__file__).resolve().parent
sys.path.insert(0, r'C:\dev\game\tools\villas_reference'); from haies_taillees import lire
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); SORTES = ('tree_complexe_balneaire', 'median_complexe_balneaire')

def ecrire(chemin, tete, groupes):
    out = bytearray(tete); struct.pack_into('<I', out, 8, len(groupes))
    for noms, m in groupes:
        for t in noms: b = t.encode(); out += struct.pack('<H', len(b)) + b
        out += struct.pack('<I', len(m)) + m.astype('<f4').tobytes()
    chemin.write_bytes(out)

def appliquer(chemin=BIN):
    plan = json.loads((ICI / 'plan.json').read_text()); Z = Polygon(plan['contours']['zone'][0])
    dedans = Z.buffer(-0.3); shapely.prepare(dedans); kit = Z.buffer(-1.5); shapely.prepare(kit)
    tete, groupes = lire(chemin.read_bytes()); st = {}
    nouveaux = []
    for (a, b), m in groupes:
        if b in SORTES: continue                                       # (rejouable)
        if len(m):
            x, y = m[:, 9] / 100, m[:, 10] / 100
            ote = (shapely.contains_xy(dedans, x, y) & (b.startswith('tree') | b.startswith('median'))) | (shapely.contains_xy(kit, x, y) & b.startswith('kit'))
            if ote.any(): st[b] = st.get(b, 0) + int(ote.sum()); m = m[~ote]
        nouveaux.append(([a, b], m))
    groupes = nouveaux
    # palmier de référence tree_8 : les 7 pièces d'un même palmier (même position)
    t8 = [(a, m) for (a, b), m in groupes if b == 'tree_8' and len(m)]
    ref = t8[0][1][0, 9:12]
    pieces = []
    for a, m in t8:
        i = np.argmin(np.linalg.norm(m[:, 9:12] - ref, axis=1))
        if np.linalg.norm(m[i, 9:12] - ref) < 1: pieces.append((a, m[i].copy()))
    # palmiers : modèle (regroupés à 1 m) + jardin
    pb = np.array(json.loads((ICI / 'palmiers_batiment.json').read_text()))
    vus = []
    for p in pb:
        if all(np.hypot(p[0] - q[0], p[1] - q[1]) > 1.0 for q in vus): vus.append(list(p))
    palmiers = vus + plan['palmiers']; rng = np.random.default_rng(1121)
    ajout = {}
    for x, y, h in palmiers:
        s = h / 12.0; yaw = rng.uniform(0, 2 * np.pi); c, s_ = np.cos(yaw), np.sin(yaw); Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
        for a, m in pieces:
            A = m[:9].reshape(3, 3); off = m[9:12] - ref
            r = np.zeros(12, '<f4'); r[:9] = (Rz @ A.T).T.ravel() * s   # axes (lignes) tournés puis mis à l'échelle
            r[9:12] = np.array([x * 100, y * 100, plan['sol'] * 100 + 13]) + Rz @ off * s
            ajout.setdefault(a, []).append(r)
    for a, rows in ajout.items(): groupes.append(([a, SORTES[0]], np.array(rows, '<f4')))
    # haies : (x, y, angle, longueur) -> HaieBombee (2 m de long), sur la pelouse
    H = []
    for x, y, ang, L in plan['haies']:
        t = np.radians(ang); c, s_ = np.cos(t), np.sin(t); sx, sy, sz = L / 2 * 1.12, 1.0, rng.uniform(1.0, 1.25)
        r = np.zeros(12, '<f4'); r[0], r[1] = sx * c, sx * s_; r[3], r[4] = -sy * s_, sy * c; r[8] = sz
        r[9:12] = (x * 100, y * 100, plan['sol'] * 100 + 13); H.append(r)
    groupes.append((['SM_ClotureJardin_HaieBombee', SORTES[1]], np.array(H, '<f4')))
    ecrire(chemin, tete, groupes)
    st.update(palmiers=len(palmiers), pieces_palmier=len(pieces), haies=len(H)); print('complexe balnéaire :', st); return st

if __name__ == '__main__': appliquer()
