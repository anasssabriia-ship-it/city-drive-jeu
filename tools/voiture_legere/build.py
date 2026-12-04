"""Voiture légère, version générique (2026-11-10) : la méthode mise au point sur la S600 (tools/s600_lite), valable
pour toutes les voitures. Lancé par voiture_legere.py (qui ajuste le budget pour tenir sous 1 Mo) :

    blender -b --python tools/voiture_legere/build.py -- <réglages.json> <sortie.glb>   (VL_BUDGET = triangles)

L'algorithme est décrit dans tools/voiture_legere/README.md. Le fichier de réglages ne donne que le modèle source
et, si besoin, des corrections (classe d'un matériau, couleur d'un cache de feu, sens de l'avant...).
"""
import bpy, bmesh, json, math, os, re, struct, sys
import numpy as np
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--') + 1:]
CFG_PATH, OUT = ARGS[0], ARGS[1]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CFG = json.load(open(CFG_PATH))
SRC = os.path.join(ROOT, CFG['src'])
BUDGET = int(os.environ.get('VL_BUDGET', CFG.get('budget', 40000)))
ATLAS = int(CFG.get('atlas', 1024))
# share of the stored triangles (S600: 22 000 paint, 8 000 details, 5 000 chrome, 4 500 for the one shared wheel)
SHARE = {'paint': 0.55, 'rest': 0.20, 'chrome': 0.13, 'wheel': 0.12}
if CFG.get('lods'):  # LOD0 at ~22 000 drawn: the four wheels get a fifth (1 100 each), they are seen up close
    SHARE.update({'paint': 0.50, 'wheel': 0.20})
SHARE.update(CFG.get('share', {}))
CLASSES = CFG.get('classes', {})        # material -> paint | glass | cover | wheel | rest | drop
COVER_RGB = CFG.get('cover_colors', {})  # material -> sRGB, for the light covers
DARKEN = CFG.get('darken', {})           # material -> factor on its baked color
NAME = CFG.get('name', os.path.splitext(os.path.basename(OUT))[0])


def log(*a):
    print('[vl]', *a, flush=True)


# ---------------------------------------------------------------- glTF materials, read from the file itself
raw = open(SRC, 'rb').read()
GJ = json.loads(raw[20:20 + struct.unpack_from('<I', raw, 12)[0]])
GMAT = {}
for m in GJ.get('materials', []):
    pb = m.get('pbrMetallicRoughness', {})
    f = pb.get('baseColorFactor', [1, 1, 1, 1])
    GMAT[m.get('name', '')] = {
        'rgb': f[:3], 'alpha': f[3], 'mode': m.get('alphaMode', 'OPAQUE'), 'tex': 'baseColorTexture' in pb,
        'metal': pb.get('metallicFactor', 1.0), 'rough': pb.get('roughnessFactor', 1.0),
        'mrtex': 'metallicRoughnessTexture' in pb, 'ext': m.get('extensions', {})}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene


def select(objs, active=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def bounds(objs):
    pts = np.array([tuple(o.matrix_world @ v.co) for o in objs for v in o.data.vertices])
    return pts.min(0), pts.max(0)


def center(objs):
    lo, hi = bounds(objs)
    return Vector(((lo + hi) / 2).tolist())


def join(objs, name):
    select(objs)
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    return o


def copy(o):
    c = o.copy()
    c.data = o.data.copy()
    scene.collection.objects.link(c)
    return c


# ---------------------------------------------------------------- 1. flatten: world transforms applied, one material per object
meshes = [o for o in scene.objects if o.type == 'MESH']
# light halos and "lit" copies of the lights: the game draws the first as light only (src/carGltf.js GLOW_RE) and
# hides the second; merged into the body they showed as big black / red planes -> dropped (names of the node and
# its parents, and material names, read before the parents go away)
def _path(o):
    n, p = [], o
    while p:
        n.append(p.name)
        p = p.parent
    return ' '.join(n)
_mats = lambda o: ' '.join(s.material.name for s in o.material_slots if s.material)
for o in list(meshes):
    if re.search(r'glow|flare', _path(o), re.I) or (re.search(r'lit(?!off)', _mats(o), re.I) and not re.search(r'split', _mats(o), re.I)):
        log('light halo dropped', o.name, _mats(o))
        meshes.remove(o)
        bpy.data.objects.remove(o)
for o in meshes:  # skinned parts (some game rips): the pose is applied first
    for mod in list(o.modifiers):
        if mod.type == 'ARMATURE':
            select([o])
            bpy.ops.object.modifier_apply(modifier=mod.name)
select(meshes)
bpy.ops.object.make_single_user(object=True, obdata=True)
for o in meshes:
    mw = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = mw
select(meshes)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in [o for o in scene.objects if o.type != 'MESH']:
    bpy.data.objects.remove(o)
for o in list(meshes):
    if len(o.material_slots) > 1:
        select([o])
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.separate(type='MATERIAL')
        bpy.ops.object.mode_set(mode='OBJECT')
meshes = [o for o in scene.objects if o.type == 'MESH' and len(o.data.polygons)]


def mat_name(o):
    m = o.material_slots[0].material if o.material_slots else None
    if not m:
        return ''
    n = m.name
    return n if n in GMAT else re.sub(r'\.\d{3}$', '', n)


def area(objs):
    return sum(p.area * (o.matrix_world.to_scale()[0] ** 2) for o in objs for p in o.data.polygons)


def tex_stats(mat):
    """Average (linear) and spread of the base color texture of a Blender material, None without texture."""
    b = next((x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None) if mat and mat.node_tree else None
    if not b:
        return None
    stack, img = [l.from_node for l in b.inputs['Base Color'].links], None
    while stack and not img:
        n = stack.pop()
        if n.type == 'TEX_IMAGE':
            img = n.image
        stack += [l.from_node for i in n.inputs for l in i.links]
    if not img or not img.size[0]:
        return None
    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)[::7, :3]
    return px.mean(0), float(px.std(0).mean()), img


# ---------------------------------------------------------------- 2. classes of the materials
CORNER_RE = re.compile(r'(?:wheel)[\s_-]*([fbr])[\s_-]*([lr])(?![a-z])', re.I)
LIGHT_RE = re.compile(r'light|lamp|head|tail|feu|phare|indic|signal|blink|brake|reverse|stop', re.I)


def transparent(info):
    return info['mode'] == 'BLEND' or info['alpha'] < 0.98 or 'KHR_materials_transmission' in info['ext']


by_mat = {}
for o in meshes:
    by_mat.setdefault(mat_name(o), []).append(o)
named_corner = {o: CORNER_RE.search(o.name) for o in meshes}


def guess_paint():
    if 'paint' in CFG:
        return set([CFG['paint']] if isinstance(CFG['paint'], str) else CFG['paint'])
    opaque = [n for n in by_mat if n in GMAT and not transparent(GMAT[n]) and CLASSES.get(n) in (None, 'paint')
              and not any(named_corner[o] for o in by_mat[n])]
    coat = [n for n in opaque if 'KHR_materials_clearcoat' in GMAT[n]['ext']]
    named = [n for n in opaque if re.search(r'paint|body|carpaint|skin|carros|peinture', n, re.I)]
    pool = coat or named or opaque
    return {max(pool, key=lambda n: area(by_mat[n]))}


PAINT = {n for n, c in CLASSES.items() if c == 'paint'} or guess_paint()


def classify(n):
    if n in CLASSES:
        return CLASSES[n]
    if n in PAINT:
        return 'paint'
    info = GMAT.get(n)
    if not info:
        return 'rest'
    if info['mode'] == 'MASK' and info['alpha'] < 0.05:
        return 'drop'
    if info['mode'] == 'MASK' and info['tex']:
        return 'decal'
    if not transparent(info):
        return 'rest'
    if 'KHR_materials_transmission' in info['ext'] and not LIGHT_RE.search(n):
        return 'glass'   # refraction glass (the Fusion's windows: textured, alpha 0.25)
    if info['alpha'] < 0.03 or re.search(r'inner', n, re.I):
        return 'drop'
    if re.search(r'logo|decal|text|badge|plate|sticker', n, re.I):
        return 'decal' if info['tex'] else 'drop'
    if LIGHT_RE.search(n):
        return 'cover'
    if re.search(r'glass|window|vitre|windscreen|windshield|mask', n, re.I):
        return 'glass'
    if not info['tex']:
        return 'glass' if max(info['rgb']) < 0.25 else 'rest'
    return 'decal'


def decal_faces(o):
    m = o.material_slots[0].material
    b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    stack, img = ([l.from_node for l in b.inputs['Base Color'].links] if b else []), None
    while stack and not img:
        n = stack.pop()
        if n.type == 'TEX_IMAGE':
            img = n.image
        stack += [l.from_node for i in n.inputs for l in i.links]
    if not img or not o.data.uv_layers:
        bpy.data.objects.remove(o)
        return None
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[..., 3] * GMAT.get(mat_name(o), {'alpha': 1})['alpha']
    uv = o.data.uv_layers.active.data
    bm = bmesh.new()
    bm.from_mesh(o.data)
    lay = bm.loops.layers.uv.active
    drop = []
    for f in bm.faces:
        pts = [l[lay].uv for l in f.loops]
        pts.append(sum(pts, Vector((0, 0))) / len(pts))
        vals = [a[int((p.y % 1) * (h - 1)), int((p.x % 1) * (w - 1))] for p in pts]
        if sum(vals) / len(vals) < 0.5:
            drop.append(f)
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    log('decal', mat_name(o), 'faces kept', len(o.data.polygons), 'dropped', len(drop))
    if not o.data.polygons:
        bpy.data.objects.remove(o)
        return None
    return o


groups = {k: [] for k in ('paint', 'glass', 'cover', 'wheel', 'rest')}
for o in meshes:
    c = classify(mat_name(o))
    if named_corner[o] and c not in ('drop', 'glass'):
        c = 'wheel'
    if c == 'drop':
        bpy.data.objects.remove(o)
        continue
    if c == 'decal':
        # see-through decal (plates, stickers, logos sheet): only its faces drawn opaque in the texture are kept,
        # baked like the other details (the taxi's plates are on such a sheet with the logos around)
        k = decal_faces(o)
        if k:
            groups['rest'].append(k)
        continue
    groups[c].append(o)
log('classes', {k: sorted({mat_name(o) for o in v}) for k, v in groups.items()})
assert groups['paint'], 'no paint found: set "paint" in the settings'

# ---------------------------------------------------------------- 3. car frame and wheels
mid = center(groups['paint'])
corners = {}
for o in groups['wheel']:
    m = named_corner[o]
    if m:
        corners.setdefault(('F' if m.group(1).upper() == 'F' else 'R') + m.group(2).upper(), []).append(o)
if len(corners) == 4:
    fwd = center(corners['FL'] + corners['FR']) - center(corners['RL'] + corners['RR'])
else:
    # wheels from the tire material (by name), else from their shape: round pieces touching the ground
    tire = [o for o in groups['wheel'] + groups['rest'] if re.search(CFG.get('tire', r'tire|tyre|pneu'), mat_name(o), re.I)]
    round_parts = []
    if tire:
        lo, hi = bounds(tire)
    else:
        plo, phi = bounds(groups['paint'])
        ground, height = plo[2], phi[2] - plo[2]
        for o in groups['wheel'] + groups['rest']:
            me = o.data
            n = len(me.vertices)
            if not n:
                continue
            parent = list(range(n))
            def find(i):
                while parent[i] != i:
                    parent[i] = parent[parent[i]]
                    i = parent[i]
                return i
            for e in me.edges:
                a, b = find(e.vertices[0]), find(e.vertices[1])
                if a != b:
                    parent[a] = b
            co = np.array([v.co[:] for v in me.vertices])
            roots = np.array([find(i) for i in range(n)])
            for r_ in np.unique(roots):
                pts = co[roots == r_]
                if len(pts) < 12:
                    continue
                ilo, ihi = pts.min(0), pts.max(0)
                dz = ihi[2] - ilo[2]
                ex, ey = ihi[0] - ilo[0], ihi[1] - ilo[1]
                if (ilo[2] < ground + 0.12 * height and 0.35 < dz < 1.2 and abs(max(ex, ey) - dz) < 0.2 * dz
                        and min(ex, ey) < 0.6 * dz):
                    round_parts.append((ilo, ihi))
        assert len(round_parts) >= 4, 'no wheel found: name the tire material ("tire") or the wheel nodes'
        lo = np.min([p[0] for p in round_parts], 0)
        hi = np.max([p[1] for p in round_parts], 0)
    fwd = Vector((1, 0, 0)) if hi[0] - lo[0] > hi[1] - lo[1] else Vector((0, 1, 0))
    alive = [o for g in groups.values() for o in g]
    front = [o for o in alive if re.search(r'head|front|phare', mat_name(o) + o.name, re.I)]
    rear = [o for o in alive if re.search(r'tail|rear|brake|stop', mat_name(o) + o.name, re.I)]
    if 'front' in CFG:
        fwd = Vector({'+x': (1, 0, 0), '-x': (-1, 0, 0), '+y': (0, 1, 0), '-y': (0, -1, 0)}[CFG['front']])
    elif front and rear:
        if (center(front) - center(rear)).dot(fwd) < 0:
            fwd = -fwd
    elif fwd.y:
        # nothing tells the front: the game then keeps the model as it is, front toward glTF +Z = Blender -Y
        fwd = Vector((0, -1, 0))
fwd.z = 0
fwd.normalize()
left = Vector((0, 0, 1)).cross(fwd)
log('forward', tuple(round(x, 2) for x in fwd))


def corner_of(p):
    d = p - mid
    return ('F' if d.dot(fwd) > 0 else 'R') + ('L' if d.dot(left) > 0 else 'R')


def split_faces(o, keep):
    """A copy of o keeping only the faces where keep(face center) is true (None if empty)."""
    k = copy(o)
    bm = bmesh.new()
    bm.from_mesh(k.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(k.data)
    bm.free()
    if not k.data.polygons:
        bpy.data.objects.remove(k)
        return None
    return k


if len(corners) != 4:
    corners = {c: [] for c in ('FL', 'FR', 'RL', 'RR')}
    cyl = {}
    for ilo, ihi in round_parts:  # the biggest round piece of each corner is its tire
        cc = Vector(((ilo + ihi) / 2).tolist())
        c = corner_of(cc)
        if c not in cyl or ihi[2] - ilo[2] > cyl[c][1] * 2:
            lat = sorted(((Vector(ilo.tolist()) - cc).dot(left), (Vector(ihi.tolist()) - cc).dot(left)))
            cyl[c] = (cc, (ihi[2] - ilo[2]) / 2 * 1.03, lat)
    for o in tire:
        for c in corners:
            k = split_faces(o, lambda p, c=c: corner_of(p) == c)
            if k:
                corners[c].append(k)
        if o in groups['rest']:
            groups['rest'].remove(o)
        if o in groups['wheel']:
            groups['wheel'].remove(o)
        bpy.data.objects.remove(o)
    # everything else inside each tire's cylinder (rim, hub, disc) goes with the wheel
    for c, objs in corners.items():
        if c in cyl:
            cc, r, lat = cyl[c]
        else:
            lo, hi = bounds(objs)
            cc = Vector(((lo + hi) / 2).tolist())
            r = (hi[2] - lo[2]) / 2
            lat = sorted(((Vector(lo.tolist()) - cc).dot(left), (Vector(hi.tolist()) - cc).dot(left)))
        def inside(p, cc=cc, r=r, lat=lat):
            d = p - cc
            s = d.dot(left)
            return lat[0] - 0.02 <= s <= lat[1] + 0.02 and (d - left * s).length <= 0.97 * r
        for o in list(groups['wheel'] + groups['rest']):
            lo_, hi_ = bounds([o])  # quick reject: objects far from this wheel
            if any(hi_[i] < cc[i] - r - 0.05 or lo_[i] > cc[i] + r + 0.05 for i in range(3)):
                continue
            k = split_faces(o, inside)
            if not k:
                continue
            corners[c].append(k)
            rest_part = split_faces(o, lambda p, f=inside: not f(p))
            (groups['wheel'] if o in groups['wheel'] else groups['rest']).remove(o)
            bpy.data.objects.remove(o)
            if rest_part:
                groups['rest'].append(rest_part)
    groups['wheel'] = []
wheel_center = {c: center(objs) for c, objs in corners.items()}
log('wheels', {c: sum(tris(o) for o in v) for c, v in corners.items()})

# ---------------------------------------------------------------- 4. sources for the bake (metal off, darkened, opaque)
info_of = lambda n: GMAT.get(n, {'metal': 0.0, 'mrtex': False})


def darken_factor(n):
    if n in DARKEN:
        return DARKEN[n]
    i = info_of(n)
    metal = i['metal'] * (0.5 if i.get('mrtex') else 1.0)
    return 1 - 0.65 * min(max(metal, 0), 1)  # S600: chrome 0.75 -> 0.51, rims 0.44 -> 0.72


def prepare_source(o):
    c = copy(o)
    for slot in c.material_slots:
        m = slot.material.copy()
        slot.material = m
        n = mat_name(o)
        for b in m.node_tree.nodes:
            if b.type != 'BSDF_PRINCIPLED':
                continue
            for name in ('Metallic', 'Transmission Weight', 'Coat Weight', 'Alpha'):
                if name in b.inputs:
                    for l in list(b.inputs[name].links):
                        m.node_tree.links.remove(l)
                    b.inputs[name].default_value = 1.0 if name == 'Alpha' else 0.0
            k = darken_factor(n)
            inp = b.inputs['Base Color']
            if k < 0.999:
                if inp.links:
                    mul = m.node_tree.nodes.new('ShaderNodeMix')
                    mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
                    mul.inputs['Factor'].default_value = 1
                    src = inp.links[0].from_socket
                    m.node_tree.links.remove(inp.links[0])
                    m.node_tree.links.new(src, mul.inputs[6])
                    mul.inputs[7].default_value = (k, k, k, 1)
                    m.node_tree.links.new(mul.outputs[2], inp)
                else:
                    inp.default_value = tuple(x * k for x in inp.default_value[:3]) + (1,)
    return c


paint_stats = tex_stats(groups['paint'][0].material_slots[0].material)
# the paint keeps a texture only if it really draws something (spread of the texture times the color factor; the S600
# paint texture is a faint grain under a 0.1 factor: uniform)
_pf = max(GMAT.get(next(iter(PAINT)), {'rgb': [1, 1, 1]})['rgb'])
paint_textured = CFG.get('paint_textured', bool(paint_stats and paint_stats[1] * _pf > CFG.get('paint_texture_spread', 0.06)))
log('paint', next(iter(PAINT)), 'factor', _pf, 'texture', None if not paint_stats else (paint_stats[0].round(3).tolist(), round(paint_stats[1], 3)), 'textured', paint_textured)
src = {'rest': [prepare_source(o) for o in groups['rest']], 'cover': [prepare_source(o) for o in groups['cover']],
       'wheel': {c: [prepare_source(o) for o in v] for c, v in corners.items()},
       'paint': [prepare_source(o) for o in groups['paint']] if paint_textured else []}

# ---------------------------------------------------------------- 5. reduction


def reduce(o, target, sym=True, transfer=False, dissolve=True):
    select([o])
    if tris(o) <= target:
        # nothing to remove: the part keeps its own normals (recomputed ones turned the Asphalt wheel-arch liners
        # toward the sun, light instead of black)
        log('reduce', o.name, tris(o), '-> kept as is')
        return o
    hi = copy(o) if transfer else None
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.0005)
    bpy.ops.object.mode_set(mode='OBJECT')
    n = tris(o)
    if n > target and dissolve:
        mod = o.modifiers.new('plan', 'DECIMATE')
        mod.decimate_type = 'DISSOLVE'
        mod.angle_limit = math.radians(1.5)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.object.mode_set(mode='OBJECT')
    if tris(o) > target:
        mod = o.modifiers.new('dec', 'DECIMATE')
        mod.ratio = target / tris(o)
        mod.use_collapse_triangulate = True
        if sym:  # left/right symmetric, about the car's middle plane (only when it is an axis plane through 0)
            ax = 'X' if abs(left.x) > 0.99 and abs(mid.x) < 0.02 else 'Y' if abs(left.y) > 0.99 and abs(mid.y) < 0.02 else None
            if ax:
                mod.use_symmetry, mod.symmetry_axis = True, ax
        bpy.ops.object.modifier_apply(modifier=mod.name)
    select([o])
    if o.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    if hi:
        bpy.ops.object.shade_smooth()
        mod = o.modifiers.new('normales', 'DATA_TRANSFER')
        mod.object = hi
        mod.use_loop_data = True
        mod.data_types_loops = {'CUSTOM_NORMAL'}
        mod.loop_mapping = 'POLYINTERP_NEAREST'
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(hi)
    else:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    log('reduce', o.name, n, '->', tris(o))
    return o


T = {k: int(BUDGET * v) for k, v in SHARE.items()}
# budget: the wheel and the paint take their share (or less if they are smaller); what is left goes to the details
# and the chrome in proportion to their size (chrome counted 1.5x: thin trims suffer most from the reduction)
_metal = lambda o: info_of(mat_name(o))['metal'] >= 0.5
_one_wheel = max(sum(tris(o) for o in v) for v in corners.values())
# the budget counts the triangles drawn: four wheels (shared or not) and the light covers (kept whole) included
T['wheel'] = min(T['wheel'] // 4 if CFG.get('lods') else T['wheel'], _one_wheel)
T['paint'] = min(T['paint'], sum(tris(o) for o in groups['paint']))
_covers = sum(tris(o) for o in groups['cover'])
_left = BUDGET - (4 * T['wheel'] if CFG.get('lods') else T['wheel']) - T['paint'] - (_covers if CFG.get('lods') else 0)
_n_chrome = sum(tris(o) for o in groups['rest'] if _metal(o))
_n_other = sum(tris(o) for o in groups['rest'] if not _metal(o))
_w = 1.5 * _n_chrome + _n_other or 1
T['chrome'] = min(_n_chrome, int(_left * 1.5 * _n_chrome / _w))
T['rest'] = max(_left - T['chrome'], min(_n_other, 500))
log('budget', BUDGET, T)
counts = {c: sum(tris(o) for o in v) for c, v in corners.items()}
# one shared wheel only when it is worth it (big wheels, S600: 6 400 triangles each); small ones (Asphalt rips, ~1 000)
# stay four, a shared one turned half a turn did not fit the right side of the Ferrari exactly
instance = CFG.get('instance_wheels', max(counts.values()) > 2000) and max(counts.values()) <= 1.03 * min(counts.values())
if instance:
    for c in ('FR', 'RL', 'RR'):
        for o in corners[c]:
            bpy.data.objects.remove(o)
    wheels = {'FL': reduce(join(corners['FL'], 'WheelFL'), T['wheel'], sym=False, dissolve=False)}
else:
    wheels = {c: reduce(join(v, 'Wheel' + c), T['wheel'] if CFG.get('lods') else max(T['wheel'] // 2, min(counts[c], T['wheel'])), sym=False, dissolve=False) for c, v in corners.items()}
for c, w in wheels.items():
    select([w])
    scene.cursor.location = wheel_center[c]
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

covers = None
if groups['cover']:
    covers = join(groups['cover'], 'Feux')
    # the covers are often two shells (outer + inner): faces turned toward the inside of the car removed
    bm = bmesh.new()
    bm.from_mesh(covers.data)
    inner = [f for f in bm.faces if f.normal.dot(f.calc_center_median() - mid) < 0]
    bmesh.ops.delete(bm, geom=inner, context='FACES')
    bm.to_mesh(covers.data)
    bm.free()
    select([covers])
    if covers.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bpy.ops.object.shade_smooth()
    log('covers', tris(covers), 'inner faces removed', len(inner))
    cover_mat = [mat_name_slot for mat_name_slot in [s.material.name for s in covers.material_slots]]
    cover_poly = [re.sub(r'\.\d{3}$', '', cover_mat[p.material_index]) if re.sub(r'\.\d{3}$', '', cover_mat[p.material_index]) in GMAT
                  else cover_mat[p.material_index] for p in covers.data.polygons]

metal_names = {mat_name(o) for o in groups['rest'] if info_of(mat_name(o))['metal'] >= 0.5}
chrome_objs = [o for o in groups['rest'] if mat_name(o) in metal_names]
other_objs = [o for o in groups['rest'] if o not in chrome_objs]
parts = []
if chrome_objs:
    parts.append(reduce(join(chrome_objs, 'Chromes'), T['chrome']))
if other_objs:
    parts.append(reduce(join(other_objs, 'Details'), T['rest']))
rest = join(parts, 'Carrosserie_details')
paint = reduce(join(groups['paint'], 'Carrosserie_peinture'), T['paint'], transfer=True, dissolve=False)
glass = join(groups['glass'], 'Vitres') if groups['glass'] else None
if glass:
    select([glass])
    if glass.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()

# ---------------------------------------------------------------- 6. materials (paint = the original paint's settings)
pname = next(iter(PAINT))
pi = GMAT.get(pname, {'rgb': [0.05] * 3, 'metal': 0.5, 'rough': 0.3, 'ext': {}, 'tex': False})
pcol = list(pi['rgb'])
if paint_stats and not paint_textured:
    pcol = [a * b for a, b in zip(pcol, paint_stats[0])]
for m in list(bpy.data.materials):
    if m.name in ('Window_Glass', 'body_paint', NAME + '_details'):
        m.name = 'src_' + m.name


def principled(name, color, rough, metal=0.0, alpha=1.0, image=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        if hasattr(m, 'surface_render_method'):
            m.surface_render_method = 'BLENDED'
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = image
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        m.node_tree.nodes.active = t
    return m


atlas = bpy.data.images.new(NAME + '_atlas', ATLAS, ATLAS)
# textured paint: its own texture kept with its own UVs (shrunk to the atlas size) rather than re-baked; the bake
# turned the black wheel-arch liners of the Asphalt body atlases light (the wheels seemed to stick out of the arches)
paint_keep_uv = paint_textured and CFG.get('paint_keep_uv', True) and all(o.data.uv_layers for o in [paint])
patlas = None
if paint_textured and paint_keep_uv:
    _src = paint_stats[2].copy()
    PATLAS = int(ATLAS * float(os.environ.get('VL_TEX', '1')))  # voiture_legere.py halves it when the triangles run short
    if max(_src.size) > PATLAS:
        _src.scale(PATLAS, PATLAS)
    # a new image from the pixels: a copy of the imported one was exported with the original file bytes (0.52 MB
    # for the grand taxi) whatever its size
    patlas = bpy.data.images.new(NAME + '_peinture', _src.size[0], _src.size[1])
    patlas.pixels[:] = _src.pixels[:]
    pcol = list(pi['rgb'])
elif paint_textured:
    patlas = bpy.data.images.new(NAME + '_peinture', ATLAS, ATLAS)
m_glass = principled('Window_Glass', (0, 0, 0), 0.6, alpha=0.5)   # Aventador glass
m_paint = principled('body_paint', tuple(pcol) if paint_keep_uv or not paint_textured else (1, 1, 1), pi['rough'], metal=pi['metal'], image=patlas)
b = m_paint.node_tree.nodes['Principled BSDF']
cc = pi['ext'].get('KHR_materials_clearcoat')
if cc:
    b.inputs['Coat Weight'].default_value = cc.get('clearcoatFactor', 0)
    b.inputs['Coat Roughness'].default_value = cc.get('clearcoatRoughnessFactor', 0)
elif CFG.get('game_coat') and any(k.startswith('KHR_materials_') for k in pi['ext']):
    # player's car only (main.js gives it a finish list): its paint is a physical material in game and
    # src/vehicleFinish.js adds this coat to it; traffic cars get no finish, so no coat
    b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value = 0.65, 0.14
m_atlas = principled(NAME + '_details', (1, 1, 1), 0.82, image=atlas)   # Aventador look: matte, no metal


def set_material(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)


atlas_targets = [rest] + ([covers] if covers else []) + list(wheels.values())
# texel density per part (linear factor on its UV islands): hidden parts get less of the atlas, writing more
UV_WEIGHTS = CFG.get('uv_weights', {r'interior|inside|bottom|chassis|under|engine|seat|dash|cockpit': 0.35,
                                     r'enseigne|sign|plate|plaque|text|logo|badge': 3.0})


def face_weight(name):
    for rx, w in UV_WEIGHTS.items():
        if re.search(rx, name, re.I):
            return w
    return 1.0


face_w = {o.name: [face_weight(re.sub(r'\.\d{3}$', '', o.material_slots[p.material_index].material.name)
                               if o.material_slots and o.material_slots[p.material_index].material else '')
                   for p in o.data.polygons] for o in atlas_targets}
log('uv weights', {o.name: sorted(set(v)) for o, v in zip(atlas_targets, face_w.values())})
# hidden parts (interior, underside: weight < 1) marked on the faces, the far levels drop them first
for o in atlas_targets:
    at = o.data.attributes.new('vl_hidden', 'INT', 'FACE')
    at.data.foreach_set('value', [1 if w < 1 else 0 for w in face_w[o.name]])
for o in atlas_targets:
    set_material(o, m_atlas)
set_material(paint, m_paint)
if glass:
    set_material(glass, m_glass)
for o in ([glass] if glass else []) + ([] if paint_textured else [paint]):
    while o.data.uv_layers:
        o.data.uv_layers.remove(o.data.uv_layers[0])


def new_uvs(objs, active):
    for o in objs:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap')
    select(objs, active)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    if not any(any(w != 1.0 for w in face_w.get(o.name, [])) for o in objs):
        return
    for o in objs:
        ws = face_w.get(o.name)
        if not ws:
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        lay = bm.loops.layers.uv.active
        bm.faces.ensure_lookup_table()
        # UV islands: faces joined by an edge whose two UV ends match
        parent = list(range(len(bm.faces)))
        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for e in bm.edges:
            lf = e.link_loops
            if len(lf) != 2:
                continue
            l1, l2 = lf
            a1, b1 = l1[lay].uv, l1.link_loop_next[lay].uv
            a2, b2 = l2.link_loop_next[lay].uv, l2[lay].uv
            if (a1 - a2).length < 1e-6 and (b1 - b2).length < 1e-6:
                parent[find(l1.face.index)] = find(l2.face.index)
        isl = {}
        for f in bm.faces:
            isl.setdefault(find(f.index), []).append(f)
        for faces in isl.values():
            w = max(ws[f.index] for f in faces)
            if w == 1.0:
                continue
            uvs = [l[lay] for f in faces for l in f.loops]
            c = sum((u.uv for u in uvs), Vector((0, 0))) / len(uvs)
            for u in uvs:
                u.uv = c + (u.uv - c) * w
        bm.to_mesh(o.data)
        bm.free()
    select(objs, active)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')


new_uvs(atlas_targets, rest)
if paint_textured and not paint_keep_uv:
    new_uvs([paint], paint)
elif paint_keep_uv:
    while len(paint.data.uv_layers) > 1:  # only the one the texture uses
        paint.data.uv_layers.remove([l for l in paint.data.uv_layers if not l.active_render][0])

# ---------------------------------------------------------------- 7. bake (color only, rays from the reduced surface)
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 4
bk = scene.render.bake
bk.use_selected_to_active = True
bk.cage_extrusion = CFG.get('cage', 0.012)
bk.max_ray_distance = CFG.get('ray', 0.04)
bk.margin = 4
jobs = [(rest, src['rest'], True)] + ([(covers, src['cover'], False)] if covers else [])
jobs += [(w, src['wheel'][c], False) for c, w in wheels.items()]
for tgt, srcs, clear in jobs:
    select(srcs + [tgt], tgt)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_clear=clear, margin=4)
    log('baked', tgt.name)
if paint_textured and not paint_keep_uv:
    select(src['paint'] + [paint], paint)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_clear=True, margin=4)
    log('baked paint')


def srgb(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


# covers: untextured -> one even color (sRGB of the original color, or the settings); textured -> baked, darkened
# (they are see-through over dark reflectors in the original)
if covers:
    W = H = ATLAS
    px = np.array(atlas.pixels[:], dtype=np.float32).reshape(H, W, 4)
    uvl = covers.data.uv_layers.active.data
    covers.data.calc_loop_triangles()
    for t in covers.data.loop_triangles:
        n = cover_poly[t.polygon_index]
        info = GMAT.get(n, {'rgb': [0.5] * 3, 'tex': False})
        fill = COVER_RGB.get(n) or (None if info['tex'] else [srgb(x) for x in info['rgb']])
        mul = CFG.get('cover_darken', 0.65)
        q = np.array([uvl[i].uv[:] for i in t.loops]) * [W, H]
        x0, y0 = np.floor(q.min(0) - 2).astype(int).clip(0, W - 1)
        x1, y1 = np.ceil(q.max(0) + 2).astype(int).clip(0, W - 1)
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        a_, b_, c_ = q
        d = (b_[1] - c_[1]) * (a_[0] - c_[0]) + (c_[0] - b_[0]) * (a_[1] - c_[1])
        if abs(d) < 1e-9:
            continue
        l1 = ((b_[1] - c_[1]) * (xs - c_[0]) + (c_[0] - b_[0]) * (ys - c_[1])) / d
        l2 = ((c_[1] - a_[1]) * (xs - c_[0]) + (a_[0] - c_[0]) * (ys - c_[1])) / d
        tol = 1.0 / max(np.linalg.norm(b_ - a_), np.linalg.norm(c_ - b_), np.linalg.norm(a_ - c_), 1)
        inside = (l1 > -tol) & (l2 > -tol) & (1 - l1 - l2 > -tol)
        sub = px[y0:y1 + 1, x0:x1 + 1]
        if fill:
            sub[inside, :3] = fill
        else:
            sub[inside, :3] *= mul
    atlas.pixels[:] = px.ravel()

tmp = []
for img in [atlas] + ([patlas] if patlas else []):
    img.filepath_raw = os.path.join(os.path.dirname(OUT), img.name + '_tmp.jpg')
    img.file_format = 'JPEG'
    scene.render.image_settings.quality = 85
    img.save()
    img.source = 'FILE'
    img.filepath = img.filepath_raw
    img.reload()
    tmp.append(img.filepath_raw)

for o in src['rest'] + src['cover'] + src['paint'] + [x for v in src['wheel'].values() for x in v]:
    if o.name in bpy.data.objects:
        bpy.data.objects.remove(o)

# ---------------------------------------------------------------- 8. assembly and export
if covers:
    rest = join([rest, covers], 'Carrosserie_details')
if instance:
    w0 = wheels['FL']
    for c in ('FR', 'RL', 'RR'):
        w = bpy.data.objects.new('Wheel' + c, w0.data)
        scene.collection.objects.link(w)
        w.location = wheel_center[c]
        if c[1] == 'R':  # rim facing out on the right side
            w.rotation_euler = (0, 0, math.pi)
        wheels[c] = w
# wheels in the original's order: the game takes the FIRST wheel's radius for all four (src/carGltf.js wheelRadius);
# the Ferrari lists a rear wheel first (rear 0.71 m, front 0.67 m): another order changed the ride height
order = []
for nd in GJ.get('nodes', []):
    m = CORNER_RE.search(nd.get('name', ''))
    if m:
        c = ('F' if m.group(1).upper() == 'F' else 'R') + m.group(2).upper()
        if c not in order:
            order.append(c)
order += [c for c in ('FL', 'FR', 'RL', 'RR') if c not in order]
final = ([glass] if glass else []) + [paint, rest] + [wheels[c] for c in order]
for i, o in enumerate(final):
    if not o.name.startswith('Wheel'):
        o.name = f'{i}_{o.name}'

# ---------------------------------------------------------------- 9. levels of detail (only with "lods": true)
# LOD1 / LOD2 / LOD3: the same car reduced to about 7 000 / 2 000 / 500 triangles (settings "lod_tris"), in the same
# file and with the same materials and texture: nodes LOD<n>_peinture, LOD<n>_vitres, LOD<n>_reste (wheels merged in,
# they no longer turn). From LOD2 on the hidden parts (interior, underside) are left out and the windows are opaque
# (an opaque dark material: through half-transparent glass the missing interior showed the street).
if CFG.get('lods'):
    LOD_TRIS = CFG.get('lod_tris', [7000, 2000, 500])
    m_lod_glass = principled('lod_glass', (0.02, 0.022, 0.025), 0.25)
    shown = sum(tris(o) for o in final)  # wheels counted four times (as drawn)

    def realize(o):
        c = copy(o)
        select([c])
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        return c

    def drop_hidden(o):
        at = o.data.attributes.get('vl_hidden')
        if not at:
            return
        vals = [0] * len(o.data.polygons)
        at.data.foreach_get('value', vals)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i, v in enumerate(vals) if v], context='FACES')
        bm.to_mesh(o.data)
        bm.free()

    # LOD1: the pieces reduced (same materials and atlas, 3 meshes)
    def lod1(total):
        ratio = total / shown
        level = []
        for src_o, name in ((paint, 'peinture'), (glass, 'vitres')):
            if not src_o:
                continue
            c = realize(src_o)
            c.name = f'LOD1_{name}'
            level.append(reduce(c, max(40, int(tris(src_o) * ratio)), transfer=False, dissolve=False))
        r = join([realize(rest)] + [realize(wheels[c]) for c in order], 'LOD1_reste')
        level.append(reduce(r, max(60, int(tris(r) * ratio)), transfer=False, dissolve=False))
        return level

    # LOD2 / LOD3: reducing that far tore the separate panels apart (holes, spikes). Instead, as in games: one
    # closed shell (voxel remesh of the whole car, windows and wheels included), reduced, with its own small texture
    # baked from LOD0 -> one mesh, one draw call. Material "lod_far": the traffic tints it with the car's paint color
    # when the family is recolored (white body).
    bake_src = []
    for o in ([glass] if glass else []) + [paint, rest] + [wheels[c] for c in order]:
        c = realize(o)
        for slot in c.material_slots:
            m = slot.material.copy()
            slot.material = m
            b_ = m.node_tree.nodes.get('Principled BSDF') or next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
            b_.inputs['Metallic'].default_value = 0
            b_.inputs['Alpha'].default_value = 1
            if o is glass:
                b_.inputs['Base Color'].default_value = (0.02, 0.022, 0.025, 1)
        bake_src.append(c)

    def far(li, total, px):
        # the panels are thin sheets: thickened by a few cm they merge into one solid car; remeshed in voxels, the
        # outside is one closed skin (the inside cavity, if any, is a separate piece: only the biggest piece is kept).
        # (A box shrunk onto the car was tried first: it made a tent between the roof sign and the hood.)
        shell = join([copy(o) for o in bake_src], f'LOD{li}_coque')
        select([shell])
        mod = shell.modifiers.new('epaisseur', 'SOLIDIFY')
        mod.thickness = CFG.get('lod_thickness', 0.07)
        mod.offset = 0
        bpy.ops.object.modifier_apply(modifier=mod.name)
        mod = shell.modifiers.new('voxels', 'REMESH')
        mod.mode = 'VOXEL'
        mod.voxel_size = CFG.get('lod_voxel', 0.035)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.separate(type='LOOSE')
        bpy.ops.object.mode_set(mode='OBJECT')
        pieces = [o for o in bpy.context.selected_objects if o.type == 'MESH']
        def diag(o):
            lo, hi = bounds([o])
            return float(np.linalg.norm(hi - lo))
        pieces.sort(key=diag, reverse=True)
        shell = pieces[0]
        for o in pieces[1:]:
            bpy.data.objects.remove(o)
        shell.name = f'LOD{li}_coque'
        select([shell])
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.object.mode_set(mode='OBJECT')
        while shell.data.uv_layers:
            shell.data.uv_layers.remove(shell.data.uv_layers[0])
        n = tris(shell)
        mod = shell.modifiers.new('dec', 'DECIMATE')
        mod.ratio = min(1.0, total / n)
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
        img = bpy.data.images.new(f'{NAME}_lod{li}', px, px)
        mat = principled(f'lod{li}_far', (1, 1, 1), 0.6, image=img)
        set_material(shell, mat)
        while shell.data.uv_layers:
            shell.data.uv_layers.remove(shell.data.uv_layers[0])
        shell.data.uv_layers.new(name='UVMap')
        select([shell])
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.01, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode='OBJECT')
        bk.cage_extrusion, bk.max_ray_distance = 0.02, 0.12
        select(bake_src + [shell], shell)
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_clear=True, margin=2)
        img.filepath_raw = os.path.join(os.path.dirname(OUT), img.name + '_tmp.jpg')
        img.file_format = 'JPEG'
        img.save()
        img.source = 'FILE'
        img.filepath = img.filepath_raw
        img.reload()
        tmp.append(img.filepath_raw)
        log(f'LOD{li}', 'shell', n, '->', tris(shell))
        return [shell]

    for li, total in enumerate(LOD_TRIS, 1):
        level = lod1(total) if li == 1 else far(li, total, CFG.get('lod_texture', [0, 0, 256, 128])[li])
        log(f'LOD{li}', {o.name: tris(o) for o in level}, 'total', sum(tris(o) for o in level))
        final += level
    for o in bake_src:
        bpy.data.objects.remove(o)
    log('LOD0 shown', shown)

select(final)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                          export_texcoords=True, export_normals=True, export_tangents=False, export_materials='EXPORT',
                          export_image_format='JPEG', export_jpeg_quality=85, export_extras=False)
for p in tmp:
    os.remove(p)
log('done', OUT, 'stored tris', sum(tris(o) for o in final if o.name in ('WheelFL',) or not o.name.startswith('Wheel')) if instance else sum(tris(o) for o in final),
    'instanced wheels', instance, 'paint textured', paint_textured)
