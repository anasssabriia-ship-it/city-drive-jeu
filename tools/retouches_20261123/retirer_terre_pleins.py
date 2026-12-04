"""Retire les trottoirs au milieu de la route dans les zones jaunes de l'utilisateur (2026-11-23 : « je ne veux pas de
trottoir au milieu de la route, supprime sur ces zones le trottoir au milieu de la route avec toutes les pièces qui
restent ») et comble la chaussée dessous.
  1. morceaux retenus par terre_pleins.py (entourés de chaussée), plus les morceaux longs entourés de chaussée (terre-plein
     central, couronne >= 95 %) : seule leur partie DANS la zone jaune ; le rond-point (couronne < 70 %) est gardé ;
  2. tous les triangles « sidewalks » des tuiles (dessus et faces de bordure) dont le centre tombe dans l'emprise retirée
     (+ 0,3 m) deviennent dégénérés (comme tools/trottoirs/neutraliser.py ; sauvegarde .bak-20261123b une fois) ;
  3. chaussee.json : emprise retirée moins la chaussée existante (trou à combler), hauteur = chaussée la plus proche ;
     lu par chaussee_glb.py (maillage d'asphalte) et par tools/el_hank/routes.py (CASA_ROUTES_PLUS) pour le marquage.
    python tools/retouches_20261123/retirer_terre_pleins.py"""
from pathlib import Path
import json, struct, shutil, sys
import numpy as np, shapely
from shapely.geometry import Polygon, mapping
from scipy.spatial import cKDTree
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts'); from glb import GLB
ICI = Path(__file__).parent; EX = Path('C:/dev/game/export_unreal'); T = EX / 'tuiles'
sys.path.insert(0, str(ICI)); from annotations import A
from terre_pleins_lib import morceaux
ZONES = shapely.union_all([Polygon(A[k][1]).buffer(0) for k in (19, 41, 42, 43)])
man = json.loads((EX / 'manifeste.json').read_text())
trous = []; total = 0
for t in man['tuiles']:
    k = Path(t['fichier']).stem; b = t['bornes']
    if not ZONES.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
    f = T / (k + '.glb'); sv = f.with_name(f.name + '.bak-20261123b')
    if not sv.exists(): shutil.copy2(f, sv)
    o = t['origine']; geo = list(GLB(sv).geometry((0, 0, 0)))
    retire = [p for p, frac, aire in morceaux(geo, o) if (frac >= 0.7 and aire < 120) or frac >= 0.95]
    retire = shapely.union_all([p.intersection(ZONES) for p in retire]) if retire else Polygon()
    if retire.is_empty or retire.area < 1: continue
    retire = retire.buffer(0.3); shapely.prepare(retire)
    d = bytearray(sv.read_bytes()); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    routes = []; RP = []
    for node, prim, P, ids in geo:
        P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        if 'roads_' in node.lower() and not any(x in node.lower() for x in ('footway', 'path', 'steps', 'track')):
            routes += [Polygon(np.c_[P[tr][:, 0] + o[0], P[tr][:, 2] + o[2]]) for tr in I]; RP.append(P + o)
        if 'sidewalk' not in node: continue
        c = P[I].mean(1); m = shapely.contains_xy(retire, c[:, 0] + o[0], c[:, 2] + o[2])
        if not m.any(): continue
        a = J['accessors'][prim['indices']]; v = J['bufferViews'][a['bufferView']]; off = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        dt = {5121: '<u1', 5123: '<u2', 5125: '<u4'}[a['componentType']]; sz = np.dtype(dt).itemsize
        Ix = np.frombuffer(bytes(d[off:off + a['count'] * sz]), dt).reshape(-1, 3).copy()
        kk = np.nonzero(m)[0]; Ix[kk, 1] = Ix[kk, 0]; Ix[kk, 2] = Ix[kk, 0]
        d[off:off + a['count'] * sz] = Ix.astype(dt).tobytes(); total += len(kk)
        print(k, node, prim['indices'], len(kk), 'triangles retirés')
    f.write_bytes(d)
    R = shapely.union_all([g for g in routes if g.area > 1e-4]).buffer(0.05)
    trou = retire.buffer(0.2).difference(R)
    if trou.is_empty: continue
    RP = np.vstack(RP); kd = cKDTree(RP[:, [0, 2]])
    for g in getattr(trou, 'geoms', [trou]):
        if g.area < 0.3: continue
        pts = np.array(g.exterior.coords); _, j = kd.query(pts)
        trous.append(dict(tuile=k, poly=pts.round(3).tolist(), y=float(np.median(RP[j, 1])),
                          trous=[np.array(h.coords).round(3).tolist() for h in g.interiors]))
json.dump(dict(trous=trous, zone=mapping(shapely.union_all([Polygon(t_['poly'], t_['trous']).buffer(0) for t_ in trous]))), open(ICI / 'chaussee.json', 'w'))
print('total', total, 'triangles ; trous à combler', len(trous), '%.0f m2' % sum(Polygon(t_['poly'], t_['trous']).area for t_ in trous))
