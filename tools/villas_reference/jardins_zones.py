"""Jardins des villas des zones tracées (villas_zones_rouges_20261119/plan_parcelles.pkl, 2 244 parcelles) plantés comme la
planche de référence : une couronne de palmiers des Canaries le long de la clôture (tous les ~6,5 m, à 1,6 m du bord),
un buisson doré au pied d'un palmier sur deux, un pin de Norfolk côté rue (2 parcelles sur 3).
Rien devant le portail (4,5 m), rien à moins de 2,5 m de la maison, rien à moins de 4 m d'un palmier déjà planté.
Ajoute les groupes « tree_villa_zones » à C:/dev/Casa/Donnees/instances.bin (retire ceux d'une passe précédente).
    python tools/villas_reference/jardins_zones.py"""
from pathlib import Path
import pickle, ast, math, struct, collections, sys
import numpy as np, shapely
from shapely.geometry import shape, Point
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent)); from haies_taillees import lire
R = Path(r'C:\dev\game\resultats_codex\villas_zones_rouges_20261119'); BIN = Path(r'C:\dev\Casa\Donnees\instances.bin')
SORTE = 'tree_villa_zones'

def appliquer(chemin=BIN):
    vs = pickle.loads((R / 'plan_parcelles.pkl').read_bytes())['placed']
    tete, groupes = lire(chemin.read_bytes()); groupes = [g for g in groupes if g[0][1] != SORTE]
    P = [m[:, 9:11] / 100 for (nm, so), m in groupes if nm in ('SM_ClotureJardin_PalmierCanaries', 'SM_I_w0wk67') and len(m)]
    deja = cKDTree(np.concatenate(P)) if P else None
    rng = np.random.default_rng(2011); N = collections.defaultdict(list); st = collections.Counter()
    def ev(x): return ast.literal_eval(x) if isinstance(x, str) else x
    for v in vs:
        parc = shape(ev(v['parcel'])); maison = shape(ev(v['body_rectangle'])).buffer(2.5)
        g = ev(v['gate']); porte = Point(g['center']) if g else None
        z = ev(v['location_unreal_cm'])[2] / 100
        anneau = parc.buffer(-1.6)
        if anneau.is_empty or anneau.geom_type != 'Polygon': continue
        L = anneau.exterior.length; n = max(3, int(L / 6.5)); d0 = rng.uniform(0, L / n)
        pris = []
        for k in range(n):
            q = anneau.exterior.interpolate(d0 + k * L / n); x, y = q.x + rng.normal(0, .3), q.y + rng.normal(0, .3)
            if maison.contains(Point(x, y)) or (porte and porte.distance(Point(x, y)) < 4.5): continue
            if deja is not None and deja.query_ball_point((x, y), 4.0): continue
            s = rng.uniform(1.0, 1.45); N['SM_ClotureJardin_PalmierCanaries'].append([x, y, z, rng.uniform(-180, 180), s, s, s * rng.uniform(.9, 1.1)]); pris.append((x, y))
            if rng.random() < .5:
                t = rng.uniform(0, 2 * math.pi); r = rng.uniform(.8, 1.6); kk = rng.uniform(.8, 1.2)
                N['SM_ClotureJardin_BuissonDore'].append([x + r * math.cos(t), y + r * math.sin(t), z, rng.uniform(-180, 180), kk, kk, kk])
        st['palmiers'] += len(pris)
        if porte and rng.random() < .67:                                   # pin de Norfolk côté rue, à côté du portail
            c = np.array(g['center']); u = np.array(g['u']); w = np.array(g['inward'])
            for _ in range(10):
                q = c + w * rng.uniform(3, 5) + u * rng.choice([-1, 1]) * rng.uniform(6, 10)
                if anneau.contains(Point(q)) and not maison.contains(Point(q)):
                    k = rng.uniform(.6, .85); N['SM_ClotureJardin_PinNorfolk'].append([q[0], q[1], z, rng.uniform(-180, 180), k, k, k]); st['pins'] += 1; break
    for nom, rows in N.items():
        a = np.array(rows); t = np.radians(a[:, 3]); c, s = np.cos(t), np.sin(t); m = np.zeros((len(a), 12), '<f4')
        m[:, 0] = a[:, 4] * c; m[:, 1] = a[:, 4] * s; m[:, 3] = -a[:, 5] * s; m[:, 4] = a[:, 5] * c; m[:, 8] = a[:, 6]; m[:, 9:12] = a[:, :3] * 100
        groupes.append(([nom, SORTE], m))
    out = bytearray(tete); struct.pack_into('<I', out, 8, len(groupes))
    for noms, m in groupes:
        for t_ in noms: b = t_.encode(); out += struct.pack('<H', len(b)) + b
        out += struct.pack('<I', len(m)) + m.astype('<f4').tobytes()
    chemin.write_bytes(out); st['buissons'] = len(N['SM_ClotureJardin_BuissonDore']); print('jardins des zones :', dict(st)); return st

if __name__ == '__main__': appliquer()
