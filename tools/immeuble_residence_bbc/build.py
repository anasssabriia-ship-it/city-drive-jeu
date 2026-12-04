"""Construction de l'immeuble résidentiel d'après la planche de vues.
    blender -b --python tools/immeuble_residence_bbc/build.py -- assets/buildings/immeuble_residence_bbc/immeuble_residence_bbc.glb [dossier_controle]
Dimensions mesurées sur la façade de face (planche 1536x1024, vue de face 474x710 px) :
  largeur 7,6 m, profondeur 9,0 m, hauteur totale 11,4 m
  soubassement 0,50 m ; RDC 2,90 m ; étage 1 2,80 m ; étage 2 2,80 m ; attic 2,40 m
Origine au centre du pied, Z vers le haut, façade avant en -Y.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
out = os.path.abspath(argv[0]) if argv else os.path.join(ROOT, 'assets/buildings/immeuble_residence_bbc.glb')
controle = os.path.abspath(argv[1]) if len(argv) > 1 else None
TEX = os.path.join(ROOT, 'assets/buildings/immeuble_residence_bbc')

random.seed(11)

# dimensions
W = 7.6
D = 9.0
H = 11.4
BASE = 0.5
H_RDC = 2.9
H_ET = 2.8
H_ATTIC = 2.4
levels = [BASE, H_RDC, H_ET, H_ET, H_ATTIC]
level_z = [0.0]
for h in levels:
    level_z.append(level_z[-1] + h)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat_img(nom, fich, alpha=False, rough=.9, metallic=0.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    t = m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.join(TEX, fich), check_existing=True)
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    if alpha:
        m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
        try:
            m.blend_method = 'CLIP'
        except Exception:
            pass
    return m


def mat_col(nom, col, rough=.9):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    return m


MATS = {
    'facade': mat_img('facade_avant', 'facade_avant.jpg', rough=.92),
    'mur': mat_img('mur_lateral', 'mur_lateral.jpg', rough=.9),
    'toit': mat_img('toit', 'toit.jpg', rough=.95),
    'soubassement': mat_img('soubassement', 'soubassement.jpg', rough=.98),
    'bordure': mat_img('bordure', 'bordure.jpg', rough=.85),
    'metal': mat_col('metal_gris', (0.18, 0.18, 0.20), rough=.4),
    'noir': mat_col('noir_metal', (0.05, 0.05, 0.06), rough=.35),
    'rouille': mat_col('rouille', (0.45, 0.22, 0.14), rough=.8),
    'beton': mat_img('beton_attic', 'beton_attic.jpg', rough=.95),
}
MAT_LIST = [MATS['facade'], MATS['mur'], MATS['toit'], MATS['soubassement'], MATS['bordure'],
            MATS['metal'], MATS['noir'], MATS['rouille'], MATS['beton']]


def add_mesh(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


def face_quad(bm, verts, uv, mat_index, uvl):
    """Ajoute une face quadrangulaire avec 4 UV."""
    f = bm.faces.new(verts)
    f.material_index = mat_index
    for l, q in zip(f.loops, uv):
        l[uvl].uv = q
    return f


# ---------------------------------------------------------------- soubassement (tout le pourtour)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
v = [
    bm.verts.new((-W/2, -D/2, 0)), bm.verts.new((W/2, -D/2, 0)), bm.verts.new((W/2, D/2, 0)), bm.verts.new((-W/2, D/2, 0)),
    bm.verts.new((-W/2, -D/2, BASE)), bm.verts.new((W/2, -D/2, BASE)), bm.verts.new((W/2, D/2, BASE)), bm.verts.new((-W/2, D/2, BASE)),
]
# bottom
face_quad(bm, (v[0], v[1], v[2], v[3]), [(0,0),(1,0),(1,1),(0,1)], 3, uvl)
# top
face_quad(bm, (v[4], v[7], v[6], v[5]), [(0,0),(1,0),(1,1),(0,1)], 3, uvl)
# front
face_quad(bm, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 3, uvl)
# back
face_quad(bm, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 3, uvl)
# right
face_quad(bm, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(1,1),(1,0)], 3, uvl)
# left
face_quad(bm, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(1,1),(1,0)], 3, uvl)
add_mesh('soubassement', bm, [MATS['soubassement']])

# ---------------------------------------------------------------- corps principal au-dessus du soubassement
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
v = [
    bm.verts.new((-W/2, -D/2, BASE)), bm.verts.new((W/2, -D/2, BASE)), bm.verts.new((W/2, D/2, BASE)), bm.verts.new((-W/2, D/2, BASE)),
    bm.verts.new((-W/2, -D/2, H)), bm.verts.new((W/2, -D/2, H)), bm.verts.new((W/2, D/2, H)), bm.verts.new((-W/2, D/2, H)),
]
# bottom (caché)
face_quad(bm, (v[0], v[1], v[2], v[3]), [(0,0),(1,0),(1,1),(0,1)], 1, uvl)
# top (toit)
face_quad(bm, (v[4], v[7], v[6], v[5]), [(0,0),(W/3,0),(W/3,D/3),(0,D/3)], 2, uvl)
# front (facade_avant.jpg : largeur W, hauteur H, ratio identique)
face_quad(bm, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl)
# back (mur_lateral.jpg)
face_quad(bm, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 1, uvl)
# right (mur_lateral.jpg)
face_quad(bm, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/4,1),(D/4,0)], 1, uvl)
# left (mur_lateral.jpg)
face_quad(bm, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(D/4,1),(D/4,0)], 1, uvl)
add_mesh('corps_principal', bm, MAT_LIST)

# ---------------------------------------------------------------- bandeaux rouges entre étages (pignons + arrière)
def bandeau(z, h=0.10):
    bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
    # arrière
    v = [bm2.verts.new((-W/2, D/2, z)), bm2.verts.new((W/2, D/2, z)), bm2.verts.new((W/2, D/2+h, z)), bm2.verts.new((-W/2, D/2+h, z)),
         bm2.verts.new((-W/2, D/2, z+h)), bm2.verts.new((W/2, D/2, z+h)), bm2.verts.new((W/2, D/2+h, z+h)), bm2.verts.new((-W/2, D/2+h, z+h))]
    face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
    # droite
    v = [bm2.verts.new((W/2, -D/2, z)), bm2.verts.new((W/2+h, -D/2, z)), bm2.verts.new((W/2+h, D/2, z)), bm2.verts.new((W/2, D/2, z)),
         bm2.verts.new((W/2, -D/2, z+h)), bm2.verts.new((W/2+h, -D/2, z+h)), bm2.verts.new((W/2+h, D/2, z+h)), bm2.verts.new((W/2, D/2, z+h))]
    face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
    face_quad(bm2, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
    face_quad(bm2, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
    face_quad(bm2, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
    # gauche
    v = [bm2.verts.new((-W/2-h, -D/2, z)), bm2.verts.new((-W/2, -D/2, z)), bm2.verts.new((-W/2, D/2, z)), bm2.verts.new((-W/2-h, D/2, z)),
         bm2.verts.new((-W/2-h, -D/2, z+h)), bm2.verts.new((-W/2, -D/2, z+h)), bm2.verts.new((-W/2, D/2, z+h)), bm2.verts.new((-W/2-h, D/2, z+h))]
    face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
    face_quad(bm2, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
    face_quad(bm2, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
    face_quad(bm2, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
    return add_mesh('bandeau', bm2, [MATS['bordure']])


for z in [BASE + H_RDC, BASE + H_RDC + H_ET, BASE + H_RDC + 2 * H_ET]:
    bandeau(z)

# bandeau rouge au-dessus du soubassement (pignons + arrière, pas l'avant car déjà dans texture)
bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
h = 0.08
# arrière
v = [bm2.verts.new((-W/2, D/2, BASE-h)), bm2.verts.new((W/2, D/2, BASE-h)), bm2.verts.new((W/2, D/2+h, BASE-h)), bm2.verts.new((-W/2, D/2+h, BASE-h)),
     bm2.verts.new((-W/2, D/2, BASE)), bm2.verts.new((W/2, D/2, BASE)), bm2.verts.new((W/2, D/2+h, BASE)), bm2.verts.new((-W/2, D/2+h, BASE))]
face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
# droite
v = [bm2.verts.new((W/2, -D/2, BASE-h)), bm2.verts.new((W/2+h, -D/2, BASE-h)), bm2.verts.new((W/2+h, D/2, BASE-h)), bm2.verts.new((W/2, D/2, BASE-h)),
     bm2.verts.new((W/2, -D/2, BASE)), bm2.verts.new((W/2+h, -D/2, BASE)), bm2.verts.new((W/2+h, D/2, BASE)), bm2.verts.new((W/2, D/2, BASE))]
face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
face_quad(bm2, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
face_quad(bm2, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
# gauche
v = [bm2.verts.new((-W/2-h, -D/2, BASE-h)), bm2.verts.new((-W/2, -D/2, BASE-h)), bm2.verts.new((-W/2, D/2, BASE-h)), bm2.verts.new((-W/2-h, D/2, BASE-h)),
     bm2.verts.new((-W/2-h, -D/2, BASE)), bm2.verts.new((-W/2, -D/2, BASE)), bm2.verts.new((-W/2, D/2, BASE)), bm2.verts.new((-W/2-h, D/2, BASE))]
face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
face_quad(bm2, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
face_quad(bm2, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
add_mesh('bandeau_base', bm2, [MATS['bordure']])

# ---------------------------------------------------------------- toit plat
bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
v = [bm2.verts.new((-W/2, -D/2, H)), bm2.verts.new((W/2, -D/2, H)), bm2.verts.new((W/2, D/2, H)), bm2.verts.new((-W/2, D/2, H)),
     bm2.verts.new((-W/2, -D/2, H+0.20)), bm2.verts.new((W/2, -D/2, H+0.20)), bm2.verts.new((W/2, D/2, H+0.20)), bm2.verts.new((-W/2, D/2, H+0.20))]
face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[4], v[7], v[6], v[5]), [(0,0),(W/3,0),(W/3,D/3),(0,D/3)], 0, uvl2)
face_quad(bm2, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/3,1),(D/3,0)], 0, uvl2)
face_quad(bm2, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(D/3,1),(D/3,0)], 0, uvl2)
add_mesh('toit_plat', bm2, [MATS['toit']])

# ---------------------------------------------------------------- petit local technique sur le toit (attic)
aw, ad = 5.0, 6.0
ax0, ax1 = -aw / 2, aw / 2
ay0, ay1 = -ad / 2, ad / 2
az0, az1 = H + 0.20, H + 1.80
bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
v = [bm2.verts.new((ax0, ay0, az0)), bm2.verts.new((ax1, ay0, az0)), bm2.verts.new((ax1, ay1, az0)), bm2.verts.new((ax0, ay1, az0)),
     bm2.verts.new((ax0, ay0, az1)), bm2.verts.new((ax1, ay0, az1)), bm2.verts.new((ax1, ay1, az1)), bm2.verts.new((ax0, ay1, az1))]
face_quad(bm2, (v[0], v[1], v[2], v[3]), [(0,0),(1,0),(1,1),(0,1)], 0, uvl2)
face_quad(bm2, (v[4], v[7], v[6], v[5]), [(0,0),(aw/2,0),(aw/2,ad/2),(0,ad/2)], 0, uvl2)
face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
add_mesh('local_toit', bm2, [MATS['beton']])

# toit en pente du local
bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
apex = Vector((0, 0, az1 + 0.8))
v = [bm2.verts.new((ax0, ay0, az1)), bm2.verts.new((ax1, ay0, az1)), bm2.verts.new((ax1, ay1, az1)), bm2.verts.new((ax0, ay1, az1)),
     bm2.verts.new((apex.x, apex.y, apex.z))]
for idx, fvs in enumerate([(v[0], v[1], v[4]), (v[1], v[2], v[4]), (v[2], v[3], v[4]), (v[3], v[0], v[4])]):
    f = bm2.faces.new(fvs)
    f.material_index = 0
    for l in f.loops:
        l[uvl2].uv = (0.5, 0) if l.vert == v[4] else ((0, 1) if idx % 2 else (1, 1))
add_mesh('toit_local', bm2, [MATS['toit']])

# ---------------------------------------------------------------- fenêtres du local sur toit
bm2 = bmesh.new()
for x, y in [(-1.2, -ad/2 - 0.01), (1.2, -ad/2 - 0.01), (0, ad/2 + 0.01)]:
    v = [bm2.verts.new((x-0.35, y, az0+0.6)), bm2.verts.new((x+0.35, y, az0+0.6)),
         bm2.verts.new((x+0.35, y, az0+1.2)), bm2.verts.new((x-0.35, y, az0+1.2))]
    f = bm2.faces.new(v); f.material_index = 0
add_mesh('fenetres_local', bm2, [MATS['noir']])

# ---------------------------------------------------------------- antenne sur le toit
bm2 = bmesh.new()
h_m = 1.8
base = [bm2.verts.new((-0.02, -0.02, az1+0.8)), bm2.verts.new((0.02, -0.02, az1+0.8)),
        bm2.verts.new((0.02, 0.02, az1+0.8)), bm2.verts.new((-0.02, 0.02, az1+0.8))]
top = [bm2.verts.new((-0.01, -0.01, az1+0.8+h_m)), bm2.verts.new((0.01, -0.01, az1+0.8+h_m)),
       bm2.verts.new((0.01, 0.01, az1+0.8+h_m)), bm2.verts.new((-0.01, 0.01, az1+0.8+h_m))]
for fv in [(base[0], base[1], top[1], top[0]), (base[1], base[2], top[2], top[1]),
           (base[2], base[3], top[3], top[2]), (base[3], base[0], top[0], top[3])]:
    f = bm2.faces.new(fv); f.material_index = 0
for z in [az1+0.8+h_m-0.3, az1+0.8+h_m-0.6]:
    v = [bm2.verts.new((-0.6, 0, z)), bm2.verts.new((0.6, 0, z)), bm2.verts.new((0.6, 0, z+0.02)), bm2.verts.new((-0.6, 0, z+0.02))]
    f = bm2.faces.new(v); f.material_index = 0
add_mesh('antenne', bm2, [MATS['metal']])

# ---------------------------------------------------------------- parabole sur le pignon droit
bm2 = bmesh.new()
v = [bm2.verts.new((W/2+0.01, 1.0, 8.0)), bm2.verts.new((W/2+0.25, 1.0, 8.0)),
     bm2.verts.new((W/2+0.25, 1.0, 8.03)), bm2.verts.new((W/2+0.01, 1.0, 8.03))]
f = bm2.faces.new(v); f.material_index = 0
segs = 16
r1, r2 = 0.45, 0.08
cx, cy, cz = W/2+0.28, 1.0, 8.0
bottom, top = [], []
for i in range(segs):
    a = 2 * math.pi * i / segs
    bottom.append(bm2.verts.new((cx+r1*math.cos(a), cy+r1*math.sin(a), cz)))
    top.append(bm2.verts.new((cx+r2*math.cos(a), cy+r2*math.sin(a), cz+0.15)))
for i in range(segs):
    j = (i+1) % segs
    f = bm2.faces.new((bottom[i], bottom[j], top[j], top[i])); f.material_index = 0
add_mesh('parabole', bm2, [MATS['metal']])

# ---------------------------------------------------------------- fenêtres sur les pignons (visibles sur la perspective de la planche)
bm2 = bmesh.new()
# pignon droit : 2 fenêtres à l'étage 1, 1 petite à l'étage 2, 1 petite au RDC
for y, z, wy, wz in [(1.8, BASE + H_RDC + H_ET * 0.5, 0.70, 1.10),
                       (-1.0, BASE + H_RDC + H_ET * 0.5, 0.70, 1.10),
                       (0.5, BASE + H_RDC + H_ET * 1.5, 0.50, 0.80),
                       (2.0, BASE + H_RDC * 0.5, 0.45, 0.70)]:
    v = [bm2.verts.new((W/2 + 0.01, y - wy/2, z - wz/2)), bm2.verts.new((W/2 + 0.01, y + wy/2, z - wz/2)),
         bm2.verts.new((W/2 + 0.01, y + wy/2, z + wz/2)), bm2.verts.new((W/2 + 0.01, y - wy/2, z + wz/2))]
    f = bm2.faces.new(v); f.material_index = 0
# pignon gauche : moins de fenêtres, 1 à l'étage 1 et 1 petite en haut
for y, z, wy, wz in [(-1.5, BASE + H_RDC + H_ET * 0.5, 0.70, 1.10),
                       (0.0, BASE + H_RDC + H_ET * 1.5, 0.50, 0.80)]:
    v = [bm2.verts.new((-W/2 - 0.01, y - wy/2, z - wz/2)), bm2.verts.new((-W/2 - 0.01, y + wy/2, z - wz/2)),
         bm2.verts.new((-W/2 - 0.01, y + wy/2, z + wz/2)), bm2.verts.new((-W/2 - 0.01, y - wy/2, z + wz/2))]
    f = bm2.faces.new(v); f.material_index = 0
# arrière : quelques petites ouvertures
for x, z, wx, wz in [(-2.0, BASE + H_RDC + H_ET * 0.5, 0.70, 1.10),
                      (2.0, BASE + H_RDC + H_ET * 1.5, 0.70, 1.10),
                      (0.0, BASE + H_RDC * 0.6, 1.50, 1.80)]:
    v = [bm2.verts.new((x - wx/2, D/2 + 0.01, z - wz/2)), bm2.verts.new((x + wx/2, D/2 + 0.01, z - wz/2)),
         bm2.verts.new((x + wx/2, D/2 + 0.01, z + wz/2)), bm2.verts.new((x - wx/2, D/2 + 0.01, z + wz/2))]
    f = bm2.faces.new(v); f.material_index = 0
add_mesh('fenetres_pignons', bm2, [MATS['noir']])

# ---------------------------------------------------------------- appuis de fenêtre en relief très fin
bm2 = bmesh.new()
z_f = [BASE + H_RDC + H_ET*0.5, BASE + H_RDC + H_ET*1.5]
for z in z_f:
    for x in [-1.4, 1.4]:
        v = [bm2.verts.new((x-0.75, -D/2-0.01, z-0.55)), bm2.verts.new((x+0.75, -D/2-0.01, z-0.55)),
             bm2.verts.new((x+0.75, -D/2-0.01, z-0.48)), bm2.verts.new((x-0.75, -D/2-0.01, z-0.48))]
        f = bm2.faces.new(v); f.material_index = 0
add_mesh('appuis_fenetres', bm2, [MATS['rouille']])

# ---------------------------------------------------------------- export
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='AUTO', use_selection=True,
                          export_apply=True, export_yup=True)
print('écrit', out, '%.0f ko' % (os.path.getsize(out) / 1e3))

# ---------------------------------------------------------------- images de contrôle
if controle:
    os.makedirs(controle, exist_ok=True)
    moteurs = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in moteurs else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = 1200, 900
    sc.render.film_transparent = True
    w = bpy.data.worlds.new('w'); sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    if w.use_nodes:
        w.node_tree.nodes['Background'].inputs[0].default_value = (.94, .95, .96, 1)
        w.node_tree.nodes['Background'].inputs[1].default_value = .8
    for (nom, oeil, cible) in (
        ('face', (0, -18, 7), (0, 0, 5.5)),
        ('trois_quarts', (-13, -13, 8), (0, 0, 5.5)),
        ('haut', (-12, -12, 16), (0, 0, 6)),
    ):
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(cam); sc.camera = cam
        cam.location = oeil; cam.data.lens = 35
        cam.rotation_euler = (Vector(cible) - Vector(oeil)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(controle, 'immeuble_%s.png' % nom)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
    print('contrôles', controle)
