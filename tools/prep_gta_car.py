"""Readies a car converted from GTA San Andreas (Sketchfab) for the traffic
(src/traffic.js): the damaged duplicates (*_dam nodes) removed, the four
wheels named by corner (wheel_fl...: src/carGltf.js steers and spins them),
the body color material renamed carpaint (recolored per car), the car scaled
to its real length. Run in Blender:

    blender -b --python tools/prep_gta_car.py -- <in.glb> <out.glb> <length m>

The front is found from the headlights (objects named *front light*), left
from their side; the car is not turned (src/carGltf.js turns it by its
wheel names).
"""
import sys
import bpy
from mathutils import Vector

src, out, length = sys.argv[sys.argv.index('--') + 1:][:3]
length = float(length)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = list(bpy.context.scene.objects)

dead = {d for o in objs if '_dam' in o.name for d in [o, *o.children_recursive]}
for o in dead:
    bpy.data.objects.remove(o, do_unlink=True)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']


def center(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return sum(bb, Vector()) / 8


def extent(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


# Front and left from the headlights; the long axis is the one they lie along
heads = [o for o in meshes if 'front light' in (o.parent.name if o.parent else o.name)]
lo, hi = extent(meshes)
mid = (lo + hi) / 2
axis = max(range(2), key=lambda i: hi[i] - lo[i])
side = 1 - axis
front = 1 if sum(center(o)[axis] for o in heads) / len(heads) > mid[axis] else -1
lefts = [o for o in heads if 'left' in o.parent.name]
left = 1 if center(lefts[0])[side] > mid[side] else -1

# Wheels: the parents of the wheel meshes, by quadrant
wheels = {o.parent for o in meshes if o.parent and o.parent.name.startswith('wheel')}
for w in wheels:
    c = sum((center(k) for k in w.children), Vector()) / len(w.children)
    fb = 'f' if (c[axis] - mid[axis]) * front > 0 else 'r'
    lr = 'l' if (c[side] - mid[side]) * left > 0 else 'r'
    w.name = f'wheel_{fb}{lr}'
print('WHEELS', sorted(w.name for w in wheels))

for m in bpy.data.materials:
    if m.name == 'primary':
        m.name = 'carpaint'

# Real length: scale the whole scene about the origin
k = length / (hi[axis] - lo[axis])
for o in bpy.context.scene.objects:
    if o.parent is None:
        o.scale = o.scale * k
        o.location = o.location * k
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB')
print('CAR written', out, 'scale', round(k, 3))
