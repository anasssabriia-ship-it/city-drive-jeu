"""Zones de rochers d'après les tracés de l'utilisateur (2026-11-23) -> zones_rochers.json :
  - « vide » : zones vides à couvrir du sol rocheux beach_rocks13 « avec fluidité » (bleu ciel 29-39, rouge 40) :
      sable d'El Hank sud (enveloppe des tracés 30-38, + 15 m) et terrain vague devant la Cascade (tracés 39-40) ;
      dans la terre (rivage.json / terrain.json), hors voirie, trottoirs et chemins des tuiles (+1 m), hors repères
      (phare, bâtiments, terrains de sport : emprise de leurs triangles au-dessus de 0,3 m, + 2 m) ;
  - « sans_rochers » : bleu 20 (rochers à supprimer), + 3 m.
    python tools/retouches_20261123/zones_rochers.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon, MultiPoint, mapping, LineString
sys.path.insert(0, str(Path(__file__).parent)); from annotations import A
sys.path.insert(0, 'C:/dev/game/resultats_codex/remplacement_villas_cotieres/scripts'); from glb import GLB
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
terre = Polygon(json.loads(Path('C:/dev/game/tools/el_hank/rivage.json').read_text())['terre']).buffer(0)
terrain = Polygon(json.loads(Path('C:/dev/game/tools/el_hank/terrain.json').read_text())['terrain']).buffer(0)
sud = MultiPoint([p for k in (30, 31, 32, 34, 35, 36, 37, 38) for p in A[k][1]]).convex_hull.buffer(15).intersection(terre.buffer(-5))
lot = MultiPoint([p for k in (39, 40) for p in A[k][1]]).convex_hull.buffer(30)      # (terrain vague devant la Cascade : hors terrain.json)
cadre = shapely.box(*shapely.union_all([sud, lot]).buffer(30).bounds)
obst = []; obst_lot = []; SOLS = []
for t in man['tuiles']:
    b = t['bornes']
    if not cadre.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
    o = t['origine']
    for node, prim, P, I in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower()
        if n.startswith('terrain') or 'sidewalk' in n or 'pedestrian' in n:
            SOLS.append((np.asarray(P, float) + o)[np.asarray(I).reshape(-1, 3)])
        if not any(k in n for k in ('roads_', 'sidewalk', 'paths_', 'pedestrian', 'buildings')): continue
        P = np.asarray(P, float); I = np.asarray(I).reshape(-1, 3)
        _g = [Polygon(np.c_[P[tr][:, 0] + o[0], P[tr][:, 2] + o[2]]) for tr in I]
        obst += _g
        if 'roads_' in n or 'buildings' in n: obst_lot += _g          # (le terrain vague est couvert par les trottoirs des tuiles)
for r in man['reperes'] + man.get('reperesTraites', []):
    (x0, _, z0), (x1, _, z1) = r['bornes'] or [[0, 0, 0], [0, 0, 0]]
    if not cadre.intersects(shapely.box(x0, z0, x1, z1)) or (x1 - x0) * (z1 - z0) > 2e6: continue
    u = r.get('url'); f = Path('C:/dev/game') / u if u else None
    if not f or not f.exists() or 'terrain' in u: continue
    M = np.array(r.get('matrice') or [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]).reshape(4, 4)
    for node, prim, P, I in GLB(f).geometry((0, 0, 0)):
        P = np.c_[np.asarray(P, float), np.ones(len(P))] @ M; I = np.asarray(I).reshape(-1, 3)
        if any(k in node for k in ('_sand', '_earth', '_grass', '_lawn', 'terrain')):   # (sols : la pointe d'El Hank monte à 6,7 m)
            SOLS.append(P[I][:, :, :3]); continue
        haut = P[I][:, :, 1].max(1) > 0.3
        _g = [Polygon(P[tr][:, [0, 2]]).buffer(2) for tr in I[haut][::1]]; obst += _g; obst_lot += _g
obst = shapely.union_all([g for g in obst if g.is_valid and g.area > 1e-4]).buffer(1.0)
obst_lot = shapely.union_all([g for g in obst_lot if g.is_valid and g.area > 1e-4]).buffer(1.5)
_l = lot.difference(obst_lot).buffer(-0.5).buffer(0.5)
_tr = shapely.union_all([LineString(A[k][1]) for k in (39, 40)])
_l = shapely.union_all([g for g in getattr(_l, 'geoms', [_l]) if g.intersects(_tr)])     # le morceau où sont les tracés
vide = shapely.union_all([sud.difference(obst), _l]).buffer(-0.5).buffer(0.5)
vide = shapely.union_all([g for g in getattr(vide, 'geoms', [vide]) if g.area > 150])
sans = Polygon(A[20][1]).buffer(0).buffer(3)
# hauteur du sol (le plus haut des sols, 1 m) sur le cadre
X0, Y0, X1, Y1 = cadre.bounds; RES = 1.0; nx, ny = int((X1 - X0) / RES) + 1, int((Y1 - Y0) / RES) + 1
HAUT = np.full((ny, nx), -99.0, np.float32)
for T in SOLS:
    for tr in T:
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tr
        i0, i1 = int((min(ax, bx, cx) - X0) / RES), int((max(ax, bx, cx) - X0) / RES) + 1
        j0, j1 = int((min(az, bz, cz) - Y0) / RES), int((max(az, bz, cz) - Y0) / RES) + 1
        if i1 < 0 or j1 < 0 or i0 >= nx or j0 >= ny: continue
        i0, j0, i1, j1 = max(i0, 0), max(j0, 0), min(i1, nx - 1), min(j1, ny - 1)
        gx, gy = np.meshgrid(X0 + np.arange(i0, i1 + 1) * RES, Y0 + np.arange(j0, j1 + 1) * RES)
        d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        if abs(d) < 1e-9: continue
        l1 = ((bz - cz) * (gx - cx) + (cx - bx) * (gy - cz)) / d; l2 = ((cz - az) * (gx - cx) + (ax - cx) * (gy - cz)) / d; l3 = 1 - l1 - l2
        m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        h = l1 * ay + l2 * by + l3 * cy; sub = HAUT[j0:j1 + 1, i0:i1 + 1]
        sub[m] = np.maximum(sub[m], h[m])
np.savez_compressed(Path(__file__).parent / 'sol_rochers.npz', haut=HAUT, origine=np.array([X0, Y0]), res=RES)
print('hauteurs', float(HAUT[HAUT > -99].min()), float(HAUT.max()))
json.dump(dict(vide=mapping(vide), sans_rochers=mapping(sans)), open(Path(__file__).parent / 'zones_rochers.json', 'w'))
print('vide %.0f m2 (sud %.0f, lot %.0f), sans rochers %.0f m2' % (vide.area, vide.intersection(sud).area, vide.intersection(lot).area, sans.area))
