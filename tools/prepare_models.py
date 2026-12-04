"""Prepares scanned models (Sketchfab) for the game: removes the scanned
ground, scales to real size, turns the front toward +z (glTF), reduces the
triangle count and the texture size, and for cars cuts the wheels out as
separate objects named WheelFL / WheelFR / WheelRL / WheelRR (the game's car
loader animates objects named like that).

Usage (Blender 3.x or newer, headless):
  blender -b --python tools/prepare_models.py -- car <in.glb> <out.glb> [wheels]
  blender -b --python tools/prepare_models.py -- character <in.glb> <out.glb>

Car settings are in CAR below (one entry per model file name).
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix

kind, src, out = sys.argv[-3:] if sys.argv[-1] != 'wheels' else sys.argv[-4:-1]
cut_wheels = sys.argv[-1] == 'wheels'

# Per car: real length (m), front direction in the source (Blender axes),
# target triangles, and wheels in final meters (x = left/right from the
# center line, z = along the car, + toward the front), radius, tire width.
CAR = {
    'mercedes-benz_w123': {
        'length': 4.72, 'front': '+X', 'triangles': 160000,
        'ground_cut': 0.045,  # fraction of the height: faces below are the scanned ground
        # measured on a gridded side/front view of the prepared car
        'wheels': {'x': 0.74, 'front_z': 1.55, 'rear_z': -1.25, 'radius': 0.29, 'width': 0.27, 'center_x': -0.06},
    },
}
TEXTURE = 2048  # max texture size
LOW_CUT = 0.16  # m


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    # Bake transforms and join everything
    for o in meshes:
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1: bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def vertices(o):
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


def decimate(o, target):
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if tris <= target: return
    m = o.modifiers.new('decimate', 'DECIMATE')
    m.ratio = target / tris
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=m.name)
    print('decimated', tris, '->', sum(len(p.vertices) - 2 for p in o.data.polygons))


def shrink_textures():
    """Resizes big textures. The reduced image is saved to a file and loaded
    again (Blender 3.0's exporter fails on images resized in memory)."""
    import tempfile
    tmp = tempfile.mkdtemp()
    for im in list(bpy.data.images):
        w, h = im.size
        if max(w, h) <= TEXTURE: continue
        k = TEXTURE / max(w, h)
        im.scale(int(w * k), int(h * k))
        path = os.path.join(tmp, im.name + '.jpg')
        im.filepath_raw = path
        im.file_format = 'JPEG'
        im.save()
        small = bpy.data.images.load(path)
        for m in bpy.data.materials:
            if not m.node_tree: continue
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image == im: n.image = small
        print('texture', im.name, (w, h), '->', tuple(small.size))


def export(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True,
                              export_image_format='JPEG', export_yup=True)
    print('exported', out, os.path.getsize(out) // 1024, 'KB')


def prepare_car():
    cfg = CAR[os.path.splitext(os.path.basename(src))[0]]
    o = load()
    P = vertices(o)
    zmin, zmax = P[:, 2].min(), P[:, 2].max()
    # Remove the scanned ground: faces whose vertices are all near the bottom,
    # then everything outside the car's footprint (measured on the body)
    bm = bmesh.new(); bm.from_mesh(o.data)
    cut = zmin + cfg['ground_cut'] * (zmax - zmin)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < cut for v in f.verts)], context='FACES')
    body = np.array([v.co[:] for v in bm.verts if v.co.z > zmin + 0.35 * (zmax - zmin)])
    lo, hi = body.min(0), body.max(0)
    margin = 0.02 * (hi[0] - lo[0])
    outside = [f for f in bm.faces if any(
        not (lo[0] - margin <= v.co.x <= hi[0] + margin and lo[1] - margin <= v.co.y <= hi[1] + margin) for v in f.verts)]
    bmesh.ops.delete(bm, geom=outside, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free()

    # Scale, center, ground at 0, front toward -Y in Blender (= +Z in glTF)
    P = vertices(o)
    lo, hi = P.min(0), P.max(0)
    axis = {'+X': 0, '-X': 0, '+Y': 1, '-Y': 1}[cfg['front']]
    k = cfg['length'] / (hi[axis] - lo[axis])
    center = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    turn = {'+X': -math.pi / 2, '-X': math.pi / 2, '+Y': math.pi, '-Y': 0}[cfg['front']]  # front -> Blender -Y
    o.data.transform(Matrix.Rotation(turn, 4, 'Z') @ Matrix.Scale(k, 4) @ Matrix.Translation(-center))
    # Leftover ground (grass, curb) under the sills: everything below
    # LOW_CUT m except the tires
    w = cfg['wheels']
    def in_wheel(c):
        for side in (1, -1):
            for along in (w['front_z'], w['rear_z']):
                if (math.hypot(c.y + along, c.z - w['radius']) < w['radius'] * 1.05
                        and abs(c.x - (w['center_x'] + side * w['x'])) < w['width'] / 2 + 0.05):
                    return True
        return False
    bm = bmesh.new(); bm.from_mesh(o.data)
    low = [f for f in bm.faces if max(v.co.z for v in f.verts) < LOW_CUT and not in_wheel(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=low, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    P = vertices(o)
    print('car size', np.round(P.max(0) - P.min(0), 2), 'removed low faces', len(low))

    decimate(o, cfg['triangles'])
    shrink_textures()
    o.name = 'body'
    objs = [o]
    if cut_wheels:
        objs += split_wheels(o, cfg['wheels'])
    export(objs)


def split_wheels(o, w):
    """Moves the faces inside each wheel's cylinder to their own object."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    wheels = []
    for name, side, along in (('WheelFL', 1, w['front_z']), ('WheelFR', -1, w['front_z']),
                              ('WheelRL', 1, w['rear_z']), ('WheelRR', -1, w['rear_z'])):
        # Final glTF (x, z) -> Blender (x, -y); left is +x
        cx, cy, cz = w['center_x'] + side * w['x'], -along, w['radius']
        faces = []
        for f in bm.faces:
            c = f.calc_center_median()
            r = math.hypot(c.y - cy, c.z - cz)
            if r < w['radius'] * 1.02 and abs(c.x - cx) < w['width'] / 2:
                faces.append(f)
        sub = bmesh.new()
        uv = sub.loops.layers.uv.new()
        src_uv = bm.loops.layers.uv.active
        for f in faces:
            vs = [sub.verts.new(v.co) for v in f.verts]
            nf = sub.faces.new(vs)
            nf.material_index = f.material_index
            for l, sl in zip(nf.loops, f.loops):
                l[uv].uv = sl[src_uv].uv
        bmesh.ops.remove_doubles(sub, verts=sub.verts, dist=1e-5)
        me = bpy.data.meshes.new(name)
        sub.to_mesh(me); sub.free()
        for m in o.data.materials: me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        wheels.append(ob)
        bmesh.ops.delete(bm, geom=faces, context='FACES')
        print(name, len(me.polygons), 'faces')
    bm.to_mesh(o.data); bm.free()
    return wheels


def prepare_character():
    o = load()
    decimate(o, 30000)
    shrink_textures()
    export([o])


prepare_car() if kind == 'car' else prepare_character()
