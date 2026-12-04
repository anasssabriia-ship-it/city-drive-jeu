"""Vide les enclos des murs végétalisés dans les tuiles Unreal (export_unreal/tuiles/*.glb), toujours depuis l'original
(.bak-20261114, fait une fois) et pour tous les enclos d'un coup (2026-11-14, l'utilisateur) :
- complexe (plan.json) : les bâtiments de l'îlot ou traversés par le mur ;
- go_slow (plan_go_slow.json) : idem + les routes, chemins, marquages et trottoirs (triangles dont le centre est dans
  l'enclos ; le terrain reste).
Les triangles retirés deviennent dégénérés (même taille de fichier ; Unreal les ignore à l'import).
Écrit la liste des tuiles modifiées dans tuiles_modifiees.json (à réimporter, puis tools/unreal/reparer_tuile.py).
    python tools/mur_vegetalise/vider_tuiles.py"""
import json, struct, shutil, os
import numpy as np
from shapely.geometry import Polygon, LineString, MultiPoint, box
import shapely
ICI = os.path.dirname(os.path.abspath(__file__)); EXP = r'C:\dev\game\export_unreal'
SITES = []
for f, routes in (('plan.json', False), ('plan_go_slow.json', True), ('../grillage_foret/plan.json', True), ('../complexe_place/plan.json', True)):   # (2026-11-16 : + zone du complexe balnéaire)
    if os.path.exists(os.path.join(ICI, f)):
        pl = json.load(open(os.path.join(ICI, f))); SITES.append((Polygon(pl['zone']).buffer(0), LineString(pl['ligne']), routes, f))
# (2026-11-15) le pont vers la maison (tools/pont_maison/plan.json) : la bande de terre de l'ancienne jetée et son chemin
# sous les arches disparaissent (l'eau passe dessous), la plateforme de la maison reste
PONT = os.path.join(ICI, '..', 'pont_maison', 'plan.json')
if os.path.exists(PONT):
    pp = json.load(open(PONT)); S0_ = np.array(pp['S0']); d_ = np.array(pp['d'])
    couloir = LineString([S0_ + d_ * (pp['X_eau'] - 6), S0_ + d_ * (pp['X_plat'] + 45)]).buffer(35, cap_style=2).difference(Polygon(pp['plateforme']).buffer(-.5))   # (toute l'ancienne jetée, bout arrondi compris)
    SITES.append((couloir, LineString([S0_, S0_ + d_]), 'pont', 'pont_maison/plan.json'))
ROUTES = ('map_5osm_roads', 'map_5osm_paths', 'markings', 'sidewalks', 'map_5osm_areas')   # (2026-11-16 : + esplanades / pistes)
# (2026-11-16, l'utilisateur : « supprime toutes les routes qui touchent le grillage ») chaussée et marquages des tronçons
# fermés autour du grillage, aussi hors de l'enclos (grillage_foret/plan.json 'chaussee_effacee')
_g = os.path.join(ICI, '..', 'grillage_foret', 'plan.json')
EFFACE = shapely.union_all([Polygon(p) for p in json.load(open(_g)).get('chaussee_effacee', [])]).buffer(0) if os.path.exists(_g) else Polygon()
if not EFFACE.is_empty: SITES.append((EFFACE, LineString([(0, 0), (1, 0)]), 'efface', 'grillage_foret/chaussee_effacee'))
EFFACE_TR = shapely.union_all([Polygon(p) for p in json.load(open(_g)).get('trottoirs_effaces', [])]).buffer(0) if os.path.exists(_g) else Polygon()
if not EFFACE_TR.is_empty: SITES.append((EFFACE_TR, LineString([(0, 0), (1, 0)]), 'efface_tr', 'grillage_foret/trottoirs_effaces'))
man = json.load(open(os.path.join(EXP, 'manifeste.json'), encoding='utf8'))
modifiees = []
for t in man['tuiles']:
    x0, x1, z0, z1 = t['bornes']; bt = box(x0, z0, x1, z1)
    ici = [s for s in SITES if bt.intersects(s[0])]
    if not ici: continue
    F = os.path.join(EXP, t['fichier'])
    if not os.path.exists(F + '.bak-20261114'): shutil.copy(F, F + '.bak-20261114')
    d = bytearray(open(F + '.bak-20261114', 'rb').read())
    n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    def vue(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
        return B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0), a['count'], a['componentType']
    total = 0
    for nd in J['nodes']:
        nom = nd.get('name', '')
        if 'mesh' not in nd: continue
        bat = nom.startswith('map_5osm_buildings') and any(s[2] not in ('pont', 'efface', 'efface_tr') for s in ici); rt = nom.startswith(ROUTES)
        terre = nom.startswith(('Terrain', 'map_5osm_paths')) and any(s[2] == 'pont' for s in ici)
        efface = (nom.startswith(('map_5osm_roads', 'markings')) and any(s[2] == 'efface' for s in ici)) or (nom.startswith('sidewalks') and any(s[2] == 'efface_tr' for s in ici))
        if not (bat or (rt and any(s[2] is True for s in ici)) or terre or efface): continue
        me = J['meshes'][nd['mesh']]
        po, pc, _ = vue(me['primitives'][0]['attributes']['POSITION'])
        P = np.frombuffer(bytes(d[po:po + pc * 12]), '<f4').reshape(-1, 3).astype(float)
        prims = []
        for pr in me['primitives']:
            io, ic, it = vue(pr['indices']); dt = '<u2' if it == 5123 else '<u4'; sz = 2 if it == 5123 else 4
            prims.append((io, ic, dt, sz, np.frombuffer(bytes(d[io:io + ic * sz]), dt).reshape(-1, 3).copy()))
        if bat:
            # bâtiments : pièces connexes (sommets confondus au cm) ; retirées si le centre est dans un enclos ou si un mur les traverse
            cle = {}; rep = np.array([cle.setdefault(tuple(np.round(p, 2)), i) for i, p in enumerate(P)])
            par = np.arange(len(P))
            def f(i):
                while par[i] != i: par[i] = par[par[i]]; i = par[i]
                return i
            for *_, I in prims:
                for a, b, c in rep[I]:
                    ra = f(a); rb = f(b)
                    if rb != ra: par[rb] = ra
                    rc = f(c)
                    if rc != ra: par[rc] = ra
            lab = np.array([f(i) for i in range(len(P))]); morts = set()
            for g in np.unique(lab):
                pts = P[lab == g][:, [0, 2]]
                if len(pts) < 4: continue
                h = MultiPoint(pts).convex_hull
                if any(z.contains(h.centroid) or h.intersects(L_) for z, L_, r, _ in ici if r not in ('pont', 'efface', 'efface_tr')): morts.add(g)
            tue = lambda I: np.isin(lab[rep[I[:, 0]]], list(morts))
        else:
            # (z, règle) : 'tout' = triangle entièrement dedans (trottoirs d'un enclos : un trottoir à cheval reste),
            # 'centre' = centre dedans (chaussées, chemins ; bouts de trottoir des rues effacées ; terre du pont)
            trottoir = nom.startswith('sidewalks')
            zs = [(z, 'tout' if trottoir else 'centre') for z, _, r, _ in ici if r is True and nom.startswith(ROUTES)]
            zs += [(z, 'centre') for z, _, r, _ in ici if (r == 'pont' and terre) or (r == 'efface' and nom.startswith(('map_5osm_roads', 'markings'))) or (r == 'efface_tr' and trottoir)]
            def tue(I):
                T = P[I][:, :, [0, 2]]; c = T.mean(1); k = np.zeros(len(I), bool)
                for z, regle in zs:
                    if regle == 'tout': k |= np.all([shapely.contains_xy(z, T[:, j, 0], T[:, j, 1]) for j in range(3)], axis=0)
                    else: k |= shapely.contains_xy(z, c[:, 0], c[:, 1])
                return k
        for io, ic, dt, sz, I in prims:
            k = tue(I)
            if k.any():
                I[k] = I[k, :1]; d[io:io + ic * sz] = I.astype(dt).tobytes(); total += int(k.sum())
    open(F, 'wb').write(d)
    modifiees.append(t['fichier']); print(t['fichier'], ':', total, 'triangles retirés', [s[3] for s in ici])
json.dump(modifiees, open(os.path.join(ICI, 'tuiles_modifiees.json'), 'w')); print(len(modifiees), 'tuiles')
