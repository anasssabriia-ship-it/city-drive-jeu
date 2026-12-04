"""PlantCatalog's realistic plants (Sketchfab, CC BY 4.0, credited in index.html) as plants of
src/vegetation.js: root nodes lod0 (near) and lod1 (far), each piece collapse-decimated on its own, the
foot at the origin (node 'foot'), images at most 2048 px high, the leaves' cut-outs' transparent pixels
given their opaque pixels' mean colour (no white fringe far away), the leaves without their normal
maps and matte (their sheen against the light read as frost).
  - the date palm of the corniche to the Aksal mall (2026-11-02, its scaly trunk):
    ~/Téléchargements/realistic_hd_date_palm_1678.glb -> assets/plants/date_palm.glb 30000 6000 4000
    Its trunk is 1369 separate scales: decimated far, it melts away; lod1's trunk is a plain tapered
    column (its radius read off the scales by height, a bark colour), lod0 keeps TRUNK triangles of scales.
  - the flowering shrub over its sea-side hedge (2026-11-02, the user's pick, Ixora chinensis):
    LEAF_TINT=assets/textures/road/grass.jpg FLOWER=#e8476a FLOWER_SCALE=3.2 ... ~/Téléchargements/realistic_hd_chinese_jungle_geranium_710.glb -> assets/plants/ixora.glb 7000 1800
    (its buds, green in the file, coloured as the sheet's pink-red flowers)
Then tools/add_plant_lod2.py for lod2.

    blender -b --python tools/prepare_plantcatalog.py -- <src.glb> <out.glb> <lod0 tris> <lod1 tris> [trunk tris]
"""
import bpy, sys, os
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[:2]
T0, T1 = int(args[2]), int(args[3])
TRUNK = int(args[4]) if len(args) > 4 else 0
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
parts = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in parts:
    mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = Matrix.Identity(4)
for x in [x for x in bpy.context.scene.objects if x.type != 'MESH']: bpy.data.objects.remove(x)
for img in bpy.data.images:
    if max(img.size) > 2048:
        f = 2048 / max(img.size); img.scale(max(1, int(img.size[0] * f)), max(1, int(img.size[1] * f)))
# the leaves' cut-outs: their transparent pixels white in the files, which the far mipmaps blend into
# the leaflets' edges (a white fringe): those pixels given the mean colour of the opaque ones
import numpy as np
for img in bpy.data.images:
    if img.channels < 4 or img.size[0] == 0: continue
    w, h = img.size
    a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
    op = a[..., 3] > 0.5
    if op.all() or not op.any(): continue
    mean = a[op][:, :3].mean(0)
    a[~op, :3] = mean
    # LEAF_TINT=<image>: the leaves' colours scaled, channel by channel, to that image's mean (2026-11-02,
    # the user: the Ixora's leaves the green of the corniche's lawn, assets/textures/road/grass.jpg)
    if os.environ.get('LEAF_TINT') and img.size[0] < img.size[1] * 4:
        _g = bpy.data.images.load(os.path.abspath(os.environ['LEAF_TINT']))
        G = np.array(_g.pixels[:], np.float32).reshape(-1, 4)[:, :3].mean(0); bpy.data.images.remove(_g)
        a[..., :3] = np.clip(a[..., :3] * (G / np.maximum(1e-3, mean)), 0, 1)
    img.pixels[:] = a.ravel(); img.update()
for m in bpy.data.materials:
    if m.blend_method in ('BLEND', 'HASHED') or 'lft' in m.name or 'leaf' in m.name:
        m.blend_method = 'CLIP'; m.alpha_threshold = 0.4
        if hasattr(m, 'surface_render_method'): m.surface_render_method = 'DITHERED'
        nt = m.node_tree
        for n in [n for n in nt.nodes if n.type == 'NORMAL_MAP']:
            for l in list(n.outputs['Normal'].links): nt.links.remove(l)
        b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if b: b.inputs['Roughness'].default_value = 0.95; b.inputs['Specular IOR Level'].default_value = 0.2
# FLOWER=#rrggbb: the buds (Ixora's flower heads, green in the file) in bloom, that colour
if os.environ.get('FLOWER'):
    h = os.environ['FLOWER']; c = tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))
    for m in bpy.data.materials:
        if 'bud' not in m.name.lower(): continue
        nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
        b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = 0.7
    # (and each bud grown into a flower head: its loose piece scaled FLOWER_SCALE times round its middle)
    import bmesh
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and 'bud' in o.name.lower()]:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
        seen, n_ = set(), 0
        for v0 in bm.verts:
            if v0 in seen: continue
            isl, st = [], [v0]; seen.add(v0)
            while st:
                v = st.pop(); isl.append(v)
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w not in seen: seen.add(w); st.append(w)
            c_ = sum((v.co for v in isl), Vector()) / len(isl)
            for v in isl: v.co = c_ + (v.co - c_) * float(os.environ.get('FLOWER_SCALE', 3.0))
            n_ += 1
        bm.to_mesh(o.data); bm.free()
        print('FLOWER heads', o.name, n_)
# the trunk's foot: the lowest ring of the trunk, its centre
trunk = next((o for o in parts if 'trunk' in o.name), None) if TRUNK else None
base = [trunk] if trunk else parts
zmin = min(v.co.z for o in base for v in o.data.vertices)
low = [v.co for o in base for v in o.data.vertices if v.co.z < zmin + 0.05]
ax = Vector((sum(c.x for c in low) / len(low), sum(c.y for c in low) / len(low), zmin))
for o in parts: o.data.transform(Matrix.Translation(-ax))
total = sum(len(o.data.polygons) for o in parts)
# share of each piece: the trunk keeps less (its texture carries the scales), the leaves more
rest = [o for o in parts if o is not trunk]
wsum = sum(len(o.data.polygons) for o in rest)


def decimated(o, tris, name):
    d = o.copy(); d.data = o.data.copy(); d.name = name; bpy.context.scene.collection.objects.link(d)
    bpy.context.view_layer.objects.active = d
    for m in d.modifiers: d.modifiers.remove(m)
    w = d.modifiers.new('w', 'WELD'); w.merge_threshold = 1e-5
    bpy.ops.object.modifier_apply(modifier=w.name)
    dm = d.modifiers.new('d', 'DECIMATE'); dm.ratio = min(1.0, tris / max(1, len(d.data.polygons)))
    bpy.ops.object.modifier_apply(modifier=dm.name)
    return d


import math, bmesh


def column(name):
    """The trunk as a tapered 10-sided column: radius by height (the scales' 85th percentile), their mean colour."""
    vs = [v.co for v in trunk.data.vertices]
    top = max(c.z for c in vs)
    rings = []
    for k in range(13):
        z0, z1 = top * k / 13, top * (k + 1) / 13
        r = sorted(math.hypot(c.x, c.y) for c in vs if z0 <= c.z < z1)
        rings.append(((z0 + z1) / 2, r[int(len(r) * 0.85)] if r else 0.2))
    rings = [(0.0, rings[0][1])] + rings + [(top, rings[-1][1] * 0.9)]
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); n = 10
    ring_v = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for z, r in rings]
    for a, b in zip(ring_v, ring_v[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new('date_palm_tronc_loin'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.21, 0.175, 0.135, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


made = []
for level, tris in (('lod0', T0), ('lod1', T1)):
    root = bpy.data.objects.new(level, None); bpy.context.scene.collection.objects.link(root); made.append(root)
    for o in parts:
        if o is trunk:
            d = column(f'{level}_tronc') if level != 'lod0' else decimated(o, TRUNK, f'{level}_{o.data.materials[0].name}')
            d.parent = root; made.append(d); continue
        share = (tris - (TRUNK if level == 'lod0' and trunk else 0)) * len(o.data.polygons) / wsum
        d = decimated(o, share, f'{level}_{o.data.materials[0].name}')
        d.parent = root; made.append(d)
foot = bpy.data.objects.new('foot', None); bpy.context.scene.collection.objects.link(foot); made.append(foot)
for o in parts: bpy.data.objects.remove(o)
for x in bpy.context.scene.objects: x.select_set(x in made)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('PALM written', out, total, '->', {r.name: sum(len(c.data.polygons) for c in r.children) for r in made if r.name in ('lod0', 'lod1')},
      'height %.1f m' % max(v.co.z for o in made if o.type == 'MESH' for v in o.data.vertices), os.path.getsize(out) // 1000, 'kB', flush=True)
