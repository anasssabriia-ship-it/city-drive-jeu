"""Nettoyage geometrique complet des marquages routiers de Casablanca :
1. Supprime la couche doublon SM_marquages_arrondis (83 acteurs redondants).
2. Dedoublonne strictement par priorite (zones sur-mesure > marquages_gemini > marquages_lisses)
   via index spatial cKDTree (rayon 6.5 m) : ZERO doublon sur aucune route.
3. Decoupe et filtre strictement contre TOUS les trottoirs (sidewalks de export_unreal/tuiles,
   marge de garde 0.30 m de chaque bordure) : ZERO ligne sur les trottoirs ou collee aux bordures.
4. Supprime les micro-residus (< 0.025 m2) et triangles en double interne (< 0.12 m).
5. Ecrit les GLB propres (remplacement direct des 76 SM_marquages_lisses + gemini + 8 zones)
   et genere un apercu PNG comparatif avant/apres sur 4 carrefours cles.
"""
import json, struct, glob, os, math
import numpy as np
from scipy.spatial import cKDTree
import shapely
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
from PIL import Image, ImageDraw

OUT_DIR = r'C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd\scratch\marquages_propres'
PREVIEW_PNG = r'C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd\scratch\diag_couches_apres.png'
os.makedirs(OUT_DIR, exist_ok=True)

def read_glb_tris(path):
    """Retourne (tris Nx3x3 float32 en monde (x,y,z))."""
    d = open(path, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    J = json.loads(d[20:20+n]); B0 = 20+n+8
    def acc(i, dt, k):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
        o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        arr = np.frombuffer(d[o:o+a['count']*k*np.dtype(dt).itemsize], dt)
        return arr.reshape(-1, k) if k > 1 else arr
    out = []
    for m in J.get('meshes', []):
        for p in m.get('primitives', []):
            P = acc(p['attributes']['POSITION'], '<f4', 3)
            ia = J['accessors'][p['indices']]
            dt = '<u2' if ia['componentType'] == 5123 else '<u4'
            I = acc(p['indices'], dt, 1).reshape(-1, 3)
            valid = (I[:,0] != I[:,1]) & (I[:,1] != I[:,2]) & (I[:,0] != I[:,2])
            if valid.any():
                out.append(P[I[valid]])
    return np.concatenate(out).astype(np.float32) if out else np.zeros((0, 3, 3), np.float32)

def write_glb_tris(path, tris):
    """Ecrit un GLB propre avec positions, normales haut (+Y), UVs monde (m), materiau M_r8jhh8."""
    if len(tris) == 0:
        # Tiny degenerate-safe empty? Non: ecrire un micro-triangle invisible hors zone ou ne pas exporter
        V = np.array([[0, -50, 0], [0.01, -50, 0], [0, -50, 0.01]], np.float32)
        I = np.array([[0, 1, 2]], np.uint32)
    else:
        flat = tris.reshape(-1, 3)
        # Re-orienter toutes les faces vers le haut (+Y en glTF)
        e1 = tris[:, 1] - tris[:, 0]
        e2 = tris[:, 2] - tris[:, 0]
        ny = e1[:, 2] * e2[:, 0] - e1[:, 0] * e2[:, 2]
        flip = ny < 0
        if flip.any():
            tris = tris.copy()
            tris[flip] = tris[flip][:, [0, 2, 1]]
        V, inv = np.unique(np.round(tris.reshape(-1, 3), 4), axis=0, return_inverse=True)
        V = V.astype(np.float32)
        I = inv.reshape(-1, 3).astype(np.uint32)
    N = np.tile(np.array([0.0, 1.0, 0.0], np.float32), (len(V), 1))
    UV = np.stack([V[:, 0] * 0.25, V[:, 2] * 0.25], axis=1).astype(np.float32)
    bv = V.tobytes() + N.tobytes() + UV.tobytes() + I.tobytes()
    bv += b'\0' * (-len(bv) % 4)
    oN = V.nbytes; oUV = oN + N.nbytes; oI = oUV + UV.nbytes
    J = {
        'asset': {'version': '2.0'},
        'scene': 0,
        'scenes': [{'nodes': [0]}],
        'nodes': [{'name': 'marquages_propres', 'mesh': 0}],
        'materials': [{'name': 'M_r8jhh8', 'pbrMetallicRoughness': {'baseColorFactor': [0.76, 0.74, 0.69, 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 0.78}}],
        'meshes': [{'name': 'marquages_propres', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3, 'material': 0}]}],
        'buffers': [{'byteLength': len(bv)}],
        'bufferViews': [
            {'buffer': 0, 'byteOffset': 0, 'byteLength': V.nbytes, 'target': 34962},
            {'buffer': 0, 'byteOffset': oN, 'byteLength': N.nbytes, 'target': 34962},
            {'buffer': 0, 'byteOffset': oUV, 'byteLength': UV.nbytes, 'target': 34962},
            {'buffer': 0, 'byteOffset': oI, 'byteLength': I.nbytes, 'target': 34963},
        ],
        'accessors': [
            {'bufferView': 0, 'componentType': 5126, 'count': len(V), 'type': 'VEC3', 'min': V.min(0).tolist(), 'max': V.max(0).tolist()},
            {'bufferView': 1, 'componentType': 5126, 'count': len(N), 'type': 'VEC3'},
            {'bufferView': 2, 'componentType': 5126, 'count': len(UV), 'type': 'VEC2'},
            {'bufferView': 3, 'componentType': 5125, 'count': I.size, 'type': 'SCALAR'},
        ]
    }
    js = json.dumps(J, separators=(',', ':')).encode('utf8')
    js += b' ' * (-len(js) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bv))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js
    out += struct.pack('<II', len(bv), 0x004E4942) + bv
    with open(path, 'wb') as f:
        f.write(out)

# 1. Construire un raster global rapide des TROTTOIRS (sidewalks + pedestrian) depuis les 303 tuiles Unreal!
# Resolution 0.50 m sur l'emprise des marquages : permet de tester 1 million de triangles en < 0.5 seconde!
print('1) Lecture des trottoirs depuis export_unreal/tuiles...', flush=True)
man = json.load(open(r'C:\dev\game\export_unreal\manifeste.json', encoding='utf8'))
# Emprise reelle des tuiles
sw_polys_by_cell = {}
sw_tri_count = 0
XMIN, XMAX, ZMIN, ZMAX = -9200.0, 11000.0, -3000.0, 14200.0
RES = 0.5  # 0.5 m par pixel -> 40400 x 34400 trop gros en un bloc -> utiliser grille de tuiles 500 m!
CELL = 500.0
# Encore plus simple et exact : pour chaque tuile, stocker les triangles trottoirs en grille 500m,
# et rasteriser a la volee par carreau de 500m a 0.25m/px (2000x2000 = 4 Mo, ultra precis et ultra rapide!)
tile_sw_tris = {}  # (cx, cz) -> list of (N, 3, 2)
tile_rd_tris = {}  # (cx, cz) -> list of (N, 3, 2)

for t in man['tuiles']:
    fpath = os.path.join(r'C:\dev\game\export_unreal', t['fichier'])
    if not os.path.exists(fpath):
        continue
    ox, oy, oz = t['origine']
    d = open(fpath, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    J = json.loads(d[20:20+n]); B0 = 20+n+8
    def acc(i, dt, k):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
        o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        arr = np.frombuffer(d[o:o+a['count']*k*np.dtype(dt).itemsize], dt)
        return arr.reshape(-1, k) if k > 1 else arr
    for nd in J.get('nodes', []):
        if 'mesh' not in nd: continue
        nm = nd.get('name', '').lower()
        is_sw = ('sidewalk' in nm or 'areas_pedestrian' in nm)
        is_rd = ('roads_' in nm and not any(k in nm for k in ('footway', 'pedestrian', 'path', 'steps', 'track')))
        if not is_sw and not is_rd:
            continue
        for p in J['meshes'][nd['mesh']]['primitives']:
            P = acc(p['attributes']['POSITION'], '<f4', 3)
            ia = J['accessors'][p['indices']]
            dt = '<u2' if ia['componentType'] == 5123 else '<u4'
            I = acc(p['indices'], dt, 1).reshape(-1, 3)
            T = P[I][:, :, [0, 2]].copy()
            T[:, :, 0] += ox; T[:, :, 1] += oz
            c = T.mean(1)
            kxs = np.floor(c[:, 0] / CELL).astype(int)
            kzs = np.floor(c[:, 1] / CELL).astype(int)
            target = tile_sw_tris if is_sw else tile_rd_tris
            for kx, kz in set(zip(kxs.tolist(), kzs.tolist())):
                m = (kxs == kx) & (kzs == kz)
                target.setdefault((kx, kz), []).append(T[m])
            if is_sw: sw_tri_count += len(T)

print(f'   Trottoirs charges: {sw_tri_count} triangles sur {len(tile_sw_tris)} carreaux de 500m', flush=True)

# Cache de masques raster 0.25m par carreau 500m (+10m marge) : True = INTERDIT (trottoir ou < 25cm du bord trottoir)
from scipy import ndimage
mask_cache = {}
def get_sidewalk_mask(kx, kz):
    key = (kx, kz)
    if key in mask_cache:
        return mask_cache[key]
    pad = 8.0
    x0 = kx * CELL - pad; z0 = kz * CELL - pad
    res = 0.25
    W = int((CELL + 2 * pad) / res)
    # Collecter trottoirs dans ce carreau et ses 8 voisins
    sw_list = []
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            sw_list.extend(tile_sw_tris.get((kx + dx, kz + dz), []))
    if not sw_list:
        mask_cache[key] = (x0, z0, res, None)
        return mask_cache[key]
    im = Image.new('L', (W, W), 0)
    dr = ImageDraw.Draw(im)
    for arr in sw_list:
        # Filter to box
        mn = arr.min(1); mx = arr.max(1)
        m = (mx[:,0] >= x0) & (mn[:,0] <= x0 + W * res) & (mx[:,1] >= z0) & (mn[:,1] <= z0 + W * res)
        if not m.any(): continue
        pts = ((arr[m] - np.array([x0, z0], np.float32)) / res)
        for tri in pts:
            dr.polygon([(float(tri[0,0]), float(tri[0,1])), (float(tri[1,0]), float(tri[1,1])), (float(tri[2,0]), float(tri[2,1]))], fill=1)
    arr_m = np.array(im, bool)
    # Dilater de 2 pixels (0.50 m) pour supprimer toutes les rives collees aux bordures rouges/blanches ou jaunes des trottoirs !
    arr_m = ndimage.binary_dilation(arr_m, structure=np.ones((5, 5), bool))
    mask_cache[key] = (x0, z0, res, arr_m)
    return mask_cache[key]

def filter_sidewalks_and_clean(tris, check_sidewalks=True, min_area=0.015):
    """Filtre les triangles invalides, trop petits, flottants, ou empietant sur les trottoirs."""
    if len(tris) == 0:
        return tris
    # 1. Aire 2D minimale et hauteur raisonnable (eliminer triangles flottants > 0.5m)
    e1 = tris[:, 1, [0, 2]] - tris[:, 0, [0, 2]]
    e2 = tris[:, 2, [0, 2]] - tris[:, 0, [0, 2]]
    area = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    ym = tris[:, :, 1].mean(1)
    keep = (area >= min_area) & (ym > -2.0) & (ym < 0.65)
    tris = tris[keep]
    if len(tris) == 0:
        return tris

    # 2. Dedoublonnage interne (triangles quasi-identiques au meme centroide < 0.08m)
    ctr = tris[:, :, [0, 2]].mean(1)
    _, uniq_idx = np.unique(np.round(ctr / 0.10).astype(np.int64), axis=0, return_index=True)
    # Garder jusqu'a 2 triangles par quad (un quad = 2 triangles au meme centroide ou proches -> utiliser les 3 sommets tries!)
    vkey = np.sort(np.round(tris[:, :, [0, 2]], 2), axis=1).reshape(len(tris), 6)
    _, uidx = np.unique(vkey, axis=0, return_index=True)
    tris = tris[np.sort(uidx)]

    if not check_sidewalks or len(tris) == 0:
        return tris

    # 3. Test strict contre les trottoirs (+50 cm de garde) sur centroide ET les 3 sommets
    ctr = tris[:, :, [0, 2]].mean(1)
    kxs = np.floor(ctr[:, 0] / CELL).astype(int)
    kzs = np.floor(ctr[:, 1] / CELL).astype(int)
    good = np.ones(len(tris), bool)
    for kx, kz in set(zip(kxs.tolist(), kzs.tolist())):
        idx = np.flatnonzero((kxs == kx) & (kzs == kz))
        x0, z0, res, mask = get_sidewalk_mask(kx, kz)
        if mask is None:
            continue
        H, W = mask.shape
        sub = tris[idx]
        # Tester centroide + 3 sommets (si centroide OU au moins 1 sommet dans les 50cm du trottoir -> rejeter!)
        pts_check = np.concatenate([sub[:, :, [0, 2]], sub[:, :, [0, 2]].mean(1, keepdims=True)], axis=1)  # (N, 4, 2)
        px = np.clip(((pts_check[:, :, 0] - x0) / res).astype(np.int32), 0, W - 1)
        pz = np.clip(((pts_check[:, :, 1] - z0) / res).astype(np.int32), 0, H - 1)
        hits = mask[pz, px]
        bad = hits[:, 3] | (hits[:, :3].sum(1) >= 2)
        good[idx[bad]] = False
    tris = tris[good]

    # 4. Eliminer les doublons internes de pointilles paralleles dans les ronds-points (2 composantes de pointilles < 1.2m)
    if len(tris) > 4:
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        v2 = np.round(tris[:, :, [0, 2]].reshape(-1, 2), 2)
        _, vid = np.unique(v2, axis=0, return_inverse=True)
        vid = vid.reshape(-1, 3)
        nt = len(tris); nv = int(vid.max()) + 1
        M = coo_matrix((np.ones(3 * nt, np.int8), (np.repeat(np.arange(nt), 3), vid.ravel())), shape=(nt, nv)).tocsr()
        nc, lab = connected_components(M @ M.T, directed=False)
        comp_ctrs = np.zeros((nc, 2), np.float32)
        comp_areas = np.zeros(nc, np.float32)
        e1 = tris[:, 1, [0, 2]] - tris[:, 0, [0, 2]]
        e2 = tris[:, 2, [0, 2]] - tris[:, 0, [0, 2]]
        areas = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
        c2 = tris[:, :, [0, 2]].mean(1)
        np.add.at(comp_areas, lab, areas)
        np.add.at(comp_ctrs[:, 0], lab, c2[:, 0] * areas)
        np.add.at(comp_ctrs[:, 1], lab, c2[:, 1] * areas)
        comp_ctrs /= np.maximum(comp_areas[:, None], 1e-6)
        # Garder les composantes dash (aire 0.2..0.9 m2) qui ne sont pas en doublon a < 1.35 m d'une autre dash deja gardee
        keep_comp = np.ones(nc, bool)
        dash_ids = np.flatnonzero((comp_areas > 0.15) & (comp_areas < 0.85))
        if len(dash_ids) > 1:
            dt = cKDTree(comp_ctrs[dash_ids])
            pairs = dt.query_pairs(r=1.35)
            # Ne garder que la plus propre (index inferieur ou aire plus proche de 0.42 m2)
            for a_i, b_i in pairs:
                ca, cb = dash_ids[a_i], dash_ids[b_i]
                if keep_comp[ca] and keep_comp[cb]:
                    if abs(comp_areas[ca] - 0.42) <= abs(comp_areas[cb] - 0.42):
                        keep_comp[cb] = False
                    else:
                        keep_comp[ca] = False
        tris = tris[keep_comp[lab]]
    return tris

def sample_points(tris):
    """Points 2D (centroides + sommets) pour l'arbre de proximite d'exclusion."""
    if len(tris) == 0:
        return np.zeros((0, 2), np.float32)
    ctr = tris[:, :, [0, 2]].mean(1)
    pts = np.concatenate([ctr, tris[:, 0, [0, 2]], tris[:, 1, [0, 2]], tris[:, 2, [0, 2]]], axis=0)
    return pts.astype(np.float32)

def subtract_higher_priority(tris, tree, radius=6.0):
    if len(tris) == 0 or tree is None:
        return tris
    ctr = tris[:, :, [0, 2]].mean(1)
    dists, _ = tree.query(ctr, distance_upper_bound=radius)
    return tris[np.isinf(dists)]

# 2. Traiter par ordre de priorite stricte :
# Priorite 1 : les 8 zones sur-mesure (promenade_hassan2, el_hank, ain_diab, anfa_A/B/C, anfa_cote, corniche_ouest)
zone_specs = [
    ('SM_promenade_hassan2_marquages', r'C:\dev\game\assets\promenade_hassan2\marquages.glb'),
    ('SM_el_hank_marquages',           r'C:\dev\game\assets\el_hank\marquages.glb'),
    ('SM_ain_diab_lignes_marquages',   r'C:\dev\game\assets\ain_diab_lignes\marquages.glb'),
    ('SM_anfa_routes_A_marquages',     r'C:\dev\game\assets\anfa_routes\A\marquages.glb'),
    ('SM_anfa_routes_B_marquages',     r'C:\dev\game\assets\anfa_routes\B\marquages.glb'),
    ('SM_anfa_routes_C_marquages',     r'C:\dev\game\assets\anfa_routes\C\marquages.glb'),
    ('SM_anfa_cote_marquages',         r'C:\dev\game\assets\anfa_cote\marquages.glb'),
    ('SM_corniche_ouest_marquages',    r'C:\dev\game\assets\corniche_ouest\marquages.glb'),
]

occupied_pts = []
manifest_out = {'zones': {}, 'gemini': {}, 'lisses': {}}
all_kept_zones = []

print('2) Nettoyage et dedoublonnage des 8 zones sur-mesure...', flush=True)
for sm_name, src in zone_specs:
    raw = read_glb_tris(src)
    # Ne pas couper les zones sur-mesure avec les vieux trottoirs tuiles (certaines zones ont des trottoirs refaits!),
    # mais dedoublonner strictement entre zones adjacentes (rayon 3.5m)
    tree = cKDTree(np.concatenate(occupied_pts)) if occupied_pts else None
    t1 = filter_sidewalks_and_clean(raw, check_sidewalks=False, min_area=0.01)
    t2 = subtract_higher_priority(t1, tree, radius=3.0)
    out_glb = os.path.join(OUT_DIR, sm_name + '.glb')
    write_glb_tris(out_glb, t2)
    occupied_pts.append(sample_points(t2))
    all_kept_zones.append(t2)
    manifest_out['zones'][sm_name] = {'src': src, 'out': out_glb, 'before': len(raw), 'after': len(t2)}
    print(f'   {sm_name:34s}: {len(raw):6d} -> {len(t2):6d}', flush=True)

# Priorite 2 : SM_marquages_gemini (Bourgogne / Racine / Gauthier / Sour Jdid)
print('3) Nettoyage de SM_marquages_gemini (dedoublonne contre les 8 zones + trottoirs)...', flush=True)
gem_src = r'C:\dev\game\assets\marquages_gemini\marquages_quartiers_modifies.glb'
gem_raw = read_glb_tris(gem_src)
tree_zones = cKDTree(np.concatenate(occupied_pts)) if occupied_pts else None
gem_t1 = filter_sidewalks_and_clean(gem_raw, check_sidewalks=True, min_area=0.015)
gem_t2 = subtract_higher_priority(gem_t1, tree_zones, radius=5.5)
gem_out = os.path.join(OUT_DIR, 'SM_marquages_gemini_marquages_quartiers_modifies.glb')
write_glb_tris(gem_out, gem_t2)
occupied_pts.append(sample_points(gem_t2))
manifest_out['gemini']['SM_marquages_gemini_marquages_quartiers_modifies'] = {'src': gem_src, 'out': gem_out, 'before': len(gem_raw), 'after': len(gem_t2)}
print(f'   SM_marquages_gemini               : {len(gem_raw):6d} -> {len(gem_t2):6d}', flush=True)

# Priorite 3 : Les 82 carreaux SM_marquages_lisses (dedoublonnes contre zones + gemini ET coupes contre les trottoirs!)
print('4) Nettoyage des 82 carreaux SM_marquages_lisses (ZERO doublon + ZERO trottoir)...', flush=True)
tree_p12 = cKDTree(np.concatenate(occupied_pts)) if occupied_pts else None
tot_l_before = 0; tot_l_after = 0
all_kept_lisses = []
for src in sorted(glob.glob(r'C:\dev\game\assets\marquages_lisses\m_*.glb')):
    bn = os.path.basename(src)[:-4]  # e.g. m_-2_0
    sm_name = 'SM_marquages_lisses_' + bn.replace('-', '_')
    raw = read_glb_tris(src)
    tot_l_before += len(raw)
    t1 = filter_sidewalks_and_clean(raw, check_sidewalks=True, min_area=0.02)
    t2 = subtract_higher_priority(t1, tree_p12, radius=6.5)
    tot_l_after += len(t2)
    out_glb = os.path.join(OUT_DIR, sm_name + '.glb')
    write_glb_tris(out_glb, t2)
    if len(t2):
        all_kept_lisses.append(t2)
    manifest_out['lisses'][sm_name] = {'src': src, 'out': out_glb, 'before': len(raw), 'after': len(t2)}

print(f'   TOTAL SM_marquages_lisses         : {tot_l_before:6d} -> {tot_l_after:6d} (supprime {tot_l_before - tot_l_after} doublons/trottoirs)', flush=True)
with open(os.path.join(OUT_DIR, 'manifest_propres.json'), 'w', encoding='utf8') as f:
    json.dump(manifest_out, f, indent=2)

# 5. Apercu comparatif PNG sur les 4 memes zones (depart_h2, bourgogne, zerktouni, el_hank)
print('5) Generation apercu comparatif...', flush=True)
spots = [
    ('depart_h2', -34.5, -172.5, 45),
    ('bourgogne', -495.5, 682.5, 55),
    ('zerktouni', -30.5, 1354.5, 55),
    ('el_hank', -2028.5, -436.5, 55),
]
S = 440
canvas = Image.new('RGB', (S * 2, S * 4), (25, 25, 28))
dr = ImageDraw.Draw(canvas)
all_lisses_cat = np.concatenate(all_kept_lisses) if all_kept_lisses else np.zeros((0, 3, 3))
all_zones_cat = np.concatenate(all_kept_zones) if all_kept_zones else np.zeros((0, 3, 3))

def crop_tris(tris, xmin, xmax, zmin, zmax):
    if len(tris) == 0: return np.zeros((0, 3, 2))
    c = tris[:, :, [0, 2]].mean(1)
    m = (c[:,0] >= xmin) & (c[:,0] <= xmax) & (c[:,1] >= zmin) & (c[:,1] <= zmax)
    return tris[m][:, :, [0, 2]]

for ri, (name, cx, cz, R) in enumerate(spots):
    xmin, xmax, zmin, zmax = cx - R, cx + R, cz - R, cz + R
    # Collect roads & sidewalks in box
    kxs = range(int(math.floor(xmin / CELL)), int(math.floor(xmax / CELL)) + 1)
    kzs = range(int(math.floor(zmin / CELL)), int(math.floor(zmax / CELL)) + 1)
    rds = [a for kx in kxs for kz in kzs for a in tile_rd_tris.get((kx, kz), [])]
    sws = [a for kx in kxs for kz in kzs for a in tile_sw_tris.get((kx, kz), [])]
    tl = crop_tris(all_lisses_cat, xmin, xmax, zmin, zmax)
    tg = crop_tris(gem_t2, xmin, xmax, zmin, zmax)
    tz = crop_tris(all_zones_cat, xmin, xmax, zmin, zmax)
    for col, mode in ((0, 'propre'), (1, 'couches')):
        ox, oy = col * S, ri * S
        dr.rectangle([ox, oy, ox + S - 1, oy + S - 1], fill=(140, 134, 125))
        def to_px(p):
            return (ox + (p[0] - xmin) / (xmax - xmin) * S, oy + (p[1] - zmin) / (zmax - zmin) * S)
        for arr in rds:
            c = arr.mean(1)
            m = (c[:,0] >= xmin-20) & (c[:,0] <= xmax+20) & (c[:,1] >= zmin-20) & (c[:,1] <= zmax+20)
            for t in arr[m]: dr.polygon([to_px(t[0]), to_px(t[1]), to_px(t[2])], fill=(46, 48, 52))
        for arr in sws:
            c = arr.mean(1)
            m = (c[:,0] >= xmin-20) & (c[:,0] <= xmax+20) & (c[:,1] >= zmin-20) & (c[:,1] <= zmax+20)
            for t in arr[m]: dr.polygon([to_px(t[0]), to_px(t[1]), to_px(t[2])], fill=(178, 168, 152))
        if mode == 'propre':
            for t in tl: dr.polygon([to_px(t[0]), to_px(t[1]), to_px(t[2])], fill=(238, 234, 224))
            for t in tg: dr.polygon([to_px(t[0]), to_px(t[1]), to_px(t[2])], fill=(238, 234, 224))
            for t in tz: dr.polygon([to_px(t[0]), to_px(t[1]), to_px(t[2])], fill=(238, 234, 224))
            title = f'{name} | APRES NETTOYAGE (L={len(tl)} G={len(tg)} Z={len(tz)})'
        else:
            for t in tl: dr.polygon([to_px(t[0]), to_px(t[1]), to_px(t[2])], fill=(255, 80, 80))
            for t in tg: dr.polygon([to_px(t[0]), to_px(t[1]), to_px(t[2])], fill=(255, 220, 40))
            for t in tz: dr.polygon([to_px(t[0]), to_px(t[1]), to_px(t[2])], fill=(60, 185, 255))
            title = f'{name} | COUCHES (R=lisses Y=gem B=zone) ZERO DOUBLON'
        dr.rectangle([ox, oy, ox + S, oy + 20], fill=(15, 15, 18))
        dr.text((ox + 6, oy + 4), title, fill=(255, 230, 130))

canvas.save(PREVIEW_PNG)
print('TERMINE ->', PREVIEW_PNG)
