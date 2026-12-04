"""Le petit taxi de Casablanca à partir de la Dacia Logan (2026-11-09, l'utilisateur : « transforme juste ça en taxi,
peins-le en rouge avec le porte-bagage » ; modèle assets/taxi_marocain/source/logan.glb, Sketchfab « Dacia Logan »
de romanian_guy_0069, CC BY 4.0).
- la peinture (matériau Gimap1Mtl) en rouge taxi ;
- les textures sans marque (tools/taxi_marocain/logan_textures.py) ;
- sur le toit, la galerie (2 barres, 4 pieds posés sur le toit, lancer de rayons) et l'enseigne PETIT TAXI / TAXI
  (tex/enseigne.png, faces avant et arrière, comme la fiche assets/taxi_marocain/source/fiche.png) ;
- à l'échelle réelle (4,29 m), l'avant vers +z dans le jeu.
    blender -b --python tools/taxi_marocain/logan_taxi.py   -> assets/traffic/petit_taxi.glb"""
import bpy, bmesh
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT = Path(__file__).resolve().parents[2]; TEX = ROOT / 'assets/taxi_marocain/tex'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/taxi_marocain/source/logan.glb'))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
# (tout à plat, en mètres)
mn = Vector((1e9,) * 3); mx = -mn
for o in meshes:
    for c in o.bound_box:
        p = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, p)); mx = Vector(map(max, mx, p))
S = 4.29 / (mx.y - mn.y); ctr = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
T = Matrix.Scale(S, 4) @ Matrix.Translation(-ctr)
for o in meshes:
    M = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(T @ M); o.matrix_world = Matrix.Identity(4)
for o in [o for o in bpy.context.scene.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
# la peinture rouge, les textures sans marque
for m in bpy.data.materials:
    if not m.use_nodes: continue
    bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if m.name.startswith('Gimap1Mtl') and bsdf:
        bsdf.inputs['Base Color'].default_value = (0.42, 0.008, 0.009, 1)
        bsdf.inputs['Roughness'].default_value = 0.35
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            if m.name.startswith('Textlogos'): n.image = bpy.data.images.load(str(TEX / 'logan_logos.png'))
            if m.name.startswith('Misc1'): n.image = bpy.data.images.load(str(TEX / 'logan_misc.png'))
            if m.name.startswith('Interior1'): n.image = bpy.data.images.load(str(TEX / 'logan_interieur.png'))
# l'écusson de la marque (calandre, coffre) : les faces chromées (Misc1Mtl) dans sa boîte, mesurée sur le modèle
# (avant : |x| < 8 cm, z 0,56..0,70 ; coffre : |x| < 6 cm, z 0,86..0,98 ; la serrure du coffre, plus bas, reste)
BOX = [lambda c: abs(c.x) < .08 and c.y < -2.04 and .56 < c.z < .70, lambda c: abs(c.x) < .06 and c.y > 2.06 and .86 < c.z < .98]
for o in meshes:
    idx = [i for i, s_ in enumerate(o.material_slots) if s_.material and s_.material.name.startswith('Misc1')]
    if not idx: continue
    bm_ = bmesh.new(); bm_.from_mesh(o.data)
    kill = [f for f in bm_.faces if f.material_index in idx and any(t(f.calc_center_median()) for t in BOX)]
    if kill:
        print('écusson', o.name, len(kill), 'faces'); bmesh.ops.delete(bm_, geom=kill, context='FACES'); bm_.to_mesh(o.data)
    bm_.free()
# le toit : hauteur par lancer de rayons
bm = bmesh.new()
for o in meshes:
    if any(s.material and s.material.name.startswith(('Gimap1Mtl', 'Windowmask')) for s in o.material_slots): bm.from_mesh(o.data)
bvh = BVHTree.FromBMesh(bm)
def toit(x, y):
    h = bvh.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))
    return h[0].z if h[0] else None
ys = [y / 100 for y in range(-200, 200, 2)]
top = max((toit(0, y) or 0, y) for y in ys)
roof = [y for y in ys if (toit(0, y) or 0) > top[0] - .03]
y0, y1 = min(roof), max(roof)                     # (la partie plate du toit)
print('toit', round(top[0], 3), 'de y', y0, 'à', y1)
def mat(name, color, rough=.5, metal=0., img=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if img:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(img))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m
RACK = mat('taxi_galerie', (.02, .02, .022), .45, .5)
SIGN = mat('taxi_enseigne', (1, 1, 1), .4, 0, TEX / 'enseigne.png')
parts = {}
def box(m, c, s, uv=None):
    """pavé centré c, demi-tailles s ; uv : {'-y': (u0,u1), '+y': (u0,u1)} pour l'enseigne, sinon le bord noir"""
    b = parts.setdefault(m.name, (bmesh.new(), m))[0]; lay = b.loops.layers.uv.verify()
    r = bmesh.ops.create_cube(b, size=1.0)
    for v in r['verts']: v.co = Vector((c[0] + v.co.x * 2 * s[0], c[1] + v.co.y * 2 * s[1], c[2] + v.co.z * 2 * s[2]))
    for f in {f for v in r['verts'] for f in v.link_faces}:
        f.normal_update(); key = '-y' if f.normal.y < -.9 else '+y' if f.normal.y > .9 else None
        for l in f.loops:
            if uv and key in uv:
                u0, u1 = uv[key]; tx = (l.vert.co.x - (c[0] - s[0])) / (2 * s[0]); tz = (l.vert.co.z - (c[2] - s[2])) / (2 * s[2])
                l[lay].uv = (u0 + (u1 - u0) * tx, tz)
            else: l[lay].uv = (.004, .5)
Z = top[0]
BARS = [y0 + .12, y0 + .12 + min(.85, (y1 - y0) - .3)]   # (deux barres sur la partie plate)
for yb in BARS:
    zb = Z + .07
    box(RACK, (0, yb, zb), (.66, .018, .015))
    for sx in (-1, 1):
        x = sx * .56; zr = toit(x, yb) or Z - .05
        box(RACK, (x, yb, (zr + zb) / 2), (.025, .03, (zb - zr) / 2 + .01))
# l'enseigne sur la barre avant : 1,04 x 0,16 x 0,18 m ; face avant (-y) lue de gauche à droite vue de face (+x à droite),
# face arrière vue de derrière (-x à droite)
ys_ = BARS[0]; zs = Z + .085 + .08
box(SIGN, (0, ys_, zs), (.52, .09, .08), uv={'-y': (0, 1), '+y': (1, 0)})
for name, (b, m) in parts.items():
    me = bpy.data.meshes.new(name); b.to_mesh(me); me.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new(name, me))
# les roues, nommées pour le jeu (src/carGltf.js : WheelFL... ; sinon il cherche des îlots ronds et prenait le toit
# et le capot pour des roues) : les faces de Wheelrb1Mtl par coin ; avant = -y ici (+z dans le jeu), gauche = +x
for o in list(meshes):
    idx = [i for i, s_ in enumerate(o.material_slots) if s_.material and s_.material.name.startswith('Wheelrb')]
    if not idx: continue
    YW = {'F': -1.345, 'R': 1.295}                  # (centres des roues, mesurés)
    for fb, sy in (('F', -1), ('R', 1)):
        for lr, sx in (('L', 1), ('R', -1)):
            bm_ = bmesh.new(); bm_.from_mesh(o.data)
            kill = [f for f in bm_.faces if not (f.material_index in idx and f.calc_center_median().x * sx > .55 and abs(f.calc_center_median().y - YW[fb]) < .36)]
            bmesh.ops.delete(bm_, geom=kill, context='FACES')
            me = bpy.data.meshes.new('Wheel' + fb + lr); bm_.to_mesh(me); bm_.free()
            for m_ in o.data.materials: me.materials.append(m_)
            w = bpy.data.objects.new('Wheel' + fb + lr, me); bpy.context.collection.objects.link(w)
            print(w.name, len(me.polygons), 'faces', [round(v, 2) for v in w.bound_box[0]], [round(v, 2) for v in w.bound_box[6]])
    bm_ = bmesh.new(); bm_.from_mesh(o.data)
    bmesh.ops.delete(bm_, geom=[f for f in bm_.faces if f.material_index in idx and abs(f.calc_center_median().x) > .55 and min(abs(f.calc_center_median().y - y_) for y_ in YW.values()) < .36], context='FACES'); bm_.to_mesh(o.data); bm_.free()   # (la roue de secours reste)
# les vitres d'abord dans le fichier : au loin (src/traffic.js farModel), toutes les pièces transparentes prennent le
# matériau de la première ; c'était le monogramme (presque tout transparent) et les vitres disparaissaient
for o in meshes:
    if any(s_.material and s_.material.name.startswith('Windowmask') for s_ in o.material_slots): o.name = '00_vitres'
col = bpy.context.collection
objs = sorted([o for o in col.objects], key=lambda o: o.name != '00_vitres')
for o in objs: col.objects.unlink(o)
for o in objs: col.objects.link(o)
for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH' and len(o.data.polygons) > 0)
out = ROOT / 'assets/traffic/petit_taxi.glb'
bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True)
print('written', out)
