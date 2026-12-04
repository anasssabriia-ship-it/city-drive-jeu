# Générateur de bâtiments casablancais (2026-11-13, point 8 de la liste City Sample) : la méthode d'Epic (City Sample :
# volume + kit de façade + règles par niveau, fichiers .bdf), sans Houdini, sur NOS emprises au sol (les immeubles-
# boîtes « map_5osm_buildings » des tuiles de la ville) et avec NOTRE kit marocain (bandes de façade v3 :
# assets/textures/v3). Sur le boulevard Mohammed V, les étages reçoivent les pièces Art déco « Chicago » de City Sample
# (kit CH/A copié dans Casa, pierre blanchie par art_deco_blanc.py) posées selon la grammaire d'Epic (CHA_primary.bdf) :
# angles (CornerEx / CornerIn), murs et piliers répartis sur chaque façade, un niveau après l'autre, couronnement.
# Rez-de-chaussée : boutiques, cafés, rideaux du kit marocain. Ailleurs dans la zone : volumes habillés des bandes
# marocaines (2 étages par bande), acrotère, toit.
#
# Sorties (export_unreal/genere/<zone>/) :
#   - genere.glb : rez-de-chaussée, volumes marocains, cœurs (derrière les fenêtres Art déco), toits, acrotères
#     (coordonnées du jeu, autour de l'origine de la zone) ; textures jpg à côté ;
#   - genere.json : modules Art déco (maillage City Sample + x, y, z en cm Unreal, lacet, échelle de largeur) et
#     origine ; lu par ACasaGenere (C++) qui pose le tout au lancement (Donnees/genere_<zone>.json) ;
#   (les tuiles ne sont pas modifiées : les immeubles-boîtes restent, habillés par-dessus — rien à défaire dans la carte)
# Usage : python generateur_casa.py [zone]   (zone : mohammed_v)
import json, math, os, shutil, struct, sys, re
import numpy as np
from shapely.geometry import Polygon, LineString, Point, MultiPolygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient

JEU = r'C:\dev\game'
EXPORT = os.path.join(JEU, 'export_unreal')
CS_BDF = r'D:\dev\CitySample\Content\Building\HDA\Bldg\BDF\CHA_primary.bdf'
MODULES = os.path.join(EXPORT, 'cha_modules.json')        # dimensions et pivots mesurés dans City Sample
sys.path.insert(0, os.path.join(JEU, 'tools'))
import geo

ZONE = sys.argv[1] if len(sys.argv) > 1 else 'mohammed_v'
SORTIE = os.path.join(EXPORT, 'genere', ZONE); os.makedirs(SORTIE, exist_ok=True)
AFFINE = np.array(json.load(open(os.path.join(JEU, 'tools', 'osm_to_city.json')))['affine'])
def jeu(lat, lon):
    x, z = geo.to_game(lat, lon)
    return float(AFFINE[0, 0] * x + AFFINE[0, 1] * z + AFFINE[0, 2]), float(AFFINE[1, 0] * x + AFFINE[1, 1] * z + AFFINE[1, 2])

# ------------------------------------------------------------------ zone : le boulevard (OSM) et un couloir autour
def axe_boulevard(nom_debut):
    import glob
    lignes = []
    for f in sorted(glob.glob(os.path.join(JEU, 'tools', 'osm', 'roads_parts', '*.json'))):
        d = json.load(open(f, encoding='utf8'))
        for e in (d.get('elements', d) if isinstance(d, dict) else d):
            n = (e.get('tags') or {}).get('name', '') if isinstance(e, dict) else ''
            if n.startswith(nom_debut) and e.get('geometry'):
                lignes.append(LineString([jeu(p['lat'], p['lon']) for p in e['geometry']]))
    return unary_union(lignes)
ZONES = {'mohammed_v': {'axe': 'Boulevard Mohammed V ', 'couloir': 140.0, 'facade': 32.0}}
Z = ZONES[ZONE]
AXE = axe_boulevard(Z['axe'])
COULOIR = AXE.buffer(Z['couloir'])
FACADE = AXE.buffer(Z['facade'])
print('axe : %.0f m, couloir %.2f km2' % (AXE.length, COULOIR.area / 1e6))

# ------------------------------------------------------------------ glb des tuiles
def lire_glb(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n]); off = 20 + n; bl = struct.unpack('<I', b[off:off + 4])[0]
    return j, bytearray(b[off + 8:off + 8 + bl])
def acces(j, binb, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
    nb = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
    st = v.get('byteStride', 0) or np.dtype(dt).itemsize * nb
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    brut = np.frombuffer(bytes(binb[off:off + st * a['count']]), dtype=np.uint8).reshape(a['count'], st)
    return brut[:, :np.dtype(dt).itemsize * nb].copy().view(dt).reshape(a['count'], nb) if nb > 1 else brut[:, :np.dtype(dt).itemsize].copy().view(dt).reshape(-1)

man = json.load(open(os.path.join(EXPORT, 'manifeste.json'), encoding='utf8'))
minx, miny, maxx, maxy = COULOIR.bounds
batiments = []          # (polygone jeu (x, z), hauteur, tuile, indices de triangles)
tuiles_touchees = {}
for t in man['tuiles']:
    x0, x1, z0, z1 = t['bornes']
    if x1 < minx or x0 > maxx or z1 < miny or z0 > maxy: continue
    j, binb = lire_glb(os.path.join(EXPORT, t['fichier']))
    for ni, nd in enumerate(j['nodes']):
        if 'mesh' not in nd or 'buildings' not in (nd.get('name') or ''): continue
        M = np.array(nd.get('matrix', [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1])).reshape(4, 4).T
        for pi, prim in enumerate(j['meshes'][nd['mesh']]['primitives']):
            P = acces(j, binb, prim['attributes']['POSITION']).astype(np.float64)
            P = (np.c_[P, np.ones(len(P))] @ M.T)[:, :3] + np.array(t['origine'])
            I = acces(j, binb, prim['indices']).astype(np.int64).reshape(-1, 3)
            # composantes connexes (sommets à la même position = même bâtiment)
            cle = np.round(P[:, [0, 2]], 2)
            _, inv = np.unique(cle, axis=0, return_inverse=True)
            parent = np.arange(inv.max() + 1)
            def trouve(a):
                while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
                return a
            for a, b, c in inv[I]:
                ra, rb, rc = trouve(a), trouve(b), trouve(c)
                parent[rb] = ra; parent[rc] = ra
            racine = np.array([trouve(k) for k in inv])
            groupes = {}
            for k, tri in enumerate(I): groupes.setdefault(racine[tri[0]], []).append(k)
            for g, tris in groupes.items():
                T = P[I[tris]]
                h = T[:, :, 1].max()
                n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
                haut = [k for k in range(len(T)) if abs(n[k, 1]) > 0.9 * np.linalg.norm(n[k]) + 1e-9 and T[k, :, 1].min() > h - 0.05]
                if not haut: continue
                poly = unary_union([Polygon(T[k][:, [0, 2]]).buffer(0.01) for k in haut]).buffer(-0.01)
                if poly.is_empty or poly.area < 25: continue
                if isinstance(poly, MultiPolygon): poly = max(poly.geoms, key=lambda q: q.area)
                if not COULOIR.contains(poly.centroid): continue
                batiments.append({'poly': poly, 'h': float(h), 'tuile': t['fichier'], 'noeud': ni, 'prim': pi, 'tris': [int(x) for x in tris]})
                tuiles_touchees.setdefault(t['fichier'], []).append((ni, pi, [int(x) for x in tris]))
print(len(batiments), 'immeubles-boîtes dans le couloir,', len(tuiles_touchees), 'tuiles')

# ------------------------------------------------------------------ kit Art déco (Epic) : grammaire CHA
bdf = json.load(open(CS_BDF, encoding='utf8'))['Building']
mods = json.load(open(MODULES, encoding='utf8'))['modules']
def module(niveau, gram):
    for nom, m in mods.items():
        if m.get('niveau') == str(niveau) and m.get('g') == gram and not m.get('manque'): return m
    return None
HAUTEUR_NIV = {int(k): v['Height'] for k, v in bdf['Levels'].items()}
# niveaux du corps (après le rez-de-chaussée, niveau 1 d'Epic remplacé par nos boutiques de 5 m) puis couronnement
CORPS = [2, 3, 4, 5, 6, 8, 9, 6, 8]
COURONNE = 19

def oriente(poly):
    """Sens tel que la normale extérieure de chaque arête t soit (-t.y, t.x) (repère des modules d'Epic : X dehors, -Y le long)."""
    return orient(poly, sign=-1.0)

def aretes(poly):
    c = list(poly.exterior.coords)[:-1]
    return [(np.array(c[i]), np.array(c[(i + 1) % len(c)])) for i in range(len(c))]

def angle_coin(t_a, t_b):
    z = t_a[0] * t_b[1] - t_a[1] * t_b[0]; d = float(np.dot(t_a, t_b))
    return z, d   # z ~ -1 : coin saillant (convexe), +1 : rentrant ; d ~ 0 : angle droit

def ue(x, z, y): return [x * 100.0, z * 100.0, y * 100.0]   # jeu (m) -> Unreal (cm)

placements = {}   # maillage -> [[x, y, z, lacet, échelle largeur]]
def poser(m, p, n, hauteur, sy=1.0):
    lacet = math.degrees(math.atan2(n[1], n[0]))
    placements.setdefault(m['ref'], []).append([round(v, 1) for v in ue(p[0], p[1], hauteur)] + [round(lacet, 2), round(sy, 4)])

def facade_art_deco(poly, etages):
    poly = oriente(poly.simplify(0.4))
    A = aretes(poly)
    z = 5.0   # au-dessus du rez-de-chaussée marocain
    niveaux = CORPS[:etages] + [COURONNE]
    for niv in niveaux:
        H = HAUTEUR_NIV.get(niv, 3.0)
        W, P_, CE, CI = module(niv, 'W1'), module(niv, 'P1'), module(niv, 'C_E'), module(niv, 'C_I')
        if not W: z += H; continue
        for i, (a, b) in enumerate(A):
            v = b - a; L = float(np.linalg.norm(v))
            if L < 1.0: continue
            t = v / L; n = np.array([-t[1], t[0]])
            tp = A[i - 1][1] - A[i - 1][0]; tp = tp / (np.linalg.norm(tp) + 1e-9)
            tn = A[(i + 1) % len(A)][1] - A[(i + 1) % len(A)][0]; tn = tn / (np.linalg.norm(tn) + 1e-9)
            zd, dd = angle_coin(tp, t); zf, df = angle_coin(t, tn)
            # place des angles (modules d'Epic : 1 à 1,5 m de chaque côté) aux coins droits
            dc = CE['dim'][0] if CE else 1.5
            debut = dc if abs(dd) < 0.3 else 0.0
            fin = dc if abs(df) < 0.3 else 0.0
            # angle en fin d'arête (repère de cette arête) : saillant -> CornerEx, rentrant -> CornerIn
            if abs(df) < 0.3:
                c = CE if zf < 0 else CI
                if c: poser(c, b, n, z)
            Li = L - debut - fin
            if Li < 0.6: continue
            w = W['dim'][0]; p = P_['dim'][0] if P_ else 0.0
            k = max(1, int(round((Li + p) / (w + p))))
            s = Li / (k * w + (k - 1) * p)
            pos = debut
            for j_ in range(k):
                poser(W, a + t * pos, n, z, s); pos += w * s
                if j_ < k - 1 and P_: poser(P_, a + t * pos, n, z, s); pos += p * s
        z += H
    return z   # hauteur du haut de la couronne

# ------------------------------------------------------------------ maillage du glb (rez-de-chaussée, volumes, toits)
V3 = os.path.join(JEU, 'assets', 'textures', 'v3')
kit = json.load(open(os.path.join(V3, 'kit.json'), encoding='utf8'))
RDC = {k['file'][:-4]: k['size'] for k in kit['ground']}
ETAGES = {k['file'][:-4]: k['size'] for k in kit['upper']}
geom = {}   # matériau -> (positions, normales, uv, indices)
def quad(mat, p0, p1, h0, h1, u0, u1, v0=0.0, v1=1.0):
    """Mur vertical de p0 à p1 (x, z jeu), de h0 à h1, face vers l'extérieur (normale (-t.y, t.x) dans le plan x, z)."""
    P, N, U, I = geom.setdefault(mat, ([], [], [], []))
    t = (p1 - p0) / (np.linalg.norm(p1 - p0) + 1e-9); n = np.array([-t[1], t[0]])
    k = len(P)
    for (q, h, u, vv) in ((p0, h0, u0, v0), (p1, h0, u1, v0), (p1, h1, u1, v1), (p0, h1, u0, v1)):
        P.append((q[0] - O[0], h, q[1] - O[1])); N.append((n[0], 0.0, n[1])); U.append((u, 1.0 - vv))
    # sens : la normale du triangle doit être n
    a, b, c = [np.array(P[k + i]) for i in (0, 1, 2)]
    nt = np.cross(b - a, c - a)
    I += [k, k + 1, k + 2, k, k + 2, k + 3] if nt[0] * n[0] + nt[2] * n[1] >= 0 else [k, k + 2, k + 1, k, k + 3, k + 2]
def dalle(mat, poly, h, vers_haut=True):
    import shapely
    P, N, U, I = geom.setdefault(mat, ([], [], [], []))
    for tri in shapely.constrained_delaunay_triangles(poly).geoms:
        c = list(tri.exterior.coords)[:3]; k = len(P)
        for x, zz in c: P.append((x - O[0], h, zz - O[1])); N.append((0.0, 1.0 if vers_haut else -1.0, 0.0)); U.append((x / 4.0, zz / 4.0))
        a, b, cc = [np.array(P[k + i]) for i in (0, 1, 2)]
        up = np.cross(b - a, cc - a)[1] > 0
        I += [k, k + 1, k + 2] if up == vers_haut else [k, k + 2, k + 1]

def tiles(L, largeur):
    """nombre entier de répétitions de la bande sur la longueur L (bande étirée ou comprimée de 30 % au plus)"""
    return max(1, int(round(L / largeur)))

import random
O = np.array(AXE.centroid.coords[0])     # origine de la zone (x, z jeu)
stats = {'art_deco': 0, 'maroc': 0, 'modules': 0}
for bt in batiments:
    # on habille l'immeuble-boîte de la tuile sans le retirer : façades posées devant ses murs (Art déco : 80 cm
    # devant, la boîte fait le cœur opaque derrière les fenêtres ; marocain : 6 cm), toit au-dessus du sien
    base = bt['poly'].simplify(0.4)
    rnd = random.Random(int(abs(base.centroid.x * 1000 + base.centroid.y)))
    sur_bd = base.intersects(FACADE)
    poly = oriente(base.buffer(0.8 if sur_bd else 0.06, join_style=2).simplify(0.2))
    if poly.geom_type != 'Polygon': continue
    A = aretes(poly)
    # rez-de-chaussée marocain (boutiques côté rue, portes / rideaux ailleurs)
    h_rdc = 5.0 if sur_bd else 4.2
    choix_rdc = ['g_cafe', 'g_vitrines', 'g_rideaux', 'g_volets_bleus', 'g_vitrines'] if sur_bd else ['g_rideaux', 'g_portes', 'g_grilles', 'g_vitrines']
    tex_rdc = rnd.choice(choix_rdc)
    for a, b in A:
        L = float(np.linalg.norm(b - a))
        if L < 0.5: continue
        quad('rdc_' + tex_rdc, a, b, 0.0, h_rdc, 0.0, tiles(L, RDC[tex_rdc][0]))
    if sur_bd:
        etages = rnd.randint(4, 6)
        while 5.0 + sum(HAUTEUR_NIV.get(n, 3.0) for n in CORPS[:etages]) < bt['h'] + 0.5 and etages < len(CORPS): etages += 1
        avant = sum(len(v) for v in placements.values())
        haut = facade_art_deco(poly, etages)
        stats['modules'] += sum(len(v) for v in placements.values()) - avant
        # cœur opaque derrière les fenêtres + toit
        coeur = oriente(base)   # au-dessus de la boîte d'origine seulement
        if bt['h'] < haut - 0.6:
            for a, b in aretes(coeur): quad('coeur', a, b, bt['h'] - 0.1, haut - 0.5, 0, 1)
        dalle('toit', poly.buffer(-0.2, join_style=2) if poly.buffer(-0.2, join_style=2).geom_type == 'Polygon' else poly, haut - 0.4)
        dalle('plancher', poly, h_rdc, vers_haut=False)
        stats['art_deco'] += 1
    else:
        etages = max(2, int(math.ceil((bt['h'] + 0.1 - h_rdc) / 3.2)))
        tex = rnd.choice(['maroc_arcs', 'mixte_arcs', 'cafe_beige', 'mixte_rose', 'coursives', 'maroc_arcs_g'])
        haut = h_rdc + etages * 3.2
        for a, b in A:
            L = float(np.linalg.norm(b - a))
            if L < 0.5: continue
            quad('etage_' + tex, a, b, h_rdc, haut, 0.0, tiles(L, ETAGES[tex][0]), 0.0, etages * 3.2 / ETAGES[tex][1])
            quad('acrotere', a, b, haut, haut + 0.8, 0, L / 4.0)
        dalle('toit', poly, haut + 0.05)
        stats['maroc'] += 1
print('immeubles Art déco : %(art_deco)d (%(modules)d modules d\'Epic) ; immeubles marocains : %(maroc)d' % stats)

# ------------------------------------------------------------------ écriture du glb
COULEURS = {'toit': (0.55, 0.53, 0.5), 'coeur': (0.12, 0.12, 0.13), 'acrotere': (0.93, 0.91, 0.86), 'plancher': (0.85, 0.83, 0.78)}
corps = bytearray(); vues = []; accs = []; mats = []; prims = []; images = []; textures = []
def ajouter(a, typ, cible, mn=False, comp=5126):
    global corps
    off = len(corps); corps += a.tobytes()
    while len(corps) % 4: corps += b'\0'
    vues.append({'buffer': 0, 'byteOffset': off, 'byteLength': a.nbytes, 'target': cible})
    d = {'bufferView': len(vues) - 1, 'componentType': comp, 'count': int(len(a)), 'type': typ}
    if mn: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
    accs.append(d); return len(accs) - 1
for mat, (P, N, U, I) in geom.items():
    if not I: continue
    if mat in COULEURS:
        mats.append({'name': 'GEN_' + mat, 'pbrMetallicRoughness': {'baseColorFactor': list(COULEURS[mat]) + [1], 'metallicFactor': 0, 'roughnessFactor': 0.9}})
    else:
        f = mat.split('_', 1)[1] + '.jpg'
        shutil.copy(os.path.join(V3, f), os.path.join(SORTIE, f))
        images.append({'uri': f}); textures.append({'source': len(images) - 1})
        mats.append({'name': 'GEN_' + mat, 'pbrMetallicRoughness': {'baseColorTexture': {'index': len(textures) - 1}, 'metallicFactor': 0, 'roughnessFactor': 0.85}})
    p = ajouter(np.array(P, np.float32), 'VEC3', 34962, True); n = ajouter(np.array(N, np.float32), 'VEC3', 34962)
    u = ajouter(np.array(U, np.float32), 'VEC2', 34962); i = ajouter(np.array(I, np.uint32), 'SCALAR', 34963, comp=5125)
    prims.append({'attributes': {'POSITION': p, 'NORMAL': n, 'TEXCOORD_0': u}, 'indices': i, 'material': len(mats) - 1})
gl = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'SM_Genere_' + ZONE, 'mesh': 0}],
      'meshes': [{'name': 'SM_Genere_' + ZONE, 'primitives': prims}], 'materials': mats, 'images': images, 'textures': textures,
      'samplers': [{'wrapS': 10497, 'wrapT': 10497}], 'buffers': [{'byteLength': len(corps)}], 'bufferViews': vues, 'accessors': accs}
for t in gl['textures']: t['sampler'] = 0
jj = json.dumps(gl).encode()
while len(jj) % 4: jj += b' '
open(os.path.join(SORTIE, 'genere.glb'), 'wb').write(b'glTF' + struct.pack('<II', 2, 28 + len(jj) + len(corps)) + struct.pack('<I', len(jj)) + b'JSON' + jj + struct.pack('<I', len(corps)) + b'BIN\0' + bytes(corps))

# ------------------------------------------------------------------ modules d'Epic (lus par ACasaGenere)
json.dump({'zone': ZONE, 'origine': ue(O[0], O[1], 0.0), 'maillage': '/Game/Casa/Genere/SM_Genere_%s.SM_Genere_%s' % (ZONE, ZONE),
           'modules': [{'m': m + '.' + m.split('/')[-1], 't': v} for m, v in placements.items()]},
          open(os.path.join(SORTIE, 'genere.json'), 'w', encoding='utf8'))

print('écrit :', SORTIE)
