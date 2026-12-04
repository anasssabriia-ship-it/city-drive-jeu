"""Point 1 + #22 #23 (2026-11-24, « le sol de la mosquée doit couvrir tout le trottoir jusqu'à la fin sauf s'il y a un autre
sol ; j'ai tracé 22 et 23 pour le sol de la mosquée, il doit aller jusque-là, tu t'arrêtes au trottoir sinon ») :
  - sol gris (M_8i8j9i : terrain, places et chemins piétons des tuiles, PAS les trottoirs des rues) relié au sol de la mosquée
    (M_9exyim) dans un rayon de 80 m : devient sol de la mosquée -> il s'arrête aux trottoirs ;
  - le long de la mer, entre l'esplanade et les traits #22 (est) et #23 (ouest) : trottoirs compris ;
  - jamais sur la chaussée, la végétation ni les autres sols posés (promenade).
Suite (« va jusqu'à la fin du trottoir ») : les trottoirs qui bordent ce sol aussi, jusqu'à la bordure.
Calque posé 1,2 cm au-dessus (M_9exyim, UV = m / 16 comme les tuiles) -> assets/grand_chantier/sol_mosquee.glb.
    python tools/grand_chantier/sol_mosquee.py"""
from pathlib import Path
import json, struct, sys
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, box
from scipy.spatial import cKDTree
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import A
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); from glbw import ecrire, vers_le_haut
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text()); J = Path('C:/dev/game')
CADRE = box(-140, -620, 470, -100)
def lire(f):
    d = Path(f).read_bytes(); n = struct.unpack('<I', d[12:16])[0]; Jd = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    def acc(i, k):
        a = Jd['accessors'][i]; v = Jd['bufferViews'][a['bufferView']]; o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        dt = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: '<u1'}[a['componentType']]
        return np.frombuffer(d[o:o + a['count'] * k * np.dtype(dt).itemsize], dt).reshape(-1, k)
    for nd in Jd['nodes']:
        if 'mesh' not in nd: continue
        M = np.array(nd.get('matrix', [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])).reshape(4, 4)
        for p in Jd['meshes'][nd['mesh']]['primitives']:
            P = acc(p['attributes']['POSITION'], 3).astype(float) @ M[:3, :3] + M[3, :3]
            I = acc(p['indices'], 1).reshape(-1, 3).astype(int); I = I[I[:, 0] != I[:, 1]]
            yield nd['name'], Jd['materials'][p['material']]['name'], P, I
S = {k: [] for k in ('sol', 'mosquee', 'trottoir', 'route', 'autre')}; HP = []; HT = []
for t in man['tuiles']:
    b = t['bornes']
    if not CADRE.intersects(box(b[0], b[2], b[1], b[3])): continue
    o = np.array(t['origine'], float)
    for nom, mat, P, I in lire(EX / t['fichier']):
        P = P + o; tr = [Polygon(P[x][:, [0, 2]]) for x in I]; tr = [g for g in tr if g.is_valid and g.area > 1e-4 and g.intersects(CADRE)]
        if not tr: continue
        if 'roads_' in nom: S['route'] += tr
        elif mat == 'M_9exyim': S['mosquee'] += tr; HP.append(P)
        elif nom == 'sidewalks' and mat == 'M_8i8j9i':
            plat = [g for g, x in zip([Polygon(P[x][:, [0, 2]]) for x in I], I) if g.is_valid and g.area > 1e-4 and g.intersects(CADRE) and np.ptp(P[x][:, 1]) < 0.03]
            S['trottoir'] += plat; HT.append(P[np.unique(I)])
        elif mat == 'M_8i8j9i': S['sol'] += tr; HP.append(P)
        elif nom == 'sidewalks': S['trottoir'] += tr
        else: S['autre'] += tr
U = {k: shapely.union_all(v).buffer(0.02) if v else Polygon() for k, v in S.items()}
# autres sols posés (promenade, jardin de la mosquée...) : jamais recouverts
for r in man['reperes']:
    if any(k in r['url'] for k in ('promenade.glb', 'zone_mosquee/jardin')):
        from glb_outils import GLB
        for node, prim, P, ids in GLB(J / r['url']).geometry((0, 0, 0)):
            P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
            tr = [Polygon(P[x][:, [0, 2]]) for x in I]; tr = [g for g in tr if g.is_valid and g.area > 1e-4 and g.intersects(CADRE)]
            if tr: U['autre'] = U['autre'].union(shapely.union_all(tr))
interdit = U['route'].union(U['autre'].difference(U['mosquee'].union(U['sol'])))
# 1) sol gris relié à la mosquée (s'arrête aux trottoirs)
sol = U['sol'].difference(U['trottoir']).difference(interdit).intersection(U['mosquee'].buffer(80))
garde = [g for g in getattr(sol, 'geoms', [sol]) if g.geom_type == 'Polygon' and g.buffer(0.3).intersects(U['mosquee'])]
# 2) bandes de bord de mer jusqu'aux traits #22 et #23 : tout le sol gris, trottoirs compris
l22, l23 = LineString(A['22']['pts']), LineString(A['23']['pts'])
est = Polygon([(225, -500), (A['22']['pts'][0][0], -500), *A['22']['pts'], (A['22']['pts'][1][0], -395), (225, -395)])
ouest = Polygon([(A['23']['pts'][0][0], A['23']['pts'][0][1] - 40), (-95, A['23']['pts'][0][1] - 40), (-95, A['23']['pts'][1][1]), *A['23']['pts'][::-1]][:-1] + [A['23']['pts'][0]]).buffer(0)
bandes = U['sol'].union(U['trottoir']).intersection(est.union(ouest)).difference(interdit)
# limites : rien à l'est du trait #22 (ni de son prolongement vers le sud, x 300 : l'îlot d'immeubles), rien sous la mosquée
(x22a, y22a), (x22b, y22b) = A['22']['pts']
limite = Polygon([(-200, -700), (x22a + (y22a + 700) * (x22b - x22a) / (y22b - y22a) * -1 if False else x22a, -700), (x22a, y22a), (x22b, y22b), (300, -395), (300, -50), (-200, -50)])
mosquee_bat = box(-153, -550, 224, -356)
Z = shapely.union_all(garde + [bandes]).intersection(limite).difference(mosquee_bat)
# (2026-11-24, « va jusqu'à la fin du trottoir ») : les trottoirs qui bordent ce sol, jusqu'à la bordure (chaussée exclue)
tr_ = U['trottoir'].difference(interdit).intersection(limite).difference(mosquee_bat)
ZT = shapely.union_all([g for g in getattr(tr_, 'geoms', [tr_]) if g.geom_type == 'Polygon' and g.buffer(0.5).intersects(Z.union(U['mosquee']))]).intersection(U['mosquee'].buffer(120)).intersection(Z.union(U['mosquee']).buffer(6.0))   # (côté esplanade seulement)
Z = Z.difference(ZT.buffer(0.05)).difference(U['mosquee'].buffer(-0.05)).buffer(-0.02).buffer(0.02)
Z = shapely.union_all([g for g in getattr(Z, 'geoms', [Z]) if g.geom_type == 'Polygon' and g.area > 0.5])
HP = np.vstack(HP); HT = np.vstack(HT); kds = {0: (cKDTree(HP[:, [0, 2]]), HP), 1: (cKDTree(HT[:, [0, 2]]), HT)}
Pm = []; Im = []
for zone_, src in ((Z, 0), (ZT, 1)):                   # (sol et trottoirs à part : chacun à sa hauteur)
  kd, HH = kds[src]
  def h(x, y):
    d, j = kd.query((x, y), 3); return float(HH[j, 1].max())
  for g in getattr(zone_, 'geoms', [zone_]):
    if g.geom_type != 'Polygon': continue
    x0, y0, x1, y1 = g.bounds
    for xx in np.arange(x0, x1, 4.0):
        for yy in np.arange(y0, y1, 4.0):
            c = box(xx, yy, xx + 4, yy + 4).intersection(g)
            for cc in getattr(c, 'geoms', [c]):
                if cc.geom_type != 'Polygon' or cc.area < 1e-3: continue
                for tr in shapely.constrained_delaunay_triangles(cc).geoms:
                    q = np.array(tr.exterior.coords)[:3]; k0 = len(Pm); Pm += [(x, h(x, y) + 0.012, y) for x, y in q]; Im.append((k0, k0 + 1, k0 + 2))
Pm = np.array(Pm); Im = vers_le_haut(Pm, np.array(Im))
ecrire(J / 'assets/grand_chantier/sol_mosquee.glb', [('M_9exyim', Pm, Im, np.c_[Pm[:, 0], Pm[:, 2]] / 16, None)], 'grand_chantier_sol_mosquee')
Z = Z.union(ZT)
json.dump([np.array(g.exterior.coords).round(2).tolist() for g in getattr(Z, 'geoms', [Z]) if g.geom_type == 'Polygon'], open(ICI / 'sol_mosquee.json', 'w'))
print('trottoirs : %.0f m2' % ZT.area)
print('sol de la mosquée : %.0f m2 ajoutés (%.0f relié, %.0f bandes #22/#23), %d triangles' % (Z.area, shapely.union_all(garde).area if garde else 0, bandes.area, len(Im)))
