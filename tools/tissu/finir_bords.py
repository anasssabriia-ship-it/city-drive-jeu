# (2026-12-02) « affine le maillot, il n'est pas bien fini au bord » : la coque du t-shirt (separer_tshirt.py) était
# découpée face par face d'après la couleur de la texture -> bas, manches et col dentelés (dents de triangles), petits
# morceaux isolés (filet rouge sur le cou, éclats sur le jean), trous, bord d'épaisseur nulle.
# Ce script reprend l'objet « tshirt » d'un glb (morocco_peau.glb) :
#   1. îlots < 150 faces retirés, « dents » (faces seules en pointe sur le bord) retirées, petits trous bouchés ;
#   2. les 4 grands bords (bas, 2 manches, col) lissés le long de la boucle et reprojetés sur la coque d'origine, UV
#      ré-interpolés au point projeté (le liseré vert suit), premier anneau intérieur détendu ;
#   3. ourlet : bord roulé (0,25 cm) puis bande retournée vers l'intérieur (1,6 cm, 0,55 cm sous la coque), même UV
#      et mêmes poids de peau que le bord -> vraie épaisseur, et le corps peint n'est plus visible sous le bord ;
#   4. le bas et les manches descendent de 0,6 cm (ils recouvrent le maillot peint du corps).
#   blender -b -P tools/tissu/finir_bords.py -- <entrée.glb> <sortie.glb> [rapport.json]
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
args = sys.argv[sys.argv.index('--') + 1:]
src, dst = args[:2]
rapport = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Ico'): bpy.data.objects.remove(o)
ts = next(o for o in bpy.data.objects if o.type == 'MESH' and 'tshirt' in o.name.lower())
me = ts.data
bm = bmesh.new(); bm.from_mesh(me)
uvl = bm.loops.layers.uv.active
dl = bm.verts.layers.deform.active
rapport['faces_avant'] = len(bm.faces)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)

# --- 1a. îlots
def composantes():
    vu = set(); comps = []
    for f in bm.faces:
        if f.index in vu: continue
        pile = [f]; c = []; vu.add(f.index)
        while pile:
            g = pile.pop(); c.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in vu: vu.add(h.index); pile.append(h)
        comps.append(c)
    return comps
bm.faces.ensure_lookup_table()
petits = [f for c in composantes() if len(c) < 150 for f in c]
rapport['ilots_retires'] = len(petits)
bmesh.ops.delete(bm, geom=petits, context='FACES')

# --- 1b. dents : face dont un sommet de bord n'appartient qu'à elle (pointe), 6 passes
retirees = 0
for _ in range(6):
    bm.faces.ensure_lookup_table()
    dents = set()
    for v in bm.verts:
        if v.is_boundary and len(v.link_faces) == 1:
            f = v.link_faces[0]
            if sum(1 for e in f.edges if e.is_boundary) >= 2: dents.add(f)
    if not dents: break
    retirees += len(dents)
    bmesh.ops.delete(bm, geom=list(dents), context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
rapport['dents_retirees'] = retirees

# --- boucles de bord
def boucles():
    bords = {e for e in bm.edges if e.is_boundary}; res = []
    while bords:
        e0 = bords.pop(); v0, v = e0.verts; chaine = [v0, v]; e = e0
        while v is not v0:
            suiv = [x for x in v.link_edges if x in bords]
            if not suiv: break
            e = suiv[0]; bords.discard(e); v = e.other_vert(v); chaine.append(v)
        if chaine[-1] is v0: chaine.pop()
        res.append(chaine)
    return res
def perimetre(c): return sum((c[i].co - c[(i + 1) % len(c)].co).length for i in range(len(c)))

# --- 1c. petits trous bouchés (périmètre < 25 cm), UV / poids repris des sommets
bm.verts.ensure_lookup_table()
def uv_de(v):
    return v.link_loops[0][uvl].uv.copy() if v.link_loops else Vector((0, 0))
trous = [c for c in boucles() if perimetre(c) < 0.25 and len(c) >= 3]
for c in trous:
    try:
        uvs = {v: uv_de(v) for v in c}
        r = bmesh.ops.contextual_create(bm, geom=[e for i in range(len(c)) for e in c[i].link_edges if e.other_vert(c[i]) is c[(i + 1) % len(c)]])
        for f in r['faces']:
            for l in f.loops: l[uvl].uv = uvs.get(l.vert, l[uvl].uv)
    except Exception as ex: print('trou non bouché', ex)
rapport['trous_bouches'] = len(trous)

# --- 2. grands bords lissés et reprojetés
ref = bm.copy(); bmesh.ops.triangulate(ref, faces=ref.faces[:])
ref.faces.ensure_lookup_table(); ruv = ref.loops.layers.uv.active
bvh = BVHTree.FromBMesh(ref)
def projeter(p):
    q, n, i, d = bvh.find_nearest(p)
    f = ref.faces[i]; a, b, c = (l.vert.co for l in f.loops)
    ua, ub, uc = (l[ruv].uv.to_3d() for l in f.loops)
    return q, barycentric_transform(q, a, b, c, ua, ub, uc).to_2d()
grands = sorted(boucles(), key=perimetre, reverse=True)[:4]
zs = [sum(v.co.z for v in c) / len(c) for c in grands]
noms = {}
for c, z in zip(grands, zs):
    cx = sum(v.co.x for v in c) / len(c)
    noms[id(c)] = 'bas' if z == min(zs) else ('col' if z == max(zs) else ('manche_d' if cx < 0 else 'manche_g'))
rapport['bords'] = {noms[id(c)]: {'sommets': len(c), 'perimetre_cm': round(perimetre(c) * 100, 1)} for c in grands}
def rugosite(c):   # écart moyen à la moyenne des voisins (cm) : mesure du « dentelé »
    return 100 * sum((c[i].co - (c[i - 1].co + c[(i + 1) % len(c)].co) / 2).length for i in range(len(c))) / len(c)
for c in grands: rapport['bords'][noms[id(c)]]['dentele_avant_mm'] = round(10 * rugosite(c), 2)
anneau1 = set()
for c in grands:
    for v in c:
        for e in v.link_edges:
            w = e.other_vert(v)
            if not w.is_boundary: anneau1.add(w)
for it in range(40):
    for c in grands:
        n = len(c); P = [v.co.copy() for v in c]
        for i, v in enumerate(c):
            v.co = 0.5 * P[i] + 0.25 * (P[i - 1] + P[(i + 1) % n])
    if it % 2 == 1:
        for w in anneau1:
            nb = [e.other_vert(w).co for e in w.link_edges]
            w.co = 0.7 * w.co + 0.3 * sum(nb, Vector()) / len(nb)
    for v in list(anneau1) + [v for c in grands for v in c]:
        q, uv = projeter(v.co); v.co = q
for v in list(anneau1) + [v for c in grands for v in c]:
    q, uv = projeter(v.co)
    for l in v.link_loops: l[uvl].uv = uv
for c in grands: rapport['bords'][noms[id(c)]]['dentele_apres_mm'] = round(10 * rugosite(c), 2)

# --- 3./4. ourlet
bm.normal_update()
haut = Vector((0, 0, 1))
def poids(v): return dict(v[dl]) if dl else {}
nouvelles = 0
for c in grands:
    nom = noms[id(c)]; n = len(c)
    # sens « vers l'extérieur du tissu » au bord (dans le plan de la surface)
    T = []; N = []
    for i, v in enumerate(c):
        e_dir = (c[(i + 1) % n].co - c[i - 1].co).normalized()
        nv = v.normal.normalized()
        t = e_dir.cross(nv).normalized()
        f = v.link_faces[0]; ctr = f.calc_center_median()
        if (v.co - ctr).dot(t) < 0: t = -t
        T.append(t); N.append(nv)
    # bas et manches un peu plus longs (recouvrent le maillot peint du corps) ; pas le col
    if nom != 'col':
        for i, v in enumerate(c): v.co += T[i] * 0.006
    A, B = [], []
    for i, v in enumerate(c):
        a = bm.verts.new(v.co + T[i] * 0.0025 - N[i] * 0.003)
        b = bm.verts.new(v.co - T[i] * 0.016 - N[i] * 0.0055)
        if dl:
            for k, w in poids(v).items(): a[dl][k] = w; b[dl][k] = w
        A.append(a); B.append(b)
    uvs = [uv_de(v) for v in c]
    for i in range(n):
        j = (i + 1) % n
        for quad in ((c[i], c[j], A[j], A[i]), (A[i], A[j], B[j], B[i])):
            try:
                f = bm.faces.new(quad); nouvelles += 1
                for l in f.loops:
                    k = i if l.vert in (c[i], A[i], B[i]) else j
                    l[uvl].uv = uvs[k]
                f.smooth = True
            except ValueError: pass
rapport['faces_ourlet'] = nouvelles
for f in bm.faces: f.smooth = True
bm.normal_update()
rapport['faces_apres'] = len(bm.faces)
bm.to_mesh(me); bm.free(); ref.free()
me.update()
if len(args) > 2: json.dump(rapport, open(args[2], 'w'), indent=1)
print('RAPPORT', json.dumps(rapport))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=False, export_skins=True, export_animations=False)
print('->', dst)
