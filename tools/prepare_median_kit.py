"""Cuts the plants and street furniture out of the generated roadside
landscape model (Hi3D: lawn, agaves, palms, a billboard, lamp posts, all one
fused mesh with one texture atlas) for the median of boulevard Sidi Mohammed
Ben Abdellah (src/median.js). Each piece keeps its mesh, UVs and material
as they are in the model; it is only cut out (the lawn under it removed),
moved to its own origin (base center on the ground) and scaled uniformly to
its real size. Two lighter levels of detail are added for the distance.

Also renders the model's lawn from above, with its own texture and no
lighting, as the median's lawn texture (<out_dir>/median_lawn.jpg).

    blender -b --python tools/prepare_median_kit.py -- <Hi3D model>.glb assets/median

Writes <out_dir>/median_kit.glb: one node per piece and level,
"<kind>_lod0" (as in the model), "<kind>_lod1", "<kind>_lod2" (decimated).
"""
import sys, os, math
import numpy as np

if '--clean' in sys.argv:
    import io
    from PIL import Image
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from glb_edit import Glb
    Image.MAX_IMAGE_PIXELS = None
    path = sys.argv[sys.argv.index('--clean') + 1]
    g = Glb(path)
    mat = g.json['materials'][0]
    img = g.json['images'][g.json['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
    tex = Image.open(io.BytesIO(g.view_bytes(img['bufferView'])))
    tex.draft('RGB', (1024, 1024))
    tex = np.asarray(tex.convert('RGB').resize((1024, 1024)), np.float32) / 255
    masks, removed = {}, 0
    for mi, pi, tris in g.triangles():
        prim = g.json['meshes'][mi]['primitives'][pi]
        uv = g.accessor(prim['attributes']['TEXCOORD_0'])[g.indices(prim).reshape(-1, 3)].mean(1)
        px = tex[(np.clip(uv[:, 1], 0, 0.999) * 1024).astype(int), (np.clip(uv[:, 0], 0, 0.999) * 1024).astype(int)]
        hi, lo = px.max(1), px.min(1)
        whitish = (hi > 0.45) & ((hi - lo) < 0.12 * hi + 0.03)   # light grey to white (agaves are blue-grey)
        low = tris[:, :, 1].max(1) < 0.4
        below = tris[:, :, 1].max(1) < 0.03          # at or under the lawn's level: path, curbs
        keep = ~((whitish & low) | below)
        name = g.json['meshes'][mi].get('name', '')
        if 'billboard' in name or 'lamp' in name: keep[:] = True   # their own white parts stay
        masks[(mi, pi)] = keep
        removed += int((~keep).sum())
    g.keep_triangles(masks)
    g.save(path)
    print('curb bits removed:', removed)
    sys.exit(0)

import bpy, bmesh
from mathutils import Vector, Matrix

src, out_dir = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(out_dir, exist_ok=True)

# Pieces in the model (Blender frame, model units): center x, y, cut radius,
# real height in meters (uniform scale from the piece's own height)
PIECES = {
    'agave_1': (-0.010, 0.440, 0.072, 1.1),
    'agave_2': (-0.135, 0.330, 0.068, 1.1),
    'agave_3': (-0.020, -0.165, 0.070, 1.1),
    'agave_4': (-0.100, -0.215, 0.072, 1.1),
    'palm_tall': (-0.120, -0.045, 0.085, 10.0),
    'palm_a': (-0.228, 0.435, 0.050, 7.5),
    'palm_b': (-0.213, 0.245, 0.050, 7.5),
    'lamp': (0.092, 0.210, 0.014, 9.0),
}
# The billboard: a box (x0, x1, y0, y1)
BILLBOARD = ((-0.272, -0.083, 0.100, 0.145), 5.0)
LOD_RATIOS = (0.12, 0.025)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
model = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
model.data.transform(model.matrix_world)
model.parent = None
model.matrix_world = Matrix.Identity(4)
for o in list(bpy.context.scene.objects):
    if o is not model: bpy.data.objects.remove(o)
me = model.data
mat = me.materials[0]

# Lawn height around a point: up-facing faces in a ring around it
cent = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get('center', cent); cent = cent.reshape(-1, 3)
norm = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get('normal', norm); norm = norm.reshape(-1, 3)
UPF = norm[:, 2] > 0.7
# Connected pieces (vertices welded by position): the lawn and its plants
# are one piece; lamp posts and signs are small pieces of their own
co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
_, weld = np.unique(np.round(co.reshape(-1, 3), 5), axis=0, return_inverse=True)
weld = weld.ravel()
pv = np.zeros(len(me.polygons) * 3, np.int64); me.polygons.foreach_get('vertices', pv); pv = weld[pv.reshape(-1, 3)]
nv = weld.max() + 1
parent = np.arange(nv)


def root(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


for a_, b_, c_ in pv.tolist():
    ra, rb, rc = root(a_), root(b_), root(c_)
    parent[rb] = ra
    parent[rc] = ra
label = np.array([root(i) for i in range(nv)])
FACE_PIECE = label[pv[:, 0]]
MAIN = np.bincount(FACE_PIECE).argmax()
print('pieces', len(np.unique(FACE_PIECE)))


def lawn_at(x, y, r):
    d = np.hypot(cent[:, 0] - x, cent[:, 1] - y)
    m = UPF & (d > r) & (d < r + 0.03) & (cent[:, 2] < -0.15)
    return float(np.median(cent[m, 2])) if m.any() else -0.2


def cut(name, inside, base, piece=None):
    """Copy of the model's faces whose center is inside (x, y, z arrays ->
    bool) and on the given connected piece (default: the lawn's), less the
    lawn: up-facing faces near the base height."""
    keep = inside(cent[:, 0], cent[:, 1], cent[:, 2]) & (FACE_PIECE == (MAIN if piece is None else piece))
    keep &= ~(UPF & (cent[:, 2] < base + 0.012))
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    dead = [f for f in bm.faces if not keep[f.index]]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    data = bpy.data.meshes.new(name)
    bm.to_mesh(data)
    bm.free()
    data.materials.append(mat)
    return data


coll = bpy.context.scene.collection
pieces = []
for kind, (x, y, r, height) in PIECES.items():
    if kind == 'lamp':   # its own piece, standing where it stands
        d = np.hypot(cent[:, 0] - x, cent[:, 1] - y)
        lp = FACE_PIECE[np.argmin(np.where(FACE_PIECE != MAIN, d, 9))]
        base = float(cent[FACE_PIECE == lp, 2].min())
        data = cut(kind, lambda X, Y, Z: np.ones(len(X), bool), -9.0, lp)
    else:
        base = lawn_at(x, y, r)
        data = cut(kind, lambda X, Y, Z: np.hypot(X - x, Y - y) < r, base)
    pieces.append((kind, data, (x, y, base), height))
(bx0, bx1, by0, by1), bh = BILLBOARD
base = lawn_at((bx0 + bx1) / 2, (by0 + by1) / 2, 0.1)
pieces.append(('billboard', cut('billboard', lambda X, Y, Z: (X > bx0) & (X < bx1) & (Y > by0) & (Y < by1), base),
                ((bx0 + bx1) / 2, (by0 + by1) / 2, base), bh))

for kind, data, (x, y, base), height in pieces:
    v = np.zeros(len(data.vertices) * 3); data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    top = v[:, 2].max()
    s = height / (top - base)
    data.transform(Matrix.Diagonal((s, s, s, 1)) @ Matrix.Translation((-x, -y, -base)))
    tris = sum(len(p.vertices) - 2 for p in data.polygons)
    for lod, ratio in enumerate((1.0,) + LOD_RATIOS):
        d = data if lod == 0 else data.copy()
        o = bpy.data.objects.new(f'{kind}_lod{lod}', d)
        coll.objects.link(o)
        if ratio < 1:
            m = o.modifiers.new('decimate', 'DECIMATE')
            m.ratio = ratio
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=m.name)
        print(kind, 'lod', lod, sum(len(p.vertices) - 2 for p in o.data.polygons), 'triangles, scale', round(s, 2))

# Lawn texture: the model's lawn from above, base color only (emission), with
# the plants hidden; the cleanest rectangle is cropped by the caller
lawn = bpy.data.objects.new('lawn_bake', cut('lawn_bake', lambda X, Y, Z: (Z < -0.17) & (X < 0.18), -9.0))
coll.objects.link(lawn)
emat = mat.copy()
nt = emat.node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
src_link = bsdf.inputs['Base Color'].links[0].from_socket
em = nt.nodes.new('ShaderNodeEmission')
nt.links.new(src_link, em.inputs['Color'])
outn = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
nt.links.new(em.outputs['Emission'], outn.inputs['Surface'])
lawn.data.materials.clear(); lawn.data.materials.append(emat)
for o in coll.objects: o.hide_render = o is not lawn
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 2160, 4000
w = bpy.data.worlds.new('w'); sc.world = w
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.0
cam.location = (-0.045, 0.0, 1.0); cam.rotation_euler = (0, 0, 0)
sc.render.filepath = os.path.join(out_dir, 'lawn_bake.png')
bpy.ops.render.render(write_still=True)
bpy.data.objects.remove(lawn); bpy.data.objects.remove(cam)
bpy.data.objects.remove(model)

for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, 'median_kit.glb'), export_format='GLB', use_selection=True,
                          export_apply=True, export_yup=True, export_image_format='AUTO')
print('written', os.path.join(out_dir, 'median_kit.glb'))

# --- Second step (python3, outside Blender): the bits of curb and path cut
# along with the plants (light grey to white texture, less than 40 cm high, or under
# the lawn's level) go away.
#     python3 tools/prepare_median_kit.py --clean assets/median/median_kit.glb
