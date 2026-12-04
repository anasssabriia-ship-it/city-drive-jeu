"""Construction du sixième immeuble (très vieilli, volets marron, rideaux, numéro 56).
    blender -b --python tools/immeuble_residence_atlas/build.py -- assets/buildings/immeuble_residence_atlas/immeuble_residence_atlas.glb [dossier_controle]
Dimensions : largeur 9,0 m, profondeur 10,5 m, hauteur 13,0 m.
RDC 3,2 m ; 3 étages 2,8 m ; attic 1,4 m.
Origine au centre du pied, Z vers le haut, façade avant en -Y.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
out = os.path.abspath(argv[0]) if argv else os.path.join(ROOT, 'assets/buildings/immeuble_residence_atlas.glb')
controle = os.path.abspath(argv[1]) if len(argv) > 1 else None
TEX = os.path.join(ROOT, 'assets/buildings/immeuble_residence_atlas')

random.seed(101)

W = 9.0
D = 10.5
H = 13.0
BASE = 0.5
H_RDC = 3.2
H_ET = 2.8
H_ATTIC = 1.4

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
    'frise': mat_img('frise', 'frise.jpg', rough=.85),
    'metal': mat_col('metal_gris', (0.35, 0.35, 0.37), rough=.4),
    'noir': mat_col('noir', (0.05, 0.05, 0.06), rough=.35),
    'beton': mat_col('beton', (0.65, 0.62, 0.56), rough=.95),
    'linge': mat_col('linge_blanc', (0.92, 0.92, 0.92), rough=.9),
    'linge_rouge': mat_col('linge_rouge', (0.65, 0.15, 0.15), rough=.9),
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

# ---------------------------------------------------------------- frises vertes entre étages (pignons + arrière)
def frise(z, h=0.12):
    bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
    # arrière
    v = [bm2.verts.new((-W/2, D/2, z)), bm2.verts.new((W/2, D/2, z)), bm2.verts.new((W/2, D/2+h, z)), bm2.verts.new((-W/2, D/2+h, z)),
         bm2.verts.new((-W/2, D/2, z+h)), bm2.verts.new((W/2, D/2, z+h)), bm2.verts.new((W/2, D/2+h, z+h)), bm2.verts.new((-W/2, D/2+h, z+h))]
    face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(2,1),(2,0)], 0, uvl2)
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
    return add_mesh('frise', bm2, [MATS['frise']])


for z in [BASE + H_RDC, BASE + H_RDC + H_ET, BASE + H_RDC + 2 * H_ET]:
    frise(z)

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
         bm2.verts.new((x0, y0, H+0.15+0.60)), bm2.verts.new((x1, y0, H+0.15+0.60)), bm2.verts.new((x1, y1, H+0.15+0.60)), bm2.verts.new((x0, y1, H+0.15+0.60))]
    for fv in [(v[0],v[1],v[5],v[4]),(v[1],v[2],v[6],v[5]),(v[2],v[3],v[7],v[6]),(v[3],v[0],v[4],v[7]),(v[4],v[7],v[6],v[5])]:
        f = bm2.faces.new(fv); f.material_index = 0
add_mesh('parapet', bm2, [MATS['beton']])

# ---------------------------------------------------------------- petit local sur le toit (droite arrière)
aw, ad = 2.0, 2.5
ax0, ax1 = W/2 - aw - 0.6, W/2 - 0.6
ay0, ay1 = D/2 - ad - 0.7, D/2 - 0.7
az0, az1 = H + 0.15, H + 0.15 + H_ATTIC
bm2 = bmesh.new()
v = [bm2.verts.new((ax0, ay0, az0)), bm2.verts.new((ax1, ay0, az0)), bm2.verts.new((ax1, ay1, az0)), bm2.verts.new((ax0, ay1, az0)),
     bm2.verts.new((ax0, ay0, az1)), bm2.verts.new((ax1, ay0, az1)), bm2.verts.new((ax1, ay1, az1)), bm2.verts.new((ax0, ay1, az1))]
for fv in [(v[0],v[1],v[2],v[3]),(v[4],v[7],v[6],v[5]),(v[0],v[4],v[5],v[1]),(v[2],v[6],v[7],v[3]),(v[1],v[5],v[6],v[2]),(v[3],v[7],v[4],v[0])]:
    f = bm2.faces.new(fv); f.material_index = 0
add_mesh('local_toit', bm2, [MATS['beton']])

# ---------------------------------------------------------------- linge qui sèche au premier étage (devant)
bm2 = bmesh.new()
# corde
v = [bm2.verts.new((-2.5, -D/2-0.02, BASE+H_RDC+1.4)), bm2.verts.new((0.5, -D/2-0.02, BASE+H_RDC+1.35)),
     bm2.verts.new((0.5, -D/2+0.02, BASE+H_RDC+1.35)), bm2.verts.new((-2.5, -D/2+0.02, BASE+H_RDC+1.4))]
f = bm2.faces.new(v); f.material_index = 0
# drap blanc
v = [bm2.verts.new((-1.8, -D/2-0.01, BASE+H_RDC+0.5)), bm2.verts.new((-1.0, -D/2-0.01, BASE+H_RDC+0.5)),
     bm2.verts.new((-1.0, -D/2-0.01, BASE+H_RDC+1.37)), bm2.verts.new((-1.8, -D/2-0.01, BASE+H_RDC+1.38))]
f = bm2.faces.new(v); f.material_index = 1
# petit linge rouge
v = [bm2.verts.new((-0.9, -D/2-0.01, BASE+H_RDC+0.9)), bm2.verts.new((-0.6, -D/2-0.01, BASE+H_RDC+0.9)),
     bm2.verts.new((-0.6, -D/2-0.01, BASE+H_RDC+1.36)), bm2.verts.new((-0.9, -D/2-0.01, BASE+H_RDC+1.36))]
f = bm2.faces.new(v); f.material_index = 2
add_mesh('linge', bm2, [MATS['noir'], MATS['linge'], MATS['linge_rouge']])

# ---------------------------------------------------------------- fenêtres des pignons
bm2 = bmesh.new()
# pignon droit
for y, z in [(-3.0, BASE + H_RDC + H_ET*0.5),
             (-1.0, BASE + H_RDC + H_ET*1.5),
             (1.0, BASE + H_RDC + H_ET*2.5),
             (-2.0, BASE + H_RDC*0.5)]:
    v = [bm2.verts.new((W/2+0.01, y-0.40, z-0.50)), bm2.verts.new((W/2+0.01, y+0.40, z-0.50)),
         bm2.verts.new((W/2+0.01, y+0.40, z+0.50)), bm2.verts.new((W/2+0.01, y-0.40, z+0.50))]
    f = bm2.faces.new(v); f.material_index = 0
# arrière
for x, z in [(-2.5, BASE + H_RDC + H_ET*0.5),
             (0.0, BASE + H_RDC + H_ET*1.5),
             (2.5, BASE + H_RDC + H_ET*2.5),
             (-2.5, BASE + H_RDC*0.5),
             (2.5, BASE + H_RDC*0.5)]:
    v = [bm2.verts.new((x-0.40, D/2+0.01, z-0.50)), bm2.verts.new((x+0.40, D/2+0.01, z-0.50)),
         bm2.verts.new((x+0.40, D/2+0.01, z+0.50)), bm2.verts.new((x-0.40, D/2+0.01, z+0.50))]
    f = bm2.faces.new(v); f.material_index = 0
# gauche
for y, z in [(-3.0, BASE + H_RDC + H_ET*0.5),
             (0.0, BASE + H_RDC + H_ET*1.5),
             (3.0, BASE + H_RDC + H_ET*2.5)]:
    v = [bm2.verts.new((-W/2-0.01, y-0.40, z-0.50)), bm2.verts.new((-W/2-0.01, y+0.40, z-0.50)),
         bm2.verts.new((-W/2-0.01, y+0.40, z+0.50)), bm2.verts.new((-W/2-0.01, y-0.40, z+0.50))]
    f = bm2.faces.new(v); f.material_index = 0
add_mesh('fenetres_pignons', bm2, [MATS['noir']])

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
        ('face', (0, -20, 8), (0, 0, 6.5)),
        ('trois_quarts', (-14, -14, 10), (0, 0, 6.5)),
        ('haut', (-14, -14, 20), (0, 0, 7)),
    ):
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(cam); sc.camera = cam
        cam.location = oeil; cam.data.lens = 35
        cam.rotation_euler = (Vector(cible) - Vector(oeil)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(controle, 'immeuble6_%s.png' % nom)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
    print('contrôles', controle)
