"""Construction du deuxième immeuble résidentiel (coin de rue, balcon-balustrade en toit).
    blender -b --python tools/immeuble_residence_6e85/build.py -- assets/buildings/immeuble_residence_6e85/immeuble_residence_6e85.glb [dossier_controle]
Dimensions : largeur 11,0 m, profondeur 12,0 m, hauteur 12,2 m.
RDC 3,0 m ; étages 2,8 / 2,8 / 2,6 m ; parapet/balustrade de toit 1,0 m.
Origine au centre du pied, Z vers le haut, façade avant en -Y.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
out = os.path.abspath(argv[0]) if argv else os.path.join(ROOT, 'assets/buildings/immeuble_residence_6e85.glb')
controle = os.path.abspath(argv[1]) if len(argv) > 1 else None
TEX = os.path.join(ROOT, 'assets/buildings/immeuble_residence_6e85')

random.seed(23)

W = 11.0
D = 12.0
H = 12.2
BASE = 0.45
H_RDC = 3.0
H_ET1 = 2.8
H_ET2 = 2.8
H_ET3 = 2.6
H_PARAPET = 1.0
levels = [BASE, H_RDC, H_ET1, H_ET2, H_ET3]
level_z = [0.0]
for h in levels:
    level_z.append(level_z[-1] + h)
H_ROOF = level_z[-1]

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
    'metal': mat_col('metal_gris', (0.22, 0.22, 0.24), rough=.4),
    'noir': mat_col('noir_metal', (0.05, 0.05, 0.06), rough=.35),
    'rouille': mat_col('rouille', (0.45, 0.22, 0.14), rough=.8),
    'beton_clair': mat_col('beton_clair', (0.70, 0.66, 0.58), rough=.95),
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
    bm.verts.new((-W/2, -D/2, H_ROOF)), bm.verts.new((W/2, -D/2, H_ROOF)), bm.verts.new((W/2, D/2, H_ROOF)), bm.verts.new((-W/2, D/2, H_ROOF)),
]
face_quad(bm, (v[0], v[1], v[2], v[3]), [(0,0),(1,0),(1,1),(0,1)], 1, uvl)
face_quad(bm, (v[4], v[7], v[6], v[5]), [(0,0),(W/3,0),(W/3,D/3),(0,D/3)], 2, uvl)
face_quad(bm, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl)
face_quad(bm, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 1, uvl)
face_quad(bm, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/4,1),(D/4,0)], 1, uvl)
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


for z in [BASE + H_RDC, BASE + H_RDC + H_ET1, BASE + H_RDC + H_ET1 + H_ET2]:
    bandeau(z)

# bandeau au-dessus du soubassement
bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
h = 0.08
v = [bm2.verts.new((-W/2, D/2, BASE-h)), bm2.verts.new((W/2, D/2, BASE-h)), bm2.verts.new((W/2, D/2+h, BASE-h)), bm2.verts.new((-W/2, D/2+h, BASE-h)),
     bm2.verts.new((-W/2, D/2, BASE)), bm2.verts.new((W/2, D/2, BASE)), bm2.verts.new((W/2, D/2+h, BASE)), bm2.verts.new((-W/2, D/2+h, BASE))]
face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
v = [bm2.verts.new((W/2, -D/2, BASE-h)), bm2.verts.new((W/2+h, -D/2, BASE-h)), bm2.verts.new((W/2+h, D/2, BASE-h)), bm2.verts.new((W/2, D/2, BASE-h)),
     bm2.verts.new((W/2, -D/2, BASE)), bm2.verts.new((W/2+h, -D/2, BASE)), bm2.verts.new((W/2+h, D/2, BASE)), bm2.verts.new((W/2, D/2, BASE))]
face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
face_quad(bm2, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
face_quad(bm2, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
v = [bm2.verts.new((-W/2-h, -D/2, BASE-h)), bm2.verts.new((-W/2, -D/2, BASE-h)), bm2.verts.new((-W/2, D/2, BASE-h)), bm2.verts.new((-W/2-h, D/2, BASE-h)),
     bm2.verts.new((-W/2-h, -D/2, BASE)), bm2.verts.new((-W/2, -D/2, BASE)), bm2.verts.new((-W/2, D/2, BASE)), bm2.verts.new((-W/2-h, D/2, BASE))]
face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
face_quad(bm2, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/2,1),(D/2,0)], 0, uvl2)
face_quad(bm2, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
add_mesh('bandeau_base', bm2, [MATS['bordure']])

# ---------------------------------------------------------------- toit plat avec parapet / balustrade
bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
# dalle de toit
v = [bm2.verts.new((-W/2, -D/2, H_ROOF)), bm2.verts.new((W/2, -D/2, H_ROOF)), bm2.verts.new((W/2, D/2, H_ROOF)), bm2.verts.new((-W/2, D/2, H_ROOF)),
     bm2.verts.new((-W/2, -D/2, H_ROOF+0.15)), bm2.verts.new((W/2, -D/2, H_ROOF+0.15)), bm2.verts.new((W/2, D/2, H_ROOF+0.15)), bm2.verts.new((-W/2, D/2, H_ROOF+0.15))]
face_quad(bm2, (v[0], v[4], v[5], v[1]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[4], v[7], v[6], v[5]), [(0,0),(W/3,0),(W/3,D/3),(0,D/3)], 0, uvl2)
face_quad(bm2, (v[2], v[6], v[7], v[3]), [(0,0),(0,1),(1,1),(1,0)], 0, uvl2)
face_quad(bm2, (v[1], v[5], v[6], v[2]), [(0,0),(0,1),(D/3,1),(D/3,0)], 0, uvl2)
face_quad(bm2, (v[3], v[7], v[4], v[0]), [(0,0),(0,1),(D/3,1),(D/3,0)], 0, uvl2)
add_mesh('toit_plat', bm2, [MATS['toit']])

# balustrade sur le devant et le pignon gauche (coin de rue)
def balustre(x0, x1, y0, y1, z0, z1):
    bm2 = bmesh.new()
    # base
    v = [bm2.verts.new((x0, y0, z0)), bm2.verts.new((x1, y0, z0)), bm2.verts.new((x1, y1, z0)), bm2.verts.new((x0, y1, z0)),
         bm2.verts.new((x0, y0, z0+0.12)), bm2.verts.new((x1, y0, z0+0.12)), bm2.verts.new((x1, y1, z0+0.12)), bm2.verts.new((x0, y1, z0+0.12))]
    for fv in [(v[0], v[1], v[5], v[4]), (v[1], v[2], v[6], v[5]), (v[2], v[3], v[7], v[6]), (v[3], v[0], v[4], v[7]),
               (v[4], v[7], v[6], v[5])]:
        f = bm2.faces.new(fv); f.material_index = 0
    # balustres
    n = max(int(round(abs(x1-x0) / 0.35)), 5) if abs(x1-x0) > abs(y1-y0) else max(int(round(abs(y1-y0) / 0.35)), 5)
    for i in range(1, n):
        if abs(x1-x0) > abs(y1-y0):
            x = x0 + i * (x1-x0) / n
            vx = [bm2.verts.new((x-0.04, y0+0.04, z0+0.12)), bm2.verts.new((x+0.04, y0+0.04, z0+0.12)),
                  bm2.verts.new((x+0.04, y1-0.04, z0+0.12)), bm2.verts.new((x-0.04, y1-0.04, z0+0.12)),
                  bm2.verts.new((x-0.025, y0+0.04, z1)), bm2.verts.new((x+0.025, y0+0.04, z1)),
                  bm2.verts.new((x+0.025, y1-0.04, z1)), bm2.verts.new((x-0.025, y1-0.04, z1))]
        else:
            y = y0 + i * (y1-y0) / n
            vx = [bm2.verts.new((x0+0.04, y-0.04, z0+0.12)), bm2.verts.new((x1-0.04, y-0.04, z0+0.12)),
                  bm2.verts.new((x1-0.04, y+0.04, z0+0.12)), bm2.verts.new((x0+0.04, y+0.04, z0+0.12)),
                  bm2.verts.new((x0+0.04, y-0.025, z1)), bm2.verts.new((x1-0.04, y-0.025, z1)),
                  bm2.verts.new((x1-0.04, y+0.025, z1)), bm2.verts.new((x0+0.04, y+0.025, z1))]
        for fv in [(vx[0], vx[1], vx[5], vx[4]), (vx[1], vx[2], vx[6], vx[5]), (vx[2], vx[3], vx[7], vx[6]), (vx[3], vx[0], vx[4], vx[7])]:
            f = bm2.faces.new(fv); f.material_index = 0
    # main courante
    v = [bm2.verts.new((x0, y0, z1)), bm2.verts.new((x1, y0, z1)), bm2.verts.new((x1, y1, z1)), bm2.verts.new((x0, y1, z1)),
         bm2.verts.new((x0, y0, z1+0.12)), bm2.verts.new((x1, y0, z1+0.12)), bm2.verts.new((x1, y1, z1+0.12)), bm2.verts.new((x0, y1, z1+0.12))]
    for fv in [(v[0], v[1], v[5], v[4]), (v[1], v[2], v[6], v[5]), (v[2], v[3], v[7], v[6]), (v[3], v[0], v[4], v[7]),
               (v[4], v[7], v[6], v[5])]:
        f = bm2.faces.new(fv); f.material_index = 0
    return add_mesh('balustrade', bm2, [MATS['beton_clair']])


# balustrade devant (toute la largeur)
balustre(-W/2, W/2, -D/2-0.08, -D/2, H_ROOF+0.15, H_ROOF+0.15+0.55)
# balustrade gauche
t = 0.35  # épaisseur du parapet
balustre(-W/2-t, -W/2, -D/2, D/2, H_ROOF+0.15, H_ROOF+0.15+0.55)
# parapet arrière et droit (plein, sans balustres)
bm2 = bmesh.new()
for (x0, x1, y0, y1) in [(-W/2, W/2, D/2, D/2+t), (W/2, W/2+t, -D/2, D/2)]:
    v = [bm2.verts.new((x0, y0, H_ROOF+0.15)), bm2.verts.new((x1, y0, H_ROOF+0.15)), bm2.verts.new((x1, y1, H_ROOF+0.15)), bm2.verts.new((x0, y1, H_ROOF+0.15)),
         bm2.verts.new((x0, y0, H_ROOF+0.15+0.55)), bm2.verts.new((x1, y0, H_ROOF+0.15+0.55)), bm2.verts.new((x1, y1, H_ROOF+0.15+0.55)), bm2.verts.new((x0, y1, H_ROOF+0.15+0.55))]
    for fv in [(v[0], v[1], v[5], v[4]), (v[1], v[2], v[6], v[5]), (v[2], v[3], v[7], v[6]), (v[3], v[0], v[4], v[7]),
               (v[4], v[7], v[6], v[5])]:
        f = bm2.faces.new(fv); f.material_index = 0
add_mesh('parapet', bm2, [MATS['beton_clair']])

# ---------------------------------------------------------------- petit local technique sur le toit (arrière droite)
aw, ad, ah = 2.8, 3.2, 1.4
ax0, ax1 = W/2 - aw - 0.6, W/2 - 0.6
ay0, ay1 = D/2 - ad - 0.8, D/2 - 0.8
az0, az1 = H_ROOF + 0.15, H_ROOF + 0.15 + ah
bm2 = bmesh.new()
v = [bm2.verts.new((ax0, ay0, az0)), bm2.verts.new((ax1, ay0, az0)), bm2.verts.new((ax1, ay1, az0)), bm2.verts.new((ax0, ay1, az0)),
     bm2.verts.new((ax0, ay0, az1)), bm2.verts.new((ax1, ay0, az1)), bm2.verts.new((ax1, ay1, az1)), bm2.verts.new((ax0, ay1, az1))]
for fv in [(v[0], v[1], v[2], v[3]), (v[4], v[7], v[6], v[5]), (v[0], v[4], v[5], v[1]), (v[2], v[6], v[7], v[3]),
           (v[1], v[5], v[6], v[2]), (v[3], v[7], v[4], v[0])]:
    f = bm2.faces.new(fv); f.material_index = 0
add_mesh('local_toit', bm2, [MATS['beton_clair']])

# ---------------------------------------------------------------- fenêtres des pignons (simplifiées)
bm2 = bmesh.new()
# pignon gauche
for y, z in [(-4.0, BASE + H_RDC + H_ET1 * 0.5),
             (-2.0, BASE + H_RDC + H_ET1 * 1.5),
             (0.0, BASE + H_RDC + H_ET1 * 0.5)]:
    v = [bm2.verts.new((-W/2 - 0.01, y - 0.45, z - 0.55)), bm2.verts.new((-W/2 - 0.01, y + 0.45, z - 0.55)),
         bm2.verts.new((-W/2 - 0.01, y + 0.45, z + 0.55)), bm2.verts.new((-W/2 - 0.01, y - 0.45, z + 0.55))]
    f = bm2.faces.new(v); f.material_index = 0
# pignon droit
for y, z in [(2.0, BASE + H_RDC + H_ET1 * 0.5),
             (3.5, BASE + H_RDC + H_ET1 * 1.5)]:
    v = [bm2.verts.new((W/2 + 0.01, y - 0.40, z - 0.50)), bm2.verts.new((W/2 + 0.01, y + 0.40, z - 0.50)),
         bm2.verts.new((W/2 + 0.01, y + 0.40, z + 0.50)), bm2.verts.new((W/2 + 0.01, y - 0.40, z + 0.50))]
    f = bm2.faces.new(v); f.material_index = 0
# arrière
for x, z in [(-3.0, BASE + H_RDC + H_ET1 * 0.5),
             (0.0, BASE + H_RDC + H_ET1 * 1.5),
             (3.0, BASE + H_RDC + H_ET1 * 0.5),
             (-3.0, BASE + H_RDC + H_ET1 * 2.5),
             (3.0, BASE + H_RDC + H_ET1 * 2.5)]:
    v = [bm2.verts.new((x - 0.45, D/2 + 0.01, z - 0.45)), bm2.verts.new((x + 0.45, D/2 + 0.01, z - 0.45)),
         bm2.verts.new((x + 0.45, D/2 + 0.01, z + 0.45)), bm2.verts.new((x - 0.45, D/2 + 0.01, z + 0.45))]
    f = bm2.faces.new(v); f.material_index = 0
add_mesh('fenetres_pignons', bm2, [MATS['noir']])

# ---------------------------------------------------------------- cables / fils électriques horizontaux (lignes fines)
bm2 = bmesh.new()
for z in [BASE + H_RDC + 0.15, BASE + H_RDC + H_ET1 + 0.10]:
    v = [bm2.verts.new((-W/2, -D/2 - 0.02, z)), bm2.verts.new((W/2, -D/2 - 0.02, z)),
         bm2.verts.new((W/2, -D/2 + 0.02, z)), bm2.verts.new((-W/2, -D/2 + 0.02, z))]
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
        ('face', (0, -22, 7.5), (0, 0, 6)),
        ('trois_quarts', (-16, -16, 9), (0, 0, 6)),
        ('haut', (-15, -15, 20), (0, 0, 7)),
    ):
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(cam); sc.camera = cam
        cam.location = oeil; cam.data.lens = 35
        cam.rotation_euler = (Vector(cible) - Vector(oeil)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(controle, 'immeuble2_%s.png' % nom)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
    print('contrôles', controle)
