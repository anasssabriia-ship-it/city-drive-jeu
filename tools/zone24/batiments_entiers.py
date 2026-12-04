"""Bâtiments entiers (2026-11-27) : l'utilisateur voyait des toits qui flottent et des bouts d'immeubles après un retrait.
Cause : retirer.py décidait morceau par morceau (composante connexe d'UN nœud) ; un immeuble est fait de plusieurs
morceaux (murs, dalle de toit, étages, édicules, et, dans les blocs zerktouni, un nœud par matériau : white / cream /
glass / deco...). Un morceau de toit à moins de 40 % dans la zone restait alors que ses murs partaient.
Ici : tous les morceaux de TOUT le fichier (tous nœuds) près de la zone, regroupés en bâtiments (emprises au sol qui se
recouvrent à 60 %, petits morceaux rattachés au bâtiment voisin) ; un bâtiment part dès qu'un de ses morceaux part
(règle d'avant par morceau : >= 40 % de son emprise dans la zone).
    masques(fichier, Z, filtre_noeud, origine) -> {(nom du nœud, n-ième primitive non vide de ce nœud): masque de triangles}"""
import numpy as np, shapely
from shapely.geometry import MultiPoint
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import sys
sys.path.insert(0, 'C:/dev/game/tools/grand_chantier')
from glb_outils import GLB

SEUIL = 0.4          # part de l'emprise du bâtiment dans la zone pour le retirer
RECOUVRE = 0.6       # deux morceaux = même bâtiment si 60 % de l'emprise du plus petit est sur l'autre (étages / toit sur
                     # leur base ; pas de chaîne entre voisins d'une rangée, qui ne font que se toucher)
PETIT = 40.0         # m² : un morceau plus petit (balcon, corniche, édicule, enseigne) va avec le bâtiment le plus proche...
PROCHE = 1.5         # ... s'il est à moins de 1,5 m

def composantes(P, I):
    q = np.round(P / 0.02).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel()
    T = inv[I]; nv = inv.max() + 1
    g = coo_matrix((np.ones(2 * len(T)), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), shape=(nv, nv))
    return connected_components(g, directed=False)[1][T[:, 0]]

def masques(fichier, Z, filtre=lambda node: True, origine=(0, 0, 0), proche_zone=8.0):
    Zp = Z.buffer(proche_zone); shapely.prepare(Zp)
    prims = []; morceaux = []                    # morceaux : (indice prim, label, emprise, bas, haut)
    vus = {}
    for node, prim, P, ids in GLB(fichier).geometry((0, 0, 0)):
        P = np.asarray(P, float) + np.asarray(origine, float); I = np.asarray(ids).reshape(-1, 3)
        if not len(I): continue
        k = (node, vus.get(node, 0)); vus[node] = k[1] + 1; prims.append(len(I)); k = (k, len(prims) - 1)
        if not filtre(node): continue
        c = P[I].mean(1)
        if not shapely.contains_xy(Zp, c[:, 0], c[:, 2]).any(): continue
        lab = composantes(P, I)
        for L in np.unique(lab[shapely.contains_xy(Zp, c[:, 0], c[:, 2])]):
            s = lab == L; V = P[np.unique(I[s])]
            h = MultiPoint(V[:, [0, 2]]).convex_hull
            morceaux.append((k, L, lab, h, float(V[:, 1].min()), float(V[:, 1].max())))
    n = len(morceaux)
    if not n: return {}
    par = list(range(n))
    def tete(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    H = [m[3] for m in morceaux]; arbre = shapely.STRtree(H)
    for a, b in zip(*arbre.query(H, predicate='intersects')):
        if a >= b: continue
        ia = H[a].intersection(H[b]).area
        if ia > RECOUVRE * min(H[a].area, H[b].area): par[tete(a)] = tete(b)
    # petits morceaux encore seuls : rattachés au plus proche gros bâtiment
    taille = {}
    for i in range(n): taille[tete(i)] = taille.get(tete(i), 0) + morceaux[i][3].area
    for i in range(n):
        if taille[tete(i)] >= PETIT: continue
        cand = [j for j in arbre.query(morceaux[i][3].buffer(PROCHE)) if tete(j) != tete(i) and taille[tete(j)] >= PETIT]
        if cand:
            j = min(cand, key=lambda j: morceaux[i][3].distance(morceaux[j][3])); par[tete(i)] = tete(j)
    groupes = {}
    for i in range(n): groupes.setdefault(tete(i), []).append(i)
    # (décision) chaque morceau d'abord comme avant (entièrement dans la zone, ou >= 40 % de son emprise) ; puis si un
    # morceau d'un bâtiment part, tout le bâtiment part (jamais moins retiré qu'avant : rien de plus sous les immeubles posés)
    def seul(i):
        h = morceaux[i][3]
        if h.area < 1e-6: return bool(shapely.contains_xy(Z, *np.array(h.centroid.coords[0])))
        return h.intersection(Z).area / h.area >= SEUIL or Z.contains(h)
    out = {}
    for ms in groupes.values():
        retirer = any(seul(i) for i in ms)
        if not retirer: continue
        for i in ms:
            (k, ip), L, lab = morceaux[i][:3]
            m = out.get(k)
            if m is None: m = out[k] = np.zeros(prims[ip], bool)
            m |= lab == L
    return out
