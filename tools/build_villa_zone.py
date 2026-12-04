"""A villa quarter: the plots of tools/plan_villa_zone.py filled with villas
of the kit (tools/build_villas.py), variants drawn at random from the
pictures' seven (house colors and volumes, walls, hedges, gates, trees),
scaled to each plot. The villas are merged by 500 m cell and material
(a few draw calls a cell), as landmarks.

    blender -b --python tools/build_villa_zone.py -- assets/villas/anfa/plan.json assets/villas/anfa [variants]

Writes <dir>/cell_<i>_<j>.glb (origin on the ground at the cell's middle),
<dir>/zone.json (the cells as landmarks, the plots the map's buildings give
way to) and <dir>/villas.props.json (their palms and trees).
"""
import sys, os, json, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Matrix, Vector
import build_villas as BV

args = sys.argv[sys.argv.index('--') + 1:]
plan_path, out = args[:2]
N_VAR = int(args[2]) if len(args) > 2 else 30
CELL = 500.0
BASE_W, BASE_D = 26.0, 28.0
os.makedirs(out, exist_ok=True)

WHITES = [(0.95, 0.95, 0.94), (0.94, 0.94, 0.92), (0.96, 0.95, 0.93), (0.93, 0.91, 0.86), (0.92, 0.89, 0.82)]
GREYS = [(0.30, 0.31, 0.32), (0.45, 0.46, 0.47), (0.62, 0.62, 0.61)]
WALLS = [(0.93, 0.93, 0.91), (0.93, 0.93, 0.91), (0.78, 0.74, 0.66), (0.88, 0.86, 0.80)]
HEDGES = ['hedge', 'hedge', 'hedge2', 'bougain', 'oleander']
GATES = ['slats', 'grey', 'black', 'wood', 'pattern']


def random_villa(i, W):
    r = random.Random(1000 + i)
    D = BASE_D
    grey = r.random() < 0.15
    house = r.choice(GREYS[:1]) if grey else r.choice(WHITES)
    v = dict(W=W, D=D, seed=50 + i, house_color=house, wall_color=r.choice(WALLS))
    if r.random() < 0.3: v['accent'] = r.choice(GREYS)
    if r.random() < 0.18 and not grey: v['weathered'] = r.uniform(0.3, 0.7)
    v['wall'] = 'railing' if r.random() < 0.15 else 'render'
    v['wall_h'] = r.choice([1.8, 2.0, 2.2, 2.4, 2.6])
    v['wall_band'] = v['wall_color'][2] < 0.8
    # the openings: the door near the middle, the car gate toward one end
    v['door'] = round(r.uniform(0.35, 0.6) * W, 1)
    v['gate'] = round(r.choice([r.uniform(2.5, 5.0), r.uniform(W - 5.0, W - 2.5)]), 1)
    if abs(v['gate'] - v['door']) < 4.5: v['gate'] = round(W - 3.5 if v['door'] < W / 2 else 3.5, 1)
    v['gate_kind'] = r.choice(GATES); v['door_kind'] = r.choice(['grey', 'black', 'wood', 'slats'])
    v['gate_w'] = r.choice([3.2, 3.4, 3.6, 3.8])
    v['portal_columns'] = r.random() < 0.15
    # the house: a main block, maybe a second one and an upper floor
    x0 = r.uniform(2.0, min(6.0, W * 0.2)); w = min(r.uniform(11, 16), W - x0 - 2.0); floors = r.choice([1, 2, 2, 2, 2, 3])
    yb = r.uniform(3.0, 5.0)
    vols = [(round(x0, 1), round(yb, 1), round(w, 1), round(r.uniform(9, 12), 1), floors)]
    if r.random() < 0.7:
        x1 = x0 + w
        w2 = min(W - 2 - x1, r.uniform(5, 9))
        if w2 > 3: vols.append((round(x1, 1), round(yb + r.uniform(-1.5, 2.5), 1), round(w2, 1), round(r.uniform(7, 10), 1),
                                max(1, floors + r.choice([-1, 0, 0]))), )
    if floors >= 2 and r.random() < 0.4:
        vols.append((round(x0 + r.uniform(1, 4), 1), round(yb + 2, 1), round(r.uniform(4, 7), 1), round(r.uniform(4, 6), 1), floors + 1, 'accent' if 'accent' in v else 'house'))
    if grey and r.random() < 0.5: vols[0] = vols[0] + ('house',)
    v['volumes'] = vols
    v['windows'] = r.choice([['shutter', 'glass'], ['glass', 'shutter', 'bars'], ['black', 'glass'], ['shutter', 'shutter', 'glass'], ['black']])
    v['bay'] = r.choice([2.6, 3.0, 3.4, 4.0]); v['win_w'] = r.choice([1.0, 1.4, 1.4, 2.0])
    v['frames'] = grey or r.random() < 0.1
    v['cornice'] = r.random() < 0.3
    if r.random() < 0.3 and floors >= 2:
        v['pergolas'] = [(round(x0, 1), round(yb, 1), round(r.uniform(4, 7), 1), 4, floors * 3.4 + 0.75)]
    if r.random() < 0.4 and floors >= 2:
        v['balconies'] = [(round(x0 + w * 0.55, 1), round(yb, 1), round(r.uniform(3, 5), 1), 3.4)]
    if r.random() < 0.15:
        v['chimneys'] = [(round(x0 + w * 0.7, 1), round(yb + 5, 1), floors * 3.4 + 2.2)]
    # the garden
    key = r.choice(HEDGES)
    if v['wall'] == 'railing':
        v['hedge'] = None
    else:
        v['hedge'] = (key, r.uniform(0.8, 1.6), 'top') if r.random() < 0.5 else (key, r.uniform(2.3, 3.0), 'front')
    shrubs = []
    for _ in range(r.randint(1, 5)):
        sx = r.uniform(2, W - 2); front = r.random() < 0.6
        shrubs.append((r.choice(['hedge', 'hedge2', 'hedge2', 'bougain', 'oleander']), round(sx, 1),
                       round(r.uniform(0.9, 1.4) if front else r.uniform(4, 8), 1), round(r.uniform(0.8, 2.2), 1),
                       round(r.uniform(0.7, 1.5), 1), round(r.uniform(0.8, 3.0), 1)))
    v['shrubs'] = shrubs
    trees = []
    for _ in range(r.randint(1, 5)):
        q = r.random()
        kind = 'palm_free' if q < 0.4 else 'palm_small_free' if q < 0.65 else 'palm_tall_free' if q < 0.8 else 'ficus_free'
        trees.append((kind, round(r.uniform(1.5, max(2.0, W - 1.5)), 1), round(r.choice([r.uniform(0.8, 1.5), r.uniform(3, 7), r.uniform(15, 25)]), 1)))
    v['trees'] = trees
    return v


# --- Variants ------------------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
WIDTHS = [16.0, 22.0, 28.0, 34.0]
variants = []
for i in range(N_VAR):
    v = random_villa(i, WIDTHS[i % len(WIDTHS)])
    if not v.get('hedge'): v.pop('hedge', None)
    k = BV.make(f'zone_{i}', v)
    parts = k.finish()
    meshes = []
    for mat, bm in parts:
        me = bpy.data.meshes.new(f'var{i}_{mat.name}')
        bm.to_mesh(me)
        meshes.append((mat, me))
    variants.append((meshes, k.props, v['W']))
print('ZONE variants', len(variants), 'materials', len(BV.SHARED), flush=True)

# --- Plots ---------------------------------------------------------------------------------------------
plan = json.load(open(plan_path))
cells = {}
props = []
replace = []
rng = random.Random(7)
for p in plan['plots']:
    ox, oz = p['origin']; tx, tz = p['t']; nx, nz = p['n']; W, D = p['W'], p['D']
    near = min(WIDTHS, key=lambda w: abs(w - W))
    choice = [i for i, v in enumerate(variants) if v[2] == near]
    vi = rng.choice(choice)
    meshes, vprops, VW = variants[vi]
    sx, sy = W / VW, D / BASE_D
    # model (Blender: x along the street, y into the plot, z up) -> world (Blender: x, y = -game z, z up)
    M = Matrix(((tx * sx, nx * sy, 0, ox), (-tz * sx, -nz * sy, 0, -oz), (0, 0, 1, 0), (0, 0, 0, 1)))
    mx, mz = ox + tx * W / 2 + nx * D / 2, oz + tz * W / 2 + nz * D / 2
    key = (math.floor(mx / CELL), math.floor(mz / CELL))
    cell = cells.setdefault(key, {})
    cxw, czw = (key[0] + 0.5) * CELL, (key[1] + 0.5) * CELL
    T = Matrix.Translation((-cxw, czw, 0)) @ M
    for mat, me in meshes:
        bm = cell.setdefault(mat.name, (mat, bmesh.new()))[1]
        tmp = bmesh.new(); tmp.from_mesh(me)
        bmesh.ops.transform(tmp, matrix=T, verts=tmp.verts)
        m2 = bpy.data.meshes.new('t'); tmp.to_mesh(m2); tmp.free()
        bm.from_mesh(m2); bpy.data.meshes.remove(m2)
    for kind, x, y, z, yaw in vprops:
        by = -z
        gx = ox + tx * x * sx + nx * by * sy
        gz = oz + tz * x * sx + nz * by * sy
        props.append([kind, round(gx, 2), 0.0, round(gz, 2), round(yaw, 2)])
    replace.append(p['rect'])

# --- Export the cells ----------------------------------------------------------------------------------------
coll = bpy.context.scene.collection
landmarks = []
total = 0
for (i, j), mats in cells.items():
    for o in list(coll.objects): bpy.data.objects.remove(o)
    for name, (mat, bm) in mats.items():
        bm.normal_update()
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        me.materials.append(mat)
        coll.objects.link(bpy.data.objects.new(name, me))
    for o in coll.objects: o.select_set(True)
    path = os.path.join(out, f'cell_{i}_{j}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='AUTO')
    faces = sum(len(o.data.polygons) for o in coll.objects)
    total += faces
    landmarks.append({'url': path.replace(os.path.abspath('.') + '/', '') if path.startswith('/') else path,
                      'world': [(i + 0.5) * CELL, 0.0, (j + 0.5) * CELL]})
    print('ZONE cell', i, j, 'materials', len(mats), 'faces', faces, flush=True)
json.dump(props, open(os.path.join(out, 'villas.props.json'), 'w'))
json.dump({'_doc': 'tools/build_villa_zone.py: villa cells (landmarks) and the plots they replace',
           'cells': landmarks, 'replace': replace, 'props': os.path.join(out, 'villas.props.json')}, open(os.path.join(out, 'zone.json'), 'w'))
print('ZONE written', len(plan['plots']), 'villas', len(cells), 'cells', total, 'faces', len(props), 'trees', flush=True)
