"""Trottoirs en briques rouges le long des villas (image de référence rendu_aerien.png de la villa côtière, 2026-11-19).
Pour chaque tuile qui contient des villas : triangles du nœud « sidewalks » de assets/casablanca_tiles/tile_i_j.glb,
gardés à moins de 8 m des parcelles (et hors des parcelles), retriangulés et posés 1,5 cm au-dessus du trottoir.
Sorties : tools/clotures_villas/modeles/Trottoir_<tuile>.glb (centrés sur la tuile) + trottoirs.json (jobs + positions).
    python tools/clotures_villas/trottoirs.py"""
from pathlib import Path
import sys, json, pickle, math
import numpy as np, shapely
from shapely.geometry import shape, Polygon
from scipy.spatial import cKDTree
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from mesh_builder import Builder
from glb import GLB
ICI = Path(__file__).resolve().parent; OUT = ICI / 'modeles'; OUT.mkdir(exist_ok=True)
TUILES = Path(r'C:\dev\game\assets\casablanca_tiles')
vs = pickle.loads(Path(r'C:\dev\game\resultats_codex\villas_fideles_catalogue_20261119\plan_parcelles.pkl').read_bytes())['placed']
import ast                                                                    # (2026-11-20) + villas des zones tracées
vz = pickle.loads(Path(r'C:\dev\game\resultats_codex\villas_zones_rouges_20261119\plan_parcelles.pkl').read_bytes())['placed']
vs = vs + [{k: (ast.literal_eval(x) if k in ('parcel', 'center_game_m') and isinstance(x, str) else x) for k, x in v.items()} for v in vz]
# (2026-11-24, grand chantier : « le dallage rose des villas n'est pas bien fait » -> partout dans les villas) + AjoutsAnfa
va = pickle.loads(Path('C:/dev/game/resultats_codex/villas_manquantes_anfa_20261119/plan_parcelles.pkl').read_bytes())['placed']
vs = vs + [{k: (ast.literal_eval(x) if k in ('parcel', 'center_game_m') and isinstance(x, str) else x) for k, x in v.items()} for v in va]
BANDE_TROTTOIR, BANDE_SOL = 20.0, 8.0     # (2026-11-24 : trottoir rose sur toute sa largeur jusqu'à 20 m des parcelles ; avant 8 m)
parcelles = [shape(v['parcel']) for v in vs]
# (2026-11-20) motif du pavage parallèle à la rue : UV tournés selon la direction du tronçon de route le plus proche
_r = json.loads(Path(r'C:\dev\game\assets\roads.json').read_text(encoding='utf8')); _M, _D = [], []
for _e in _r['edges']:
    _p = np.array(_e[5:], float).reshape(-1, 2) / 10
    for _a, _b in zip(_p[:-1], _p[1:]):
        _l = np.linalg.norm(_b - _a)
        if _l < .05: continue
        _n = max(1, int(_l / 3))
        for _k in range(_n): _M.append(_a + (_b - _a) * (_k + .5) / _n); _D.append((_b - _a) / _l)
ROUTE = cKDTree(np.array(_M)); RDIR = np.array(_D)
def uv(c):
    d = RDIR[ROUTE.query(c.mean(0))[1]]; n = np.array([-d[1], d[0]])
    return [[float(q @ d) / 1.2, float(q @ n) / 1.2] for q in c]
arbre = shapely.STRtree(parcelles)
jobs, poses = [], []
cles = sorted({(int(math.floor(v['center_game_m'][0] / 1000)), int(-math.floor(v['center_game_m'][1] / 1000) - 1)) for v in vs})
for i, j in cles:
    f = TUILES / f'tile_{i}_{j}.glb'
    if not f.exists(): continue
    g = GLB(f); T = []; V = []; CH = []; OCC = []; TER = []
    for node, prim, p, ids in g.geometry((0, 0, 0)):
        ids = np.asarray(ids).reshape(-1, 3); n_ = node.lower()
        if node == 'sidewalks': T.append(p[ids]); V.append(p)
        elif any(k in n_ for k in ('paths_footway', 'areas_pedestrian')): CH.append(p[ids]); OCC.append(p[ids])
        elif n_.startswith('terrain'): TER.append(p)
        else: OCC.append(p[ids])                                              # routes, végétation, bâtiments...
    if not T: continue
    T = np.concatenate(T); V = np.concatenate(V)
    # parcelles de la tuile (+ voisines), zone : bande de 8 m autour, sans l'intérieur des parcelles
    x0, z0 = i * 1000, -(j + 1) * 1000
    proches = [parcelles[k] for k in arbre.query(shapely.box(x0 - 10, z0 - 10, x0 + 1010, z0 + 1010))]
    if not proches: continue
    U = shapely.union_all(proches)
    zone = U.buffer(BANDE_TROTTOIR, join_style='mitre').difference(U); zone8 = U.buffer(BANDE_SOL, join_style='mitre').difference(U)
    def surf(A_):
        t_ = shapely.polygons(A_[:, :, [0, 2]]); t_ = t_[shapely.is_valid(t_) & (shapely.area(t_) > 1e-6)]
        return shapely.union_all(t_).buffer(0) if len(t_) else Polygon()
    tri = shapely.polygons(T[:, :, [0, 2]])
    tri = tri[shapely.is_valid(tri) & (shapely.area(tri) > 1e-6)]
    tri = tri[shapely.intersects(tri, zone)]
    if not len(tri): continue
    TROT = shapely.union_all(tri).buffer(0)
    tout = TROT.intersection(zone)
    # chemins piétons gris devant les villas -> rose aussi
    CHs = surf(np.concatenate(CH)) if CH else Polygon()
    tout = tout.union(CHs.intersection(zone8))
    # sol nu gris entre la parcelle et le trottoir (ni chaussée, ni trottoir, ni chemin, ni végétation, ni bâtiment) -> gazon
    OCCs = surf(np.concatenate(OCC)) if OCC else Polygon()
    gazon = zone8.difference(TROT.buffer(0.05)).difference(OCCs.buffer(0.05)).difference(CHs)
    gazon = shapely.union_all([x for x in shapely.get_parts(gazon) if x.area > 2.0]) if not gazon.is_empty else Polygon()
    TERV = np.concatenate(TER) if TER else V; kdt = cKDTree(TERV[:, [0, 2]])
    kd = cKDTree(V[:, [0, 2]])
    for qi in range(2):                                                       # carrés de 500 m (distance d'affichage)
        for qj in range(2):
            bx, bz = x0 + qi * 500, z0 + qj * 500
            sol = tout.intersection(shapely.box(bx, bz, bx + 500, bz + 500))
            gz = gazon.intersection(shapely.box(bx, bz, bx + 500, bz + 500)) if not gazon.is_empty else Polygon()
            if (sol.is_empty or sol.area < 1) and (gz.is_empty or gz.area < 1): continue
            cx, cz = bx + 250, bz + 250
            b = Builder((0, 0)); parts = shapely.get_parts(sol); parts = parts[shapely.area(parts) > .05]
            for t in shapely.get_parts(shapely.constrained_delaunay_triangles(parts)):
                c = np.array(t.exterior.coords)[:3]
                if Polygon(c).area < 1e-4: continue
                e1, e2 = c[1] - c[0], c[2] - c[0]
                if e1[0] * e2[1] - e1[1] * e2[0] > 0: c = c[::-1]             # face vers le haut (+y)
                y = np.array([V[kd.query_ball_point(q, 1.2) or [kd.query(q)[1]], 1].max() for q in c]) + .015   # (haut du trottoir, pas le pied de bordure)
                b.face('paves_rouges', [[c[m, 0] - cx, y[m], c[m, 1] - cz] for m in range(3)], uv(c))
            for t in (shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.get_parts(gz)[shapely.area(shapely.get_parts(gz)) > .05])) if not gz.is_empty else []):
                c = np.array(t.exterior.coords)[:3]
                if Polygon(c).area < 1e-4: continue
                e1, e2 = c[1] - c[0], c[2] - c[0]
                if e1[0] * e2[1] - e1[1] * e2[0] > 0: c = c[::-1]
                y = np.array([TERV[kdt.query(q, 3)[1], 1].max() for q in c]) + .03
                b.face('gazon', [[c[m, 0] - cx, y[m], c[m, 1] - cz] for m in range(3)], [[float(q[0]) / 3, float(q[1]) / 3] for q in c])
            nom = f'Trottoir_{i}_{j}_{qi}{qj}'.replace('-', 'm')
            p = OUT / (nom + '.glb'); tris = b.save(p)
            jobs.append(dict(name='SM_ClotureJardin_' + nom, source=str(p), kind='sol', triangles=tris))
            poses.append(dict(nom='SM_ClotureJardin_' + nom, x=cx, y=cz, aire=round(sol.area), gazon=round(gz.area)))
            print(nom, tris, 'triangles', round(sol.area), 'm²', flush=True)
(ICI / 'trottoirs.json').write_text(json.dumps(dict(jobs=jobs, poses=poses), indent=1))
print('TROTTOIRS', len(jobs), 'tuiles', sum(p['aire'] for p in poses), 'm²')
