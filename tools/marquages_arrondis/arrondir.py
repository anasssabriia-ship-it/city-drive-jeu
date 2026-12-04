"""Marquages : seulement les angles aigus arrondis (2026-11-16, l'utilisateur : « reviens à la version précédente, je veux
juste que les lignes où il y a un angle aigu deviennent courbées »).
Pour chaque tuile (export_unreal/tuiles, marquages actuels) : les triangles de peinture sont réunis en traits ; pour un trait
continu et mince (largeur < 0,4 m), on retrouve son axe ; s'il tourne de plus de 25° en un point, l'angle est remplacé par
un arc (rayon jusqu'à 4 m), le trait est refait à la même largeur. Tout le reste (pointillés, flèches, passages piétons,
traits droits, croisements) est gardé tel quel. Les tuiles qui ont au moins un angle arrondi sont réécrites en GLB par
carré de 2 km (assets/marquages_arrondis), leurs anciens marquages seront masqués dans Unreal (tools/unreal/marquages_lisses.py
avec CASA_MARQ=assets/marquages_arrondis).
    python tools/marquages_arrondis/arrondir.py"""
import json, struct, os, glob, math, sys
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'marquages_lisses'))
EXP = r'C:\dev\game\export_unreal'; OUT = r'C:\dev\game\assets\marquages_arrondis'
SEUIL = math.radians(25)          # coudes arrondis
DETECTE = math.radians(40)        # (un trait n'est refait que s'il a au moins un vrai angle, > 40°)

def lire(f):
    d = open(f, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    def acc(i, dt, k):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(d[o:o + a['count'] * k * np.dtype(dt).itemsize], dt).reshape(-1, k)
    tris = []
    for nd in J['nodes']:
        if 'mesh' not in nd or not nd.get('name', '').startswith('markings'): continue
        for p in J['meshes'][nd['mesh']]['primitives']:
            P = acc(p['attributes']['POSITION'], '<f4', 3).astype(float)
            ia = J['accessors'][p['indices']]; I = acc(p['indices'], '<u2' if ia['componentType'] == 5123 else '<u4', 1).reshape(-1, 3).astype(int)
            I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
            tris.append(P[I])
    return np.concatenate(tris) if tris else np.zeros((0, 3, 3))

def arc(a, b, c, r=4.0):
    d1 = (b - a) / np.linalg.norm(b - a); d2 = (c - b) / np.linalg.norm(c - b)
    ang = math.acos(max(-1, min(1, d1 @ d2)))
    if ang < SEUIL: return [b]
    r = min(r, .45 * min(np.linalg.norm(b - a), np.linalg.norm(c - b)) / math.tan(ang / 2)); k = r * math.tan(ang / 2)
    t1 = b - d1 * k; sg = 1 if d1[0] * d2[1] - d1[1] * d2[0] > 0 else -1; nrm = np.array([-d1[1], d1[0]]) * sg; ctr = t1 + nrm * r
    a1 = math.atan2(*(t1 - ctr)[::-1]); a2 = math.atan2(*(b + d2 * k - ctr)[::-1]); da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    n = max(3, int(abs(da) * r / .25)); return [ctr + r * np.array([math.cos(a1 + da * j / n), math.sin(a1 + da * j / n)]) for j in range(n + 1)]

def axe(poly, w):
    """Axe d'un trait mince : le bord du noyau est coupé en deux moitiés de même longueur ; les deux bouts sont choisis
    pour que les deux moitiés se suivent au plus près (un V aigu avait ses deux pointes plus proches que la pointe du V)."""
    core = poly.buffer(-(w / 2 - .015), join_style=2)
    if core.is_empty or core.geom_type != 'Polygon' or len(core.interiors): return None
    ring = core.exterior; P = ring.length
    c = np.array(ring.coords)[:-1]
    if len(c) < 4: return None
    pt = lambda S: shapely.get_coordinates(shapely.line_interpolate_point(ring, np.asarray(S) % P)).reshape(np.shape(S) + (2,))
    S0 = shapely.line_locate_point(ring, shapely.points(c)); t = np.linspace(0, P / 2, 60)
    E = np.linalg.norm(pt(S0[:, None] + t) - pt(S0[:, None] - t), axis=2).max(1)
    k = E.argmin(); s0 = S0[k]
    if E[k] > 3 * w: return None
    t = np.linspace(0, P / 2, max(20, int(P / 2 / .1)))
    A = pt(s0 + t); B = pt(s0 - t)
    return LineString((A + B) / 2).simplify(.25)   # (assez pour que les segments autour d'un coin soient longs : arcs de vrai rayon)

def traiter(tris):
    """-> liste de (polygone 2D, change) pour tous les traits de la tuile."""
    # traits = triangles reliés par des sommets communs (deux lignes qui se croisent restent deux traits)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, vid = np.unique(np.round(tris[:, :, [0, 2]].reshape(-1, 2), 3), axis=0, return_inverse=True); vid = vid.reshape(-1, 3)
    nt = len(tris); nv = vid.max() + 1
    M = coo_matrix((np.ones(3 * nt), (np.repeat(np.arange(nt), 3), vid.ravel())), shape=(nt, nv)).tocsr()
    nc, lab = connected_components(M @ M.T, directed=False)
    T = [Polygon(t[:, [0, 2]]) for t in tris]
    G = []
    for k in range(nc):
        u = shapely.union_all([T[i].buffer(.004) for i in np.flatnonzero(lab == k) if T[i].area > 1e-6])
        if not u.is_empty: G += list(getattr(u.buffer(-.004), 'geoms', [u.buffer(-.004)]))
    sortie = []; n = 0
    for g in G:
        if g.is_empty or g.area < 1e-4: continue
        w = 2 * g.area / max(g.length, 1e-6)
        if w > .4 or g.length < 6: sortie.append((g, False)); continue
        core = g.buffer(-(w / 2 - .015), join_style=2) if len(g.interiors) == 1 else None
        if core is not None and not core.is_empty and core.geom_type == 'Polygon' and len(core.interiors) == 1:   # anneau (îlot)
            r = np.array(core.exterior.coords)[:-1]; r2 = np.array(core.interiors[0].coords)[:-1]
            if len(r) < 3: sortie.append((g, False)); continue
            r = np.array(LineString(np.vstack([r, r[:1]])).simplify(.03).coords)[:-1]
            d = np.diff(np.vstack([r, r[:1]]), axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
            ang = np.arccos(np.clip((d * np.roll(d, 1, axis=0)).sum(1), -1, 1))
            if ang.max() < DETECTE: sortie.append((g, False)); continue
            q = []
            for k in range(len(r)): q += arc(r[k - 1], r[k], r[(k + 1) % len(r)])
            mil = shapely.LinearRing(q).buffer(-.015)                # (bord extérieur du noyau -> axe du trait)
            if mil.is_empty or mil.geom_type != 'Polygon': sortie.append((g, False)); continue
            ng = mil.exterior.buffer(w / 2, join_style=1, quad_segs=6)
            if ng.is_empty or abs(ng.area - g.area) > .5 * g.area: sortie.append((g, False)); continue
            sortie.append((ng, True)); n += 1; continue
        if len(g.interiors) > 1: sortie.append((g, False)); continue
        L = axe(g, w)        # (trait ouvert, ou « anneau » dont les deux bouts se touchent seulement)
        if L is None or L.length < 3: sortie.append((g, False)); continue
        p = np.array(L.coords)
        if len(p) < 3: sortie.append((g, False)); continue
        d = np.diff(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
        ang = np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))
        if ang.max() < DETECTE: sortie.append((g, False)); continue
        q = [p[0]]
        for k in range(1, len(p) - 1): q += arc(p[k - 1], p[k], p[k + 1])
        q.append(p[-1])
        ng = LineString(q).buffer(w / 2, cap_style=2, join_style=1, quad_segs=6)
        if ng.is_empty or abs(ng.area - g.area) > .5 * g.area: sortie.append((g, False)); continue
        sortie.append((ng, True)); n += 1
    return sortie, n

def tri3d(sortie, tris):
    Vo = tris.reshape(-1, 3); arbre = cKDTree(Vo[:, [0, 2]])
    V = []; I = []
    for g, _ in sortie:
        for t in getattr(shapely.constrained_delaunay_triangles(g), 'geoms', []):
            q = np.array(t.exterior.coords)[:3]
            if not g.buffer(1e-3).contains(Polygon(q).representative_point()): continue
            _, k = arbre.query(q); y = Vo[k, 1]
            if np.cross(q[1] - q[0], q[2] - q[0]) > 0: q = q[::-1]; y = y[::-1]   # (face vers le haut en glTF : y haut)
            o = len(V); V += [[x, yy, z] for (x, z), yy in zip(q, y)]; I.append([o, o + 1, o + 2])
    return np.array(V, np.float32), np.array(I, np.uint32)

if __name__ == '__main__':
    from extraire import ecrire                     # (l'écrivain GLB des marquages lissés)
    os.makedirs(OUT, exist_ok=True); cases = {}; tuiles = []; total = 0
    for f in sorted(glob.glob(os.path.join(EXP, 'tuiles', 'tile_*.glb'))):
        tris = lire(f)
        if not len(tris): continue
        sortie, n = traiter(tris)
        if not n: continue
        V, I = tri3d(sortie, tris)
        if not len(I): continue
        total += n; tuiles.append(os.path.basename(f)[:-4])
        c = V[I].mean(1); kx = np.floor(c[:, 0] / 2000).astype(int); kz = np.floor(c[:, 2] / 2000).astype(int)
        for k in set(zip(kx, kz)):
            m = (kx == k[0]) & (kz == k[1]); sub = I[m]; u, inv = np.unique(sub, return_inverse=True)
            cases.setdefault(k, []).append((V[u], inv.reshape(-1, 3).astype(np.uint32)))
        print(os.path.basename(f), n, 'angles arrondis', flush=True)
    for k, L in sorted(cases.items()): ecrire(os.path.join(OUT, 'm_%d_%d.glb' % k), L)
    json.dump({'tuiles': tuiles, 'glb': ['assets/marquages_arrondis/m_%d_%d.glb' % k for k in sorted(cases)]}, open(os.path.join(OUT, 'tuiles.json'), 'w'))
    print(len(tuiles), 'tuiles,', total, 'traits arrondis,', len(cases), 'GLB')
