"""Emprises (enveloppes convexes) des bâtiments des tuiles de la carte autour du mur végétalisé -> batiments.json
(comme tools/hotel_cloture/plan.py).   python tools/mur_vegetalise/batiments.py"""
import json, struct, numpy as np
from shapely.geometry import MultiPoint
exec(open('tools/place_buildings.py').read().split('def read_glb')[1].split('def piece_in_zone')[0].join(['def read_glb', '']), g := {'json': json, 'struct': struct, 'np': np})
src = open('tools/build_zone_buildings.py').read(); exec(src[src.index('def pieces_of'):src.index('# --- Read the map')], g)
import os
SITE = os.environ.get('MUR_SITE', 'complexe')
X0, X1, Z0, Z1 = (-4360, -4200, 1540, 1720) if SITE == 'complexe' else (-5200, -4560, 1780, 2360)
idx = json.load(open('assets/casablanca_tiles/tiles.json'))['tiles']; fps = []
for t in idx:
    if t['maxX'] < X0 or t['minX'] > X1 or t['maxZ'] < Z0 or t['minZ'] > Z1: continue
    for name, tris in g['read_glb']('assets/casablanca_tiles/' + t['file']):
        if 'buildings' not in name: continue
        lab, _ = g['pieces_of'](tris)
        for pc in np.unique(lab):
            p = tris[lab == pc].reshape(-1, 3)
            if p[:, 0].max() < X0 or p[:, 0].min() > X1 or p[:, 2].max() < Z0 or p[:, 2].min() > Z1: continue
            h = MultiPoint(p[:, [0, 2]]).convex_hull
            if h.geom_type != 'Polygon': continue
            fps.append([list(map(lambda v: round(v, 2), c)) for c in h.exterior.coords[:-1]])
json.dump(fps, open('tools/mur_vegetalise/batiments%s.json' % ('' if SITE == 'complexe' else '_' + SITE), 'w')); print(len(fps), 'bâtiments')
