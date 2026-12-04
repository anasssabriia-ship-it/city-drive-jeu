"""Construction du troisième immeuble résidentiel (forme en L, deux volumes).
    blender -b --python tools/immeuble_residence_14f6/build.py -- assets/buildings/immeuble_residence_14f6/immeuble_residence_14f6.glb [dossier_controle]
Forme en L : volume A (gauche, bas : 4,6 x 8,0 m, h 8,7 m) et volume B (droite, haut : 4,7 x 5,5 m, h 11,5 m).
Origine au centre du pied, Z vers le haut, façade avant en -Y.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
out = os.path.abspath(argv[0]) if argv else os.path.join(ROOT, 'assets/buildings/immeuble_residence_14f6.glb')
controle = os.path.abspath(argv[1]) if len(argv) > 1 else None
TEX = os.path.join(ROOT, 'assets/buildings/immeuble_residence_14f6')

random.seed(41)

# dimensions des deux volumes
W_A, D_A, H_A = 4.6, 8.0, 8.7
W_B, D_B, H_B = 4.7, 5.5, 11.5
BASE = 0.55

Ax0, Ax1 = -W_A, 0.0
Ay0, Ay1 = -D_A/2, D_A/2
Az0, Az1 = 0.0, H_A

Bx0, Bx1 = 0.0, W_B
By0, By1 = -D_A/2, -D_A/2 + D_B
Bz0, Bz1 = 0.0, H_B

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
    'facade_A': mat_img('facade_avant_A', 'facade_avant_A.jpg', rough=.92),
    'facade_B': mat_img('facade_avant_B', 'facade_avant_B.jpg', rough=.92),
    'mur': mat_img('mur_lateral', 'mur_lateral.jpg', rough=.9),
    'toit': mat_img('toit', 'toit.jpg', rough=.95),
    'soubassement': mat_img('soubassement', 'soubassement.jpg', rough=.98),
    'bande_bleue': mat_img('bande_bleue', 'bande_bleue.jpg', rough=.85),
    'metal_fonce': mat_img('metal_fonce', 'metal_fonce.jpg', rough=.5, metallic=.4),
    'metal': mat_col('metal_gris', (0.35, 0.35, 0.37), rough=.4),
    'noir': mat_col('noir', (0.05, 0.05, 0.06), rough=.35),
    'bois': mat_col('bois', (0.35, 0.22, 0.13), rough=.7),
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


def box_faces(bm, uvl, x0, x1, y0, y1, z0, z1, mat_top, mat_front, mat_back, mat_right, mat_left, uv_front=None):
    """Crée un parallélépipède avec les 6 faces."""
    v = [
        bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)), bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)), bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
    ]
    face_quad(bm, (v[0], v[1], v[2], v[3]), [(0,0),(1,0),(1,1),(0,1)], mat_top, uvl)
    face_quad(bm, (v[4], v[7], v[6], v[5]), [(0,0),((x1-x0)/3,0),((x1-x0)/3,(y1-y0)/3),(0,(y1-y0)/3)], mat_top, uvl)
    if uv_front is None:
        uv_front = [(0,0),(0,1),(1,1),(1,0)]
    face_quad(bm, (v[0], v[4], v[5], v[1]), uv_front, mat_front, uvl)
    face_quad(bm, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], mat_back, uvl)
    face_quad(bm, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),((y1-y0)/4,1),((y1-y0)/4,0)], mat_right, uvl)
    face_quad(bm, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),((y1-y0)/4,1),((y1-y0)/4,0)], mat_left, uvl)


# ---------------------------------------------------------------- soubassement
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
box_faces(bm, uvl, Ax0, Ax1, Ay0, Ay1, 0, BASE, 2, 3, 3, 3, 3)
box_faces(bm, uvl, Bx0, Bx1, By0, By1, 0, BASE, 2, 3, 3, 3, 3)
add_mesh('soubassement', bm, MAT_LIST)

# ---------------------------------------------------------------- corps volume A (facade_A sur l'avant)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
box_faces(bm, uvl, Ax0, Ax1, Ay0, Ay1, BASE, Az1, 2, 0, 2, 2, 2,
          uv_front=[(0,0),(0,1),(1,1),(1,0)])
add_mesh('corps_A', bm, MAT_LIST)

# ---------------------------------------------------------------- corps volume B (facade_B sur l'avant)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
box_faces(bm, uvl, Bx0, Bx1, By0, By1, BASE, Bz1, 2, 1, 2, 2, 2,
          uv_front=[(0,0),(0,1),(1,1),(1,0)])
add_mesh('corps_B', bm, MAT_LIST)

# ---------------------------------------------------------------- bande bleue au-dessus du soubassement (tout le pourtour)
bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
h = 0.08
# arrière A
v = [bm2.verts.new((Ax0, Ay1, BASE)), bm2.verts.new((Ax1, Ay1, BASE)), bm2.verts.new((Ax1, Ay1+h, BASE)), bm2.verts.new((Ax0, Ay1+h, BASE))]
face_quad(bm2, (v[0], v[1], v[2], v[3]), [(0,0),(2,0),(2,1),(0,1)], 0, uvl2)
# droite A
v = [bm2.verts.new((Ax1, Ay0, BASE)), bm2.verts.new((Ax1+h, Ay0, BASE)), bm2.verts.new((Ax1+h, Ay1, BASE)), bm2.verts.new((Ax1, Ay1, BASE))]
face_quad(bm2, (v[0], v[1], v[2], v[3]), [(0,0),(D_A/2,0),(D_A/2,1),(0,1)], 0, uvl2)
# gauche A
v = [bm2.verts.new((Ax0-h, Ay0, BASE)), bm2.verts.new((Ax0, Ay0, BASE)), bm2.verts.new((Ax0, Ay1, BASE)), bm2.verts.new((Ax0-h, Ay1, BASE))]
face_quad(bm2, (v[0], v[1], v[2], v[3]), [(0,0),(D_A/2,0),(D_A/2,1),(0,1)], 0, uvl2)
# arrière B
v = [bm2.verts.new((Bx0, By1, BASE)), bm2.verts.new((Bx1, By1, BASE)), bm2.verts.new((Bx1, By1+h, BASE)), bm2.verts.new((Bx0, By1+h, BASE))]
face_quad(bm2, (v[0], v[1], v[2], v[3]), [(0,0),(W_B/2,0),(W_B/2,1),(0,1)], 0, uvl2)
# droite B
v = [bm2.verts.new((Bx1, By0, BASE)), bm2.verts.new((Bx1+h, By0, BASE)), bm2.verts.new((Bx1+h, By1, BASE)), bm2.verts.new((Bx1, By1, BASE))]
face_quad(bm2, (v[0], v[1], v[2], v[3]), [(0,0),(D_B/2,0),(D_B/2,1),(0,1)], 0, uvl2)
# devant B (pas A car déjà dans la texture A)
v = [bm2.verts.new((Bx0, By0-h, BASE)), bm2.verts.new((Bx1, By0-h, BASE)), bm2.verts.new((Bx1, By0, BASE)), bm2.verts.new((Bx0, By0, BASE))]
face_quad(bm2, (v[0], v[1], v[2], v[3]), [(0,0),(W_B/2,0),(W_B/2,1),(0,1)], 0, uvl2)
add_mesh('bandeaux_bleus', bm2, [MATS['bande_bleue']])

# ---------------------------------------------------------------- toits avec garde-corps métallique
def garde_corps(x0, x1, y0, y1, z, h=0.85):
    bm2 = bmesh.new()
    nx = max(2, int(round((x1-x0) / 0.80)))
    ny = max(2, int(round((y1-y0) / 0.80)))
    pts = []
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            px = x0 + ix * (x1-x0) / nx
            py = y0 + iy * (y1-y0) / ny
            if ix == 0 or ix == nx or iy == 0 or iy == ny:
                pts.append((px, py))
    for px, py in pts:
        v = [bm2.verts.new((px-0.02, py-0.02, z)), bm2.verts.new((px+0.02, py-0.02, z)),
             bm2.verts.new((px+0.02, py+0.02, z)), bm2.verts.new((px-0.02, py+0.02, z)),
             bm2.verts.new((px-0.015, py-0.015, z+h)), bm2.verts.new((px+0.015, py-0.015, z+h)),
             bm2.verts.new((px+0.015, py+0.015, z+h)), bm2.verts.new((px-0.015, py+0.015, z+h))]
        for fv in [(v[0],v[1],v[5],v[4]),(v[1],v[2],v[6],v[5]),(v[2],v[3],v[7],v[6]),(v[3],v[0],v[4],v[7])]:
            f = bm2.faces.new(fv); f.material_index = 0
    for zl in [z + h*0.25, z + h*0.55, z + h]:
        v = [bm2.verts.new((x0, y0, zl)), bm2.verts.new((x1, y0, zl)), bm2.verts.new((x1, y0, zl+0.03)), bm2.verts.new((x0, y0, zl+0.03))]
        f = bm2.faces.new(v); f.material_index = 0
        v = [bm2.verts.new((x1, y1, zl)), bm2.verts.new((x0, y1, zl)), bm2.verts.new((x0, y1, zl+0.03)), bm2.verts.new((x1, y1, zl+0.03))]
        f = bm2.faces.new(v); f.material_index = 0
        v = [bm2.verts.new((x1, y0, zl)), bm2.verts.new((x1, y1, zl)), bm2.verts.new((x1, y1, zl+0.03)), bm2.verts.new((x1, y0, zl+0.03))]
        f = bm2.faces.new(v); f.material_index = 0
        v = [bm2.verts.new((x0, y1, zl)), bm2.verts.new((x0, y0, zl)), bm2.verts.new((x0, y0, zl+0.03)), bm2.verts.new((x0, y1, zl+0.03))]
        f = bm2.faces.new(v); f.material_index = 0
    return add_mesh('garde_corps', bm2, [MATS['metal']])


garde_corps(Ax0, Ax1, Ay0, Ay1, Az1)
garde_corps(Bx0, Bx1, By0, By1, Bz1)

# ---------------------------------------------------------------- dalles de toit
bm2 = bmesh.new()
# toit A
v = [bm2.verts.new((Ax0, Ay0, Az1)), bm2.verts.new((Ax1, Ay0, Az1)), bm2.verts.new((Ax1, Ay1, Az1)), bm2.verts.new((Ax0, Ay1, Az1)),
     bm2.verts.new((Ax0, Ay0, Az1+0.12)), bm2.verts.new((Ax1, Ay0, Az1+0.12)), bm2.verts.new((Ax1, Ay1, Az1+0.12)), bm2.verts.new((Ax0, Ay1, Az1+0.12))]
for fv in [(v[0],v[4],v[5],v[1]),(v[4],v[7],v[6],v[5]),(v[2],v[6],v[7],v[3]),(v[1],v[5],v[6],v[2]),(v[3],v[7],v[4],v[0])]:
    f = bm2.faces.new(fv); f.material_index = 0
# toit B
v = [bm2.verts.new((Bx0, By0, Bz1)), bm2.verts.new((Bx1, By0, Bz1)), bm2.verts.new((Bx1, By1, Bz1)), bm2.verts.new((Bx0, By1, Bz1)),
     bm2.verts.new((Bx0, By0, Bz1+0.12)), bm2.verts.new((Bx1, By0, Bz1+0.12)), bm2.verts.new((Bx1, By1, Bz1+0.12)), bm2.verts.new((Bx0, By1, Bz1+0.12))]
for fv in [(v[0],v[4],v[5],v[1]),(v[4],v[7],v[6],v[5]),(v[2],v[6],v[7],v[3]),(v[1],v[5],v[6],v[2]),(v[3],v[7],v[4],v[0])]:
    f = bm2.faces.new(fv); f.material_index = 0
add_mesh('toits', bm2, [MATS['toit']])

# ---------------------------------------------------------------- fenêtres sur les faces non-texturées
bm2 = bmesh.new()
# pignon droit de B
for y, z in [(-2.0, BASE + 2.5), (0.0, BASE + 5.2), (-2.0, BASE + 8.0)]:
    v = [bm2.verts.new((Bx1+0.01, y-0.45, z-0.55)), bm2.verts.new((Bx1+0.01, y+0.45, z-0.55)),
         bm2.verts.new((Bx1+0.01, y+0.45, z+0.55)), bm2.verts.new((Bx1+0.01, y-0.45, z+0.55))]
    f = bm2.faces.new(v); f.material_index = 0
# arrière A
for x, z in [(-3.0, BASE + 2.0), (-1.0, BASE + 5.0), (-3.0, BASE + 6.5)]:
    v = [bm2.verts.new((x-0.45, Ay1+0.01, z-0.55)), bm2.verts.new((x+0.45, Ay1+0.01, z-0.55)),
         bm2.verts.new((x+0.45, Ay1+0.01, z+0.55)), bm2.verts.new((x-0.45, Ay1+0.01, z+0.55))]
    f = bm2.faces.new(v); f.material_index = 0
# arrière B
for x, z in [(2.0, BASE + 2.5), (2.0, BASE + 5.5), (2.0, BASE + 8.5)]:
    v = [bm2.verts.new((x-0.40, By1+0.01, z-0.50)), bm2.verts.new((x+0.40, By1+0.01, z-0.50)),
         bm2.verts.new((x+0.40, By1+0.01, z+0.50)), bm2.verts.new((x-0.40, By1+0.01, z+0.50))]
    f = bm2.faces.new(v); f.material_index = 0
# gauche A
for y, z in [(-2.5, BASE + 2.0), (-2.5, BASE + 5.0)]:
    v = [bm2.verts.new((Ax0-0.01, y-0.45, z-0.55)), bm2.verts.new((Ax0-0.01, y+0.45, z-0.55)),
         bm2.verts.new((Ax0-0.01, y+0.45, z+0.55)), bm2.verts.new((Ax0-0.01, y-0.45, z+0.55))]
    f = bm2.faces.new(v); f.material_index = 0
add_mesh('fenetres_pignons', bm2, [MATS['noir']])

# ---------------------------------------------------------------- parabole sur le pignon droit de B
bm2 = bmesh.new()
v = [bm2.verts.new((Bx1+0.01, -1.0, 6.0)), bm2.verts.new((Bx1+0.25, -1.0, 6.0)),
     bm2.verts.new((Bx1+0.25, -1.0, 6.03)), bm2.verts.new((Bx1+0.01, -1.0, 6.03))]
f = bm2.faces.new(v); f.material_index = 0
segs = 16
r1, r2 = 0.45, 0.08
cx, cy, cz = Bx1+0.28, -1.0, 6.0
bottom, top = [], []
for i in range(segs):
    a = 2 * math.pi * i / segs
    bottom.append(bm2.verts.new((cx+r1*math.cos(a), cy+r1*math.sin(a), cz)))
    top.append(bm2.verts.new((cx+r2*math.cos(a), cy+r2*math.sin(a), cz+0.15)))
for i in range(segs):
    j = (i+1) % segs
    f = bm2.faces.new((bottom[i], bottom[j], top[j], top[i])); f.material_index = 0
add_mesh('parabole', bm2, [MATS['metal']])

# ---------------------------------------------------------------- lampadaire sur le pignon droit de B
bm2 = bmesh.new()
# bras horizontal
v = [bm2.verts.new((Bx1+0.01, -2.0, 6.5)), bm2.verts.new((Bx1+0.40, -2.0, 6.5)),
     bm2.verts.new((Bx1+0.40, -2.0, 6.55)), bm2.verts.new((Bx1+0.01, -2.0, 6.55))]
f = bm2.faces.new(v); f.material_index = 0
# bras vertical
v = [bm2.verts.new((Bx1+0.35, -2.0, 6.5)), bm2.verts.new((Bx1+0.40, -2.0, 6.5)),
     bm2.verts.new((Bx1+0.40, -2.0, 5.8)), bm2.verts.new((Bx1+0.35, -2.0, 5.8))]
f = bm2.faces.new(v); f.material_index = 0
# luminaire
v = [bm2.verts.new((Bx1+0.32, -2.05, 5.75)), bm2.verts.new((Bx1+0.43, -2.05, 5.75)),
     bm2.verts.new((Bx1+0.43, -1.95, 5.75)), bm2.verts.new((Bx1+0.32, -1.95, 5.75)),
     bm2.verts.new((Bx1+0.33, -2.04, 5.65)), bm2.verts.new((Bx1+0.42, -2.04, 5.65)),
     bm2.verts.new((Bx1+0.42, -1.96, 5.65)), bm2.verts.new((Bx1+0.33, -1.96, 5.65))]
for fv in [(v[0],v[1],v[5],v[4]),(v[1],v[2],v[6],v[5]),(v[2],v[3],v[7],v[6]),(v[3],v[0],v[4],v[7]),(v[4],v[7],v[6],v[5])]:
    f = bm2.faces.new(fv); f.material_index = 0
add_mesh('lampadaire', bm2, [MATS['metal']])

# ---------------------------------------------------------------- câbles électriques
bm2 = bmesh.new()
for z in [BASE + 3.0, BASE + 5.8]:
    v = [bm2.verts.new((Ax0, Ay0-0.02, z)), bm2.verts.new((Bx1, Ay0-0.02, z)),
         bm2.verts.new((Bx1, Ay0+0.02, z)), bm2.verts.new((Ax0, Ay0+0.02, z))]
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
        ('face', (0, -22, 7), (0, 0, 5.5)),
        ('trois_quarts', (-16, -16, 9), (0, 0, 6)),
        ('haut', (-16, -16, 20), (0, 0, 7)),
    ):
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(cam); sc.camera = cam
        cam.location = oeil; cam.data.lens = 35
        cam.rotation_euler = (Vector(cible) - Vector(oeil)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(controle, 'immeuble3_%s.png' % nom)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
    print('contrôles', controle)
