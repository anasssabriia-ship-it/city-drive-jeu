"""Bourgogne, retouches de l'utilisateur sur la carte (2026-11-26, annotations comparaisons/annotations_carte_20261126.json) :
placements (repères) et zone de vidage. Les éléments fabriqués (clôture #1, enceinte #3, ruines #6, mur #7, jardins #8 #11,
mur ancien #18, variantes de couleur) sont faits par les scripts Blender de ce dossier.
  - immeubles du kit (assets/bourgonne) posés sur les emprises : #5 abtal, #10 fresque_lapin (façade vers #11 / boulevard,
    pignon à fresque vers le nord, visible depuis Zerktouni), #12..#17 torbellinos / angle_bandeaux en variantes de couleur
    (façade vers le boulevard), #18 maison_arcades au centre de son enclos (façade longue vers la rue au sud) ;
  - #2 : salle de sport (complexe) allongée jusqu'à la rue (échelle en longueur), château d'eau plus haut (x 1,3) ;
  - bâtiments OSM des tuiles sous #10, #12..#17 et route sous #18 -> comparaisons/bourgogne_20261126/bourgogne.json
    ('vider', 'vider_routes') utilisé par tools/zone24/retirer.py (zone « bourgogne » de tools/zone24/zones.json) ;
  - assets/bourgogne_retouches/reperes.json (repères ajoutés / matrices modifiées, lus par tools/zone24/manifeste.py) et
    emprises.json (objets instanciés retirés dessous, tools/grand_chantier/instances_gc.py).
Matrices : convention des modules (glTF : façade en z = 0, immeuble vers -z, x = largeur) : lignes [d, haut, n, origine],
n = normale extérieure de la façade, d = (n.y, -n.x) (comme tools/zone24/implanter.py).
    python tools/bourgogne_retouches/placer.py"""
import json, sys, struct
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, mapping
from scipy.spatial import cKDTree
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); from glb_monde import triangles
A = {a['num']: a for a in json.load(open(J / 'comparaisons/annotations_carte_20261126.json'))}
E = json.load(open(J / 'comparaisons/bourgogne_existants_20261126.json'))
poly = lambda n: Polygon(A[n]['points']).buffer(0)
OUT = J / 'assets/bourgogne_retouches'; OUT.mkdir(exist_ok=True)
# routes (axes de circulation) et hauteur du sol (sommets des chaussées / trottoirs des tuiles)
d = (Path('C:/dev/Casa-builds/Windows/Casa/Donnees/routes.bin')).read_bytes(); nr = struct.unpack_from('<I', d, 4)[0]
RP = np.frombuffer(d[12:12 + nr * 8], '<f4').reshape(-1, 2).astype(float); kr = cKDTree(RP)
man = json.load(open(J / 'export_unreal/manifeste.json')); SOL = []
for t in man['tuiles']:
    b = t['bornes']
    if not shapely.box(b[0], b[2], b[1], b[3]).intersects(shapely.box(-760, 60, -500, 560)): continue
    for nom, T in triangles(J / 'export_unreal' / t['fichier'], par_noeud=True):
        if 'roads_' in nom.lower() or nom.lower().startswith('sidewalk'): SOL.append(T.reshape(-1, 3) + np.array(t['origine'], float))
SOL = np.vstack(SOL); SOL = SOL[(SOL[:, 0] > -780) & (SOL[:, 0] < -480) & (SOL[:, 2] > 40) & (SOL[:, 2] < 580)]; ks = cKDTree(SOL[:, [0, 2]])
sol = lambda p: float(np.median(SOL[ks.query(np.asarray(p, float), 8)[1], 1]))
def ext(url):
    X = triangles(J / url).reshape(-1, 3); q = np.percentile(X, [0.2, 99.8], axis=0); return q   # [[xmin, ymin, zmin], [xmax, ymax, zmax]]

def poser(url, fp, face=None, marge=0.0, echelle_l=(0.85, 1.12)):
    """Pose le modèle url sur l'emprise fp (polygone) : rectangle minimal ; façade sur le côté le plus proche d'une route
    (ou dont la normale est la plus proche de face) ; largeur ajustée (x 0,85..1,12), profondeur à l'échelle 1."""
    R = np.array(fp.minimum_rotated_rectangle.exterior.coords)[:4]; c = np.array(fp.centroid.coords[0]); best = None
    for i in range(4):
        a, b = R[i], R[(i + 1) % 4]; m = (a + b) / 2; e = (b - a) / np.linalg.norm(b - a); n = np.array([e[1], -e[0]])
        if np.dot(m - c, n) < 0: n = -n
        s = float(np.dot(n, face)) if face is not None else -kr.query(m + n * 2)[0]
        if best is None or s > best[0]: best = (s, a, b, n)
    _, a, b, n = best; dv = np.array([n[1], -n[0]]); L = np.linalg.norm(b - a)
    q = ext(url); W = q[1, 0] - q[0, 0]; sx = float(np.clip((L - 2 * marge) / W, *echelle_l))
    m = (a + b) / 2 - n * marge; p0 = m - dv * (W * sx / 2) - dv * q[0, 0] * sx                 # (x = q[0, 0] du modèle sur le bord gauche)
    y = sol(m + n * 2.0)
    M = [sx * dv[0], 0, sx * dv[1], 0, 0, 1, 0, 0, n[0], 0, n[1], 0, float(p0[0]), y, float(p0[1]), 1]
    Mm = np.array(M).reshape(4, 4); cs = np.array([[x, h, z] for x in q[:, 0] for h in q[:, 1] for z in q[:, 2]]); Wc = cs @ Mm[:3, :3] + Mm[3, :3]
    emp = Polygon([(Wc[k, 0], Wc[k, 2]) for k in (0, 4, 5, 1)]).convex_hull if False else shapely.MultiPoint(Wc[:, [0, 2]]).convex_hull
    return dict(url=url, matrice=[round(v, 5) for v in M], bornes=[Wc.min(0).round(3).tolist(), Wc.max(0).round(3).tolist()], zone='bourgogne'), emp

reperes, emprises, vider = [], [], []
def ajoute(r, e): reperes.append(r); emprises.append(e)
fp = lambda n, k=0: Polygon(E[str(n)][k]['poly']).buffer(0)
# #5 abtal sur l'emprise de l'annotation (immeubles d'angle de la zone #24 retirés par filtrer_zone24.py)
ajoute(*poser('assets/bourgonne/abtal.glb', poly(5)))
# #10 fresque_lapin : façade vers l'est (boulevard / #11), pignon à fresque (x = W, côté +d) vers le nord
ajoute(*poser('assets/bourgonne/fresque_lapin.glb', fp(10), face=np.array([0.8, -0.6]))); vider.append(fp(10))
# #12..#17 : variantes torbellinos / angle_bandeaux, façade vers le boulevard (ouest)
V = ['assets/bourgonne/angle_bandeaux.glb', 'assets/bourgonne/variantes/torbellinos_blanc.glb', 'assets/bourgonne/variantes/angle_bandeaux_gris.glb',
     'assets/bourgonne/variantes/torbellinos_beige.glb', 'assets/bourgonne/variantes/angle_bandeaux_blanc.glb', 'assets/bourgonne/variantes/torbellinos_gris.glb']
comp = {12: 0, 13: 0, 14: 0, 15: 0, 16: 0, 17: 0}
pris = {}
for k, n in enumerate((12, 13, 14, 15, 16, 17)):
    L = E[str(n)]; b = max(L, key=lambda b: Polygon(b['poly']).buffer(0).intersection(Point(np.mean(A[n]['points'], 0)).buffer(7)).area)
    g = Polygon(b['poly']).buffer(0); pris[n] = g; vider.append(g)
    u = V[k] if (J / V[k]).exists() else V[k].replace('variantes/', '').rsplit('_', 1)[0] + '.glb'
    ajoute(*poser(u, g, face=np.array([-1.0, 0.0]), echelle_l=(0.75, 1.1)))
# #18 maison à arcades au centre de l'enclos, façade longue vers le sud ; route retirée sous l'enclos
g18 = poly(18); ajoute(*poser('assets/bourgonne/maison_arcades.glb', g18.buffer(-4.5), face=np.array([-0.2, -1.0]), echelle_l=(0.8, 1.0)))
# #9 « ajoute des immeubles ici pour fermer cette partie » : 3 immeubles v7 côte à côte, façade vers le sud (jardin #8)
g9 = poly(9); bx = g9.bounds; L9 = (bx[2] - bx[0]) / 3
for k, mod in enumerate(('v7_14f6_clair', 'v7_bbc', 'v7_974a_ocre')):
    part = g9.intersection(shapely.box(bx[0] + k * L9, bx[1] - 5, bx[0] + (k + 1) * L9, bx[3] + 5))
    r_, e_ = poser('assets/zone24/modules/%s.glb' % mod, part, face=np.array([0.0, 1.0]), echelle_l=(0.85, 1.15)); ajoute(r_, e_)
# éléments fabriqués (coordonnées du monde, matrice identité)
for f in ('cloture_metal', 'ruines', 'mur_briques', 'jardin_8', 'jardin_11', 'mur_ancien_18'):
    reperes.append(dict(url='assets/bourgogne_retouches/%s.glb' % f, matrice=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], zone='bourgogne', fabrique=True))
emprises += [poly(6), LineString(A[7]['points'][:2]).buffer(0.5)]
# #2 : complexe (salle de sport) allongé jusqu'au bout de l'annotation, château d'eau plus haut
modif = {}
r = next(r for r in man['reperes'] if r['url'] == 'assets/salle_sport/salle_sport.glb'); M = np.array(r['matrice'], float).reshape(4, 4)
q = ext('assets/salle_sport/salle_sport.glb'); z0 = M[3, 2] + q[0, 2]; z1 = max(p[1] for p in A[2]['points'])
s = (z1 - z0) / (q[1, 2] - q[0, 2]); M2 = M.copy(); M2[2, 2] = s; M2[3, 2] = z0 - s * q[0, 2]
modif['assets/salle_sport/salle_sport.glb'] = dict(matrice=[round(v, 5) for v in M2.ravel()], bornes=[[r['bornes'][0][0], 0, z0], [r['bornes'][1][0], r['bornes'][1][1], z1]], echelle=round(s, 3))
r = next(r for r in man['reperes'] if r['url'] == 'assets/chateau_eau/chateau_eau.glb'); M = np.array(r['matrice'], float).reshape(4, 4); M[1, 1] = 1.3
modif['assets/chateau_eau/chateau_eau.glb'] = dict(matrice=[round(v, 5) for v in M.ravel()], bornes=[r['bornes'][0], [r['bornes'][1][0], r['bornes'][1][1] * 1.3, r['bornes'][1][2]]])
emprises += [poly(2), poly(3), poly(8), poly(9), poly(11), poly(18), poly(1)]
json.dump(dict(reperes=reperes, modifier=modif), open(OUT / 'reperes.json', 'w'), indent=1)
json.dump(mapping(shapely.union_all(emprises).buffer(0.5)), open(OUT / 'emprises.json', 'w'))
Z = Path(J / 'comparaisons/bourgogne_20261126'); Z.mkdir(exist_ok=True)
vider += [poly(3), poly(6)]                                                   # (#3 : bloc gris instancié sur le terrain ; #6 : ruines)
json.dump(dict(vider=mapping(shapely.union_all([g.buffer(1.0) for g in vider])), vider_routes=mapping(g18), pts=list(g18.exterior.coords)), open(Z / 'bourgogne.json', 'w'))
print('REPÈRES', len(reperes), '; modifiés', list(modif), 'complexe x %.3f' % s)
for r_ in reperes:
    if not r_.get('fabrique'): print('  ', r_['url'].split('/')[-1], [round(v, 1) for v in r_['bornes'][0]], [round(v, 1) for v in r_['bornes'][1]])
