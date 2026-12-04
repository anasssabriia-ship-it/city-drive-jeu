"""Comble les vides restants dans les 35 zones tracées par l'utilisateur (villas_tracees_2026-11-19T20-44-56-173Z.geojson).
Codex (villas_zones_rouges_20261119) n'a posé des villas que sur les emprises OpenStreetMap ; son remplissage en grille
ne traitait que les zones entièrement vides. Ici : chaque morceau libre (zone - voirie - parcelles existantes) est découpé
en lots ~24 x 28 m alignés sur le morceau, une maison du catalogue est posée par lot (même méthode que completer_zones_vides.py).
Ajoute les villas à plan_parcelles.pkl de Codex ; ensuite relancer sa chaîne (voir LISEZ_MOI.txt de ce dossier).
    python tools/villas_zones_vides/combler.py"""
from pathlib import Path
import json, pickle, math, hashlib, shutil
import numpy as np, shapely
from shapely.geometry import Polygon, Point, LineString, mapping, shape

R = Path(r'C:\dev\game\resultats_codex\villas_zones_rouges_20261119')
SV = R / 'sauvegarde' / 'avant_combler_claude_20261120'
FICHIERS = ['plan_parcelles.pkl', 'nouvelles_instances.json', 'nouvelles_cellules.json', 'instances_claude.json',
            'amenagements.json', 'villas_cotieres_implantation.json', 'integration_donnees.json', 'recalage_portails.json']
if not SV.exists():
    SV.mkdir(parents=True)
    for f in FICHIERS: shutil.copy2(R / f, SV / f)
    shutil.copytree(R / 'amenagements', SV / 'amenagements')
plan = pickle.loads((SV / 'plan_parcelles.pkl').read_bytes())                 # toujours repartir de l'état Codex
plan['placed'] = [v for v in plan['placed'] if not v['id'].startswith('CLAUDE_VIDE_')]
from constructions import emprise
CONSTR = emprise()                                                             # constructions remises : pas de villa dessus
plan['placed'] = [v for v in plan['placed'] if not shape(v['parcel']).intersects(CONSTR)]
s = pickle.loads((R / 'selection.pkl').read_bytes())
walk = shapely.union_all([t['forbidden'] for t in s['tiles']], grid_size=.01)
mask = pickle.loads((R / 'masque.pkl').read_bytes())
anciens = [shape(v['parcel']) for v in pickle.loads((R.parent / 'villas_fideles_catalogue_20261119' / 'plan_parcelles.pkl').read_bytes())['placed']]
anciens = [p for p in anciens if not mask.covers(p.centroid)]
occupe = shapely.union_all([shape(v['parcel']) for v in plan['placed']] + anciens + list(s['protected']) + [CONSTR])
models = json.loads((R.parent / 'remplacement_villas_cotieres' / 'modeles_prets.json').read_text())
traces = json.loads((R / 'traces_utilisateur.json').read_text())['features']
LX, LY = 24.0, 28.0                                                            # lot : façade x profondeur

def rect(C, U, W, D):
    V = np.array([-U[1], U[0]]); return Polygon([C + sx * U * W / 2 + sy * V * D / 2 for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]])

def axes(p):
    c = np.array(p.minimum_rotated_rectangle.exterior.coords)
    e = [c[1] - c[0], c[2] - c[1]]; U = max(e, key=np.linalg.norm); return U / np.linalg.norm(U)

ajouts = []; libre_total = 0
for zi, f in enumerate(traces):
    zone = shapely.make_valid(Polygon(f['points'])).intersection(s['region'])
    libre = zone.difference(walk.buffer(.45, join_style='mitre')).difference(occupe.buffer(.05))
    morceaux = [p for p in shapely.get_parts(libre) if p.geom_type == 'Polygon' and p.area >= 250 and not p.buffer(-5).is_empty]
    nz = 0
    for mi, P in enumerate(morceaux):
        libre_total += P.area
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
                seed = int(hashlib.sha256(f'{zi}_{mi}_{ix}_{iy}'.encode()).hexdigest()[:10], 16)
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
                v = dict(id=f'CLAUDE_VIDE_{zi + 1}_{mi}_{ix}_{iy}', tags={'building': 'villa', 'source': 'vide_zone_tracee_claude'}, model=m['id'], palette=m['palette'],
                         center_game_m=[float(Cc[0]), float(Cc[1])], location_unreal_cm=[float(Cc[0] * 100), float(Cc[1] * 100), 16.],
                         yaw_degrees=math.degrees(math.atan2(axis[1], axis[0])), scale=[sx, sy, max(.82, min(1.15, math.sqrt(sx * sy)))],
                         parcel=mapping(p), body_rectangle=mapping(body), original_footprint=mapping(body), gate=None, native_height_m=0)
                ajouts.append(v); nz += 1
    print('ZONE', zi + 1, 'morceaux libres', len(morceaux), 'villas ajoutées', nz, flush=True)

polys = [shape(v['parcel']) for v in plan['placed'] + ajouts]; tree = shapely.STRtree(polys)
a, b = tree.query(polys, predicate='intersects'); recouv = max([polys[i].intersection(polys[j]).area for i, j in zip(a, b) if i < j], default=0)
assert recouv < .05, recouv
plan['placed'] += ajouts
(R / 'plan_parcelles.pkl').write_bytes(pickle.dumps(plan))
rap = dict(villas_ajoutees=len(ajouts), total_zones=len(plan['placed']), surface_libre_traitee_m2=round(libre_total), recouvrement_max_m2=recouv)
(R / 'combler_vides_claude.json').write_text(json.dumps(rap, indent=2)); print(rap)
