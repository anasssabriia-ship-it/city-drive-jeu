"""Bâtiments indépendants (2026-11-30) : chaque bâtiment ENTIER du quartier test (tuiles de quartier.json + blocs
d'immeubles posés en repères qui s'y trouvent) devient un objet séparé, sélectionnable un par un dans l'éditeur Unreal.

État ACTUEL des fichiers (ce que les zones ont déjà retiré reste retiré : triangles dégénérés ignorés).
Regroupement en bâtiments = règle de tools/zone24/batiments_entiers.py (tous nœuds ET tous fichiers du quartier :
murs, toits, étages, matériaux des blocs zb_*, devantures cafes_* ; emprises qui se recouvrent à 60 %, petits morceaux
rattachés au bâtiment voisin à moins de 1,5 m).

Sorties :
  assets/independants/<tuile>/batiments_<tuile>.glb   un nœud + un maillage par bâtiment (BAT_<tuile>_<n>), sommets
                                                       relatifs au pivot = centre de la base ; matériaux de mêmes noms
                                                       que les tuiles (M_xxx) et les blocs (zb_*, cafe_*)
  assets/independants/materiaux_blocs.glb             un triangle par matériau zb_* / cafe_* (avec ses textures) :
                                                       importé une fois avec matériaux -> /Game/Casa/Batiments/_Materiaux
  assets/independants/batiments.json                  manifeste (id, fichier, nœud, matrice, emprise, hauteur...)
  assets/independants/masques/<fichier>.npz           triangles retirés de chaque tuile / bloc (clé « nœud|k », k = n-ième
                                                       primitive non vide du nœud) : tools/zone24/retirer.py repart des
                                                       originaux .avant_zone24 et doit les retirer encore (sinon doublons)
  les tuiles / blocs eux-mêmes : triangles extraits dégénérés (sauvegardes .avant_independants)
    python tools/independants/decouper.py            -> compte seulement (rien n'est écrit)
    python tools/independants/decouper.py --ecrire   -> écrit tout (refuse si batiments.json existe : ids stables)"""
import json, sys, os, struct, shutil
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import MultiPoint, Polygon, box
J = Path('C:/dev/game'); EX = J / 'export_unreal'; ICI = Path(__file__).parent
sys.path.insert(0, str(J / 'tools/zone24')); import batiments_entiers as be
from batiments_entiers import GLB
OUT = J / 'assets/independants'
CFG = json.loads((ICI / 'quartier.json').read_text(encoding='utf8'))
man = json.loads((EX / 'manifeste.json').read_text(encoding='utf8'))
TUILES = [t for t in man['tuiles'] if Path(t['fichier']).stem in CFG['tuiles']]
BOITES = {Path(t['fichier']).stem: box(t['bornes'][0], t['bornes'][2], t['bornes'][1], t['bornes'][3]) for t in TUILES}
QUARTIER = shapely.union_all(list(BOITES.values()))
SAUVEGARDE = '.avant_independants'

def blocs():
    """Blocs d'immeubles (assets/*_parts/*.glb) posés en repères à l'identité et qui touchent le quartier."""
    ident = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    urls = sorted({r['url'] for r in man['reperes'] if '_parts/' in r['url'] and r['matrice'] == ident})
    out = []
    for u in urls:
        if not (J / u).exists(): continue
        P = np.concatenate([p for _, _, p, _ in GLB(J / u).geometry((0, 0, 0))])
        if box(P[:, 0].min(), P[:, 2].min(), P[:, 0].max(), P[:, 2].max()).intersects(QUARTIER): out.append(u)
    return out

def sources():
    """[(nom court, chemin, origine, filtre nœud)]"""
    s = [(t['fichier'], EX / t['fichier'], np.asarray(t['origine'], float), lambda n: n.startswith('map_5osm_buildings')) for t in TUILES]
    s += [(u, J / u, np.zeros(3), lambda n: True) for u in blocs()]
    return s

def morceaux_de(nom, chemin, origine, filtre):
    """Morceaux (composantes connexes, sommets soudés à 2 cm) des triangles NON dégénérés : dicts."""
    out = []; vus = {}
    for node, prim, P, ids in GLB(chemin).geometry((0, 0, 0)):
        P = np.asarray(P, float) + origine; I = np.asarray(ids).reshape(-1, 3)
        if not len(I): continue
        k = vus.get(node, 0); vus[node] = k + 1
        if not filtre(node): continue
        T = P[I]; aire = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
        ok = (aire > 1e-9) & (I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])
        if not ok.any(): continue
        c = T.mean(1); proche = ok & shapely.contains_xy(QUARTIER.buffer(60), c[:, 0], c[:, 2])
        if not proche.any(): continue
        tri = np.nonzero(ok)[0]; lab = be.composantes(P, I[tri])
        for L in np.unique(lab):
            t = tri[lab == L]; V = P[np.unique(I[t])]
            out.append(dict(src=nom, cle='%s|%d' % (node, k), node=node, prim=prim, tri=t, hull=MultiPoint(V[:, [0, 2]]).convex_hull,
                            bas=float(V[:, 1].min()), haut=float(V[:, 1].max())))
    return out

def grouper(ms):
    """Même règle que batiments_entiers.masques, sur tous les morceaux."""
    n = len(ms); par = list(range(n))
    def tete(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    H = [m['hull'] for m in ms]; arbre = shapely.STRtree(H)
    for a, b in zip(*arbre.query(H, predicate='intersects')):
        if a >= b: continue
        if H[a].intersection(H[b]).area > be.RECOUVRE * min(H[a].area, H[b].area): par[tete(a)] = tete(b)
    taille = {}
    for i in range(n): taille[tete(i)] = taille.get(tete(i), 0) + H[i].area
    for i in range(n):
        if taille[tete(i)] >= be.PETIT: continue
        cand = [j for j in arbre.query(H[i].buffer(be.PROCHE)) if tete(j) != tete(i) and taille[tete(j)] >= be.PETIT]
        if cand:
            j = min(cand, key=lambda j: H[i].distance(H[j])); par[tete(i)] = tete(j)
    g = {}
    for i in range(n): g.setdefault(tete(i), []).append(i)
    return list(g.values())

def lire_attr(g, prim, nom):
    a = prim['attributes'].get(nom)
    if a is None: return None
    acc = g.doc['accessors'][a]; x = g.read(a).astype(np.float32)
    if acc.get('normalized'):
        x = x / {5121: 255.0, 5123: 65535.0, 5120: 127.0, 5122: 32767.0}[acc['componentType']]
    return x

class Ecrivain:
    """GLB minimal : nœuds BAT -> maillage -> primitives (POSITION, NORMAL, TEXCOORD_0, COLOR_0), matériaux par nom."""
    def __init__(self): self.blob = bytearray(); self.doc = dict(asset=dict(version='2.0', generator='tools/independants'), scenes=[dict(nodes=[])], scene=0,
                                                                nodes=[], meshes=[], accessors=[], bufferViews=[], buffers=[{}], materials=[]); self.mats = {}
    def vue(self, b, cible):
        self.blob += b'\0' * ((-len(self.blob)) % 4); o = len(self.blob); self.blob += b
        self.doc['bufferViews'].append(dict(buffer=0, byteOffset=o, byteLength=len(b), target=cible)); return len(self.doc['bufferViews']) - 1
    def acc(self, x, typ, cible=34962):
        x = np.ascontiguousarray(x); v = self.vue(x.tobytes(), cible)
        a = dict(bufferView=v, componentType=5126 if x.dtype == np.float32 else 5125, count=len(x), type=typ)
        if typ == 'VEC3' and x.dtype == np.float32: a['min'] = x.min(0).tolist(); a['max'] = x.max(0).tolist()
        self.doc['accessors'].append(a); return len(self.doc['accessors']) - 1
    def materiau(self, nom):
        if nom not in self.mats:
            self.doc['materials'].append(dict(name=nom, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1))); self.mats[nom] = len(self.doc['materials']) - 1
        return self.mats[nom]
    def batiment(self, nom, pivot, parts):
        """parts : {matériau: [(P monde, N, UV, C, I)]}"""
        prims = []
        for mat, L in parts.items():
            Ps, Ns, Us, Cs, Is, base = [], [], [], [], [], 0
            for P, N, U, C, I in L:
                Ps.append(P - pivot); Ns.append(N); Us.append(U); Cs.append(C); Is.append(I + base); base += len(P)
            at = dict(POSITION=self.acc(np.concatenate(Ps).astype(np.float32), 'VEC3'))
            if all(n is not None for n in Ns): at['NORMAL'] = self.acc(np.concatenate(Ns).astype(np.float32), 'VEC3')
            if all(u is not None for u in Us): at['TEXCOORD_0'] = self.acc(np.concatenate(Us).astype(np.float32), 'VEC2')
            if all(c is not None for c in Cs):
                C = np.concatenate([c if c.shape[1] == 4 else np.c_[c, np.ones(len(c))] for c in Cs]).astype(np.float32); at['COLOR_0'] = self.acc(C, 'VEC4')
            prims.append(dict(attributes=at, indices=self.acc(np.concatenate(Is).astype(np.uint32).ravel(), 'SCALAR', 34963), material=self.materiau(mat)))
        self.doc['meshes'].append(dict(name=nom, primitives=prims))
        self.doc['nodes'].append(dict(name=nom, mesh=len(self.doc['meshes']) - 1)); self.doc['scenes'][0]['nodes'].append(len(self.doc['nodes']) - 1)
    def ecrire(self, f):
        self.doc['buffers'][0]['byteLength'] = len(self.blob)
        j = json.dumps(self.doc, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4); self.blob += b'\0' * ((-len(self.blob)) % 4)
        Path(f).parent.mkdir(parents=True, exist_ok=True)
        Path(f).write_bytes(struct.pack('<III', 0x46546c67, 2, 28 + len(j) + len(self.blob)) + struct.pack('<II', len(j), 0x4e4f534a) + j
                            + struct.pack('<II', len(self.blob), 0x004e4942) + bytes(self.blob))

def nom_tuile(t): return Path(t).stem          # 'tile_-1_-1'

def materiaux_blocs(chemins):
    """Un triangle par matériau des blocs (avec textures, images recopiées) : porteur des matériaux zb_* / cafe_*."""
    w = Ecrivain(); w.doc.update(images=[], textures=[], samplers=[]); faits = {}
    for ch in chemins:
        g = GLB(ch); d = g.doc
        for mi, m in enumerate(d.get('materials', [])):
            if m['name'] in faits: continue
            m = json.loads(json.dumps(m))
            def tex(ref):
                t = d['textures'][ref['index']]; im = d['images'][t['source']]; v = d['bufferViews'][im['bufferView']]
                b = bytes(g.blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])
                w.doc['images'].append(dict(name=im.get('name', m['name']), mimeType=im['mimeType'], bufferView=w.vue(b, None)))
                w.doc['bufferViews'][-1].pop('target')
                nt = dict(source=len(w.doc['images']) - 1)
                if 'sampler' in t: w.doc['samplers'].append(d['samplers'][t['sampler']]); nt['sampler'] = len(w.doc['samplers']) - 1
                w.doc['textures'].append(nt); ref = dict(ref); ref['index'] = len(w.doc['textures']) - 1; return ref
            pbr = m.get('pbrMetallicRoughness', {})
            for k in ('baseColorTexture', 'metallicRoughnessTexture'):
                if k in pbr: pbr[k] = tex(pbr[k])
            for k in ('normalTexture', 'emissiveTexture', 'occlusionTexture'):
                if k in m: m[k] = tex(m[k])
            w.doc['materials'].append(m); faits[m['name']] = len(w.doc['materials']) - 1
    k = 0
    for nom, i in faits.items():
        P = np.array([[k, 0, 0], [k + 1, 0, 0], [k, 1, 0]], np.float32); k += 2
        w.doc['meshes'].append(dict(name='porteur_' + nom, primitives=[dict(attributes=dict(POSITION=w.acc(P, 'VEC3'), NORMAL=w.acc(np.tile([[0, 0, 1]], (3, 1)).astype(np.float32), 'VEC3'),
                                     TEXCOORD_0=w.acc(np.array([[0, 0], [1, 0], [0, 1]], np.float32), 'VEC2')), indices=w.acc(np.array([0, 1, 2], np.uint32), 'SCALAR', 34963), material=i)]))
        w.doc['nodes'].append(dict(name='porteur_' + nom, mesh=len(w.doc['meshes']) - 1)); w.doc['scenes'][0]['nodes'].append(len(w.doc['nodes']) - 1)
    w.ecrire(OUT / 'materiaux_blocs.glb'); return sorted(faits)

def degenerer_masques(f, masques):
    """Triangles des masques ramenés sur leur 1er sommet (indices réécrits ; primitives sans indices : positions)."""
    f = Path(f); sv = f.with_name(f.name + SAUVEGARDE)
    if not sv.exists(): shutil.copy2(f, sv)
    d = bytearray(f.read_bytes()); n = struct.unpack('<I', d[12:16])[0]; Jd = json.loads(d[20:20 + n]); B0 = 20 + n + 8; tot = 0
    vus = {}
    for nd in Jd['nodes']:
        if 'mesh' not in nd: continue
        for pr in Jd['meshes'][nd['mesh']]['primitives']:
            nom = nd.get('name', '')
            ap = Jd['accessors'][pr['attributes']['POSITION']]
            vide = (Jd['accessors'][pr['indices']]['count'] if 'indices' in pr else ap['count']) < 3
            if vide: continue
            cle = '%s|%d' % (nom, vus.get(nom, 0)); vus[nom] = vus.get(nom, 0) + 1
            m = masques.get(cle)
            if m is None or not m.any(): continue
            kk = np.nonzero(m)[0]
            if 'indices' in pr:
                a = Jd['accessors'][pr['indices']]; v = Jd['bufferViews'][a['bufferView']]; off = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
                dt = {5121: '<u1', 5123: '<u2', 5125: '<u4'}[a['componentType']]; sz = np.dtype(dt).itemsize
                Ix = np.frombuffer(bytes(d[off:off + a['count'] * sz]), dt).reshape(-1, 3).copy()
                Ix[kk, 1] = Ix[kk, 0]; Ix[kk, 2] = Ix[kk, 0]; d[off:off + a['count'] * sz] = Ix.astype(dt).tobytes()
            else:
                v = Jd['bufferViews'][ap['bufferView']]; off = B0 + v.get('byteOffset', 0) + ap.get('byteOffset', 0)
                assert v.get('byteStride', 12) == 12 and ap['componentType'] == 5126
                P = np.frombuffer(bytes(d[off:off + ap['count'] * 12]), '<f4').reshape(-1, 3).copy()
                P[3 * kk + 1] = P[3 * kk]; P[3 * kk + 2] = P[3 * kk]; d[off:off + ap['count'] * 12] = P.astype('<f4').tobytes()
            tot += len(kk)
    f.write_bytes(d); return tot

def fichier_masque(src): return OUT / 'masques' / (src.replace('/', '__') + '.npz')

def main(ecrire):
    if ecrire and (OUT / 'batiments.json').exists():
        sys.exit('assets/independants/batiments.json existe déjà (ids stables) : rien refait')
    srcs = sources(); print('sources :', [s[0] for s in srcs])
    ms = []
    for nom, ch, o, filtre in srcs:
        m = morceaux_de(nom, ch, o, filtre); ms += m; print('  %-60s %6d morceaux' % (nom, len(m)))
    groupes = grouper(ms); print('morceaux %d -> bâtiments %d' % (len(ms), len(groupes)))
    bats = {}                                                             # tuile -> [groupe]
    for gr in groupes:
        U = shapely.union_all([ms[i]['hull'] for i in gr]); c = U.centroid
        t = next((k for k, b in BOITES.items() if b.contains(c)), None)
        if t: bats.setdefault(t, []).append((round(c.x, 1), round(c.y, 1), gr, U))
    for t, L in sorted(bats.items()):
        L.sort(key=lambda x: (x[1], x[0]))
        aires = np.array([x[3].area for x in L]); print('  %s : %d bâtiments (emprise médiane %.0f m², < 20 m² : %d)' % (t, len(L), np.median(aires), int((aires < 20).sum())))
    if not ecrire: return
    # ---- écriture
    OUT.mkdir(parents=True, exist_ok=True); (OUT / 'masques').mkdir(exist_ok=True)
    glbs = {nom: GLB(ch) for nom, ch, _, _ in srcs}; orig = {nom: o for nom, _, o, _ in srcs}
    prims = {}
    for nom, g in glbs.items():
        vus = {}
        for node, prim, P, ids in g.geometry((0, 0, 0)):
            I = np.asarray(ids).reshape(-1, 3)
            if not len(I): continue
            k = vus.get(node, 0); vus[node] = k + 1; prims[(nom, '%s|%d' % (node, k))] = (prim, np.asarray(P, float) + orig[nom], I)
    masques = {}; manif = dict(_doc='tools/independants/decouper.py (2026-11-30) : un objet par bâtiment entier ; matrice = jeu, colonne par colonne (pivot = centre de la base)',
                               quartier=CFG['tuiles'], sources=[s[0] for s in srcs], batiments=[])
    mats_blocs = materiaux_blocs([J / u for u in blocs()])
    for t, L in sorted(bats.items()):
        w = Ecrivain(); fich = 'assets/independants/%s/batiments_%s.glb' % (t, t)
        for n, (cx, cz, gr, U) in enumerate(L):
            bid = 'BAT_%s_%04d' % (t, n)
            bas = min(ms[i]['bas'] for i in gr); haut = max(ms[i]['haut'] for i in gr)
            pivot = np.array([cx, bas, cz]); parts = {}; srcs_b = {}
            for i in gr:
                m = ms[i]; prim, P, I = prims[(m['src'], m['cle'])]; g = glbs[m['src']]
                masques.setdefault(m['src'], {}).setdefault(m['cle'], np.zeros(len(I), bool))[m['tri']] = True
                Ii = I[m['tri']]; u, inv = np.unique(Ii.ravel(), return_inverse=True)
                N = lire_attr(g, prim, 'NORMAL'); UV = lire_attr(g, prim, 'TEXCOORD_0'); C = lire_attr(g, prim, 'COLOR_0')
                mat = g.doc['materials'][prim['material']]['name'] if 'material' in prim else 'M_defaut'
                parts.setdefault(mat, []).append((P[u], None if N is None else N[u], None if UV is None else UV[u], None if C is None else C[u], inv.reshape(-1, 3)))
                srcs_b[m['src']] = srcs_b.get(m['src'], 0) + len(m['tri'])
            w.batiment(bid, pivot, parts)
            M = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, float(pivot[0]), float(pivot[1]), float(pivot[2]), 1]
            Uc = U.simplify(0.2)
            manif['batiments'].append(dict(id=bid, tuile=t, fichier=fich, noeud=bid, matrice=M, emprise=[[round(x, 2), round(z, 2)] for x, z in Uc.exterior.coords] if Uc.geom_type == 'Polygon' else [],
                                           bas=round(bas, 2), hauteur=round(haut - bas, 2), triangles=int(sum(srcs_b.values())), sources=srcs_b))
        w.ecrire(J / fich); print('écrit', fich, '%.1f Mo' % ((J / fich).stat().st_size / 1e6))
    tot = 0
    for src, mk in masques.items():
        np.savez_compressed(fichier_masque(src), **{k: v for k, v in mk.items()})
        ch = next(ch for nom, ch, _, _ in srcs if nom == src); k = degenerer_masques(ch, mk); tot += k; print('  retiré de %s : %d triangles' % (src, k))
    manif['materiaux_blocs'] = mats_blocs
    (OUT / 'batiments.json').write_text(json.dumps(manif, indent=0), encoding='utf8')
    print('FINI : %d bâtiments, %d triangles retirés des tuiles / blocs' % (len(manif['batiments']), tot))

if __name__ == '__main__':
    main('--ecrire' in sys.argv)
