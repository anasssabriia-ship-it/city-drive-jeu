"""Le site du McDo d'Aïn Diab, troisième version (2026-11-09, la capture annotée de l'utilisateur
tools/mcdo_aindiab_v3/annotations.png ; plan : tools/mcdo_aindiab_v3/plan_v3.py -> plan_v3.json), en remplacement des
sorties de tools/build_aindiab_mcdo.py (mêmes fichiers, mêmes matériaux am_*) :
  - la pelouse jusqu'au trait vert (la bande sombre entre l'ancienne haie et la promenade), sans trou sous les
    terrasses (le sol à damier ne se bat plus avec le gazon vu de loin) ;
  - le parvis pavé autour du McDo ;
  - à gauche (mauve), une terrasse au même damier ; ses parasols et tables-bancs : terrasse_gauche.py (les pergolas
    d'abord posées ont été remplacées, l'utilisateur voulait des parasols) ;
    à droite (mauve), la terrasse du McDo d'Anfa Place : tools/build_mcdo_terrace.py sur le contour mauve ;
  - le trottoir (dalles grises, comme autour de l'ancien commissariat) : l'ancienne place du commissariat, le bout de
    pelouse à l'est de sa nouvelle place ;
  - (suite, annotations2.png) la chaussée rendue en rouge pour que la route continue (raccord.glb), les boules en inox
    le long du trait jaune, la promenade sud prolongée en bleu (dalle, vague ocre, jardinière, palmiers) ;
  - le commissariat collé au mur végétal ;
  - le chemin bleu ciel recouvert des dalles de la promenade, au niveau du sol ;
  - le mur végétal (haie haute) tout le long du nouveau contour, 0,7 m en dedans ;
  - les boules en inox de la rue en diagonale (celles de la deuxième version), plus le long du trait jaune ;
  - plus de tables de café (la place du commissariat) ni de terrasse aux parasols (terrasse2, trait rouge).

    python3 tools/mcdo_aindiab_v3/plan_v3.py
    blender -b --python tools/mcdo_aindiab_v3/build_site.py -- assets/aindiab_mcdo
    MCDO_SITE=assets/aindiab_mcdo/terrasse_site.json blender -b --python tools/build_mcdo_terrace.py -- assets/aindiab_mcdo/terrasse.glb
"""
import sys, os, json, math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
os.makedirs(out, exist_ok=True)
PLAN = json.load(open('tools/aindiab_mcdo_plan.json'))           # (la deuxième version : le McDo, les boules, les bouches)
V3 = json.load(open('tools/mcdo_aindiab_v3/plan_v3.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
Z = 0.16                                                         # (le niveau des trottoirs du bloc)
ZT = 0.17 + 0.04                                                 # (le dessus du damier de la terrasse de droite)


def V(p, z): return Vector((float(p[0]), float(-p[1]), float(z)))


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def material(name, color=None, image=None, rough=0.9, metal=0.0, cull=True, img=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if image or img:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img or bpy.data.images.load(os.path.abspath(image))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    elif color: b.inputs['Base Color'].default_value = (*srgb(color), 1)
    m.use_backface_culling = cull
    return m


# le damier de la terrasse (tools/build_mcdo_terrace.py : carreaux de 0,6 m, gris clair et gris foncé)
img = bpy.data.images.new('am_damier', 256, 256)
rng = np.random.default_rng(3)
t_ = np.zeros((256, 256, 4), np.float32); t_[..., 3] = 1
light, dark = np.array([0.80, 0.79, 0.76]), np.array([0.44, 0.43, 0.42])
for i in range(2):
    for j in range(2):
        col = light if (i + j) % 2 == 0 else dark
        blk = col[None, None, :] * (1 + 0.04 * rng.standard_normal((128, 128, 1)))
        blk[:2] *= 0.85; blk[:, :2] *= 0.85
        t_[i * 128:(i + 1) * 128, j * 128:(j + 1) * 128, :3] = np.clip(blk, 0, 1)
img.pixels.foreach_set(t_.ravel()); img.pack(); img.file_format = 'JPEG'

M = {'metal_blanc': material('am_pergola', '#f2f2ee', rough=0.4, metal=0.3, cull=False),
     'banc': material('am_banc', image='assets/villas/tex/white.jpg', rough=0.8, cull=False),
     'paves': material('am_paves', image='assets/corniche_mall/paves.jpg', rough=0.85),
     'bordure': material('am_bordure', image='assets/textures/sidewalk/curb_grey.jpg', rough=0.85),
     'inox': material('am_inox', '#c7c9cc', rough=0.22, metal=1.0),
     'gazon': material('am_gazon', image='assets/textures/road/grass.jpg', rough=0.95),
     'trottoir': material('am_trottoir', image='assets/textures/sidewalk/paving_grey.jpg', rough=0.85),
     'damier': material('am_damier', img=img, rough=0.85)}
BM = {k: bmesh.new() for k in M}
for bm in BM.values(): bm.loops.layers.uv.verify()


def face(key, pts, uvs=None, scale=2.4):
    bm = BM[key]; uvl = bm.loops.layers.uv.active
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    for l, p, i in zip(f.loops, pts, range(len(pts))): l[uvl].uv = uvs[i] if uvs else (p.x / scale, p.y / scale)
    return f


def box(key, c, t, n, along, across, z0, z1):
    cs = [c + t * along / 2 + n * across / 2, c - t * along / 2 + n * across / 2, c - t * along / 2 - n * across / 2, c + t * along / 2 - n * across / 2]
    lo = [V(q, z0) for q in cs]; hi = [V(q, z1) for q in cs]
    face(key, lo[::-1]); face(key, hi)
    for k in range(4):
        a, b = k, (k + 1) % 4
        w = float(np.linalg.norm(cs[b] - cs[a]))
        face(key, [lo[a], lo[b], hi[b], hi[a]], [(0, z0), (w, z0), (w, z1), (0, z1)])


def tris(key, T, z, uv=None):
    """des triangles (x, z monde) à la hauteur z, vers le haut ; uv(x, z) -> (u, v), sinon 3 m par image"""
    for t in T:
        vs = [V(q, z) for q in t]
        if (vs[1] - vs[0]).cross(vs[2] - vs[0]).z < 0: vs = vs[::-1]
        face(key, vs, [uv(v.x, -v.y) if uv else (v.x / 3.0, v.y / 3.0) for v in vs])


def skirt(key, ring, z0, z1):
    """les bords verticaux d'un contour (bordure), de z0 à z1"""
    R = [np.array(q) for q in ring]
    for a, b in zip(R, R[1:] + R[:1]):
        w = float(np.linalg.norm(b - a))
        if w < 1e-3: continue
        f = face(key, [V(a, z0), V(b, z0), V(b, z1), V(a, z1)], [(0, z0), (w, z0), (w, z1), (0, z1)])


# --- la pergola de la première version (tools/build_aindiab_mcdo.py), posée sur le damier : sans dalle ni bordure ----
def pergola(c, t, span=16.0, rise=3.5, width=5.6, benches=3, z0=Z):
    t = np.array(t, float); t /= np.linalg.norm(t); n = np.array([-t[1], t[0]])
    h = lambda x: rise * math.sqrt(max(0.0, 1 - (x / (span / 2)) ** 2))
    for s_ in (-1, 1):
        prev = None
        for x in np.linspace(-span / 2, span / 2, 33):
            p = c + t * x + n * s_ * width / 2
            q = (p, z0 + h(x))
            if prev:
                (a, za), (b, zb) = prev, q
                face('metal_blanc', [V(a - n * 0.04, za), V(b - n * 0.04, zb), V(b - n * 0.04, zb + 0.18), V(a - n * 0.04, za + 0.18)])
                face('metal_blanc', [V(b + n * 0.04, zb), V(a + n * 0.04, za), V(a + n * 0.04, za + 0.18), V(b + n * 0.04, zb + 0.18)])
                face('metal_blanc', [V(a - n * 0.04, za + 0.18), V(b - n * 0.04, zb + 0.18), V(b + n * 0.04, zb + 0.18), V(a + n * 0.04, za + 0.18)])
            prev = q
    for x in np.arange(-span / 2 + 0.6, span / 2 - 0.3, 0.45):
        z = z0 + h(x) + 0.18
        box('metal_blanc', c + t * x, t, n, 0.12, width + 0.6, z, z + 0.04)
    for x in (-span * 0.29, 0.0, span * 0.29):
        for s_ in (-1, 1):
            box('metal_blanc', c + t * x + n * s_ * width / 2, t, n, 0.12, 0.12, z0, z0 + h(x) + 0.05)
    for x in np.linspace(-span * 0.31, span * 0.31, benches):
        box('banc', c + t * x, t, n, 2.0, 0.6, z0 + 0.03, z0 + 0.48)


# --- les surfaces ---
tris('gazon', V3['gazon_tris'], Z + 0.03)
xd = np.array([0.66, -0.75]); xd /= np.linalg.norm(xd); zd = np.array([-xd[1], xd[0]])
tris('paves', V3['parvis_tris'], Z + 0.05, lambda x, z: (x / 2.4, -z / 2.4))
# la terrasse de gauche : le damier au niveau de celui de droite, aligné sur la façade du McDo (carreaux de 0,6 m)
tris('damier', V3['terrasse_gauche_tris'], ZT, lambda x, z: ((x * xd[0] + z * xd[1]) / 1.2, (x * zd[0] + z * zd[1]) / 1.2))
skirt('bordure', V3['terrasse_gauche'], Z + 0.02, ZT)
tris('trottoir', V3['trottoir_tris'], Z)
for r_ in V3.get('trottoir_rings', [V3['trottoir']]): skirt('bordure', r_, -0.02, Z)
tris('trottoir', V3['chemin_tris'], 0.02)                        # (le chemin : les dalles de la promenade, au sol)
# les pièces de trottoir sur les anciennes bouches de la rue en diagonale (deuxième version), hors de la nouvelle zone
from_zone = np.array(V3['zone'])


def inside(p, P):
    x, z = p; c = False
    for (x1, z1), (x2, z2) in zip(P, np.roll(P, -1, 0)):
        if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1): c = not c
    return c


for a, b in PLAN['mouth']:
    a, b = np.array(a), np.array(b)
    d = b - a; ln = float(np.linalg.norm(d))
    # (2026-11-09 : ni dans l'entrée de la route refaite : elles y faisaient une grille sombre, trait jaune court)
    if ln < 0.1 or inside((a + b) / 2, from_zone) or any(inside(q_, np.array(V3['route'])) for q_ in (a, b, (a + b) / 2)): continue
    box('trottoir', (a + b) / 2, d / ln, np.array([-d[1], d[0]]) / ln, ln, 1.1, Z - 0.1, Z - 0.005)

# (les pergolas de la terrasse de gauche remplacées par des parasols et les tables-bancs du McDo, 2026-11-09 :
# tools/mcdo_aindiab_v3/terrasse_gauche.py -> terrasse_gauche.glb)
# --- les boules en inox : celles de la rue en diagonale, et le long du trait rose (0,45 m du bord, tous les 2,6 m) ---
POL2 = np.array(V3['police_footprint'])
balls = [b for b in PLAN['balls'] if not inside(b, from_zone) and not inside(b, POL2)]
balls = [[x, z, Z + 0.2] for x, z in balls] + [[x, z, 0.02 + 0.2] for x, z in V3['boules_jaunes']]   # (au bord de la chaussée, côté promenade)
for x, z, y in balls:
    bmesh.ops.create_uvsphere(BM['inox'], u_segments=12, v_segments=8, radius=0.23, matrix=Matrix.Translation(V((x, z), y)))
print('BALLS', len(balls))

# --- la promenade prolongée (bleu) : dalle, vague ocre, jardinière, avec les matériaux de la promenade sud ---
PR = V3['promenade']
bpy.ops.import_scene.gltf(filepath=os.path.abspath('assets/corniche_ain_diab_sud.glb'))
for o in list(scene.objects): bpy.data.objects.remove(o)
for k_, mn in (('cad_beton', 'cad_beton'), ('cad_ocre', 'cad_ocre'), ('cad_gazon', 'cad_gazon')):
    M[k_] = bpy.data.materials[mn]; BM[k_] = bmesh.new(); BM[k_].loops.layers.uv.verify()
tris('cad_beton', PR['dalle_tris'], Z)
skirt('cad_beton', PR['dalle'], -0.02, Z)
tris('cad_ocre', PR['ocre_tris'], Z + 0.01)
tris('cad_ocre', PR.get('ocre_raccord_tris', []), Z + 0.015)            # (raccordée à la piste de corniche_ain_diab.glb)
tris('cad_beton', PR.get('clair_tris', []), Z)
for r_ in PR.get('clair_rings', []): skirt('cad_beton', r_, -0.02, Z)
for ring_, T_ in zip(PR['lits'], PR['lits_tris']):
    tris('cad_gazon', T_, Z + 0.04, lambda x, z: (x / 4.0, -z / 4.0)); skirt('cad_beton', ring_, Z, Z + 0.04)
print('PROMENADE', len(PR['dalle_tris']), 'triangles de dalle,', len(PR['lits']), 'jardinière(s)')
objs = []
for key, bm in BM.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new(key + '_prolongee' if key.startswith('cad_') else 'am_' + key); bm.to_mesh(me); bm.free(); me.materials.append(M[key])
    o = bpy.data.objects.new(me.name, me); scene.collection.objects.link(o); objs.append(o)
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'site.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
print('SITE written', sum(len(o.data.polygons) for o in objs), 'faces')

# --- le mur végétal : des pièces de haie haute tout le long du nouveau contour, 0,7 m en dedans, une tous les 1,9 m ---
ZP = from_zone
ring = np.vstack([ZP, ZP[:1]])
segs = np.diff(ring, axis=0); S = np.concatenate([[0], np.cumsum(np.linalg.norm(segs, axis=1))])
area2 = sum(ZP[i, 0] * ZP[(i + 1) % len(ZP), 1] - ZP[(i + 1) % len(ZP), 0] * ZP[i, 1] for i in range(len(ZP)))
props = []
for s in np.arange(0.95, S[-1], 1.9):
    p = np.array([np.interp(s, S, ring[:, 0]), np.interp(s, S, ring[:, 1])])
    a = np.array([np.interp((s + 1) % S[-1], S, ring[:, 0]), np.interp((s + 1) % S[-1], S, ring[:, 1])])
    b = np.array([np.interp((s - 1) % S[-1], S, ring[:, 0]), np.interp((s - 1) % S[-1], S, ring[:, 1])])
    t = a - b; t /= np.linalg.norm(t)
    n_in = np.array([-t[1], t[0]]) * (1 if area2 > 0 else -1)          # (vers l'intérieur)
    if not inside(p + n_in * 0.7, ZP): n_in = -n_in
    near_pol = min(np.linalg.norm(p - POL2.mean(0)), 99) < 12 and any(np.linalg.norm(p - (a_ + np.clip(np.dot(p - a_, b_ - a_) / np.dot(b_ - a_, b_ - a_), 0, 1) * (b_ - a_))) < 1.0 for a_, b_ in zip(POL2, np.roll(POL2, -1, 0)))
    q = p + n_in * (0.5 if near_pol else 0.7)          # (contre le commissariat : la haie touche son mur)
    props.append(['hedge_high_free', round(float(q[0]), 2), Z, round(float(q[1]), 2), round(float(math.atan2(-t[1], t[0])), 4)])
props += PR['palmiers']                                            # (les palmiers de la promenade prolongée)
json.dump(props, open(os.path.join(out, 'haie.props.json'), 'w'))
print('HEDGE pieces', len(props))

# --- le McDo : la matrice de la deuxième version (inchangée) ; ce que le site remplace ---
old_zone = json.load(open(os.path.join(out, 'zone.json')))
cut = V3['route_tris'] + PR['dalle_tris'] + PR.get('clair_tris', []) + PR.get('coupe_tris', []) + V3['gazon_tris'] + V3['parvis_tris'] + V3['terrasse_gauche_tris'] + V3['trottoir_tris'] + V3['chemin_tris']
# (sous la terrasse de droite aussi : son damier est dans terrasse.glb)
TD = V3['terrasse_droite']; cut += [[TD[0], TD[i], TD[i + 1]] for i in range(1, len(TD) - 1)]
# (le chemin bleu ciel fermé à la circulation : 4 m autour)
C = np.array(V3['cyan'])
chemin_ferme = []
for a, b in zip(C[:-1:4], C[4::4]):
    d = b - a; ln = np.linalg.norm(d); n = np.array([-d[1], d[0]]) / ln * 4
    chemin_ferme.append([(a - n).round(2).tolist(), (b - n).round(2).tolist(), (b + n).round(2).tolist(), (a + n).round(2).tolist()])
json.dump({'_doc': "tools/mcdo_aindiab_v3/build_site.py (2026-11-09) : le bloc du McDonald's d'Aïn Diab (les bâtiments et arbres de la carte retirés, le sol découpé sous le site, ses rues et le chemin bleu ciel fermés)",
           'replace': [PLAN['outline'], PLAN['zone'], V3['zone']], 'noTrees': True, 'cut': cut,
           'closedRoads': [V3['zone'], PLAN['zone']] + chemin_ferme,
           'mcdonalds': old_zone['mcdonalds']}, open(os.path.join(out, 'zone.json'), 'w'), indent=1)
# la terrasse de droite pour tools/build_mcdo_terrace.py : le contour mauve (convexe), arrondi
site = json.load(open(os.path.join(out, 'terrasse_site.json')))


def rounded_poly(P, r=3.0, k=8):
    P = np.array(P, float); out_ = []
    for i in range(len(P)):
        a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]
        if np.linalg.norm(a - b) < 1e-6 or np.linalg.norm(c - b) < 1e-6: continue
        u_, v_ = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        ang = math.acos(np.clip(np.dot(u_, v_), -1, 1))
        if ang > math.radians(175): out_.append(b); continue
        rr = min(r, 0.45 * np.linalg.norm(a - b) * math.tan(ang / 2), 0.45 * np.linalg.norm(c - b) * math.tan(ang / 2))
        dd = rr / math.tan(ang / 2)
        p0, p1 = b + u_ * dd, b + v_ * dd
        cen = b + (u_ + v_) / np.linalg.norm(u_ + v_) * rr / math.sin(ang / 2)
        a0, a1 = math.atan2(*(p0 - cen)[::-1]), math.atan2(*(p1 - cen)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for tt in np.linspace(0, 1, k): out_.append(cen + rr * np.array([math.cos(a0 + da * tt), math.sin(a0 + da * tt)]))
    return [[round(float(x), 2), round(float(z), 2)] for x, z in out_]


site['terrace'] = rounded_poly(TD); site['mur_proche'] = True
site['_doc'] = "tools/mcdo_aindiab_v3/build_site.py : la terrasse du McDonald's d'Aïn Diab sur le contour mauve de droite (tools/build_mcdo_terrace.py MCDO_SITE)"
json.dump(site, open(os.path.join(out, 'terrasse_site.json'), 'w'), indent=1)
print('ZONE written; terrace outline', len(site['terrace']), 'points')

# --- la chaussée rendue (rouge) : un morceau de route au niveau de la route élargie (0,046 m), raccord.glb ---
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
for t in V3['route_tris']:
    vs = [bm.verts.new(V(q, 0.046)) for q in t]
    if (vs[1].co - vs[0].co).cross(vs[2].co - vs[0].co).z < 0: vs = vs[::-1]
    f = bm.faces.new(vs)
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 6.0, l.vert.co.y / 6.0)
me = bpy.data.meshes.new('roads_secondary_mcdo'); bm.to_mesh(me); me.materials.append(material('ce_asphalte', '#3a3a3a', rough=0.9))
o = bpy.data.objects.new('roads_secondary_mcdo', me); bpy.context.scene.collection.objects.link(o); o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'raccord.glb'), export_format='GLB', use_selection=True)
print('RACCORD written', len(V3['route_tris']), 'triangles')
