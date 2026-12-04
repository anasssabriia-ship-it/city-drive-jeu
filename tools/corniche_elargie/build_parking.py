"""The Megarama parking from tools/corniche_elargie/parking_plan.json (plan_parking.py):
- parking.glb: asphalt over the area, white stall lines, the planted strips (lawn, white curb), the white
  wall along the road (as the Opera's: plaster, coping, 2.6 m) open for the gate, the gate: a closed
  sliding steel gate painted blue (ribbed sheet in a tube frame, two posts, a rail);
- voitures.glb: 30 low-poly cars of the traffic pack in stalls and the user's 4 covered cars.
Game coordinates in metres (the landmarks are placed at the origin).

    blender -b --python tools/corniche_elargie/build_parking.py
"""
import json, math, os
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'assets/parking_megarama'; OUT.mkdir(exist_ok=True)
P = json.loads((HERE / 'parking_plan.json').read_text())
rng = np.random.default_rng(20261103)
bpy.ops.wm.read_factory_settings(use_empty=True)
V = lambda p, y: Vector((float(p[0]), -float(p[1]), float(y)))     # game (x, z), height -> Blender


def lin(c): return tuple((v / 255) ** 2.2 for v in c)


def material(name, color, image=None, rough=0.9, metal=0.0, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(image))
        if tint:                                   # picture x colour (glTF baseColorFactor)
            mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1.0; mx.inputs['B'].default_value = (*tint, 1)
            m.node_tree.links.new(t.outputs['Color'], mx.inputs['A']); m.node_tree.links.new(mx.outputs['Result'], b.inputs['Base Color'])
        else:
            m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


ASPHALT = material('pk_asphalte', (1, 1, 1), ROOT / 'assets/textures/road/asphalt.jpg', rough=.95, tint=lin((105, 105, 108)))
PAINT = material('pk_marquage', lin((235, 235, 228)), rough=.8)
LAWN = material('pk_pelouse', (1, 1, 1), ROOT / 'assets/textures/road/grass.jpg', rough=.95)
CURB = material('pk_bordure', lin((215, 213, 206)), ROOT / 'assets/textures/road/curb.jpg', rough=.9)
WHITE = material('pk_mur_blanc', lin((240, 238, 232)), ROOT / 'assets/textures/v2/plaster.jpg')
COPING = material('pk_chaperon', lin((226, 224, 218)), ROOT / 'assets/textures/v2/plaster.jpg', rough=.85)
BLUE = material('pk_portail_bleu', lin((32, 78, 150)), rough=.45, metal=.6)
STEEL = material('pk_acier', lin((70, 72, 76)), rough=.5, metal=.8)
GREY = material('pk_portail_gris', lin((118, 121, 125)), rough=.45, metal=.7)
INOX = material('pk_inox', lin((199, 201, 204)), rough=.22, metal=1.0)
STONE = material('pk_banc', lin((215, 210, 200)), rough=.8)
SIDEWALK = material('pk_trottoir', (1, 1, 1), ROOT / 'assets/textures/road/sidewalk.jpg', rough=.9)


def obj(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def quad(bm, uvl, vs, uvs, mi, up=None):
    f = bm.faces.new([bm.verts.new(v) for v in vs]); f.material_index = mi
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    f.normal_update()
    if up is not None and f.normal.dot(up) < 0: f.normal_flip()
    return f


def box(bm, uvl, c, a, b, h0, h1, mi):
    """a box: centre c (x, z), half-axes a, b (2D vectors), from h0 to h1"""
    c, a, b = np.array(c), np.array(a), np.array(b)
    P4 = [c - a - b, c + a - b, c + a + b, c - a + b]
    for i in range(4):
        p, q = P4[i], P4[(i + 1) % 4]
        out = (p + q) / 2 - c
        L = np.linalg.norm(q - p)
        quad(bm, uvl, [V(p, h0), V(q, h0), V(q, h1), V(p, h1)], [(0, 0), (L, 0), (L, h1 - h0), (0, h1 - h0)], mi, V(out, 0))
    quad(bm, uvl, [V(p, h1) for p in P4], [(0, 0), (1, 0), (1, 1), (0, 1)], mi, Vector((0, 0, 1)))


# --- ground: asphalt (triangulated polygon with holes) -------------------------------------------------------------
Y_ASPH, Y_LINE = 0.05, 0.065
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
outline = P['outline']
vs = [bm.verts.new(V(p, Y_ASPH)) for p in outline]
f = bm.faces.new(vs)
bmesh.ops.triangulate(bm, faces=[f], quad_method='BEAUTY', ngon_method='EAR_CLIP')
for face in bm.faces:
    for l in face.loops: l[uvl].uv = (l.vert.co.x / 6, l.vert.co.y / 6)
    face.normal_update()
    if face.normal.z < 0: face.normal_flip()
asph = obj('roads_secondary_parking', bm, [ASPHALT])      # (named as the tiles' roads: main.js retextures it like the road)

# --- stall lines: each stall's two sides along the depth and its back line ------------------------------------------
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
W_L = 0.12
seen = set()
def paint(p, q):
    key = tuple(np.round(np.r_[p, q], 1)); rkey = tuple(np.round(np.r_[q, p], 1))
    if key in seen or rkey in seen: return
    seen.add(key)
    p, q = np.array(p), np.array(q); t = (q - p) / np.linalg.norm(q - p); n = np.array([-t[1], t[0]]) * W_L / 2
    quad(bm, uvl, [V(p - n, Y_LINE), V(q - n, Y_LINE), V(q + n, Y_LINE), V(p + n, Y_LINE)], [(0, 0), (1, 0), (1, 1), (0, 1)], 0, Vector((0, 0, 1)))
for s in P['stalls']:
    q = s['q']
    paint(q[0], q[3]); paint(q[1], q[2]); paint(q[0], q[1])
lines = obj('markings_white_parking', bm, [PAINT])

# --- planted strips: lawn raised 0.15 m in a white curb -----------------------------------------------------------
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
for s in P['strips']:
    if len(s) < 3: continue
    ring = np.array(s)
    top = [bm.verts.new(V(p, 0.2)) for p in ring]
    f = bm.faces.new(top); f.material_index = 0
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 3, l.vert.co.y / 3)
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        c = ring.mean(0); out = (p + q) / 2 - c
        L = float(np.linalg.norm(q - p))
        quad(bm, uvl, [V(p, 0), V(q, 0), V(q, 0.2), V(p, 0.2)], [(0, 0), (L, 0), (L, .2), (0, .2)], 1, V(out, 0))
strips = obj('pk_bandes', bm, [LAWN, CURB])

# --- the wall, open for the gate: as the user's photo (2026-11-03_03-06.png): painted blue panels between white
#     pillars every ~4.2 m, a white plinth and coping, bougainvillea (pink flowers) over it from the lot side --------------
W = np.array(P['wall']); NL = np.array(P['wall_normal_lot'])
U = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]
def at(u):
    i = int(np.clip(np.searchsorted(U, u) - 1, 0, len(U) - 2)); t = (u - U[i]) / (U[i + 1] - U[i])
    return W[i] + (W[i + 1] - W[i]) * t
g0, g1 = P['gate']
H, TH = 2.2, 0.12                                  # the panels' height, half their thickness
# (2026-11-09, l'utilisateur : « le mur du parking en bleu : transforme le bleu en blanc, le même blanc que Mégarama ») :
# les panneaux prennent l'enduit blanc cassé de la halle de Mégarama (extrait de assets/opera_val_anfa/halle.glb)
BLUEP = material('pk_mur_enduit_megarama', (1, 1, 1), ROOT / 'assets/parking_megarama/enduit_megarama.jpg', rough=.85)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()      # blue panels
wb = bmesh.new(); wuv = wb.loops.layers.uv.verify()      # white plinth, pillars, coping
WD_ = (W[-1] - W[0]) / np.linalg.norm(W[-1] - W[0])
for ua, ub in ((0.0, g0), (g1, U[-1])):
    us = np.r_[ua, U[(U > ua) & (U < ub)], ub]
    for a, b in zip(us[:-1], us[1:]):
        pa, pb = at(a), at(b)
        for off, sgn in ((-TH, -1), (TH, 1)):
            qa, qb = pa + NL * off, pb + NL * off
            quad(bm, uvl, [V(qa, .3), V(qb, .3), V(qb, H), V(qa, H)], [(a / 3, .1), (b / 3, .1), (b / 3, H / 3), (a / 3, H / 3)], 0, V(NL * sgn, 0))
    # plinth and coping along the stretch
    L_ = ub - ua; mid = at((ua + ub) / 2)
    box(wb, wuv, mid, WD_ * L_ / 2, NL * (TH + .04), 0, .3, 0)
    box(wb, wuv, mid, WD_ * L_ / 2, NL * (TH + .06), H, H + .1, 0)
    # pillars: at both ends and every ~4.2 m
    n = max(1, round(L_ / 4.2))
    for k in range(n + 1):
        box(wb, wuv, at(ua + L_ * k / n), WD_ * .24, NL * (TH + .08), 0, H + .22, 0)
wall = obj('pk_mur', bm, [BLUEP]); coping = obj('pk_piliers', wb, [WHITE])
# the bougainvillea over it (placed props: flowering ixora, raised behind the wall on the lot side)
rng_b = np.random.default_rng(7)
flowers = []
for u in np.arange(1.0, U[-1] - .8, 2.0):
    if g0 - 1.5 < u < g1 + 1.5 or rng_b.random() < .12: continue
    q = at(u) + NL * (TH + .9)
    flowers.append(['bush_ixora_free', round(float(q[0]), 2), round(float(rng_b.uniform(1.7, 2.2)), 2), round(float(q[1]), 2), round(float(rng_b.uniform(0, 6.28)), 2)])
json.dump([], open(OUT / 'palmiers.props.json', 'w'))          # (placed props sit on the ground, behind the wall: modelled below)
# ...as geometry: the project's flowering ixora (assets/plants/ixora.glb, its lod0), x2, standing 1 m up behind the wall
before = set(bpy.context.scene.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/plants/ixora.glb'))
new_objs = [o for o in bpy.context.scene.objects if o not in before]
# (2026-11-07 : lod1, 1 797 triangles au lieu de 6 994 : derrière le mur, vu de la route ; les 35 réunis en une pièce)
lod0 = [o for o in new_objs if o.type == 'MESH' and o.name.startswith('lod1')]
for o in new_objs:
    if o not in lod0: bpy.data.objects.remove(o)
for o in lod0:
    o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
bpy.ops.object.select_all(action='DESELECT')
for o in lod0: o.select_set(True)
bpy.context.view_layer.objects.active = lod0[0]; bpy.ops.object.join()
bush = bpy.context.view_layer.objects.active; bush.name = 'pk_bougainvillier'
bush_objs = []
for k, f in enumerate(flowers):
    o = bush if k == 0 else bpy.data.objects.new(f'pk_bougainvillier_{k}', bush.data)
    if k: bpy.context.scene.collection.objects.link(o)
    o.matrix_world = Matrix.Translation(V((f[1], f[3]), 1.0)) @ Matrix.Rotation(f[4], 4, 'Z') @ Matrix.Diagonal((3.0, 3.0, 3.3, 1))
    bush_objs.append(o)

# --- the gate: two posts, a closed sliding grille (grey steel bars in a tube frame), a rail -----------------------------
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
pa, pb = at(g0), at(g1); t = (pb - pa) / np.linalg.norm(pb - pa)
GH = 2.3
for p in (pa + t * .2, pb - t * .2):
    box(bm, uvl, p, t * .2, NL * .2, 0, GH + .25, 0)                              # posts
mid = (pa + pb) / 2; half = np.linalg.norm(pb - pa) / 2 - .45
for h0, h1 in ((.06, .14), (GH - .06, GH + .02), (1.05, 1.11)):                    # rails of the frame
    box(bm, uvl, mid, t * (half + .03), NL * .04, h0, h1, 0)
for s_ in (-1, 1):
    box(bm, uvl, mid + t * s_ * half, t * .04, NL * .04, .06, GH + .02, 0)
for u in np.arange(-half + .12, half - .06, .13):                                  # the bars, 2 cm square, spear tops
    c = mid + t * u
    box(bm, uvl, c, t * .011, NL * .011, .1, GH + .12, 0)
box(bm, uvl, mid, t * (half + 3), NL * .04, 0, .05, 0)                             # the rail
gate = obj('pk_portail', bm, [GREY])

# --- the promenade in front of the wall: paved (named as the tiles' sidewalks), steel balls along its curb, benches ---
PROM = np.array(P['promenade']); PC = np.array(P['promenade_curb'])
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
vs = [bm.verts.new(V(p, .2)) for p in PROM]
f = bm.faces.new(vs)
bmesh.ops.triangulate(bm, faces=[f], quad_method='BEAUTY', ngon_method='EAR_CLIP')
for face in bm.faces:
    for l in face.loops: l[uvl].uv = (l.vert.co.x / 3, l.vert.co.y / 3)
    face.normal_update()
    if face.normal.z < 0: face.normal_flip()
mid_ = PROM.mean(0)
for a_, b_ in zip(PC[:-1], PC[1:]):                                                 # its curb face on the road
    quad(bm, uvl, [V(a_, .046), V(b_, .046), V(b_, .2), V(a_, .2)], [(0, 0), (1, 0), (1, .15), (0, .15)], 0, V((a_ + b_) / 2 - mid_, 0) * -1)
prom = obj('sidewalks_promenade', bm, [SIDEWALK])
bs = bmesh.new()
CU = np.r_[0, np.cumsum(np.linalg.norm(np.diff(PC, axis=0), axis=1))]
WD = np.array(P['wall'][-1]) - np.array(P['wall'][0]); WD /= np.linalg.norm(WD)
for u in np.arange(1.5, CU[-1] - 1, 2.5):
    i = int(np.clip(np.searchsorted(CU, u) - 1, 0, len(CU) - 2)); tt = (u - CU[i]) / (CU[i + 1] - CU[i])
    c = PC[i] + (PC[i + 1] - PC[i]) * tt
    inward = NL * -1 if np.dot(np.array(P['wall'][0]) - c, -NL) > 0 else NL     # from the curb toward the wall
    c = c + inward * .6
    bmesh.ops.create_uvsphere(bs, u_segments=12, v_segments=8, radius=0.23, matrix=Matrix.Translation(V(c, .2 + .21)))
balls = obj('pk_boules_inox', bs, [INOX])
bb = bmesh.new(); bbl = bb.loops.layers.uv.verify()
for u in np.arange(8, np.linalg.norm(np.array(P['wall'][-1]) - np.array(P['wall'][0])) - 4, 14):
    if g0 - 3 < u < g1 + 3: continue
    c = at(u) - NL * 2.2                                                           # 2.2 m in front of the wall
    for d in (-.6, .6):
        box(bb, bbl, c + WD * d, WD * .16, NL * .21, .2, .62, 0)
    box(bb, bbl, c, WD * .85, NL * .25, .62, .74, 0)
benches = obj('pk_bancs', bb, [STONE])

def export(objs, path):
    for o in bpy.context.scene.objects: o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_image_format='AUTO')
    print('written', path, os.path.getsize(path) // 1024, 'ko')


# (2026-11-07) buissons laissés en copies liées (fichier léger), lod1 : le regroupement au chargement est 4x plus léger
ground = [asph, lines, strips, wall, coping, gate, prom, balls, benches] + bush_objs
export(ground, OUT / 'parking.glb')
for o in ground: bpy.data.objects.remove(o)

# --- cars ---------------------------------------------------------------------------------------------------------------
placed = []
def place(url, stall, flip, name):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(url))
    new = [o for o in bpy.context.scene.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:
        o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
    for o in new:
        if o.type != 'MESH': bpy.data.objects.remove(o)
    co = np.array([v.co[:] for o in meshes for v in o.data.vertices])
    lo, hi = co.min(0), co.max(0)
    long_y = (hi[1] - lo[1]) >= (hi[0] - lo[0])            # car's length along Blender y?
    c = (lo + hi) / 2
    s = P['stalls'][stall]; q = np.array(s['q'])
    depth = q[3] - q[0]; depth /= np.linalg.norm(depth)  # stall depth direction (game x, z)
    if flip: depth = -depth
    yaw = math.atan2(-depth[1], depth[0])               # Blender: game z -> -y
    pre = Matrix.Rotation(-math.pi / 2, 4, 'Z') if long_y else Matrix.Identity(4)   # length along +x first
    M = Matrix.Translation(V(s['c'], -lo[2])) @ Matrix.Rotation(yaw, 4, 'Z') @ pre @ Matrix.Translation(Vector((-c[0], -c[1], 0)))
    for o in meshes:
        o.data.transform(M); o.name = name
    placed.extend(meshes)

cov = ROOT / 'assets/parking_megarama/covered_car.glb'
for k, i in enumerate(P['covered']): place(cov, i, bool(k % 2), f'bachee_{k}')
for k, c in enumerate(P['cars']): place(ROOT / c['url'], c['stall'], c['flip'], f'voiture_{k}')
# (2026-11-07) matériaux identiques fusionnés (chaque import en refaisait une copie : 116 matériaux pour 34 voitures)
# puis toutes les voitures en une seule pièce
def signature(m):
    if not m or not m.use_nodes: return ('none', m.name if m else '')
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    imgs = tuple(sorted(n.image.name for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image))
    vals = tuple(round(v, 3) for v in b.inputs['Base Color'].default_value) + (round(b.inputs['Metallic'].default_value, 3),
        round(b.inputs['Roughness'].default_value, 3), round(b.inputs['Alpha'].default_value, 3)) if b else ()
    return (imgs, vals, m.blend_method if hasattr(m, 'blend_method') else '', m.use_backface_culling)
# images identiques (chaque import en refait une copie) : une seule, d'après le contenu
import hashlib
img_canon = {}
for im in list(bpy.data.images):
    if not im.has_data and im.source == 'FILE':
        try: im.reload()
        except Exception: pass
    try: key = hashlib.sha1(bytes(memoryview(im.pixels[:].__class__ and __import__('array').array('f', im.pixels[:])))).hexdigest() + f'{im.size[0]}x{im.size[1]}'
    except Exception: continue
    keep = img_canon.setdefault(key, im)
    if keep is not im: im.user_remap(keep)
print('images des voitures :', len(set(img_canon.values())))
canon = {}
for o in placed:
    for slot in o.material_slots:
        if slot.material:
            slot.material = canon.setdefault(signature(slot.material), slot.material)
print('matériaux des voitures :', len({id(m) for o in placed for s_ in o.material_slots for m in [s_.material] if m}))
bpy.ops.object.select_all(action='DESELECT')
for o in placed: o.select_set(True)
bpy.context.view_layer.objects.active = placed[0]; bpy.ops.object.join()
car = bpy.context.view_layer.objects.active; car.name = 'voitures_parking'
# matériaux unis et opaques (sans texture) : leur couleur écrite dans les sommets, un seul matériau partagé
def plain(m):
    if not m or not m.use_nodes: return None
    if any(n.type == 'TEX_IMAGE' and n.image for n in m.node_tree.nodes): return None
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b or b.inputs['Alpha'].default_value < 0.999 or b.inputs['Base Color'].is_linked: return None
    return tuple(b.inputs['Base Color'].default_value)
me = car.data
col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
shared = bpy.data.materials.new('voitures_unies'); shared.use_nodes = True
sb = shared.node_tree.nodes['Principled BSDF']; sb.inputs['Roughness'].default_value = 0.45; sb.inputs['Metallic'].default_value = 0.2
ca = shared.node_tree.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
shared.node_tree.links.new(ca.outputs['Color'], sb.inputs['Base Color'])
car.data.materials.append(shared); si = len(car.data.materials) - 1
colors = [plain(m) for m in car.data.materials]
for poly in me.polygons:
    c = colors[poly.material_index] if poly.material_index < len(colors) else None
    for li in poly.loop_indices: col.data[li].color = c if c else (1, 1, 1, 1)
    if c: poly.material_index = si
bpy.ops.object.material_slot_remove_unused()
print('matériaux des voitures après couleurs aux sommets :', len(car.data.materials))
placed = [car]
export(placed, OUT / 'voitures.glb')
