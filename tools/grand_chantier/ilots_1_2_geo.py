"""Géométrie des îlots #1 #2 pour ilots_1_2.py (Blender, sans shapely) : gazon (îlot - 0,35 m) et contour de clôture."""
import json, shapely
from shapely.geometry import Polygon
I = json.load(open('C:/dev/game/tools/grand_chantier/ilots_1_2.json')); out = {}
for k, il in I.items():
    poly = Polygon(il['poly']).buffer(-0.35).simplify(0.05)
    tris = [list(tr.exterior.coords)[:3] for tr in shapely.constrained_delaunay_triangles(poly).geoms if tr.representative_point().within(poly.buffer(0.01))]
    out[k] = dict(h=il['h'], tris=tris, ring=list(poly.buffer(-0.1).simplify(0.4).exterior.coords))
json.dump(out, open('C:/dev/game/tools/grand_chantier/ilots_1_2_geo.json', 'w'))
