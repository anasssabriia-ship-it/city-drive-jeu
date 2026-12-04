"""Lot B (2026-11-24) — calcul des rochers, écrit rochers_B.npz (lu par instances_gc.py) :
  - « #6 #7 #8 : tout cet espace vide (sauf le parking) [...] c'est juste de la terre, remplace-la avec le beachrock, collé,
    pas d'espace entre eux ; même cas pour #6 #9 » : nappe JOINTIVE de SM_Rocher_Plage13 (beach_rocks13, 2,16 x 1,73 m) :
      * #7/#8 : la dalle « hank_concrete » de assets/hank_courts.glb (la terre sombre), moins tout ce qui est posé dessus
        (terrains, club, pelouses, parking, piste, sol rouge...), hank_pitches, hank_garden, station, voirie des tuiles ;
      * #6 : le sable et la terre de la pointe (hp_sand / hp_earth de assets/hank_point.glb) dans le tracé #6, moins le
        phare, la sémaphore, les pistes, les rochers du bord, et une bande de 8 m le long du tracé #5 ;
      * #9 : le sol rouge (hank_soil) ;
    grille serrée (pas 0,72 x la taille de la plaque, quinconce, cap 0/180 ± 10°), grandes plaques au cœur (x3,6),
    petites au bord (x1,6, dans les 3 derniers mètres) ; plaques aplaties (épaisseur x0,55), posées au sol, -5 cm ;
  - « #5 : placer les rochers Concarneau, sans espace entre eux » : SM_Rocher_Concarneau le long du tracé #5, tous les
    4,2 m, long côté dans le sens du tracé, échelle 0,55..0,7 (6,4..8,2 m), sol de sol_rochers.npz ;
  - zones à vider (rochers déjà posés retirés) : #4 (66 Nordic), bande de 7 m autour de #5 (Nordic), nappes Plage13 des
    zones couvertes.
    python tools/grand_chantier/couverture_B.py"""
from pathlib import Path
import json, math, sys, pickle
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, mapping
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import map_coordinates
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import zone, A; from glb_outils import GLB
J = Path('C:/dev/game'); EX = J / 'export_unreal'; man = json.loads((EX / 'manifeste.json').read_text())
rng = np.random.default_rng(24112026)
def noeuds(f, mat=None):
    out = {}
    for node, prim, P, ids in GLB(J / f).geometry((0, 0, 0)):
        P = np.asarray(P, float)
        if mat is not None: P = P @ mat[:3, :3] + mat[3, :3]
        I = np.asarray(ids).reshape(-1, 3); tr = [Polygon(P[t][:, [0, 2]]) for t in I]; tr = [g for g in tr if g.is_valid and g.area > 1e-4]
        if tr: out.setdefault(node, []).append((shapely.union_all(tr), P, I))
    return {k: (shapely.union_all([a for a, _, _ in v]), np.vstack([p for _, p, _ in v])) for k, v in out.items()}
C = noeuds('assets/hank_courts.glb'); Pt = noeuds('assets/hank_point.glb')
autres = []
for r in man['reperes']:
    if any(k in r['url'] for k in ('hank_pitches', 'hank_garden', 'elhank_courts', 'elhank_station')):
        autres += [g for g, _ in noeuds(r['url'], np.array(r['matrice']).reshape(4, 4)).values()]
voirie = []
for t in man['tuiles']:
    b = t['bornes']
    if b[1] < -2200 or b[0] > -1450 or b[3] < -1100 or b[2] > -100: continue
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower()
        if ('roads_' in n or 'sidewalk' in n or 'pedestrian' in n or 'footway' in n):
            P = np.asarray(P, float) + t['origine']; I = np.asarray(ids).reshape(-1, 3); I = I[I[:, 0] != I[:, 1]]
            voirie += [Polygon(P[tr][:, [0, 2]]) for tr in I]
V = shapely.union_all([g for g in voirie if g.is_valid and g.area > 1e-4]).buffer(0.4)
L5 = LineString(A['5']['pts']); bande5 = L5.buffer(8)
# --- zones
dessus = shapely.union_all([g for k, (g, _) in C.items() if k not in ('hank_concrete', 'hank_soil')] + autres).buffer(0.5)
Z78 = C['hank_concrete'][0].difference(dessus).difference(V)
Z9 = C['hank_soil'][0].difference(shapely.union_all([g for k, (g, _) in C.items() if k not in ('hank_concrete', 'hank_soil', 'hank_lawn')])).difference(V)
pt_autres = shapely.union_all([g for k, (g, _) in Pt.items() if k not in ('hp_sand', 'hp_earth')]).buffer(0.8)
Z6 = shapely.union_all([Pt['hp_sand'][0], Pt['hp_earth'][0]]).intersection(zone('6', 0)).difference(pt_autres).difference(bande5).difference(V).difference(Z78)
# sol de la pointe : sommets du sable / de la terre (le plus haut des deux)
PP = np.vstack([Pt['hp_sand'][1], Pt['hp_earth'][1]]); ordre = np.lexsort((PP[:, 1],)); PP = PP[ordre]
_, u = np.unique(np.round(PP[:, [0, 2]], 2), axis=0, return_index=True)
sol6 = LinearNDInterpolator(PP[:, [0, 2]][sorted(set(range(len(PP))) - set()), :], PP[:, 1]) if False else None
cle = {}
for p in PP: cle[(round(p[0], 2), round(p[2], 2))] = max(cle.get((round(p[0], 2), round(p[2], 2)), -99), p[1])
K = np.array(list(cle.keys())); sol6 = LinearNDInterpolator(K, np.array(list(cle.values())))
def sol(x, y, z):
    if z is Z6:
        h = float(sol6(x, y)); return h if np.isfinite(h) else 0.12
    return 0.15
# --- nappe jointive
PL = (2.16, 1.73)
def nappe(Zn, nom):
    rows = []
    if Zn.is_empty: return rows
    shapely.prepare(Zn); coeur = Zn.buffer(-3.0); shapely.prepare(coeur)
    for e, pas_k, zone_ok in ((3.6, 0.58, coeur), (1.6, 0.58, Zn)):   # (v2 : recouvrement plus fort, plus de jours entre plaques)
        sx, sy = PL[0] * e * pas_k, PL[1] * e * pas_k; x0, y0, x1, y1 = Zn.bounds
        for j, yy in enumerate(np.arange(y0, y1 + sy, sy)):
            for xx in np.arange(x0 + (sx / 2 if j % 2 else 0), x1 + sx, sx):
                x = xx + rng.uniform(-.08, .08) * sx; y = yy + rng.uniform(-.08, .08) * sy
                if not zone_ok.contains(Point(x, y)): continue
                if e < 2 and coeur.contains(Point(x, y)): continue          # (petites plaques : seulement au bord)
                if e < 2 and not Zn.buffer(-0.5).contains(Point(x, y)): continue
                # (v2, 2026-11-24 : « le modèle apparaît en haut, ce qui laisse de l'espace entre deux parties ») : épaisseur fixe
                # ~0,30 m quelle que soit la taille, enfoncée de 0,20 m -> nappe basse et continue
                k = e * rng.uniform(.95, 1.08); hz = 0.30 / 0.377
                rows.append([x, y, sol(x, y, Zn) - 0.20, rng.choice([0, 180]) + rng.uniform(-10, 10), k, k * rng.uniform(.97, 1.05), hz])
    print(nom, '%.0f m2' % Zn.area, len(rows), 'plaques'); return rows
plaques = nappe(Z78, '#7 #8 (dalle sombre)') + nappe(Z6, '#6 (pointe)') + nappe(Z9, '#9 (sol rouge)')
# --- Concarneau le long de #5
S = np.load(J / 'tools/retouches_20261123/sol_rochers.npz'); HAUT, (X0, Y0), RES = S['haut'], S['origine'], float(S['res'])
def sol_r(x, y):
    h = map_coordinates(HAUT, [[(y - Y0) / RES], [(x - X0) / RES]], order=1, mode='nearest')[0]; return float(h) if h > -50 else 0.0
conc = []
for s in np.arange(0, L5.length, 4.2):
    p = L5.interpolate(s); q = L5.interpolate(min(L5.length, s + 1)); d = np.array([q.x - p.x, q.y - p.y]); a = math.degrees(math.atan2(d[1], d[0]))
    e = rng.uniform(0.55, 0.7); x, y = p.x + rng.uniform(-.8, .8), p.y + rng.uniform(-.8, .8)
    conc.append([x, y, sol_r(x, y) - 0.2 * 1.75 * e, a - 90 + rng.uniform(-18, 18) + rng.choice([0, 180]), e, e * rng.uniform(.9, 1.1), e * rng.uniform(.8, 1.0)])
print('#5 Concarneau', len(conc), 'sur %.0f m' % L5.length)
vider = shapely.union_all([zone('4', 0), L5.buffer(7), Z78, Z6, Z9])
np.savez_compressed(ICI / 'rochers_B.npz', plaques=np.array(plaques, float), concarneau=np.array(conc, float))
(ICI / 'rochers_B_vider.json').write_text(json.dumps(mapping(vider)))
pickle.dump(dict(Z78=Z78, Z6=Z6, Z9=Z9), open(ICI / 'rochers_B_zones.pkl', 'wb'))
