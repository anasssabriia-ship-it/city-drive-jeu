"""Prepares the "Gas station" model for the city's fuel stations: the scenery
(road, ground, backdrop, trees), the lot asphalt (the station's own outline
is drawn instead, see tools/place_stations.py) and the goods in the shop
are removed; the station is centered on its lot, front (pumps, sign pole)
toward glTF +z. Writes one model per brand look, recolored (no logos):
  afriquia: blue canopy band, sign and pumps,
  shell:    yellow canopy band and sign, red pumps,
  station:  white and grey (other brands),
plus <out_dir>/station_parts.json: collision boxes (shop, pillars, sign
pole) and where the names go (canopy band, sign panel), in model meters.
Then tools/prepare_buildings.py makes the levels of detail.

Usage: blender -b --python tools/prepare_gas_station.py -- <gas_station.glb> <out_dir>
"""
import bpy, bmesh, sys, os, json
from mathutils import Vector, Matrix

src, out_dir = sys.argv[sys.argv.index('--') + 1:]
os.makedirs(out_dir, exist_ok=True)
DROP = {'Ground', 'Road', 'Background', 'Background_01', 'Bush', 'Tree', 'Tree_01', 'Material', 'Asphalt',
        'AsphaltDamaged', 'Others', 'Sweets_others', 'Pack_lighters', 'ice_slush_machine', 'Checker', 'Management'}
LOOKS = {
    'afriquia': {'band': (0.0, 0.30, 0.66), 'pole': (0.0, 0.30, 0.66), 'pump': (0.05, 0.35, 0.70)},
    'shell': {'band': (0.99, 0.80, 0.0), 'pole': (0.99, 0.80, 0.0), 'pump': (0.85, 0.10, 0.10)},
    'station': {'band': (0.92, 0.92, 0.90), 'pole': (0.55, 0.57, 0.60), 'pump': (0.75, 0.76, 0.78)},
}
# materials recolored: the canopy and shop band, the sign panel, the shop logo, the pumps
BAND, POLE, LOGO, PUMP = 'Sign', '6twelve_Sign', '6twelve.001', 'Fuel_pump'

parts = None
for look, colors in LOOKS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    scene = bpy.context.scene
    world = {o.name: o.matrix_world.copy() for o in scene.objects}
    for o in list(scene.objects):
        mat = o.material_slots[0].material.name if o.type == 'MESH' and o.material_slots and o.material_slots[0].material else ''
        if o.type != 'MESH' or mat in DROP or mat.startswith('Foods'):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.data = o.data.copy()
        o.data.transform(world[o.name])
    for o in scene.objects:
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    meshes = list(scene.objects)
    # Nothing under the ground (the pumps' buried tanks)
    for o in meshes:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v.co.z for v in f.verts) < -0.3], context='FACES')
        bm.to_mesh(o.data); bm.free()
    meshes = [o for o in meshes if len(o.data.polygons)]
    for o in list(scene.objects):
        if o not in meshes: bpy.data.objects.remove(o, do_unlink=True)
    # Centered on its bounding box, ground at 0 (as tools/prepare_buildings.py
    # would do: the positions below then stay right)
    lo = Vector(map(min, *[v.co for o in meshes for v in o.data.vertices]))
    hi = Vector(map(max, *[v.co for o in meshes for v in o.data.vertices]))
    shift = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    for o in meshes: o.data.transform(shift)

    def bounds(o):
        vs = [v.co for v in o.data.vertices]
        return Vector(map(min, *vs)) if len(vs) > 1 else vs[0], Vector(map(max, *vs)) if len(vs) > 1 else vs[0]

    if parts is None:
        # glTF axes: x = Blender x, y = Blender z, z = -Blender y
        g = lambda lo, hi: [round((lo.x + hi.x) / 2, 2), round((lo.z + hi.z) / 2, 2), round(-(lo.y + hi.y) / 2, 2),
                            round(hi.x - lo.x, 2), round(hi.z - lo.z, 2), round(hi.y - lo.y, 2)]
        colliders = []
        band = pole = None
        for o in meshes:
            lo, hi = bounds(o)
            m = o.material_slots[0].material.name
            size = hi - lo
            if m in ('Plaster', 'Brick', 'BrickSmallPainted', 'Deposit') and size.x * size.y > 6:
                colliders.append(g(lo, hi))                     # shop, restrooms, storage
            elif size.z > 2.5 and size.x < 1.2 and size.y < 1.2 and lo.z < 0.5:
                colliders.append(g(lo, hi))                     # canopy pillars, sign pole legs
            if m == 'MetalPlates': band = g(lo, hi)             # canopy (its top plate)
            if m == POLE: pole = g(lo, hi)
        parts = {'colliders': colliders, 'canopy': band, 'sign': pole}
        print('parts', json.dumps(parts))

    for o in meshes:
        for slot in o.material_slots:
            m = slot.material
            if not m: continue
            key = {BAND: 'band', POLE: 'pole', LOGO: 'band', PUMP: 'pump'}.get(m.name)
            if not key: continue
            m = m.copy(); slot.material = m
            b = m.node_tree.nodes.get('Principled BSDF')
            # the original look (stripes, logo) is in both the color and the glow
            for socket in ('Base Color', 'Emission Color'):
                for link in list(b.inputs[socket].links): m.node_tree.links.remove(link)
            b.inputs['Base Color'].default_value = (*colors[key], 1)
            lit = key != 'pump'   # bands and sign panel are lit a little
            b.inputs['Emission Color'].default_value = (*colors[key], 1)
            b.inputs['Emission Strength'].default_value = 0.25 if lit else 0.0
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, f'{look}.glb'), export_format='GLB', use_selection=True,
                              export_yup=True, export_image_format='JPEG')
    print(look, sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons), 'triangles')

json.dump(parts, open(os.path.join(out_dir, 'station_parts.json'), 'w'), indent=1)
