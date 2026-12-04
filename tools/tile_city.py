"""Processes a whole city model and splits it into square tiles for streaming.

Usage (Blender 3.x or newer, headless):
  blender -b --python tools/tile_city.py -- <source.fbx> <out_dir> <origin_x> <origin_y> <origin_z> <tile_size>

The origin (source meters, Blender Z-up) becomes (0, 0, 0) in the game. The
Casablanca tiles use the same origin as assets/casablanca_mosque.glb so the
mosque and spawn points keep their coordinates:
  blender -b --python tools/tile_city.py -- 2025-M-049.fbx assets/casablanca_tiles -900 3950 34.21592712402344 1000

Writes <out_dir>/tile_<i>_<j>.glb and <out_dir>/tiles.json, whose bounds are
in game coordinates (x, z; y up).

CITY_TILES_ONLY="i_j,i_j,..." (environment) writes only these tiles and
updates their entries of the existing tiles.json (e.g. after a change in
tools/reality/ over a zone).
"""
import bpy, bmesh, sys, os, json, mathutils
import numpy as np

src, out_dir = sys.argv[-6], sys.argv[-5]
ox, oy, oz, size = (float(a) for a in sys.argv[-4:])
os.makedirs(out_dir, exist_ok=True)
ONLY = {t for t in os.environ.get('CITY_TILES_ONLY', '').split(',') if t}

bpy.ops.wm.read_factory_settings(use_empty=True)
# Blender 5's FBX importer still sets lamp.cycles.cast_shadow, gone from
# Cycles, and fails on the model's lights: read them as plain lights (they
# are dropped below anyway)
import io_scene_fbx.import_fbx as fbx_import
_read_light = fbx_import.blen_read_light
def _safe_read_light(*args, **kwargs):
    try:
        return _read_light(*args, **kwargs)
    except AttributeError:
        return bpy.data.lights.new('fbx_light', 'POINT')
fbx_import.blen_read_light = _safe_read_light
bpy.ops.import_scene.fbx(filepath=src)
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH':
        bpy.data.objects.remove(o, do_unlink=True)
shift = mathutils.Matrix.Translation((-ox, -oy, -oz))
for o in bpy.context.scene.objects:
    o.data.transform(shift @ o.matrix_world)
    o.matrix_world = mathutils.Matrix.Identity(4)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from city_processing import process
props = process(offset=(ox, oy))


def mesh_arrays(me):
    nv, nl, npoly = len(me.vertices), len(me.loops), len(me.polygons)
    co = np.empty(nv * 3, np.float64); me.vertices.foreach_get('co', co)
    loop_v = np.empty(nl, np.int64); me.loops.foreach_get('vertex_index', loop_v)
    start = np.empty(npoly, np.int64); me.polygons.foreach_get('loop_start', start)
    total = np.empty(npoly, np.int64); me.polygons.foreach_get('loop_total', total)
    mat = np.empty(npoly, np.int64); me.polygons.foreach_get('material_index', mat)
    return co.reshape(-1, 3), loop_v, start, total, mat


def sub_mesh(name, me, co, loop_v, start, total, mat, polys):
    """New mesh made of the given polygons of `me`."""
    loops = np.concatenate([np.arange(s, s + t) for s, t in zip(start[polys], total[polys])])
    used, remap = np.unique(loop_v[loops], return_inverse=True)
    new = bpy.data.meshes.new(name)
    new.vertices.add(len(used)); new.vertices.foreach_set('co', co[used].ravel())
    new.loops.add(len(loops)); new.loops.foreach_set('vertex_index', remap.astype(np.int32))
    new.polygons.add(len(polys))
    t = total[polys]
    new.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(t)[:-1]]).astype(np.int32))
    new.polygons.foreach_set('loop_total', t.astype(np.int32))
    new.polygons.foreach_set('material_index', mat[polys].astype(np.int32))
    for m in me.materials: new.materials.append(m)
    new.update(calc_edges=True)
    return new


# Split every layer by tile (polygon center)
tiles = {}
for o in list(bpy.context.scene.objects):
    me = o.data
    co, loop_v, start, total, mat = mesh_arrays(me)
    if not len(start): continue
    # Polygon centers (average of their vertices)
    sums = np.add.reduceat(co[loop_v], start, axis=0)
    centers = sums / total[:, None]
    ti = np.floor(centers[:, 0] / size).astype(np.int64)
    tj = np.floor(centers[:, 1] / size).astype(np.int64)
    keys = ti * 100000 + tj
    order = np.argsort(keys, kind='stable')
    uniq, first = np.unique(keys[order], return_index=True)
    bounds = list(first[1:]) + [len(order)]
    for key, a, b in zip(uniq, first, bounds):
        polys = order[a:b]
        i, j = int(ti[polys[0]]), int(tj[polys[0]])
        tiles.setdefault((i, j), []).append((o.name, sub_mesh(f'{o.name}', me, co, loop_v, start, total, mat, polys)))
    print('split', o.name, len(uniq), 'tiles')

# Export tiles
for o in list(bpy.context.scene.objects):
    bpy.data.objects.remove(o, do_unlink=True)
index = []
for (i, j), parts in sorted(tiles.items()):
    if ONLY and f'{i}_{j}' not in ONLY: continue
    objs = []
    for name, me in parts:
        # Flat faces as the original tiles: meshes rebuilt with bmesh come out
        # smooth shaded under Blender 5 (rounded, blotchy building walls)
        if 'custom_normal' in me.attributes: me.attributes.remove(me.attributes['custom_normal'])
        me.shade_flat()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    zs = [v.co.z for _, me in parts for v in me.vertices]
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs: ob.select_set(True)
    file = f'tile_{i}_{j}.glb'
    bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, file), export_format='GLB', export_yup=True,
                              export_apply=True, use_selection=True, export_cameras=False,
                              export_lights=False, export_materials='EXPORT')
    # Blender (x, y) -> game (x, -y)
    tile_props = [p for p in props if i * size <= p[1] < (i + 1) * size and j * size <= -p[3] < (j + 1) * size]
    props_file = f'tile_{i}_{j}.props.json'
    with open(os.path.join(out_dir, props_file), 'w') as f:
        json.dump(tile_props, f)
    index.append({'file': file, 'props': props_file, 'minX': i * size, 'maxX': (i + 1) * size,
                  'minZ': -(j + 1) * size, 'maxZ': -j * size, 'minY': min(zs), 'maxY': max(zs)})
    for ob in objs: bpy.data.objects.remove(ob, do_unlink=True)
    print('tile', file, len(objs), 'layers')

if ONLY:
    # Keep the other tiles' entries
    old = json.load(open(os.path.join(out_dir, 'tiles.json')))['tiles']
    written = {t['file'] for t in index}
    index = [t for t in old if t['file'] not in written] + index
with open(os.path.join(out_dir, 'tiles.json'), 'w') as f:
    json.dump({'tileSize': size, 'tiles': index}, f, indent=1)
print('done', len(index), 'tiles')
