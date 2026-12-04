"""Retire les trottoirs au milieu de la route dans des zones tracées (2026-11-24, lot A : « supprime les trottoirs au milieu
#13 #14 ») — même méthode que tools/retouches_20261123/retirer_terre_pleins.py, sur l'état actuel des tuiles :
  1. morceaux de trottoir entourés de chaussée (couronne de 1,5 m >= 70 %) qui touchent la zone : retirés en entier ;
  2. triangles « sidewalks » des tuiles dans l'emprise (+0,3 m) dégénérés (sauvegarde .avant_20261124) ;
  3. marquage posé dans l'emprise (+0,8 m : lignes jaunes collées au terre-plein) retiré des tuiles et des marquages posés ;
  4. trous à combler -> tools/grand_chantier/chaussee_<lot>.json (lu par chaussee_glb.py).
    python tools/grand_chantier/terre_pleins.py A 13 14
  Option CASA_CHEMINS=1 (#12 #15 : « il y a un trottoir au milieu de cette route » = chemin piéton OSM plat, paths_footway /
  pedestrian, posé sur la chaussée) : aussi la partie de ces chemins DANS le tracé (sans marge).
    CASA_CHEMINS=1 python tools/grand_chantier/terre_pleins.py A2 12 15"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon, mapping
from scipy.spatial import cKDTree
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); sys.path.insert(0, 'C:/dev/game/tools/retouches_20261123')
from sonde import zone
from glb_outils import degenerer, GLB
from terre_pleins_lib import morceaux
EX = Path('C:/dev/game/export_unreal'); T = EX / 'tuiles'; JEU = Path('C:/dev/game')
import os
lot = sys.argv[1]; ZONES = shapely.union_all([zone(k, 0.5) for k in sys.argv[2:]]); CHEMINS = os.environ.get('CASA_CHEMINS') == '1'
TRACE = shapely.union_all([zone(k, 0) for k in sys.argv[2:]])
man = json.loads((EX / 'manifeste.json').read_text()); trous = []; emprise = []
for t in man['tuiles']:
    k = Path(t['fichier']).stem; b = t['bornes']
    if not ZONES.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
    f = T / (k + '.glb'); o = t['origine']; geo = list(GLB(f).geometry((0, 0, 0)))
    retire = [p for p, frac, aire in morceaux(geo, o) if frac >= 0.7 and p.intersects(ZONES)]
    if CHEMINS:
        ch = [Polygon(np.asarray(P, float)[tr][:, [0, 2]] + (o[0], o[2])) for node, prim, P, ids in geo if any(x in node.lower() for x in ('paths_footway', 'pedestrian'))
              for tr in np.asarray(ids).reshape(-1, 3)]
        ch = shapely.union_all([g for g in ch if g.area > 1e-4]).intersection(TRACE) if ch else Polygon()
        if not ch.is_empty and ch.area > 1: retire.append(ch)
    if not retire: continue
    retire = shapely.union_all(retire); emprise.append(retire); R3 = retire.buffer(0.3); R8 = retire.buffer(0.8)
    shapely.prepare(R3); shapely.prepare(R8)
    def choisir(node, P, I, o=o):
        c = P[I].mean(1)
        if 'sidewalk' in node: return shapely.contains_xy(R3, c[:, 0] + o[0], c[:, 2] + o[2])
        if CHEMINS and any(x in node.lower() for x in ('paths_footway', 'pedestrian')): return shapely.contains_xy(TRACE, c[:, 0] + o[0], c[:, 2] + o[2])
        if 'marking' in node: return shapely.contains_xy(R8, c[:, 0] + o[0], c[:, 2] + o[2])
    print(k, degenerer(f, choisir), 'triangles retirés', '%.0f m2 de terre-plein' % retire.area)
    routes = []; RP = []
    for node, prim, P, ids in geo:
        P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        if 'roads_' in node.lower() and not any(x in node.lower() for x in ('footway', 'path', 'steps', 'track')):
            routes += [Polygon(np.c_[P[tr][:, 0] + o[0], P[tr][:, 2] + o[2]]) for tr in I]; RP.append(P + o)
    R = shapely.union_all([g for g in routes if g.area > 1e-4]).buffer(0.05)
    trou = retire.buffer(0.2).difference(R); RP = np.vstack(RP); kd = cKDTree(RP[:, [0, 2]])
    for g in getattr(trou, 'geoms', [trou]):
        if g.area < 0.3: continue
        pts = np.array(g.exterior.coords); _, j = kd.query(pts)
        trous.append(dict(tuile=k, poly=pts.round(3).tolist(), y=float(np.median(RP[j, 1])), trous=[np.array(h.coords).round(3).tolist() for h in g.interiors]))
# marquage posé par-dessus (repères à l'identité : anfa_routes, marquages_lisses / arrondis, el_hank, anfa_cote...)
E8 = shapely.union_all(emprise).buffer(0.8) if emprise else Polygon(); shapely.prepare(E8)
for r in man['reperes']:
    bb = r['bornes']
    if r['matrice'] != [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1] or E8.is_empty or not shapely.box(bb[0][0], bb[0][2], bb[1][0], bb[1][2]).intersects(E8): continue
    if not any(x in r['url'] for x in ('marquage', 'plateaux')): continue
    def ch(node, P, I):
        c = P[I].mean(1); return shapely.contains_xy(E8, c[:, 0], c[:, 2])
    n = degenerer(JEU / r['url'], ch)
    if n: print(r['url'], n, 'triangles de marquage retirés')
json.dump(dict(trous=trous, zone=mapping(shapely.union_all([Polygon(t_['poly'], t_['trous']).buffer(0) for t_ in trous]) if trous else Polygon())),
          open(ICI / ('chaussee_%s.json' % lot), 'w'))
print('trous à combler', len(trous), '%.0f m2' % sum(Polygon(t_['poly'], t_['trous']).area for t_ in trous))
