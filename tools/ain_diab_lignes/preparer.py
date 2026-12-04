"""Lignes de la corniche d'Aïn Diab (2026-11-23, l'utilisateur, avec 3 vues aériennes de référence : « les routes de ligne,
je veux que tu perfectionnes » ; zone : toute la corniche, rond-point de Megarama -> Val d'Anfa).
Prépare les entrées de tools/el_hank/routes.py :
  - chaussee.json : chaussée élargie de la corniche (nœuds roads_secondary_* des repères traités route_0..3, hors tuiles) ;
  - sens_unique.json : couloir de la corniche à sens unique (axe de tools/corniche_elargie/route.json, ±12 m) : 4 voies
    séparées par des pointillés, sans double ligne au milieu.
    python tools/ain_diab_lignes/preparer.py"""
import json, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, mapping
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from glb import GLB
ICI = Path(__file__).parent; EX = Path('C:/dev/game/export_unreal')
man = json.loads((EX / 'manifeste.json').read_text(encoding='utf8')); tris = []
for r in man['reperesTraites']:
    if 'corniche_elargie/route_' not in r['source']: continue
    o = r['origine']
    for node, prim, P, ids in GLB(EX / r['fichier']).geometry((0, 0, 0)):
        if not node.startswith('roads_'): continue
        P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        for a, b, c in I:
            q = [(P[k][0] + o[0], P[k][2] + o[2]) for k in (a, b, c)]
            if abs(Polygon(q).area) > 1e-4: tris.append(Polygon(q))
Z = shapely.union_all(tris).buffer(0.05).buffer(-0.05)
(ICI / 'chaussee.json').write_text(json.dumps(dict(zone=mapping(Z))))
axe = json.loads(Path('C:/dev/game/tools/corniche_elargie/route.json').read_text())['line']
(ICI / 'sens_unique.json').write_text(json.dumps(mapping(LineString(axe).buffer(12))))
print('chaussée corniche %.0f m2, %d triangles ; bornes %s' % (Z.area, len(tris), [round(v) for v in Z.bounds]))
