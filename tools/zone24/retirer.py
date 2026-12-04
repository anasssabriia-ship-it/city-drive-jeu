"""Zone #24 : retire les BÂTIMENTS existants (choix de l'utilisateur : « bâtiments seulement » ; routes, trottoirs, arbres,
mobilier gardés) : triangles des nœuds map_5osm_buildings* des tuiles et des blocs d'immeubles posés en repères
(centre_buildings_parts, zerktouni_buildings_parts, cafes_parts ; repères à l'identité) dont le centre est dans la zone.
Sauvegardes .avant_zone24 -> urls.txt (à réimporter).
    python tools/zone24/retirer.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/grand_chantier')); from glb_outils import degenerer
EX = J / 'export_unreal'; man = json.loads((EX / 'manifeste.json').read_text())
from shapely.geometry import shape
# (2026-11-25) toutes les zones de quartiers (tools/zone24/zones.json : #24 + #25..#27 + château d'eau, #29/#30...) : on repart
# toujours des originaux (.avant_zone24), il faut donc vider l'UNION des zones (sinon une zone restaurerait l'autre)
import hashlib
_zs = [json.load(open(J / z['json'])) for z in json.load(open(J / 'tools/zone24/zones.json')) if (J / z['json']).exists()]
Z = shapely.union_all([shape(_z['vider']) if 'vider' in _z else Polygon(_z['pts']) for _z in _zs]); shapely.prepare(Z)
_zr = [shape(_z['vider_routes']) for _z in _zs if 'vider_routes' in _z]; ZR = shapely.union_all(_zr) if _zr else None
if ZR is not None: shapely.prepare(ZR)
# (2026-11-26, Bourgogne 2) 'couper' : emprises des immeubles posés ; ce qui reste d'un bâtiment gardé (moins de 40 % dans la
# zone) sous un immeuble posé est retiré triangle par triangle (la coupe est cachée dans l'immeuble posé)
# [{poly, haut}] : seulement si le bâtiment gardé (étages regroupés par emprise) n'est pas plus haut que l'immeuble posé
# (sinon la coupe se verrait au-dessus de son toit : on laisse les deux se recouvrir)
ZCL = [(Polygon(it['poly']).buffer(0), float(it['haut'])) for _z in _zs for it in _z.get('couper', [])]
ZC = shapely.union_all([p for p, _ in ZCL]) if ZCL else None
if ZC is not None: shapely.prepare(ZC)
_h = lambda f: hashlib.md5(Path(f).read_bytes()).hexdigest() if Path(f).exists() else ''
urls = []; tot = 0
# (2026-11-30) bâtiments rendus indépendants (tools/independants) : on repart des originaux, il faut donc retirer encore
# leurs triangles des tuiles / blocs (ils sont posés à part dans Unreal) ; voir tools/independants/masques.py
sys.path.insert(0, str(J / 'tools/independants')); import masques as indep

def degenerer_sans_index(f, Z, sauvegarde='.avant_zone24', masques=None):
    """Primitives SANS indices (sommets par 3) : triangles dont le centre est dans Z ramenés sur leur 1er sommet (POSITION float32).
    (2026-11-27) masques (batiments_entiers) : bâtiments entiers en plus ; Z ne sert plus qu'à 'couper'."""
    import struct as st
    f = Path(f); sv = f.with_name(f.name + sauvegarde); src = sv if sv.exists() else f
    if not sv.exists(): import shutil; shutil.copy2(f, sv)
    d = bytearray(src.read_bytes()); n = st.unpack('<I', d[12:16])[0]; Jd = json.loads(d[20:20 + n]); B0 = 20 + n + 8; tot = 0
    vus = {}
    for nd in Jd['nodes']:
        if 'mesh' not in nd: continue
        M = np.eye(4)
        if 'matrix' in nd: M = np.array(nd['matrix']).reshape(4, 4).T
        if 'translation' in nd: M[:3, 3] += nd['translation']
        for pr in Jd['meshes'][nd['mesh']]['primitives']:
            nom = nd.get('name', ''); cle = (nom, vus.get(nom, 0))
            if Jd['accessors'][pr['attributes']['POSITION']]['count'] >= 3: vus[nom] = cle[1] + 1
            if 'indices' in pr: continue
            a = Jd['accessors'][pr['attributes']['POSITION']]; v = Jd['bufferViews'][a['bufferView']]
            off = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0); stv = v.get('byteStride', 12)
            if stv != 12: continue
            P = np.frombuffer(bytes(d[off:off + a['count'] * 12]), '<f4').reshape(-1, 3).copy()
            W = P @ M[:3, :3].T + M[:3, 3]; T = W[:len(W) // 3 * 3].reshape(-1, 3, 3); c = T.mean(1)
            k = shapely.contains_xy(Z, c[:, 0], c[:, 2]) if Z is not None else np.zeros(len(c), bool)
            if masques is not None and cle in masques and len(masques[cle]) == len(k): k = k | masques[cle]
            idx = np.nonzero(k)[0]
            for i in idx: P[3 * i + 1] = P[3 * i]; P[3 * i + 2] = P[3 * i]
            d[off:off + a['count'] * 12] = P.astype('<f4').tobytes(); tot += len(idx)
    f.write_bytes(d); return tot
# (2026-11-26) bâtiments ENTIERS : retirer triangle par triangle laissait, au bord des zones, des morceaux de bâtiments coupés
# en biais (murs gris en pente). Composantes connexes (sommets soudés à 2 cm) : retirée en entier si au moins 40 % de son
# enveloppe au sol est dans la zone, gardée en entier sinon.
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import MultiPoint
sys.path.insert(0, str(J / 'tools/zone24')); import batiments_entiers as be
def avec_masques(src, filtre=lambda n: True, origine=(0, 0, 0)):
    """(2026-11-27) choisir(node, P, I) pour degenerer : bâtiments entiers (tous nœuds, cf. batiments_entiers) + couper."""
    M = be.masques(src, Z, filtre, origine); vus = {}
    def ch(node, P, I):
        cle = (node, vus.get(node, 0)); vus[node] = cle[1] + 1
        if not filtre(node): return None
        r = M.get(cle, np.zeros(len(I), bool))
        if len(r) != len(I): r = np.zeros(len(I), bool)
        if ZC is not None:
            P = P + np.asarray(origine, float); r = r | couper_masque(P, I, P[I].mean(1))
        return r
    return ch
def entiers(P, I, c):
    r = _entiers(P, I, c)
    if ZC is not None: r = r | couper_masque(P, I, c)
    return r
def couper_masque(P, I, c):
    k = shapely.contains_xy(ZC, c[:, 0], c[:, 2])
    if not k.any(): return k
    q = np.round(P / 0.02).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel()
    T = inv[I]; nv = inv.max() + 1
    g = coo_matrix((np.ones(2 * len(T)), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), shape=(nv, nv))
    lab = connected_components(g, directed=False)[1][T[:, 0]]; L = np.unique(lab[k])
    hull = {l: MultiPoint(P[np.unique(I[lab == l])][:, [0, 2]]).convex_hull.buffer(0.3) for l in L}
    haut = {l: float(P[np.unique(I[lab == l])][:, 1].max()) for l in L}
    par = {l: l for l in L}
    def tete(l):
        while par[l] != l: par[l] = par[par[l]]; l = par[l]
        return l
    for i, a in enumerate(L):                                       # étages / balcons d'un même bâtiment : emprises qui se recouvrent
        for b in L[i + 1:]:
            if hull[a].intersection(hull[b]).area > 0.3 * min(hull[a].area, hull[b].area): par[tete(a)] = tete(b)
    grp = {}
    for l in L: grp.setdefault(tete(l), []).append(l)
    r = np.zeros(len(I), bool)
    for ls in grp.values():
        H = max(haut[l] for l in ls); s = np.isin(lab, ls)
        for pz, hz in ZCL:
            if hz >= H - 1.0: r |= s & shapely.contains_xy(pz, c[:, 0], c[:, 2])
    return r
def _entiers(P, I, c):
    m = shapely.contains_xy(Z, c[:, 0], c[:, 2])
    if not m.any(): return m
    q = np.round(P / 0.02).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel()
    T = inv[I]; nv = inv.max() + 1
    g = coo_matrix((np.ones(2 * len(T)), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), shape=(nv, nv))
    lab = connected_components(g, directed=False)[1][T[:, 0]]; r = np.zeros(len(I), bool)
    for L in np.unique(lab[m]):
        s = lab == L
        if m[s].all(): r |= s; continue
        h = MultiPoint(P[np.unique(I[s])][:, [0, 2]]).convex_hull
        if h.area < 1e-6 or h.intersection(Z).area / h.area >= 0.4: r |= s
    return r
for t in man['tuiles']:
    b = t['bornes']
    if not shapely.box(b[0], b[2], b[1], b[3]).intersects(Z): continue
    o = np.array(t['origine'], float)
    f0 = EX / t['fichier']; src = f0.with_name(f0.name + '.avant_zone24')
    _bat = avec_masques(src if src.exists() else f0, lambda n: n.startswith('map_5osm_buildings'), (o[0], 0, o[1]) if len(o) == 2 else o)
    def ch(node, P, I, o=o):
        if ZR is not None and ('roads_' in node.lower() or node.lower().startswith('sidewalk')):   # (2026-11-26) routes retirées (#18 Bourgogne)
            _bat(node, P, I)                                             # (garde le compte des primitives par nœud)
            c = (P + o)[I].mean(1); k = shapely.contains_xy(ZR, c[:, 0], c[:, 2]); return k if k.any() else None
        return _bat(node, P, I)
    h0 = _h(f0); k = degenerer(f0, indep.avec(t['fichier'], ch), sauvegarde='.avant_zone24', source=src if src.exists() else None)   # (repart de l'original : restaure hors zone)
    if k: tot += k; print(t['fichier'], k)
    if _h(f0) != h0: urls.append(t['fichier'])                         # (à réimporter seulement s'il a changé)
for f in ('assets/centre_buildings_parts/centre_buildings_3.glb', 'assets/centre_buildings_parts/centre_buildings_0.glb',
          'assets/zerktouni_buildings_parts/zerktouni_buildings_0.glb', 'assets/cafes_parts/cafes_0.glb',
          # (2026-11-26, Bourgogne 2 : au nord de y ~ 720 les immeubles sont dans les blocs _1 / _4)
          'assets/zerktouni_buildings_parts/zerktouni_buildings_1.glb', 'assets/centre_buildings_parts/centre_buildings_4.glb', 'assets/cafes_parts/cafes_1.glb'):
    src = (J / f).with_name((J / f).name + '.avant_zone24')
    h0 = _h(J / f)
    try: k = degenerer(J / f, indep.avec(f, avec_masques(src if src.exists() else J / f)), sauvegarde='.avant_zone24', source=src if src.exists() else None)
    except KeyError:
        k = degenerer_sans_index(J / f, ZC, masques=indep.pour_sans_index(f, be.masques(src if src.exists() else J / f, Z))); print('  %s (sans index) : %d triangles' % (f, k))
        if k: tot += k
        if _h(J / f) != h0: urls.append(f)
        continue
    if k: tot += k; print(f, k)
    if _h(J / f) != h0: urls.append(f)
(J / 'tools/zone24/urls_retrait.txt').write_text(','.join(urls))
_ri = indep.retires_par_zone(Z)                                     # (2026-11-30) bâtiments indépendants dans une zone : non posés
if _ri: print('bâtiments indépendants dans les zones (non posés) :', len(_ri))
print('RETRAIT %d triangles, %d fichiers' % (tot, len(urls)))
