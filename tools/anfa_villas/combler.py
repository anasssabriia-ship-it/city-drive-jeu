"""Villas manquantes autour d'Anfa Place / El Hank (2026-11-23, demande de l'utilisateur après l'étude etude.py) :
vides retenus d'après ses images de référence -> lots ~24 x 28 m, une maison du catalogue de Codex par lot (même méthode
que tools/villas_zones_vides/combler.py), ajoutées À LA FIN du plan de Codex (villas_zones_rouges_20261119/plan_parcelles.pkl)
pour que les villas existantes et leurs jardins ne bougent pas. Prépare aussi la suite de sa chaîne :
  - selection.pkl : tuiles des secteurs ajoutées (voirie pour orienter portails et façades) ;
  - masque.pkl : + emprise des nouveaux lots (instances génériques retirées dessous par fusionner_claude.py).
Rejouable : repart de la sauvegarde sauvegarde/avant_anfa_20261123.
    python tools/anfa_villas/combler.py"""
from pathlib import Path
import json, pickle, math, hashlib
import numpy as np, shapely
from shapely.geometry import Polygon, Point, LineString, mapping, shape, box
ICI = Path(__file__).parent
R = Path(r'C:\dev\game\resultats_codex\villas_zones_rouges_20261119'); SV = R / 'sauvegarde' / 'avant_anfa_20261123'
# (vides.json refait avec les maisons réelles du jeu : la carte interactive n'en montre qu'une partie)
RETENUS = {'A': [4, 7, 8], 'D': [11, 12, 13, 14, 16, 18, 19, 20, 21], 'C': list(range(23, 33)) + [35, 36, 37]}
vides = {v['n']: v for v in json.loads((ICI / 'vides.json').read_text())}
zones = [(k, n, shape(vides[n]['poly'])) for k, l in RETENUS.items() for n in l if n in vides]
plan = pickle.loads((SV / 'plan_parcelles.pkl').read_bytes())
assert not any(v['id'].startswith('CLAUDE_ANFA_') for v in plan['placed'])
sel = pickle.loads((SV / 'selection.pkl').read_bytes()); mask = pickle.loads((SV / 'masque.pkl').read_bytes())
sp = pickle.loads((R.parent / 'remplacement_villas_cotieres' / 'spatial.pkl').read_bytes())
cadre = box(-3850, -330, -1990, 1210)
deja = {t['tile']['fichier'] for t in sel['tiles']}
ajout_t = [t for t in sp['tiles'] if t['tile']['fichier'] not in deja and cadre.intersects(box(t['tile']['bornes'][0], t['tile']['bornes'][2], t['tile']['bornes'][1], t['tile']['bornes'][3]))]
sel['tiles'] = sel['tiles'] + ajout_t
walk = shapely.union_all([t['forbidden'] for t in sel['tiles']], grid_size=.01).intersection(cadre.buffer(50))
occupe = shapely.union_all([shape(v['parcel']) for v in plan['placed']])
models = json.loads((R.parent / 'remplacement_villas_cotieres' / 'modeles_prets.json').read_text())
LX, LY = 24.0, 28.0
def rect(C, U, W, D):
    V = np.array([-U[1], U[0]]); return Polygon([C + sx * U * W / 2 + sy * V * D / 2 for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]])
def axes(p):
    c = np.array(p.minimum_rotated_rectangle.exterior.coords); e = [c[1] - c[0], c[2] - c[1]]; U = max(e, key=np.linalg.norm); return U / np.linalg.norm(U)
ajouts = []
for sect, zi, Z in zones:
    libre = shapely.make_valid(Z).difference(walk.buffer(.45, join_style='mitre')).difference(occupe.buffer(.05))
    morceaux = [p for p in shapely.get_parts(libre) if p.geom_type == 'Polygon' and p.area >= 250 and not p.buffer(-5).is_empty]
    nz = 0
    for mi, P in enumerate(morceaux):
        U = axes(P); V = np.array([-U[1], U[0]]); q = np.array(P.exterior.coords)
        x0, x1 = (q @ U).min(), (q @ U).max(); y0, y1 = (q @ V).min(), (q @ V).max()
        nx = max(1, round((x1 - x0) / LX)); ny = max(1, round((y1 - y0) / LY)); dx = (x1 - x0) / nx; dy = (y1 - y0) / ny
        for ix in range(nx):
            for iy in range(ny):
                C = U * (x0 + (ix + .5) * dx) + V * (y0 + (iy + .5) * dy)
                parts = [p for p in shapely.get_parts(rect(C, U, dx, dy).intersection(P)) if p.geom_type == 'Polygon' and p.area > 160]
                if not parts: continue
                p = max(parts, key=lambda p: p.area).simplify(.05, preserve_topology=True); safe = p.buffer(-.65)
                if safe.is_empty: continue
                qq = np.array(p.exterior.coords); w = np.ptp(qq @ U); d = np.ptp(qq @ V)
                seed = int(hashlib.sha256(f'anfa_{zi}_{mi}_{ix}_{iy}'.encode()).hexdigest()[:10], 16)
                best = None
                for m in (models[seed % 50:] + models[:seed % 50])[:4]:
                    W, D, H = m['maison']['dimensions_blender_m']
                    sx = min(1.15, w * .64 / W); sy = min(1.15, d * .62 / D)
                    for Cc in [np.array(p.centroid.coords[0]), np.array(safe.representative_point().coords[0])]:
                        if not safe.covers(Point(Cc)): continue
                        lo, hi = 0., 1.
                        for _ in range(12):
                            k = (lo + hi) / 2
                            if safe.covers(rect(Cc, U, W * sx * k, D * sy * k)): lo = k
                            else: hi = k
                        body = rect(Cc, U, W * sx * lo, D * sy * lo)
                        if best is None or body.area > best[-1].area: best = (m, Cc, sx * lo, sy * lo, body)
                    if best and best[-1].area > .30 * p.area: break
                if best is None or best[-1].area < 45 or min(best[2], best[3]) < .30: continue
                m, Cc, sx, sy, body = best; axis = U.copy(); face = V.copy()
                ring = list(p.exterior.coords)
                fronts = [(walk.distance(LineString([a, b])), -math.dist(a, b), np.array(a), np.array(b)) for a, b in zip(ring, ring[1:]) if math.dist(a, b) > 4.3]
                if fronts:
                    dist, ml, a, b = min(fronts, key=lambda t: (round(t[0], 1), t[1]))
                    if np.dot(face, (a + b) / 2 - Cc) < 0: axis = -axis; face = -face
                ajouts.append(dict(id=f'CLAUDE_ANFA_{sect}{zi}_{mi}_{ix}_{iy}', tags={'building': 'villa', 'source': 'anfa_20261123_claude'}, model=m['id'], palette=m['palette'],
                                   center_game_m=[float(Cc[0]), float(Cc[1])], location_unreal_cm=[float(Cc[0] * 100), float(Cc[1] * 100), 16.],
                                   yaw_degrees=math.degrees(math.atan2(axis[1], axis[0])), scale=[sx, sy, max(.82, min(1.15, math.sqrt(sx * sy)))],
                                   parcel=mapping(p), body_rectangle=mapping(body), original_footprint=mapping(body), gate=None, native_height_m=0))
                nz += 1
    print('secteur', sect, 'vide', zi, 'morceaux', len(morceaux), 'villas', nz, flush=True)
polys = [shape(v['parcel']) for v in plan['placed'] + ajouts]; tree = shapely.STRtree(polys)
a, b = tree.query(polys, predicate='intersects'); recouv = max([polys[i].intersection(polys[j]).area for i, j in zip(a, b) if i < j], default=0)
assert recouv < .05, recouv
plan['placed'] += ajouts
(R / 'plan_parcelles.pkl').write_bytes(pickle.dumps(plan)); (R / 'selection.pkl').write_bytes(pickle.dumps(sel))
neuf = shapely.union_all([shape(v['parcel']).buffer(-.3) for v in ajouts])
(R / 'masque.pkl').write_bytes(pickle.dumps(shapely.union_all([mask, neuf])))
rap = dict(villas_ajoutees=len(ajouts), par_secteur={k: sum(v['id'].startswith('CLAUDE_ANFA_' + k) for v in ajouts) for k in RETENUS}, tuiles_ajoutees=len(ajout_t),
           total_plan=len(plan['placed']), recouvrement_max_m2=recouv)
(ICI / 'combler.json').write_text(json.dumps(rap, indent=2)); print(rap)
