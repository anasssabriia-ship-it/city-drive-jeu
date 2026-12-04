"""Salle de sport (2026-11-24, « remplace les arbres et plantes avec ce qu'on a déjà ») : repère la végétation du modèle Hi3D.
Le maillage est en 1 054 morceaux (composantes connexes). Végétation =
  - morceaux verts (> 30 % des faces de couleur verte sur la texture) ;
  - morceaux contenus dans la boîte d'un morceau vert (troncs, revers des palmes), sauf ceux qui s'étendent loin (clôture).
Chaque plante = groupe de morceaux de végétation qui se touchent (boîtes) -> position au sol, hauteur, largeur, type
(palmier si haute et étroite au pied, sinon arbuste).
    python tools/salle_sport/vegetation.py   (après extraire.py)  -> masque.npy (faces à retirer), plantes.json"""
import json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
D = 'C:/dev/game/tools/salle_sport/'
d = np.load(D + 'source.npz'); V, T, C = d['V'], d['T'], d['C']
nv = len(V); e = np.r_[T[:, 0], T[:, 1]]; f = np.r_[T[:, 1], T[:, 2]]
n, lab = connected_components(coo_matrix((np.ones(len(e), np.int8), (e, f)), shape=(nv, nv)), directed=False)
comp = lab[T[:, 0]]; cnt = np.bincount(comp, minlength=n)
r, g, b = C[:, 0], C[:, 1], C[:, 2]; vert = (g > r * 1.08) & (g > b * 1.08)
vf = np.bincount(comp, vert, minlength=n) / np.maximum(cnt, 1)
lo = np.full((n, 3), 9.0); hi = np.full((n, 3), -9.0)
P = V[T].reshape(-1, 3); cc = np.repeat(comp, 3)
for k in range(3):
    np.minimum.at(lo[:, k], cc, P[:, k]); np.maximum.at(hi[:, k], cc, P[:, k])
ext = hi - lo
moy = np.stack([np.bincount(comp, C[:, j], minlength=n) for j in range(3)], 1) / np.maximum(cnt, 1)[:, None]
blanc = (moy.min(1) > 0.45) & (moy.max(1) - moy.min(1) < 0.08)                 # clôture / portillons blancs
mince = np.minimum(ext[:, 0], ext[:, 1]) < 0.006                                # panneaux (clôture, portillons)
sol = (ext[:, 2] < 0.008) & (np.maximum(ext[:, 0], ext[:, 1]) > 0.05)            # massifs / pelouses plats : gardés
veg = (vf > 0.30) & (cnt >= 20) & ~sol
cour = np.nonzero(veg & (lo[:, 2] > -0.12))[0]                                  # couronnes de palmiers (en hauteur)
for _ in range(2):                                                               # 2 passes : revers des palmes, puis troncs
    vv = np.nonzero(veg)[0]
    for k in np.nonzero(~veg & ~sol & (cnt > 0))[0]:
        if max(ext[k, 0], ext[k, 1]) > 0.09: continue                         # trop long : clôture, bâtiment
        # recouvrement de boîte avec une plante (part du volume du morceau)
        i0 = np.maximum(lo[vv], lo[k]); i1 = np.minimum(hi[vv], hi[k]); iv = np.prod(np.clip(i1 - i0, 0, None), 1)
        if (blanc[k] or mince[k]) and lo[k, 2] < -0.12: continue                 # clôture au sol : jamais par recouvrement
        if (iv / max(np.prod(ext[k] + 1e-6), 1e-12)).max() > 0.5: veg[k] = True; continue
        # tronc (avec les palmes basses) ou revers de palmes en hauteur : centre dans l'emprise d'une couronne (+1 cm),
        # et soit haut (sol -> couronne), soit lui-même en hauteur
        if len(cour):
            cx, cy = (lo[k, 0] + hi[k, 0]) / 2, (lo[k, 1] + hi[k, 1]) / 2
            dans = (lo[cour, 0] - 0.01 <= cx) & (cx <= hi[cour, 0] + 0.01) & (lo[cour, 1] - 0.01 <= cy) & (cy <= hi[cour, 1] + 0.01)
            tronc = ext[k, 2] > 0.12 and hi[k, 2] >= (lo[cour[dans], 2].min() - 0.03 if dans.any() else 9)
            if dans.any() and (tronc or lo[k, 2] > -0.06): veg[k] = True
# petits morceaux au sol dans les bandes plantées, hors des façades (|x| > 0,255) : arbustes gris-vert, pots
cxk = (lo[:, 0] + hi[:, 0]) / 2
veg |= (np.abs(cxk) > 0.255) & (np.maximum(ext[:, 0], ext[:, 1]) < 0.06) & (lo[:, 2] < -0.13) & (cnt >= 20) & ~sol & ~blanc & ~mince
# plantes = groupes de morceaux de végétation dont les boîtes se touchent
ix = np.nonzero(veg)[0]; m = len(ix); A = np.zeros((m, m), bool)
for a in range(m):
    A[a] = np.all(lo[ix] <= hi[ix[a]] + 0.002, 1) & np.all(lo[ix[a]] <= hi[ix] + 0.002, 1)
ng, gl = connected_components(coo_matrix(A), directed=False)
z_sol = V[:, 2].min(); plantes = []
for g_ in range(ng):
    ks = ix[gl == g_]; l = lo[ks].min(0); h = hi[ks].max(0); nt = int(cnt[ks].sum())
    if nt < 200: continue
    haut, larg = h[2] - z_sol, max(h[0] - l[0], h[1] - l[1])
    plantes.append(dict(x=float((l[0] + h[0]) / 2), y=float((l[1] + h[1]) / 2), z=float(l[2]), haut=float(haut), larg=float(larg), tri=nt,
                        type='palmier' if haut > 0.09 else 'arbuste'))
masque = veg[comp]
# massifs soudés à leurs arbustes (morceau vert > 15 cm de long) : seules les faces vertes et les tiges au-dessus du lit sont retirées
zc = V[T][:, :, 2].mean(1)
for k in np.nonzero(veg & (np.maximum(ext[:, 0], ext[:, 1]) > 0.08) & (lo[:, 2] < -0.165))[0]:
    f = comp == k; surf = np.percentile(zc[f], 30)                               # surface du lit (pelouse / terre)
    masque[f] = vert[f] & (zc[f] > surf + 0.003)                               # la clôture blanche soudée au lit reste
np.save(D + 'masque.npy', masque)
json.dump(dict(z_sol=float(z_sol), plantes=plantes), open(D + 'plantes.json', 'w'), indent=1)
print('VEGETATION %d morceaux, %d triangles (%.0f %%), %d plantes : %d palmiers, %d arbustes' % (
    veg.sum(), masque.sum(), 100 * masque.mean(), len(plantes), sum(p['type'] == 'palmier' for p in plantes), sum(p['type'] == 'arbuste' for p in plantes)))
# --- positions des plantes de remplacement (2026-11-24) ---
# palmiers : couronnes (morceaux verts en hauteur) regroupées à 4 cm près -> centre ; arbustes : morceaux de végétation
# au sol (haut < -0,10) regroupés à 2 cm près -> centre et largeur.
from scipy.cluster.hierarchy import fcluster, linkage
def grouper(ks, eps):
    if len(ks) < 2: return [list(ks)]
    c = np.c_[(lo[ks, 0] + hi[ks, 0]) / 2, (lo[ks, 1] + hi[ks, 1]) / 2]
    g = fcluster(linkage(c, 'single'), eps, 'distance'); return [list(ks[g == u]) for u in np.unique(g)]
cour = np.nonzero(veg & (vf > 0.3) & (lo[:, 2] > -0.06))[0]
palm = []
for ks in grouper(cour, 0.04):
    ks = np.array(ks); w = cnt[ks]
    palm.append(dict(x=float(np.average((lo[ks, 0] + hi[ks, 0]) / 2, weights=w)), y=float(np.average((lo[ks, 1] + hi[ks, 1]) / 2, weights=w)),
                     haut=float(hi[ks, 2].max() - z_sol), larg=float(max((hi[ks, :2].max(0) - lo[ks, :2].min(0))))))
bas = np.nonzero(veg & (hi[:, 2] < -0.10) & (cnt >= 50))[0]
arb = []
for ks in grouper(bas, 0.02):
    ks = np.array(ks)
    if cnt[ks].sum() < 400: continue
    l, h = lo[ks].min(0), hi[ks].max(0)
    arb.append(dict(x=float((l[0] + h[0]) / 2), y=float((l[1] + h[1]) / 2), haut=float(h[2] - z_sol), larg=float(max(h[:2] - l[:2]))))
json.dump(dict(z_sol=float(z_sol), palmiers=palm, arbustes=arb), open(D + 'plantes.json', 'w'), indent=1)
print('REMPLACEMENT %d palmiers, %d arbustes' % (len(palm), len(arb)))
