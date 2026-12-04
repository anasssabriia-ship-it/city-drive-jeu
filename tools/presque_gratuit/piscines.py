"""Piscines dans les jardins des villas (2026-11-23, comme sur les images de référence de l'utilisateur) :
  - modèles SM_Piscine_A (9 x 4,5 m) et SM_Piscine_B (7 x 3,5 m) : eau (matériau « piscine ») + margelle blanche de 35 cm,
    à plat, 2 et 4 cm au-dessus de la pelouse -> tools/presque_gratuit/modeles/*.glb (import : unreal_tout.py) ;
  - une villa sur trois environ (tirage fixe par villa), dans la parcelle (tous les plans de Codex) hors de la maison
    (+1,5 m), du portail (5 m) et du bord (1 m), alignée sur la maison ; sorte median_piscine dans instances.bin ;
  - palmiers / massifs / crotons / agaves / pins (sortes tree_* et median_*) qui tomberaient dans le bassin retirés.
Rejouable (appelé en fin de tools/villas_reference/murs_hauts.py).    python tools/presque_gratuit/piscines.py"""
from pathlib import Path
import json, sys, math, pickle, hashlib
import numpy as np, shapely
from shapely.geometry import shape, Polygon, Point
ICI = Path(__file__).resolve().parent; RC = Path(r'C:\dev\game\resultats_codex')
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); SORTE = 'median_piscine'
sys.path.insert(0, str(ICI)); import glbw
sys.path.insert(0, r'C:\dev\game\tools\villas_reference'); from haies_taillees import lire
sys.path.insert(0, r'C:\dev\game\tools\complexe_balneaire_2'); from instances import ecrire
TAILLES = {'SM_Piscine_A': (9.0, 4.5), 'SM_Piscine_B': (7.0, 3.5)}

def modeles():
    (ICI / 'modeles').mkdir(exist_ok=True)
    for nom, (L, W) in TAILLES.items():
        m = 0.35; hx, hz = L / 2, W / 2
        eau = np.array([(-hx, .02, -hz), (hx, .02, -hz), (hx, .02, hz), (-hx, .02, hz)]); Ie = np.array([(0, 2, 1), (0, 3, 2)])
        UVe = eau[:, [0, 2]] / 2.0
        # margelle : 4 bandes autour
        P = []; I = []
        for x0, x1, z0, z1 in [(-hx - m, hx + m, -hz - m, -hz), (-hx - m, hx + m, hz, hz + m), (-hx - m, -hx, -hz, hz), (hx, hx + m, -hz, hz)]:
            k = len(P); P += [(x0, .04, z0), (x1, .04, z0), (x1, .04, z1), (x0, .04, z1)]; I += [(k, k + 2, k + 1), (k, k + 3, k + 2)]
        P = np.array(P); I = glbw.vers_le_haut(P, I); Ie = glbw.vers_le_haut(eau, Ie)
        glbw.ecrire(ICI / 'modeles' / (nom + '.glb'), [('piscine', eau, Ie, UVe, None), ('margelle', P, I, P[:, [0, 2]] / 1.0, None)], nom)

def villas():
    """maisons du jeu (implantation) avec leur parcelle (plans de Codex, par centre arrondi au cm)."""
    parc = {}
    for f in RC.glob('*/plan_parcelles.pkl'):
        for v in pickle.loads(f.read_bytes()).get('placed', []):
            parc[(round(v['center_game_m'][0], 2), round(v['center_game_m'][1], 2))] = v
    doc = json.loads(Path(r'C:\dev\Casa\Donnees\villas_cotieres_implantation.json').read_text())
    mods = {m['id']: m['maison']['dimensions_blender_m'] for m in json.loads((RC / 'remplacement_villas_cotieres' / 'modeles_prets.json').read_text())}
    for c in doc['cells']:
        for h in c['houses']:
            v = parc.get((round(h[1] / 100, 2), round(h[2] / 100, 2)))
            if v: yield h, v, mods.get(h[0], (12, 12, 6))

def rect(C, U, L, W):
    V = np.array([-U[1], U[0]]); return Polygon([C + sx * U * L / 2 + sy * V * W / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])

def appliquer(chemin=BIN):
    modeles(); poses = {k: [] for k in TAILLES}; bassins = []; n = 0
    for h, v, (Wm, Dm, _) in villas():
        n += 1
        if int(hashlib.md5(v['id'].encode()).hexdigest()[:6], 16) % 3: continue          # une villa sur trois
        p = shape(v['parcel']); t = math.radians(h[4]); U = np.array([math.cos(t), math.sin(t)])
        corps = rect(np.array([h[1], h[2]]) / 100, U, Wm * h[5], Dm * h[6])
        libre = p.buffer(-1.0).difference(corps.buffer(1.5))
        g_ = v.get('gate') or {}; gc_ = g_.get('center') or g_.get('center_m')
        if gc_: libre = libre.difference(Point(gc_).buffer(5))
        if libre.is_empty or libre.area < 20: continue
        fait = False
        for nom, (L, W) in TAILLES.items():
            for axe in (U, np.array([-U[1], U[0]])):
                # points candidats : grille dans le libre, du plus éloigné du bord au plus proche
                x0, y0, x1, y1 = libre.bounds
                pts = [Point(x, y) for x in np.arange(x0, x1, 1.0) for y in np.arange(y0, y1, 1.0)]
                pts = [q for q in pts if libre.contains(q)]
                pts.sort(key=lambda q: -libre.exterior.distance(q) if libre.geom_type == 'Polygon' else 0)
                for q in pts[:60]:
                    R = rect(np.array(q.coords[0]), axe, L + 0.7, W + 0.7)
                    if libre.contains(R):
                        a = math.atan2(axe[1], axe[0]); r = np.zeros(12, '<f4')
                        r[0:3] = (math.cos(a), math.sin(a), 0); r[3:6] = (-math.sin(a), math.cos(a), 0); r[6:9] = (0, 0, 1)
                        r[9:12] = (q.x * 100, q.y * 100, 16.0); poses[nom].append(r); bassins.append(R.buffer(0.4)); fait = True; break
                if fait: break
            if fait: break
    tete, groupes = lire(chemin.read_bytes()); groupes = [([a, b], m) for (a, b), m in groupes if b != SORTE]
    zone = shapely.union_all(bassins); shapely.prepare(zone); retires = 0; out = []
    for (a, b), m in groupes:
        if (b.startswith('tree_') or b.startswith('median_')) and len(m):
            dedans = shapely.contains_xy(zone, m[:, 9] / 100, m[:, 10] / 100); retires += int(dedans.sum()); m = m[~dedans]
        out.append(([a, b], m))
    for nom, rows in poses.items():
        if rows: out.append(([nom, SORTE], np.array(rows, '<f4')))
    ecrire(chemin, tete, out); st = dict(villas=n, piscines={k: len(v) for k, v in poses.items()}, plantes_retirees=retires)
    print('piscines :', st); return st
if __name__ == '__main__':
    import sys as _s
    if '--modeles' in _s.argv: modeles(); print('modèles écrits')
    else: appliquer()
