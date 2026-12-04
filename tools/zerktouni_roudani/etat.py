"""État actuel autour des tracés : repères (manifeste, bornes) et bâtiments indépendants (emprises) près de chaque tracé.
    python tools/zerktouni_roudani/etat.py"""
import json, sys
import numpy as np, shapely
from shapely.geometry import LineString, Polygon, box
J = 'C:/dev/game/'
A = json.load(open(J + 'tools/zerktouni_roudani/annotations.json', encoding='utf-8'))['annotations']
man = json.load(open(J + 'export_unreal/manifeste.json', encoding='utf-8'))
B = json.load(open(J + 'assets/independants/batiments.json', encoding='utf-8'))['batiments']
for a in A:
    g = (Polygon(a['points']) if a.get('ferme') else LineString(a['points'])).buffer(12)
    reps = [r for r in man['reperes'] if 'bornes' in r and g.intersects(box(r['bornes'][0][0], r['bornes'][0][2], r['bornes'][1][0], r['bornes'][1][2]))]
    bats = [b for b in B if g.intersects(Polygon(b['emprise']).buffer(0))]
    print('== %d : %d repères, %d indépendants' % (a['num'], len(reps), len(bats)))
    for r in reps: print('   R', r['url'], r.get('zone', ''), 'h=%.1f' % (r['bornes'][1][1] - r['bornes'][0][1]))
    for b in bats: print('   B', b['id'], 'h=%.1f' % b['hauteur'], 'aire=%.0f' % Polygon(b['emprise']).buffer(0).area)
