"""Touche Claude — pershing_hi3d_affine.
Part du GLB V23 (maillage Hi3D simplifié + enseignes nettes) et ajoute de la géométrie nette
par-dessus le scan aux arêtes molles :
  - Pershing : nez de dalle sous/sur le bandeau d'enseignes, nez de dalle et bandeau du niveau
    « M », garde-corps vitré du lounge (poteaux, main courante), couronnement d'acrotère ;
  - store bleu d'Elly's en relief (pente, lambrequin, joues) ;
  - caissons + cadres saillants pour les enseignes Exchange, Elly's, Oliver, La Croisette ;
  - La Croisette : appui sous l'entablement, corniche au-dessus, corniche haute de l'étage ;
  - tour gauche : couronnement.
Les coordonnées viennent de relevés par lancer de rayons sur le GLB (axe Blender : façade = +X,
long côté = Y, haut = Z).
blender -b -t 4 --python build.py -- <src.glb> <out.glb>
"""
import bpy, bmesh, sys, math
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene


def srgb(c): return tuple(((x / 255 + .055) / 1.055) ** 2.4 for x in c)


def mat(name, rgb, rough=.6, metal=0., alpha=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*srgb(rgb), 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m


STONE = mat('Claude pierre crème', (226, 212, 190), .7)
STONE_D = mat('Claude pierre ombrée', (205, 190, 168), .75)
ALU = mat('Claude aluminium anthracite', (52, 54, 58), .35, .8)
GLASS = mat('Claude verre garde-corps', (170, 200, 205), .05, 0., .35)
BLUE = mat('Claude toile store bleu', (1, 150, 215), .7)
BLUE_D = mat('Claude toile store bleu ombre', (0, 105, 160), .75)
CAB = mat('Claude caisson enseigne', (38, 38, 42), .5, .3)
GOLD = mat('Claude cadre laiton', (176, 140, 82), .35, .8)
MATS = [STONE, STONE_D, ALU, GLASS, BLUE, BLUE_D, CAB, GOLD]
MI = {m.name: i for i, m in enumerate(MATS)}

bm = bmesh.new()


def box(x0, x1, y0, y1, z0, z1, m, bevel=0.0):
    """Pavé axe-aligné ; bevel = chanfrein des arêtes (nez de dalle nets mais pas en lame)."""
    tmp = bmesh.new()
    vs = [tmp.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    idx = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for f in idx: tmp.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    if bevel > 0:
        bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=bevel, segments=1, affect='EDGES', profile=.5)
    for f in tmp.faces: f.material_index = MI[m.name]
    merge(tmp)


def merge(tmp):
    me = bpy.data.meshes.new('t'); tmp.to_mesh(me); tmp.free()
    bm.from_mesh(me); bpy.data.meshes.remove(me)


def quad_prism(pts_xz, y0, y1, m):
    """Prisme extrudé en Y à partir d'un polygone (x,z) convexe."""
    tmp = bmesh.new()
    a = [tmp.verts.new((x, y0, z)) for x, z in pts_xz]
    b = [tmp.verts.new((x, y1, z)) for x, z in pts_xz]
    tmp.faces.new(a); tmp.faces.new(b[::-1])
    n = len(a)
    for i in range(n):
        tmp.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    for f in tmp.faces: f.material_index = MI[m.name]
    merge(tmp)


# ---------------- Bloc LE PERSHING (y -14.4 .. 2.2) ----------------
PY0, PY1 = -14.45, 2.25
# appui saillant sous le bandeau d'enseignes (nu RDC x≈4.5, enseignes x 7.1–7.5)
box(4.4, 7.78, PY0, PY1, 4.78, 4.99, STONE, .03)
# nez de dalle au-dessus des enseignes
box(6.2, 7.62, PY0, PY1, 6.62, 6.86, STONE, .03)
# nez de dalle bas et haut du bandeau « M » (surface x≈6.9, z 8.9–10.3)
box(6.0, 7.10, PY0 + .4, PY1, 8.80, 8.97, STONE_D, .025)
box(5.7, 7.30, PY0 + .4, PY1, 10.28, 10.50, STONE, .03)
# garde-corps vitré du lounge sur la dalle (x 7.0–7.2)
GY0, GY1 = PY0 + .5, PY1 - .1
box(7.08, 7.10, GY0, GY1, 10.55, 11.42, GLASS)
box(7.02, 7.16, GY0, GY1, 11.42, 11.50, ALU, .01)            # main courante
box(7.04, 7.14, GY0, GY1, 10.50, 10.56, ALU)                 # lisse basse
n = int((GY1 - GY0) / 1.6) + 1
for i in range(n + 1):
    y = GY0 + (GY1 - GY0) * i / n
    box(7.03, 7.15, y - .04, y + .04, 10.50, 11.50, ALU)
# bandeau haut net (masque les coulures du scan au-dessus du lounge), sous-face comprise
box(5.85, 6.70, -14.0, PY1, 12.34, 13.98, STONE, .02)
# couronnement d'acrotère (toit ≈ 14.0–14.15 ; panneau PERSHING devant, x 7.75+)
box(3.6, 7.05, PY0, PY1, 14.10, 14.36, STONE, .035)
box(6.3, 7.12, PY0, PY1, 13.98, 14.10, STONE_D)              # goutte d'eau sous la corniche

# ---------------- store bleu d'Elly's (sous l'enseigne y -10.02 .. -5.45) ----------------
SY0, SY1 = -10.05, -5.42
top, bot = (6.70, 4.90), (8.02, 3.40)            # (x, z) — devant le store scanné
th = .05
quad_prism([top, bot, (bot[0] - th * .6, bot[1] - th), (top[0] - th * .6, top[1] - th)], SY0, SY1, BLUE)
# lambrequin (bande verticale avec petits festons) et joues triangulaires
box(7.97, 8.04, SY0, SY1, 3.12, 3.42, BLUE_D)
for k in range(int((SY1 - SY0) / .38)):
    y = SY0 + .19 + k * .38
    quad_prism([(7.97, 3.12), (8.04, 3.12), (8.04, 3.04), (7.97, 3.04)], y - .1, y + .1, BLUE_D)
for y in (SY0, SY1 - .03):
    quad_prism([(top[0], top[1]), (bot[0], bot[1]), (bot[0], top[1])], y, y + .03, BLUE_D)
# bras de store (acier)
for y in (SY0 + .3, (SY0 + SY1) / 2, SY1 - .3):
    quad_prism([(4.9, 4.30), (4.9, 4.36), (7.95, 3.48), (7.95, 3.42)], y - .025, y + .025, ALU)

# ---------------- caissons et cadres d'enseignes ----------------
def sign_frame(x, y0, y1, z0, z1, fm, depth=.20, w=.07, proud=.035):
    box(x - depth, x - .005, y0, y1, z0, z1, CAB)                  # caisson derrière l'image
    box(x - .02, x + proud, y0 - w, y0, z0 - w, z1 + w, fm)       # montants
    box(x - .02, x + proud, y1, y1 + w, z0 - w, z1 + w, fm)
    box(x - .02, x + proud, y0, y1, z0 - w, z0, fm)               # traverses
    box(x - .02, x + proud, y0, y1, z1, z1 + w, fm)


sign_frame(7.48, -14.33, -10.32, 5.04, 6.57, ALU)       # bureau de change
sign_frame(7.33, -10.02, -5.45, 5.04, 6.55, ALU)        # Elly's
sign_frame(7.14, -5.10, 1.61, 5.06, 6.63, GOLD)         # OLIVER (cadre laiton)
sign_frame(6.55, 13.33, 18.92, 4.64, 6.01, GOLD, depth=.15, w=.06)  # LA CROISETTE

# ---------------- bloc LA CROISETTE (RDC y 5.0 .. 22.5, étage y 11.6 .. 22.5) ----------------
CY0, CY1 = 5.0, 22.45
box(5.0, 6.62, CY0, CY1, 3.90, 4.08, STONE, .025)       # appui sous l'entablement
box(5.2, 6.80, CY0, CY1, 6.03, 6.25, STONE, .03)        # corniche d'entablement
box(5.9, 6.62, CY0 + .2, CY1, 5.95, 6.03, STONE_D)      # filet sous corniche
box(5.6, 6.66, 11.6, CY1, 9.66, 9.88, STONE, .03)       # corniche haute de l'étage

# ---------------- tour gauche (y -18.75 .. -16.0, x 5.4) ----------------
box(4.6, 5.68, -18.85, -15.9, 16.45, 16.72, STONE, .03)

me = bpy.data.meshes.new('Claude details nets')
bm.to_mesh(me); bm.free()
for m in MATS: me.materials.append(m)
ob = bpy.data.objects.new('Claude details nets', me)
scene.collection.objects.link(ob)
for p in me.polygons: p.use_smooth = False
print('ADDED_TRIS', sum(len(p.vertices) - 2 for p in me.polygons))

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO',
                          export_draco_mesh_compression_enable=False, export_apply=True)
print('EXPORTED', OUT)
