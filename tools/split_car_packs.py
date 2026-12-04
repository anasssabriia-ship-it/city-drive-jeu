"""Splits packs of car models (several cars in one glTF file) into one file
per car, for the traffic (src/traffic.js). Run in Blender:

    blender -b --python tools/split_car_packs.py -- <out dir> <pack.glb> [flip indices]

Every object about a car's length is a car. Objects much longer (wheels or
windows of a whole row of cars in one mesh) are separated into loose parts;
these parts and the small objects go to the car whose footprint holds their
center. Each car is turned so its long axis is z, centered on the origin
with its wheels on the ground, and written as <out dir>/car_<n>.glb (the
game scales it to a car's length). The front is assumed to be toward +z
after turning; give the indices of the cars to turn around after "flip"
(check with the preview image: <out dir>/preview.png).
Nothing else is changed in the models.
"""
import sys, os, math
import bpy
from mathutils import Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
out, src = argv[0], argv[1]
flips = set(int(v) for v in argv[3:]) if len(argv) > 2 and argv[2] == 'flip' else set()
os.makedirs(out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
# Bake transforms
for o in bpy.context.scene.objects: o.select_set(False)
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)

# Blender axes: z up, glTF -z is Blender y. Footprint on Blender x/y.
def box(o):
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    return [min(v.x for v in vs), max(v.x for v in vs), min(v.y for v in vs), max(v.y for v in vs), min(v.z for v in vs), max(v.z for v in vs)]

def length(b):
    return max(b[1] - b[0], b[3] - b[2])

objs = [o for o in meshes if len(o.data.vertices)]
boxes = {o.name: box(o) for o in objs}
ref = sorted(length(b) for b in boxes.values())[len(objs) // 2]
cars = [o for o in objs if 0.6 * ref <= length(boxes[o.name]) <= 1.6 * ref]
rows = [o for o in objs if length(boxes[o.name]) > 1.6 * ref]
parts = [o for o in objs if length(boxes[o.name]) < 0.6 * ref]
for row in rows:
    for o in bpy.context.scene.objects: o.select_set(False)
    row.select_set(True)
    bpy.context.view_layer.objects.active = row
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
    parts += [o for o in bpy.context.selected_objects if len(o.data.vertices)]

members = {c.name: [c] for c in cars}
# A part goes to the car whose footprint holds its center; a bigger part
# (half a body: some cars are cut in two objects) to the car it touches.
# Footprints grow with their parts, until nothing more is taken.
foot = {c.name: list(boxes[c.name][:4]) for c in cars}
left = [(p, box(p)) for p in parts]
m = 0.05 * ref
while True:
    rest = []
    for p, b in left:
        x, y = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
        best = None
        for c in cars:
            B = foot[c.name]
            inside = B[0] - m <= x <= B[1] + m and B[2] - m <= y <= B[3] + m
            touch = length(b) > 0.2 * ref and b[0] < B[1] + m and B[0] - m < b[1] and b[2] < B[3] + m and B[2] - m < b[3]
            if inside or touch:
                area = (B[1] - B[0]) * (B[3] - B[2])
                if best is None or area < best[0]: best = (area, c)
        if best:
            c = best[1]; members[c.name].append(p); B = foot[c.name]
            foot[c.name] = [min(B[0], b[0]), max(B[1], b[1]), min(B[2], b[2]), max(B[3], b[3])]
        else: rest.append((p, b))
    if len(rest) == len(left): break
    left = rest
dropped = len(left)
# Order: rows then columns
cars.sort(key=lambda c: (round(boxes[c.name][2] / (ref * 0.5)), boxes[c.name][0]))
print('cars', len(cars), 'car length', round(ref, 2), 'parts', len(parts), 'dropped', dropped)

kept = []
for i, c in enumerate(cars):
    objs = members[c.name]
    b = foot[c.name]
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = c
    if len(objs) > 1: bpy.ops.object.join()
    car = bpy.context.view_layer.objects.active
    car.name = f'car_{i:02d}'
    car.data.name = f'car_{i:02d}'
    # Center, ground, long axis along Blender -y (glTF +z), flipped if asked
    cx, cy = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
    zmin = min(v.co.z for v in car.data.vertices)
    car.data.transform(Matrix.Translation((-cx, -cy, -zmin)))
    turn = -math.pi / 2 if b[1] - b[0] > b[3] - b[2] else 0.0
    if i in flips: turn += math.pi
    car.data.transform(Matrix.Rotation(turn, 4, 'Z'))
    car.matrix_world = Matrix.Identity(4)
    kept.append(car)
for o in list(bpy.context.scene.objects):
    if o not in kept: bpy.data.objects.remove(o, do_unlink=True)

for car in kept:
    for o in bpy.context.scene.objects: o.select_set(False)
    car.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, car.name + '.glb'), export_format='GLB', use_selection=True)
print('written', len(kept), 'cars in', out)

# Preview: cars side by side, seen from the front (above)
for car in kept: car.location.x = int(car.name[4:]) * ref * 0.8
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
bpy.context.scene.collection.objects.link(cam)
n = len(kept)
span = n * ref * 0.8
cam.data.type = 'ORTHO'
cam.data.ortho_scale = span + ref
cam.location = (span / 2 - ref * 0.4, -ref * 3, ref * 2)
cam.rotation_euler = (math.radians(62), 0, 0)
bpy.context.scene.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.rotation_euler = (math.radians(40), 0, math.radians(30))
bpy.context.scene.collection.objects.link(sun)
world = bpy.data.worlds.new('w'); world.color = (0.6, 0.6, 0.6); bpy.context.scene.world = world
r = bpy.context.scene.render
r.engine = 'BLENDER_EEVEE'
r.resolution_x, r.resolution_y = min(4000, 260 * n), 360
r.filepath = os.path.join(out, 'preview.png')
bpy.ops.render.render(write_still=True)
