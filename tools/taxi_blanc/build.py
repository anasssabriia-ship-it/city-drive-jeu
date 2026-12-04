"""Le grand taxi blanc (Dacia Lodgy à damiers turquoise), étape 2 (2026-11-09, l'utilisateur : « reconstruis ce taxi
blanc avec les mêmes matériaux que tu as utilisés avant », c.-à-d. comme le petit taxi rouge : de vrais matériaux, des
roues nommées, des inscriptions nettes, aucune marque).
Entrées : assets/taxi_blanc/source/lodgy_decime.glb (tools/taxi_blanc/decime.py), la texture d'origine
assets/taxi_blanc/source/diffuse.png, les dessins de tools/taxi_blanc/prep.py.
- matériaux par face, selon la couleur de la texture et la place : peinture blanche brillante, vitres (sombres,
  très lisses), plastique noir mat, feux, pneus (« taxi_tire »), jantes ; la texture reste sur tous ;
- les roues découpées (cylindres autour des centres mesurés sur tools/taxi_blanc/vues) et nommées WheelFL... ;
- la texture repeinte à partir de la position 3D de chaque pixel : la bande à damiers turquoise (deux rangées de
  carrés de 6 cm, ligne de la référence), l'emblème des portières avant, les deux plaques, le logo de la calandre
  masqué ;
- le dôme TAXI du toit refait (coin arrondi, faces avant et arrière à tex/dome.png).
    blender -b --python tools/taxi_blanc/build.py   -> assets/traffic/grand_taxi.glb"""
import bpy, bmesh, math
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix
ROOT = Path(__file__).resolve().parents[2]; TEX = ROOT / 'assets/taxi_blanc/tex'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/taxi_blanc/source/lodgy_decime.glb'))
o = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.name = 'carrosserie'
img = bpy.data.images.load(str(ROOT / 'assets/taxi_blanc/source/diffuse.png'))
IW, IH = img.size
PIX = np.array(img.pixels[:], dtype=np.float32).reshape(IH, IW, 4)          # (de bas en haut)
bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.faces.ensure_lookup_table(); bm.normal_update()   # (les faces créées par la triangulation n'ont pas encore de normale)
uvl = bm.loops.layers.uv.active
def sample(f):
    cs = [PIX[min(IH - 1, int((l[uvl].uv.y % 1) * IH)), min(IW - 1, int((l[uvl].uv.x % 1) * IW)), :3] for l in f.loops]
    u = sum(l[uvl].uv.x for l in f.loops) / 3; v = sum(l[uvl].uv.y for l in f.loops) / 3
    cs.append(PIX[min(IH - 1, int((v % 1) * IH)), min(IW - 1, int((u % 1) * IW)), :3])
    return np.median(np.array(cs), axis=0)

# --- les roues ---
WC = {'F': (-1.4375, .30), 'R': (1.4125, .30)}; RW = .335
def wheel_of(c):
    if abs(c.x) < .55: return None
    for fb, (yc, zc) in WC.items():
        if math.hypot(c.y - yc, c.z - zc) < RW: return fb + ('L' if c.x > 0 else 'R')
    return None

# --- le dôme : faces au-dessus du toit, autour de y = 0,26 ---
YD = .2625
cand = [f for f in bm.faces if abs(f.calc_center_median().x) < .27 and abs(f.calc_center_median().y - YD) < .2 and f.calc_center_median().z > 1.55]
zr = float(np.percentile([f.calc_center_median().z for f in cand if f.normal.z > .9] or [1.66], 10))
dome_old = [f for f in cand if f.calc_center_median().z > zr + .015]
print('toit sous le dôme', round(zr, 3), '; faces du dôme IA', len(dome_old))
bmesh.ops.delete(bm, geom=dome_old, context='FACES'); bm.faces.index_update(); bm.faces.ensure_lookup_table()   # (f.index sert de clé plus bas)
# --- les débris de l'IA dans l'habitacle (visibles à travers les vitres transparentes) : faces dans la cabine, derrière
# le pare-brise (y > -1,3 + 1,35 (z - 1)), sous le toit (lancer de rayons depuis le dessus), loin des flancs
from mathutils.bvhtree import BVHTree
_bvh = BVHTree.FromBMesh(bm)
def toit_dessus(x, y):
    h = _bvh.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))
    return h[0].z if h[0] else 0
debris = []
for f in bm.faces:
    c = f.calc_center_median()
    if abs(c.x) < .62 and .33 < c.z and -1.3 + 1.35 * (c.z - 1) + .05 < c.y < 2.0 and c.z < toit_dessus(c.x, c.y) - .06: debris.append(f)
print('débris dans la cabine', len(debris))
bmesh.ops.delete(bm, geom=debris, context='FACES'); bm.faces.index_update(); bm.faces.ensure_lookup_table()

# --- les matériaux ---
def mat(name, rough, metal=0., image=img):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = image; m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m
# (« body » dans le nom : src/traffic.js le prend pour la peinture, au loin aussi ; sinon c'était la pièce la plus
# lourde, le plastique, et le taxi devenait gris au-delà de 45 m)
def verre():
    # les vitres transparentes, comme celles du petit taxi (Windowmask1Mtl de la Logan) : noir, alpha 0,46, lisse ;
    # sans la texture (l'habitacle peint par l'IA dessus)
    m = bpy.data.materials.new('taxi_vitres'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Alpha'].default_value = .46
    b.inputs['Roughness'].default_value = 0; b.inputs['Metallic'].default_value = 0
    m.surface_render_method = 'BLENDED'
    return m
MATS = {'peinture': mat('taxi_peinture_body', .28, .05), 'vitres': verre(), 'plastique': mat('taxi_plastique', .75),
        'feux': mat('taxi_feux', .1), 'pneu': mat('taxi_tire', .9), 'jante': mat('taxi_jante', .4, .5)}
ORDER = list(MATS)
o.data.materials.clear()                              # (le matériau unique du modèle IA)
for m in MATS.values(): o.data.materials.append(m)
def vitre(c, n):
    """les vitres, par leur place (mesurées sur tools/taxi_blanc/vues) : vitres latérales au-dessus de la ceinture de
    caisse, pare-brise, lunette arrière"""
    belt = 1.05 + (c.y + 1.0) * .033
    if abs(n.x) > .5 and abs(c.x) > .58 and belt < c.z < 1.51 and -1.25 < c.y < 1.97: return True
    if n.y < -.3 and n.z > .15 and .97 < c.z < 1.535 and -1.5 < c.y < -.45 and abs(c.x) < .74: return True
    if n.y > .3 and c.z > 1.14 and c.y > 1.8 and abs(c.x) < .64: return True
    return False
cls = {}
for f in bm.faces:
    c = f.calc_center_median(); r, g, b = sample(f); V = max(r, g, b)
    w = wheel_of(c)
    if w: k = 'pneu' if V < .35 else 'jante'
    elif r > .45 and g < .35 and b < .35: k = 'feux'
    elif c.y < -1.65 and .4 < abs(c.x) < .76 and .66 < c.z < .88 and f.normal.y < 0: k = 'feux'
    elif vitre(c, f.normal) and .06 < V < .97: k = 'vitres'   # (les montants noirs restent en plastique ; les reflets blancs peints par l'IA sur le verre sont du verre)
    elif V < .33: k = 'plastique'
    else: k = 'peinture'
    f.material_index = ORDER.index(k); cls[f.index] = (k, w)
from collections import Counter
print('matériaux', Counter(k for k, _ in cls.values()))

# --- la texture repeinte (pixels -> position 3D) ---
def raster(faces):
    out_p, out_x, out_n = [], [], []
    for f in faces:
        P = np.array([[l[uvl].uv.x * IW - .5, l[uvl].uv.y * IH - .5] for l in f.loops]); X = np.array([l.vert.co[:] for l in f.loops])
        x0, y0 = np.floor(P.min(0)).astype(int); x1, y1 = np.ceil(P.max(0)).astype(int)
        if x1 - x0 > 600 or y1 - y0 > 600: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); q = np.c_[gx.ravel(), gy.ravel()].astype(float)
        a, b, c = P; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9: continue
        l1 = ((b[1] - c[1]) * (q[:, 0] - c[0]) + (c[0] - b[0]) * (q[:, 1] - c[1])) / den
        l2 = ((c[1] - a[1]) * (q[:, 0] - c[0]) + (a[0] - c[0]) * (q[:, 1] - c[1])) / den
        l3 = 1 - l1 - l2; ok = (l1 >= -.02) & (l2 >= -.02) & (l3 >= -.02)
        if not ok.any(): continue
        L = np.c_[l1, l2, l3][ok]; out_p.append(q[ok].astype(int)); out_x.append(L @ X); out_n.append(np.repeat([f.normal[:]], ok.sum(), 0))
    P = np.concatenate(out_p); P[:, 0] %= IW; P[:, 1] %= IH
    return P, np.concatenate(out_x), np.concatenate(out_n)
def load_rgba(path):
    im = bpy.data.images.load(str(path)); a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4); return a
def sample_img(A, u, v):                                    # (u, v dans [0,1], v = 0 en haut de l'image)
    h, w = A.shape[:2]; px = np.clip((u * w).astype(int), 0, w - 1); py = np.clip(((1 - v) * h).astype(int), 0, h - 1)
    return A[py, px]
paint = [f for f in bm.faces if cls[f.index][0] == 'peinture']
WP = np.median(np.array([sample(f) for f in paint[::7]]), axis=0); print('blanc de la peinture', WP.round(3))
TURQ = np.array([24, 190, 190]) / 255.

# 1) les côtés : bande à damiers et emblème
side = [f for f in bm.faces if abs(f.normal.x) > .35 and .45 < f.calc_center_median().z < 1.3 and -2.0 < f.calc_center_median().y < 2.05 and not cls[f.index][1]]
P, X, N = raster(side)
col = PIX[P[:, 1], P[:, 0], :3]; V = col.max(1)
Y0, Z0, Y1, Z1 = -1.725, .88, 1.825, 1.05; S = .06
zt = Z0 + (X[:, 1] - Y0) * (Z1 - Z0) / (Y1 - Y0)
inband = (X[:, 1] > Y0) & (X[:, 1] < Y1) & (X[:, 2] < zt) & (X[:, 2] > zt - 2 * S)
turq = (col[:, 1] > .45) & (col[:, 2] > .45) & (col[:, 0] < .5) & (col[:, 1] - col[:, 0] > .15)
zone = (X[:, 2] < zt + .05) & (X[:, 2] > zt - 2 * S - .06)
clean = (turq & zone) | (inband & (V > .5))
new = col.copy(); new[clean] = WP
cell = np.floor((X[:, 1] - Y0) / S).astype(int); row = (X[:, 2] < zt - S).astype(int)
chk = inband & (V > .5) & ((cell + row) % 2 == 0)
new[chk] = TURQ
YE, ZE, EW, EH = -.525, .675, .24, .30
E = load_rgba(TEX / 'embleme.png')
ine = (np.abs(X[:, 1] - YE) < EW / 2) & (np.abs(X[:, 2] - ZE) < EH / 2)
old = ine & (V < .8) & (((X[:, 1] - YE) / (EW * .62)) ** 2 + ((X[:, 2] - ZE) / (EH * .62)) ** 2 < 1)
new[old] = WP                                            # (l'emblème IA effacé)
u = .5 + np.where(X[:, 0] > 0, 1, -1) * (X[:, 1] - YE) / EW; v = .5 - (X[:, 2] - ZE) / EH
s_ = sample_img(E, u[ine], v[ine]); a = s_[:, 3:4]
new[ine] = new[ine] * (1 - a) + s_[:, :3] * a
PIX[P[:, 1], P[:, 0], :3] = new
print('côtés', len(P), 'pixels ; damiers', int(chk.sum()), '; emblème', int(ine.sum()))

# 2) l'avant : plaque, logo masqué ; 3) l'arrière : plaque
PL = load_rgba(TEX / 'plaque.png'); PW, PH = .50, .107
for nm, sgn, zc in (('avant', -1, .45), ('arriere', 1, .9125)):
    fs = [f for f in bm.faces if abs(f.normal.y) > .3 and f.calc_center_median().y * sgn > 1.6 and not cls[f.index][1]]   # (normales du modèle IA pas toujours vers l'extérieur)
    P, X, N = raster(fs)
    inp = (np.abs(X[:, 0]) < PW / 2) & (np.abs(X[:, 2] - zc) < PH / 2)
    u = .5 - sgn * X[:, 0] / PW; v = .5 - (X[:, 2] - zc) / PH
    PIX[P[inp, 1], P[inp, 0], :3] = sample_img(PL, u[inp], v[inp])[:, :3]
    if nm == 'avant':
        logo = ((X[:, 0] / .095) ** 2 + ((X[:, 2] - .6875) / .085) ** 2 < 1) & ~inp
        PIX[P[logo, 1], P[logo, 0], :3] = (.11, .115, .13)
        print('logo masqué', int(logo.sum()), 'pixels')
    print('plaque', nm, int(inp.sum()), 'pixels')
img.pixels.foreach_set(PIX.ravel())
img.filepath_raw = str(TEX / 'carrosserie.jpg'); img.file_format = 'JPEG'; img.save()
bm.to_mesh(o.data); bm.free()

# --- les roues en objets ---
bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
for name in ('FL', 'FR', 'RL', 'RR'):
    b2 = bm.copy(); b2.faces.ensure_lookup_table()
    bmesh.ops.delete(b2, geom=[f for f in b2.faces if wheel_of(f.calc_center_median()) != name], context='FACES')
    me = bpy.data.meshes.new('Wheel' + name); b2.to_mesh(me); b2.free()
    for m in o.data.materials: me.materials.append(m)
    w = bpy.data.objects.new('Wheel' + name, me); bpy.context.collection.objects.link(w)
    print(w.name, len(me.polygons), [round(t, 2) for t in w.bound_box[0]], [round(t, 2) for t in w.bound_box[6]])
bmesh.ops.delete(bm, geom=[f for f in bm.faces if wheel_of(f.calc_center_median())], context='FACES')
bm.to_mesh(o.data); bm.free()

# --- le dôme ---
DM = mat('taxi_dome', .3, 0, bpy.data.images.load(str(TEX / 'dome.png')))
BASE = bpy.data.materials.new('taxi_dome_socle'); BASE.use_nodes = True
BASE.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.02, .02, .02, 1)
HW, HH, DB = .18, .16, .095                          # (demi-largeur, hauteur, demi-profondeur au pied)
prof = []                                            # (contour avant, de gauche à droite : coins arrondis en haut)
for i in range(13):
    t = i / 12; x = -HW + 2 * HW * t
    edge = min(t, 1 - t) * 2 * HW                     # (distance au bord)
    z = HH * (1 - (1 - min(edge / .07, 1)) ** 2) if edge < .07 else HH
    prof.append((x, z))
prof = [(-HW, 0)] + prof[1:-1] + [(HW, 0)]
depth = lambda z: DB * (1 - .8 * z / HH)
b = bmesh.new(); lay = b.loops.layers.uv.verify(); Z = zr + .03
F_ = [b.verts.new((x, YD - depth(z), Z + z)) for x, z in prof]
B_ = [b.verts.new((x, YD + depth(z), Z + z)) for x, z in prof]
ff = b.faces.new(F_); ff.material_index = 0
for l in ff.loops: l[lay].uv = ((l.vert.co.x + HW) / (2 * HW), (l.vert.co.z - Z) / HH)
fb_ = b.faces.new(B_[::-1]); fb_.material_index = 0
for l in fb_.loops: l[lay].uv = ((HW - l.vert.co.x) / (2 * HW), (l.vert.co.z - Z) / HH)
for i in range(len(prof) - 1):
    q = b.faces.new([F_[i], F_[i + 1], B_[i + 1], B_[i]]); q.material_index = 0
    for l in q.loops: l[lay].uv = (.02, .5)            # (le blanc du bord de la texture)
sb = bmesh.ops.create_cube(b, size=1.0)               # (le socle noir)
for v in sb['verts']: v.co = Vector((v.co.x * 2 * (HW + .015), YD + v.co.y * 2 * (DB + .015), zr + .015 + v.co.z * .03))
for f in {f for v in sb['verts'] for f in v.link_faces}: f.material_index = 1
bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
me = bpy.data.meshes.new('taxi_dome'); b.to_mesh(me); me.materials.append(DM); me.materials.append(BASE)
bpy.context.collection.objects.link(bpy.data.objects.new('taxi_dome', me))

# --- l'habitacle, visible derrière les vitres transparentes : le modèle IA est une coque vide ---
# l'intérieur du petit taxi (Logan : sièges, tableau de bord, contre-portes ; matériaux Interior1, Misc1, Bottom1), dans
# la boîte de son habitacle, avancé de 0,25 m et monté de 0,10 m (la Lodgy est plus haute), et sa banquette arrière
# recopiée 0,85 m plus loin (3e rangée du monospace)
from mathutils.bvhtree import BVHTree
avant = set(bpy.context.scene.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/traffic/petit_taxi.glb'))
DY, DZ = -.25, .10
ib = bmesh.new()
for ob in [x for x in bpy.context.scene.objects if x not in avant]:
    if ob.type == 'MESH':
        b2 = bmesh.new(); b2.from_mesh(ob.data); b2.transform(ob.matrix_world)
        keep = [i for i, s_ in enumerate(ob.material_slots) if s_.material and s_.material.name.split('.')[0] in ('Interior1Mtl', 'Misc1Mtl', 'Bottom1Mtl')]
        kill = [f for f in b2.faces if f.material_index not in keep or not (abs(f.calc_center_median().x) < .66 and .28 < f.calc_center_median().z < 1.3 and -1.15 < f.calc_center_median().y < 1.0) or (abs(f.calc_center_median().x) > .5 and f.calc_center_median().z > 1.0)]   # (sans les garnitures hautes des montants, rouges sur la Logan)
        bmesh.ops.delete(b2, geom=kill, context='FACES')
        me_ = bpy.data.meshes.new('tmp'); b2.to_mesh(me_); b2.free()
        if len(me_.polygons):
            # (matériaux dans l'ordre de l'objet final)
            tmpo = bpy.data.objects.new('tmp', me_); bpy.context.collection.objects.link(tmpo)
            for s_ in ob.material_slots: me_.materials.append(s_.material)
    bpy.data.objects.remove(ob)
parts = [x for x in bpy.context.scene.objects if x.name.startswith('tmp')]
for x in bpy.context.scene.objects: x.select_set(x in parts)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
inter = bpy.context.view_layer.objects.active; inter.name = 'interieur'
inter.data.transform(Matrix.Translation((0, DY, DZ)))
b2 = bmesh.new(); b2.from_mesh(inter.data)
banq = [f for f in b2.faces if f.calc_center_median().y > .35 + DY and f.calc_center_median().z > .3 + DZ]
d = bmesh.ops.duplicate(b2, geom=banq)
bmesh.ops.translate(b2, verts=[e for e in d['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, .85, 0))
b2.to_mesh(inter.data); b2.free()
print('habitacle', len(inter.data.polygons), 'faces', [m.name for m in inter.data.materials])
# garnitures sombres : plancher, ciel de toit (sous le toit, lancer de rayons), contre-portes sous les vitres, fond du coffre
cb = bmesh.new(); cb.from_mesh(o.data); bvh = BVHTree.FromBMesh(cb)
def toit(x, y):
    h = bvh.ray_cast(Vector((x, y, 1.45)), Vector((0, 0, 1)))
    return h[0].z if h[0] else None
GAR = bpy.data.materials.new('taxi_garnitures'); GAR.use_nodes = True
GAR.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.035, .035, .038, 1)
GAR.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
g = bmesh.new(); XS = [-.60 + .12 * i for i in range(11)]; YS = [-.6 + .13 * i for i in range(20)]
H_ = [[toit(x, y) for x in XS] for y in YS]
grid = [[g.verts.new((x, y, (H_[j][i] or 1.6) - .03)) for i, x in enumerate(XS)] for j, y in enumerate(YS)]
for j in range(len(YS) - 1):
    for i in range(len(XS) - 1):
        hs = [H_[j][i], H_[j][i + 1], H_[j + 1][i], H_[j + 1][i + 1]]
        if all(h and h > 1.45 for h in hs): g.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])   # (que sous le toit)
def quad(a, b, c, d_): g.faces.new([g.verts.new(a), g.verts.new(b), g.verts.new(c), g.verts.new(d_)])
quad((-.74, -1.35, .38), (.74, -1.35, .38), (.74, 2.02, .38), (-.74, 2.02, .38))          # (plancher)
for sx in (-.745, .745):
    quad((sx, -1.3, .38), (sx, 2.02, .38), (sx, 2.02, 1.02), (sx, -1.3, 1.02))            # (contre-portes)
quad((-.74, 2.02, .38), (.74, 2.02, .38), (.74, 2.02, 1.05), (-.74, 2.02, 1.05))          # (fond du coffre)
me_ = bpy.data.meshes.new('garnitures'); g.to_mesh(me_); me_.materials.append(GAR)
bpy.context.collection.objects.link(bpy.data.objects.new('garnitures', me_)); cb.free()

for ob in bpy.context.scene.objects: ob.select_set(ob.type == 'MESH')
out = ROOT / 'assets/traffic/grand_taxi.glb'
bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out)
