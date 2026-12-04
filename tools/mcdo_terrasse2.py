"""Le prolongement de la terrasse du McDonald's d'Aïn Diab (2026-11-09, l'utilisateur, zone verte : « prolonge la
terrasse du McDo avec les bancs et parasols comme la terrasse déjà faite ») : la pelouse à l'ouest de la terrasse,
entre la haie de la route côtière et le McDo (assets/aindiab_mcdo/terrasse2_site.json 'terrace', coordonnées monde).
La pelouse est trop étroite pour les travées de 13 m de tools/build_mcdo_terrace.py : ici, le même dallage à damier,
les mêmes tables-bancs (assets/models7/bancs_set.glb, copies liées) sous un parasol blanc carré chacune, en grille
alignée sur la façade nord-ouest du McDo.
    blender -b --python tools/mcdo_terrasse2.py   -> assets/aindiab_mcdo/terrasse2.glb (coordonnées monde)"""
import bpy, bmesh, json, math, os
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
S = json.load(open(ROOT / 'assets/aindiab_mcdo/terrasse2_site.json'))
H = np.array(S['terrace'], float)
U = np.array([16.15, -18.35]); U /= np.linalg.norm(U); N = np.array([-U[1], U[0]])     # (le long de la façade NO du McDo)
c0 = H.mean(0)
G = lambda p, y=0.0: Vector((float(p[0]), -float(p[1]), y))
def inside(p, marge=0.0):
    s = False
    for i in range(len(H)):
        (x1, z1), (x2, z2) = H[i], H[i - 1]
        if (z1 > p[1]) != (z2 > p[1]) and p[0] < (x2 - x1) * (p[1] - z1) / (z2 - z1) + x1: s = not s
    if not s or marge <= 0: return s
    for i in range(len(H)):
        a, b = H[i - 1], H[i]; ab = b - a; t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
        if np.linalg.norm(p - (a + t * ab)) < marge: return False
    return True
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name, color, rough=.6, metal=0., two=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = not two
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
# le dallage à damier (le même que la terrasse : tools/build_mcdo_terrace.py)
img = bpy.data.images.new('mt_tiles', 256, 256); rng = np.random.default_rng(3)
t = np.zeros((256, 256, 4), np.float32); t[..., 3] = 1
light, dark = np.array([0.80, 0.79, 0.76]), np.array([0.44, 0.43, 0.42])
for i in range(2):
    for j in range(2):
        col = light if (i + j) % 2 == 0 else dark
        blk = col[None, None, :] * (1 + 0.04 * rng.standard_normal((128, 128, 1))); blk[:2] *= .85; blk[:, :2] *= .85
        t[i * 128:(i + 1) * 128, j * 128:(j + 1) * 128, :3] = np.clip(blk, 0, 1)
img.pixels.foreach_set(t.ravel()); img.pack(); img.file_format = 'JPEG'
FLOOR = mat('mt2_floor', (1, 1, 1), .85); tx = FLOOR.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = img
FLOOR.node_tree.links.new(tx.outputs['Color'], FLOOR.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
EDGE = mat('mt2_edge', (.55, .55, .53), .9); SAIL = mat('mt2_parasol', (.93, .91, .86), .65, two=True); STEEL = mat('mt2_steel', (.72, .73, .74), .35, .8)
bms = {}
def face(m, pts, uv=None, up=None):
    b = bms.setdefault(m.name, (bmesh.new(), m))[0]; f = b.faces.new([b.verts.new(p) for p in pts]); lay = b.loops.layers.uv.verify()
    f.normal_update()
    if up is not None and f.normal.dot(up) < 0: f.normal_flip(); f.normal_update()
    for k, l in enumerate(f.loops): l[lay].uv = uv[k] if uv else (l.vert.co.x / 1.0, l.vert.co.y / 1.0)
Y0 = .17                                                     # (comme la terrasse : 17 cm au-dessus de la pelouse)
face(FLOOR, [G(p, Y0) for p in H], up=Vector((0, 0, 1)))
for i in range(len(H)):                                      # (la bordure)
    a, b = H[i - 1], H[i]
    face(EDGE, [G(a, 0), G(b, 0), G(b, Y0), G(a, Y0)], uv=[(0, 0), (1, 0), (1, .2), (0, .2)], up=G((a + b) / 2 - c0))
# la grille des tables : 4,6 m le long de la façade, 6,2 m en travers ; un parasol carré de 3,2 m par table
pts = []
uu = (H - c0) @ U; vv = (H - c0) @ N
for u in np.arange(uu.min() + 2.2, uu.max() - 1.8, 4.2):
    for v in np.arange(vv.min() + 2.9, vv.max() - 2.6, 5.6):
        p = c0 + U * u + N * v
        if inside(p, marge=2.1): pts.append(p)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/models7/bancs_set.glb'))
src = [o for o in bpy.context.selected_objects]; root = [o for o in src if o.parent is None][0]
yaw = math.atan2(-U[1], U[0])                                # (Blender : le long de U)
for k, p in enumerate(pts):
    if k == 0: o = root
    else:
        o = root.copy(); bpy.context.collection.objects.link(o)
        for ch in root.children:
            c = ch.copy(); bpy.context.collection.objects.link(c); c.parent = o
    o.matrix_world = Matrix.Translation(G(p, Y0)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    # le parasol : mât d'acier, toile en pyramide basse, bords tombants
    ce = G(p, Y0)
    face(STEEL, [ce + Vector((-.04, 0, 0)), ce + Vector((.04, 0, 0)), ce + Vector((.04, 0, 2.75)), ce + Vector((-.04, 0, 2.75))], uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    face(STEEL, [ce + Vector((0, -.04, 0)), ce + Vector((0, .04, 0)), ce + Vector((0, .04, 2.75)), ce + Vector((0, -.04, 2.75))], uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    top = ce + Vector((0, 0, 2.95)); r = 1.6
    cs = [ce + (Vector((U[0], -U[1], 0)) * sx + Vector((N[0], -N[1], 0)) * sz) * r + Vector((0, 0, 2.45)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        a, b = cs[i], cs[(i + 1) % 4]
        face(SAIL, [a, b, top], uv=[(0, 0), (1, 0), (.5, 1)], up=Vector((0, 0, 1)))
        face(SAIL, [a, b, b + Vector((0, 0, -.22)), a + Vector((0, 0, -.22))], uv=[(0, 0), (1, 0), (1, .2), (0, .2)])
for name, (b, m) in bms.items():
    me = bpy.data.meshes.new(name); b.to_mesh(me); me.materials.append(m); bpy.context.collection.objects.link(bpy.data.objects.new(name, me))
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(ROOT / 'assets/aindiab_mcdo/terrasse2.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG')
print('written terrasse2.glb', len(pts), 'tables')
