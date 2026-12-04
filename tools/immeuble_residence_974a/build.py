"""Construction du quatrième immeuble (commerce au RDC, 4 étages + local toit).
    blender -b --python tools/immeuble_residence_974a/build.py -- assets/buildings/immeuble_residence_974a/immeuble_residence_974a.glb [dossier_controle]
Dimensions : largeur 8,5 m, profondeur 10,0 m, hauteur 12,5 m.
RDC 3,2 m ; 3 étages 2,8 m ; local toit 0,9 m.
Origine au centre du pied, Z vers le haut, façade avant en -Y.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
out = os.path.abspath(argv[0]) if argv else os.path.join(ROOT, 'assets/buildings/immeuble_residence_974a.glb')
controle = os.path.abspath(argv[1]) if len(argv) > 1 else None
TEX = os.path.join(ROOT, 'assets/buildings/immeuble_residence_974a')

random.seed(61)

W = 8.5
D = 10.0
H = 12.5
BASE = 0.5
H_RDC = 3.2
H_ET = 2.8
H_ATTIC = 0.9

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
    'metal': mat_col('metal_gris', (0.35, 0.35, 0.37), rough=.4),
    'noir': mat_col('noir', (0.05, 0.05, 0.06), rough=.35),
    'beton': mat_col('beton', (0.65, 0.62, 0.56), rough=.95),
}
MAT_LIST = list(MATS.values())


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
    f = bm.faces.new(verts)
    f.material_index = mat_index
    for l, q in zip(f.loops, uv):
        l[uvl].uv = q
    return f


# ---------------------------------------------------------------- soubassement
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
v = [
    bm.verts.new((-W/2, -D/2, 0)), bm.verts.new((W/2, -D/2, 0)), bm.verts.new((W/2, D/2, 0)), bm.verts.new((-W/2, D/2, 0)),
    bm.verts.new((-W/2, -D/2, BASE)), bm.verts.new((W/2, -D/2, BASE)), bm.verts.new((W/2, D/2, BASE)), bm.verts.new((-W/2, D/2, BASE)),
]
face_quad(bm, (v[0], v[1], v[2], v[3]), [(0,0),(1,0),(1,1),(0,1)], 3, uvl)
face_quad(bm, (v[4], v[7], v[6], v[5]), [(0,0),(1,0),(1,1),(0,1)], 3, uvl)
face_quad(bm, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 3, uvl)
face_quad(bm, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 3, uvl)
face_quad(bm, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(1,1),(1,0)], 3, uvl)
face_quad(bm, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(1,1),(1,0)], 3, uvl)
add_mesh('soubassement', bm, [MATS['soubassement']])

# ---------------------------------------------------------------- corps principal
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
v = [
    bm.verts.new((-W/2, -D/2, BASE)), bm.verts.new((W/2, -D/2, BASE)), bm.verts.new((W/2, D/2, BASE)), bm.verts.new((-W/2, D/2, BASE)),
    bm.verts.new((-W/2, -D/2, H)), bm.verts.new((W/2, -D/2, H)), bm.verts.new((W/2, D/2, H)), bm.verts.new((-W/2, D/2, H)),
]
face_quad(bm, (v[0], v[1], v[2], v[3]), [(0,0),(1,0),(1,1),(0,1)], 1, uvl)
face_quad(bm, (v[4], v[7], v[6], v[5]), [(0,0),(W/3,0),(W/3,D/3),(0,D/3)], 2, uvl)
face_quad(bm, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl)
face_quad(bm, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 1, uvl)
face_quad(bm, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/4,1),(D/4,0)], 1, uvl)
face_quad(bm, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(D/4,1),(D/4,0)], 1, uvl)
add_mesh('corps_principal', bm, MAT_LIST)

# ---------------------------------------------------------------- bandeaux entre étages (pignons + arrière)
def bandeau(z, h=0.08):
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

# ---------------------------------------------------------------- toit plat avec parapet
bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
v = [bm2.verts.new((-W/2, -D/2, H)), bm2.verts.new((W/2, -D/2, H)), bm2.verts.new((W/2, D/2, H)), bm2.verts.new((-W/2, D/2, H)),
     bm2.verts.new((-W/2, -D/2, H+0.15)), bm2.verts.new((W/2, -D/2, H+0.15)), bm2.verts.new((W/2, D/2, H+0.15)), bm2.verts.new((-W/2, D/2, H+0.15))]
face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[4], v[7], v[6], v[5]), [(0,0),(W/3,0),(W/3,D/3),(0,D/3)], 0, uvl2)
face_quad(bm2, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/3,1),(D/3,0)], 0, uvl2)
face_quad(bm2, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(D/3,1),(D/3,0)], 0, uvl2)
add_mesh('toit_plat', bm2, [MATS['toit']])

# parapet
bm2 = bmesh.new()
t = 0.20
for (x0, x1, y0, y1) in [(-W/2, W/2, -D/2-t, -D/2), (W/2, W/2+t, -D/2, D/2),
                          (-W/2, W/2, D/2, D/2+t), (-W/2-t, -W/2, -D/2, D/2)]:
    v = [bm2.verts.new((x0, y0, H+0.15)), bm2.verts.new((x1, y0, H+0.15)), bm2.verts.new((x1, y1, H+0.15)), bm2.verts.new((x0, y1, H+0.15)),
         bm2.verts.new((x0, y0, H+0.15+0.65)), bm2.verts.new((x1, y0, H+0.15+0.65)), bm2.verts.new((x1, y1, H+0.15+0.65)), bm2.verts.new((x0, y1, H+0.15+0.65))]
    for fv in [(v[0],v[1],v[5],v[4]),(v[1],v[2],v[6],v[5]),(v[2],v[3],v[7],v[6]),(v[3],v[0],v[4],v[7]),(v[4],v[7],v[6],v[5])]:
        f = bm2.faces.new(fv); f.material_index = 0
# ouvertures dans le parapet (quelques rectangles manquants)
add_mesh('parapet', bm2, [MATS['beton']])

# ---------------------------------------------------------------- petit local sur le toit (droite arrière)
aw, ad = 2.2, 2.8
ax0, ax1 = W/2 - aw - 0.8, W/2 - 0.8
ay0, ay1 = D/2 - ad - 0.8, D/2 - 0.8
az0, az1 = H + 0.15, H + 0.15 + H_ATTIC
bm2 = bmesh.new()
v = [bm2.verts.new((ax0, ay0, az0)), bm2.verts.new((ax1, ay0, az0)), bm2.verts.new((ax1, ay1, az0)), bm2.verts.new((ax0, ay1, az0)),
     bm2.verts.new((ax0, ay0, az1)), bm2.verts.new((ax1, ay0, az1)), bm2.verts.new((ax1, ay1, az1)), bm2.verts.new((ax0, ay1, az1))]
for fv in [(v[0],v[1],v[2],v[3]),(v[4],v[7],v[6],v[5]),(v[0],v[4],v[5],v[1]),(v[2],v[6],v[7],v[3]),(v[1],v[5],v[6],v[2]),(v[3],v[7],v[4],v[0])]:
    f = bm2.faces.new(fv); f.material_index = 0
add_mesh('local_toit', bm2, [MATS['beton']])

# ---------------------------------------------------------------- fenêtres des pignons
bm2 = bmesh.new()
# pignon droit
for y, z in [(-3.0, BASE + H_RDC + H_ET*0.5),
             (-1.0, BASE + H_RDC + H_ET*1.5),
             (1.0, BASE + H_RDC + H_ET*2.5),
             (-2.0, BASE + H_RDC*0.5)]:
    v = [bm2.verts.new((W/2+0.01, y-0.45, z-0.55)), bm2.verts.new((W/2+0.01, y+0.45, z-0.55)),
         bm2.verts.new((W/2+0.01, y+0.45, z+0.55)), bm2.verts.new((W/2+0.01, y-0.45, z+0.55))]
    f = bm2.faces.new(v); f.material_index = 0
# arrière
for x, z in [(-2.5, BASE + H_RDC + H_ET*0.5),
             (0.0, BASE + H_RDC + H_ET*1.5),
             (2.5, BASE + H_RDC + H_ET*2.5),
             (-2.5, BASE + H_RDC*0.5),
             (2.5, BASE + H_RDC*0.5)]:
    v = [bm2.verts.new((x-0.45, D/2+0.01, z-0.55)), bm2.verts.new((x+0.45, D/2+0.01, z-0.55)),
         bm2.verts.new((x+0.45, D/2+0.01, z+0.55)), bm2.verts.new((x-0.45, D/2+0.01, z+0.55))]
    f = bm2.faces.new(v); f.material_index = 0
# gauche
for y, z in [(-2.5, BASE + H_RDC + H_ET*0.5),
             (0.0, BASE + H_RDC + H_ET*1.5),
             (2.5, BASE + H_RDC + H_ET*2.5)]:
    v = [bm2.verts.new((-W/2-0.01, y-0.45, z-0.55)), bm2.verts.new((-W/2-0.01, y+0.45, z-0.55)),
         bm2.verts.new((-W/2-0.01, y+0.45, z+0.55)), bm2.verts.new((-W/2-0.01, y-0.45, z+0.55))]
    f = bm2.faces.new(v); f.material_index = 0
add_mesh('fenetres_pignons', bm2, [MATS['noir']])

# ---------------------------------------------------------------- parabole sur le toit
bm2 = bmesh.new()
# mât
v = [bm2.verts.new((-1.5, 1.0, H+0.20)), bm2.verts.new((-1.2, 1.0, H+0.20)),
     bm2.verts.new((-1.2, 1.0, H+0.50)), bm2.verts.new((-1.5, 1.0, H+0.50))]
f = bm2.faces.new(v); f.material_index = 0
# dish
segs = 16
r1, r2 = 0.45, 0.08
cx, cy, cz = -1.35, 1.0, H+0.50
bottom, top = [], []
for i in range(segs):
    a = 2 * math.pi * i / segs
    bottom.append(bm2.verts.new((cx+r1*math.cos(a), cy+r1*math.sin(a), cz)))
    top.append(bm2.verts.new((cx+r2*math.cos(a), cy+r2*math.sin(a), cz+0.15)))
for i in range(segs):
    j = (i+1) % segs
    f = bm2.faces.new((bottom[i], bottom[j], top[j], top[i])); f.material_index = 0
add_mesh('parabole', bm2, [MATS['metal']])

# ---------------------------------------------------------------- lampadaire sur le pignon droit
bm2 = bmesh.new()
v = [bm2.verts.new((W/2+0.01, 2.0, 7.0)), bm2.verts.new((W/2+0.35, 2.0, 7.0)),
     bm2.verts.new((W/2+0.35, 2.0, 7.05)), bm2.verts.new((W/2+0.01, 2.0, 7.05))]
f = bm2.faces.new(v); f.material_index = 0
v = [bm2.verts.new((W/2+0.30, 2.0, 7.0)), bm2.verts.new((W/2+0.35, 2.0, 7.0)),
     bm2.verts.new((W/2+0.35, 2.0, 6.3)), bm2.verts.new((W/2+0.30, 2.0, 6.3))]
f = bm2.faces.new(v); f.material_index = 0
v = [bm2.verts.new((W/2+0.27, 1.95, 6.25)), bm2.verts.new((W/2+0.38, 1.95, 6.25)),
     bm2.verts.new((W/2+0.38, 2.05, 6.25)), bm2.verts.new((W/2+0.27, 2.05, 6.25)),
     bm2.verts.new((W/2+0.28, 1.96, 6.15)), bm2.verts.new((W/2+0.37, 1.96, 6.15)),
     bm2.verts.new((W/2+0.37, 2.04, 6.15)), bm2.verts.new((W/2+0.28, 2.04, 6.15))]
for fv in [(v[0],v[1],v[5],v[4]),(v[1],v[2],v[6],v[5]),(v[2],v[3],v[7],v[6]),(v[3],v[0],v[4],v[7]),(v[4],v[7],v[6],v[5])]:
    f = bm2.faces.new(fv); f.material_index = 0
add_mesh('lampadaire', bm2, [MATS['metal']])

# ---------------------------------------------------------------- câbles électriques
bm2 = bmesh.new()
for z in [BASE + 3.5, BASE + 6.3, BASE + 9.1]:
    v = [bm2.verts.new((-W/2, -D/2-0.02, z)), bm2.verts.new((W/2, -D/2-0.02, z)),
         bm2.verts.new((W/2, -D/2+0.02, z)), bm2.verts.new((-W/2, -D/2+0.02, z))]
    f = bm2.faces.new(v); f.material_index = 0
add_mesh('cables', bm2, [MATS['noir']])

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
        ('face', (0, -20, 7.5), (0, 0, 6)),
        ('trois_quarts', (-14, -14, 9), (0, 0, 6)),
        ('haut', (-14, -14, 18), (0, 0, 7)),
    ):
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(cam); sc.camera = cam
        cam.location = oeil; cam.data.lens = 35
        cam.rotation_euler = (Vector(cible) - Vector(oeil)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(controle, 'immeuble4_%s.png' % nom)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
    print('contrôles', controle)
