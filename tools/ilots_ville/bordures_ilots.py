"""Îlots retirés, 3e passe (2026-11-24, l'utilisateur : « je vois aussi des trottoirs (lignes) jaunes au milieu de la route ») :
les dessus de bordure de 25 cm (assets/bordures_larges, M_ihuu3v) qui bordaient les îlots retirés flottaient à 20 cm au
milieu de la chaussée. Triangles dont le centre est à moins de 0,6 m d'un îlot retiré (contour plein) dégénérés
(sauvegarde .avant_ilots_20261124). -> urls_3.txt
    python tools/ilots_ville/bordures_ilots.py"""
from pathlib import Path
import json, sys, glob
import numpy as np, shapely
from shapely.geometry import shape, Polygon
ICI = Path(__file__).parent; J = Path('C:/dev/game')
sys.path.insert(0, str(J / 'tools/grand_chantier')); from glb_outils import degenerer
I = json.loads((ICI / 'ilots.json').read_text())
garder = shapely.union_all([Polygon(v['poly']).buffer(2) for v in json.loads((J / 'tools/grand_chantier/ilots_1_2.json').read_text()).values()])
ab = [o for o in I if o['classe'] == 'absurde' and not (o['circ'] >= 0.75 and o['aire'] >= 8) and not shape(o['poly']).intersects(garder)]
Z = shapely.union_all([Polygon(shape(o['poly']).exterior) for o in ab]).buffer(0.6); shapely.prepare(Z); b = Z.bounds
urls = []; tot = 0
for f in sorted(glob.glob(str(J / 'assets/bordures_larges/b_*.glb'))):
    def choisir(node, P, Ix):
        c = P[Ix].mean(1)
        if c[:, 0].max() < b[0] or c[:, 0].min() > b[2] or c[:, 2].max() < b[1] or c[:, 2].min() > b[3]: return None
        return shapely.contains_xy(Z, c[:, 0], c[:, 2])
    k = degenerer(f, choisir, sauvegarde='.avant_ilots_20261124')
    if k: tot += k; urls.append(str(Path(f).relative_to(J)).replace('\\', '/'))
(ICI / 'urls_3.txt').write_text(','.join(urls))
print('BORDURES LARGES %d triangles retirés dans %d fichiers' % (tot, len(urls)))
