# (2026-11-10) Remplacé par l'outil générique tools/voiture_legere (voitures/mercedes_s600.json) ; gardé pour l'historique.
"""S600 légère (2026-11-10, demande de l'utilisateur) : une voiture qui ressemble à la Mercedes S600 (W140) du jeu,
avec le principe de matériaux de l'Aventador (peu de matériaux, mats : métal 0, rugosité 0,82 ; vitre noire
transparente 0,5, rugosité 0,6) et moins de 1 Mo.

    blender -b --python tools/s600_lite/build.py   -> assets/cars/mercedes_s600_lite.glb (compressé par quantize.py)
    blender -b --python tools/s600_lite/render.py -- <glb> <dossier> <préfixe>   (vues de contrôle)

Chaîne : import de assets/cars/mercedes_s600.glb -> tri des pièces (peinture / vitres / reste / roues) -> réduction
des triangles -> une seule texture (atlas 1024, JPEG) pour le reste et les roues, cuite depuis les pièces d'origine
(couleur seule, métal mis à 0 avant la cuisson sinon le chrome sort noir) -> roues séparées WheelFL/FR/RL/RR.
Les phares transparents extérieurs sont retirés ; les verres rouges / orange des feux arrière deviennent opaques.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'assets/cars/mercedes_s600.glb')
OUT = os.environ.get('S600_OUT', os.path.join(ROOT, 'assets/cars/mercedes_s600_lite.glb'))
ATLAS = int(os.environ.get('S600_ATLAS', '1024'))
TARGET = {'paint': int(os.environ.get('S600_PAINT', '22000')), 'rest': int(os.environ.get('S600_REST', '8000')), 'chrome': int(os.environ.get('S600_CHROME', '5000')),
          'wheel': int(os.environ.get('S600_WHEEL', '4500'))}

GLASS = {'Window_Glass'}
DROP = {'Glass_Inner_Headlights', 'Headlights'}  # Headlights: hidden behind the opaque cover
PAINT = {'Paint'}
WHEEL = {'material', 'Tire', 'Rotor', 'Plastic_Rim'}
OPAQUE_TINT = {'Glass_Headlights': (0.62, 0.65, 0.68), 'Glass_Taillights_Clear': (0.85, 0.85, 0.85), 'Glass_Taillights_Red': (0.55, 0.02, 0.02), 'Glass_Taillights_Amber': (0.95, 0.42, 0.02)}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene


def select(objs, active=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


meshes = [o for o in scene.objects if o.type == 'MESH']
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


def mat_name(o):
    return o.material_slots[0].material.name.split('.')[0] if o.material_slots and o.material_slots[0].material else ''


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def center(objs):
    # from the vertices (bound_box is stale right after a bmesh edit)
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (lo + hi) / 2


def center_box(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return sum(pts, Vector()) / len(pts)


groups = {'glass': [], 'paint': [], 'wheel': [], 'rest': []}
for o in meshes:
    n = mat_name(o)
    if n in DROP:
        bpy.data.objects.remove(o)
        continue
    groups['glass' if n in GLASS else 'paint' if n in PAINT else 'wheel' if n in WHEEL else 'rest'].append(o)
    if n in OPAQUE_TINT:
        m = o.material_slots[0].material
        bsdf = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        for l in list(bsdf.inputs['Base Color'].links):
            m.node_tree.links.remove(l)
        bsdf.inputs['Base Color'].default_value = (*OPAQUE_TINT[n], 1)
        bsdf.inputs['Alpha'].default_value = 1
# Chrome without metal turns light grey on a dark car: darkened before the bake (thin trims read better)
DARKEN = {'Chrome': 0.5, 'Chrome_Mirror': 0.6, 'material': 0.68}  # material = rims (half metal in the original, darker in game)
for o in groups['rest'] + groups['wheel']:
    k = DARKEN.get(mat_name(o))
    if not k:
        continue
    m = o.material_slots[0].material
    bsdf = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    inp = bsdf.inputs['Base Color']
    if inp.links:
        mul = m.node_tree.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1
        src_sock = inp.links[0].from_socket
        m.node_tree.links.remove(inp.links[0])
        m.node_tree.links.new(src_sock, mul.inputs[6])
        mul.inputs[7].default_value = (k, k, k, 1)
        m.node_tree.links.new(mul.outputs[2], inp)
    else:
        inp.default_value = tuple(c * k for c in inp.default_value[:3]) + (1,)
print('groups', {k: [mat_name(o) for o in v] for k, v in groups.items()})

# Car frame: forward from the taillights to the headlights, left = up x forward
head = center([o for o in groups['rest'] if mat_name(o) == 'Glass_Headlights'])
tail = center([o for o in groups['rest'] if mat_name(o) == 'Taillights'])
fwd = (head - tail)
fwd.z = 0
fwd.normalize()
left = Vector((0, 0, 1)).cross(fwd)
mid = center(groups['paint'])
print('forward', fwd, 'left', left, 'center', mid)

# Source copies (the bake reads them), metal off so the color pass is not black
sources = {}
for k in ('rest', 'wheel'):
    for o in groups[k]:
        c = o.copy()
        c.data = o.data.copy()
        scene.collection.objects.link(c)
        sources.setdefault(k, []).append(c)
for o in sources['rest'] + sources['wheel']:
    for slot in o.material_slots:
        m = slot.material
        for x in m.node_tree.nodes:
            if x.type == 'BSDF_PRINCIPLED':
                for name in ('Metallic', 'Transmission Weight', 'Coat Weight'):
                    if name in x.inputs:
                        for l in list(x.inputs[name].links):
                            m.node_tree.links.remove(l)
                        x.inputs[name].default_value = 0
                x.inputs['Alpha'].default_value = 1
                for l in list(x.inputs['Alpha'].links):
                    m.node_tree.links.remove(l)
        m.blend_method = 'OPAQUE' if hasattr(m, 'blend_method') else None


def corner_of(p):
    d = p - mid
    return ('F' if d.dot(fwd) > 0 else 'R') + ('L' if d.dot(left) > 0 else 'R')


def split_corners(objs):
    """Each wheel object holds several wheels: one copy per corner, keeping only that corner's faces."""
    out = {c: [] for c in ('FL', 'FR', 'RL', 'RR')}
    for o in objs:
        for c in out:
            k = o.copy()
            k.data = o.data.copy()
            scene.collection.objects.link(k)
            bm = bmesh.new()
            bm.from_mesh(k.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if corner_of(f.calc_center_median()) != c], context='FACES')
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
            bm.to_mesh(k.data)
            bm.free()
            if len(k.data.polygons):
                out[c].append(k)
            else:
                bpy.data.objects.remove(k)
    return out


def join(objs, name):
    select(objs)
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    return o


def reduce(o, target, sym=False, transfer=False, dissolve=True):
    select([o])
    hi = None
    if transfer:  # the original shading, copied back onto the reduced mesh (no facets on the glossy paint)
        hi = o.copy()
        hi.data = o.data.copy()
        scene.collection.objects.link(hi)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.0005)
    bpy.ops.object.mode_set(mode='OBJECT')
    n = tris(o)
    if n > target and dissolve:
        # flat areas first (keeps the silhouette), then collapse, left/right symmetric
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
        mod.use_symmetry = sym
        mod.symmetry_axis = 'X'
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
    print('reduce', o.name, n, '->', tris(o))


wheel_src = split_corners(sources['wheel'])
wheel_tgt = split_corners(groups['wheel'])
for o in groups['wheel']:
    bpy.data.objects.remove(o)
# One wheel (front left) reduced and baked; the 4 corners share its mesh in the file (instances), the right ones
# turned half a turn around the vertical so the rim faces out
wheel_center = {c: center(objs) for c, objs in wheel_tgt.items()}
for c, objs in list(wheel_tgt.items()):
    if c != 'FL':
        for o in objs + wheel_src[c]:
            bpy.data.objects.remove(o)
        del wheel_src[c]
wheel = join(wheel_tgt['FL'], 'WheelFL')
reduce(wheel, TARGET['wheel'], dissolve=False)  # (planar pass made the rim lip jagged)
select([wheel])
bpy.context.scene.cursor.location = wheel_center['FL']
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
wheels = {'FL': wheel}
# the light covers stay whole (smooth lens; reduced with the rest they came out crumpled), each painted one even
# color in the atlas (sRGB, read on the original in game): v3 had only the headlights, the rear white band (clear
# cover over the reversing lights) was dropped and showed the dashed lamps under it
COVERS = {'Glass_Headlights': (0.46, 0.48, 0.5), 'Glass_Taillights_Clear': (0.86, 0.86, 0.86),
          'Glass_Taillights_Red': (0.5, 0.02, 0.02), 'Glass_Taillights_Amber': (0.9, 0.52, 0.08)}
KEEP = set(COVERS)
# (baked on their own, only from the original covers: the rays went through to the reflectors and the grille)
kept = [o for o in groups['rest'] if mat_name(o) in KEEP]
chromes = [o for o in groups['rest'] if o not in kept and mat_name(o).startswith('Chrome')]
others = [o for o in groups['rest'] if o not in kept and o not in chromes]
lens = join(kept, 'Phares')
# the covers are two shells on top of each other (outer + inner): the inner faces (turned backward) flickered
# through the outer ones once opaque -> removed, then plain smooth shading
bm = bmesh.new()
bm.from_mesh(lens.data)
inner = [f for f in bm.faces if f.normal.dot(f.calc_center_median() - mid) < 0]
print('lens faces', len(bm.faces), 'inner removed', len(inner))
bmesh.ops.delete(bm, geom=inner, context='FACES')
bm.to_mesh(lens.data)
bm.free()
select([lens])
if lens.data.has_custom_normals:
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
bpy.ops.object.shade_smooth()
cover_rgb = [COVERS[lens.material_slots[p.material_index].material.name.split('.')[0]] for p in lens.data.polygons]
# the chrome (window trims, grille) reduced apart and less, the thin trims came out dashed
chrome = join(chromes, 'Chromes')
reduce(chrome, TARGET['chrome'], sym=True)
rest = join(others, 'Carrosserie_details')
reduce(rest, TARGET['rest'], sym=True)
rest = join([rest, chrome], 'Carrosserie_details')
paint = join(groups['paint'], 'Carrosserie_peinture')
# paint: no planar pass (its long thin triangles made streaks in the reflections), original shading copied back
reduce(paint, TARGET['paint'], sym=True, transfer=True, dissolve=False)
glass = join(groups['glass'], 'Vitres')
if glass.data.has_custom_normals:
    select([glass])
    bpy.ops.mesh.customdata_custom_splitnormals_clear()

# Paint color: the S600 paint (factor x texture average)
pm = paint.material_slots[0].material
pb = next(x for x in pm.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
col = list(pb.inputs['Base Color'].default_value)[:3]
tex = [l.from_node for l in pb.inputs['Base Color'].links]
img = None
for t in tex:
    stack = [t]
    while stack:
        n = stack.pop()
        if n.type == 'TEX_IMAGE':
            img = n.image
        for i in n.inputs:
            stack += [l.from_node for l in i.links]
if img:
    px = list(img.pixels)
    k = len(px) // 4
    avg = [sum(px[i::4]) / k for i in range(3)]
    # glTF: factor x texture (the importer puts the factor in a separate node: read it from the file)
    import json, struct
    raw = open(SRC, 'rb').read()
    gj = json.loads(raw[20:20 + struct.unpack_from('<I', raw, 12)[0]])
    factor = next(m for m in gj['materials'] if m['name'] == 'Paint')['pbrMetallicRoughness'].get('baseColorFactor', [1, 1, 1])
    col = [c * a for c, a in zip(factor, avg)]
print('paint color', col)


def principled(name, color, rough, alpha=1.0, image=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = 0
    b.inputs['Roughness'].default_value = rough
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        if hasattr(m, 'surface_render_method'):
            m.surface_render_method = 'BLENDED'
        if hasattr(m, 'blend_method'):
            m.blend_method = 'BLEND'
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = image
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        m.node_tree.nodes.active = t
    return m


def set_material(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)


# Aventador-like materials (the imported ones renamed first, so the new names stay exact)
for m in list(bpy.data.materials):
    if m.name in ('Window_Glass', 'body_paint', 's600_details'):
        m.name = 'src_' + m.name
atlas = bpy.data.images.new('s600_atlas', ATLAS, ATLAS)
m_glass = principled('Window_Glass', (0, 0, 0), 0.6, alpha=0.5)
# (2026-11-10, l'utilisateur) peinture noire brillante : vernis (clearcoat) sur un noir peu rugueux
# v3 : les réglages de la peinture d'origine (noir métallisé : couleur 0,1 x texture, métal 0,84, rugosité 0) et le
# vernis que le jeu lui ajoute (src/vehicleFinish.js : 0,65 / 0,14). En v2 (noir non métallique rugosité 0,2 + vernis 1)
# le ciel s'étalait en gris-bleu sur toute la caisse.
m_paint = principled('body_paint', tuple(col), 0.0)
_b = m_paint.node_tree.nodes['Principled BSDF']
_b.inputs['Metallic'].default_value = 0.84
_b.inputs['Coat Weight'].default_value = 0.65
_b.inputs['Coat Roughness'].default_value = 0.14
m_atlas = principled('s600_details', (1, 1, 1), 0.82, image=atlas)
set_material(glass, m_glass)
set_material(paint, m_paint)
for o in [rest, lens, *wheels.values()]:
    set_material(o, m_atlas)
for o in (glass, paint):
    while o.data.uv_layers:
        o.data.uv_layers.remove(o.data.uv_layers[0])

# One shared UV atlas for the details and the four wheels
targets = [rest, lens, *wheels.values()]
for o in targets:
    while len(o.data.uv_layers) > 0:
        o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='UVMap')
select(targets, rest)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, scale_to_bounds=True)
bpy.ops.object.mode_set(mode='OBJECT')

# Bake the color of the original parts onto the atlas
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 4
bk = scene.render.bake
bk.use_selected_to_active = True
bk.cage_extrusion = 0.012
bk.max_ray_distance = 0.04
bk.margin = 4
first = True
lens_src = [o for o in sources['rest'] if mat_name(o) in KEEP]
rest_src = [o for o in sources['rest'] if mat_name(o) not in KEEP]
for tgt, srcs in [(rest, rest_src), (lens, lens_src)] + [(wheels[c], wheel_src[c]) for c in wheels]:
    bk.use_clear = first
    first = False
    select(srcs + [tgt], tgt)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_clear=bk.use_clear, margin=4)
    print('baked', tgt.name)

# Headlight covers: one even light grey painted straight into their atlas islands (the bake left streaks on them)
import numpy as np
W = H = ATLAS
px = np.array(atlas.pixels[:], dtype=np.float32).reshape(H, W, 4)
uvl = lens.data.uv_layers.active.data
lens.data.calc_loop_triangles()
for t in lens.data.loop_triangles:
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
    l3 = 1 - l1 - l2
    # 1 px past the edges only: with 2.5 px the color ran over a neighbor island (white dot on the door trim)
    tol = 1.0 / max(np.linalg.norm(b_ - a_), np.linalg.norm(c_ - b_), np.linalg.norm(a_ - c_), 1)
    inside = (l1 > -tol) & (l2 > -tol) & (l3 > -tol)
    sub = px[y0:y1 + 1, x0:x1 + 1]
    sub[inside, :3] = cover_rgb[t.polygon_index]
atlas.pixels[:] = px.ravel()

atlas.filepath_raw = os.path.join(os.path.dirname(OUT), 's600_atlas_tmp.jpg')
atlas.file_format = 'JPEG'
scene.render.image_settings.quality = 85
atlas.save()
atlas.source = 'FILE'
atlas.filepath = atlas.filepath_raw
atlas.reload()

for o in sources['rest'] + sources['wheel'] + [x for v in wheel_src.values() for x in v]:
    if o.name in bpy.data.objects:
        bpy.data.objects.remove(o)

rest = join([rest, lens], 'Carrosserie_details')
for c in ('FR', 'RL', 'RR'):
    w = bpy.data.objects.new('Wheel' + c, wheel.data)
    scene.collection.objects.link(w)
    w.location = wheel_center[c]
    if c[1] == 'R':
        w.rotation_euler = (0, 0, math.pi)
    wheels[c] = w

# Glass first in the file (traffic.js farModel)
final = [glass, paint, rest, *wheels.values()]
for i, o in enumerate(final):
    o.name = f'{i}_{o.name}' if not o.name.startswith('Wheel') else o.name
select(final)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                          export_texcoords=True, export_normals=True, export_tangents=False, export_materials='EXPORT',
                          export_image_format='JPEG', export_jpeg_quality=85, export_extras=False)
os.remove(atlas.filepath_raw)
print('total tris', sum(tris(o) for o in final), 'size', os.path.getsize(OUT))
# positions / normals / UV compressed (KHR_mesh_quantization): 1,34 -> 0,86 Mo
import subprocess
subprocess.run(['python3', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quantize.py'), OUT, OUT], check=True)
