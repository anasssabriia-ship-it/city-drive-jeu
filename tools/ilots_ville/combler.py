"""Îlots retirés, 2e passe (2026-11-24, captures ilots_ville_20261124/planche2.jpg) :
  1) les îlots en anneau (712 sur 2 232) avaient un trou où seul le terrain restait visible (triangle, bandes) :
     trous couverts d'asphalte à la hauteur de la chaussée voisine -> assets/ilots_ville/trous_<bloc>.glb (M_102865n) ;
  2) marquages en jeu (assets/marquages_lisses, assets/marquages_arrondis, coordonnées monde) autour des îlots retirés :
     un morceau de marquage (composante connexe) dont plus de 30 % de la surface est à moins de 1,5 m de l'îlot est
     retiré entier (lignes de bord, chevrons), les autres sont seulement coupés sur l'îlot (sauvegarde .avant_ilots_20261124).
     -> urls_2.txt (GLB à réimporter)
    python tools/ilots_ville/combler.py"""
from pathlib import Path
import json, sys, collections, glob
import numpy as np, shapely
from shapely.geometry import shape, Polygon
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ICI = Path(__file__).parent; J = Path('C:/dev/game')
sys.path.insert(0, str(J / 'tools/grand_chantier')); from glb_outils import GLB, degenerer
sys.path.insert(0, str(J / 'tools/presque_gratuit')); from glbw import ecrire, vers_le_haut
EX = J / 'export_unreal'; man = json.loads((EX / 'manifeste.json').read_text())
OUT = J / 'assets/ilots_ville'
I = json.loads((ICI / 'ilots.json').read_text())
garder = shapely.union_all([Polygon(v['poly']).buffer(2) for v in json.loads((J / 'tools/grand_chantier/ilots_1_2.json').read_text()).values()])
ab = [o for o in I if o['classe'] == 'absurde' and not (o['circ'] >= 0.75 and o['aire'] >= 8) and not shape(o['poly']).intersects(garder)]
tuiles = {Path(t['fichier']).stem: t for t in man['tuiles']}
# --- 1) trous ---
par_tuile = collections.defaultdict(list)
for o in ab:
    g = shape(o['poly'])
    for h in getattr(g, 'interiors', []): par_tuile[o['tuile']].append(Polygon(h).buffer(0.35))
blocs = collections.defaultdict(lambda: ([], [])); n_tr = 0
for k, polys in sorted(par_tuile.items()):
    t = tuiles[k]; o = np.array(t['origine'], float); RP = []
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower()
        if 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian')):
            P = np.asarray(P, float) + o; Ix = np.asarray(ids).reshape(-1, 3); RP.append(P[np.unique(Ix)])
    if not RP: continue
    RP = np.vstack(RP); kd = cKDTree(RP[:, [0, 2]]); H = shapely.union_all(polys)
    b = (int(o[0] // 2000), int(o[2] // 2000)); Pm, Im = blocs[b]
    for g in getattr(H, 'geoms', [H]):
        if g.geom_type != 'Polygon' or g.area < 0.05: continue
        for tr in shapely.constrained_delaunay_triangles(g).geoms:
            if not tr.representative_point().within(g.buffer(0.01)): continue
            q = np.array(tr.exterior.coords)[:3]; d, j = kd.query(q, 4); w = 1 / (d + 0.05); y = (RP[j, 1] * w).sum(1) / w.sum(1) + 0.003
            k0 = len(Pm); Pm.extend(np.c_[q[:, 0], y, q[:, 1]].tolist()); Im.append((k0, k0 + 1, k0 + 2)); n_tr += 1
urls = []
for (bx, bz), (Pm, Im) in blocs.items():
    if not Im: continue
    P = np.array(Pm); Ix = vers_le_haut(P, np.array(Im)); nom = 'trous_%d_%d' % (bx, bz)
    ecrire(OUT / (nom + '.glb'), [('M_102865n', P, Ix, P[:, [0, 2]] / 4, None)], 'ilots_ville_' + nom); urls.append('assets/ilots_ville/%s.glb' % nom)
print('TROUS %d triangles, %d maillages' % (n_tr, len(urls)))
# --- 2) marquages ---
Z = shapely.union_all([Polygon(shape(o['poly']).exterior) for o in ab]); Zi = Z.buffer(0.2); Zp = Z.buffer(1.5)
shapely.prepare(Zi); shapely.prepare(Zp); bz = Zp.bounds; n_m = 0
for f in sorted(glob.glob(str(J / 'assets/marquages_lisses/m_*.glb')) + glob.glob(str(J / 'assets/marquages_arrondis/m_*.glb'))):
    def choisir(node, P, Ix):
        c = P[Ix].mean(1)
        if c[:, 0].max() < bz[0] or c[:, 0].min() > bz[2] or c[:, 2].max() < bz[1] or c[:, 2].min() > bz[3]: return None
        dans = shapely.contains_xy(Zi, c[:, 0], c[:, 2]); pres = shapely.contains_xy(Zp, c[:, 0], c[:, 2])
        if not pres.any(): return None
        e = np.r_[Ix[:, 0], Ix[:, 1], Ix[:, 0]]; e2 = np.r_[Ix[:, 1], Ix[:, 2], Ix[:, 2]]; nv = len(P)
        _, lab = connected_components(coo_matrix((np.ones(len(e)), (e, e2)), shape=(nv, nv)), directed=False)
        comp = lab[Ix[:, 0]]; v = P[Ix]; aire = 0.5 * np.abs(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])[:, 1])
        tot = np.bincount(comp, aire); pr = np.bincount(comp, aire * pres, minlength=len(tot))
        entier = (pr / np.maximum(tot, 1e-9)) > 0.3
        return (entier[comp] & pres) | dans | (entier[comp])
    k = degenerer(f, choisir, sauvegarde='.avant_ilots_20261124')
    if k: n_m += k; urls.append(str(Path(f).relative_to(J)).replace('\\', '/')); print('  ', Path(f).parent.name, Path(f).name, k)
print('MARQUAGES %d triangles retirés, %d fichiers' % (n_m, len(urls)))
(ICI / 'urls_2.txt').write_text(','.join(urls))
