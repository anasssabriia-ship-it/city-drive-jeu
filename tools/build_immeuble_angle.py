"""The white corner building with turquoise balcony bands of the user's
picture tools/reality/sources/models8/immeuble_angle.jpeg, at real size
(layout and textures: tools/prep_immeuble_angle_tex.py, its layout.json):
  - two wings meeting at the corner (the GALLERY with the red ring): the
    left one 45 m (the GALLERY bay, the big arched tower, the BMCI bank,
    Pizza Hut, the small arched tower), 12.5 m high; the right one 55 m
    (the second GALLERY front, the pharmacy, a door, the stepped white end
    with its fins), 10.4 m high;
  - the turquoise balcony bands at three levels per wing (1.1 m tall, their
    nose rounded underneath, 1.25 m out), red geraniums on some of them as
    3D flower masses over a green bed;
  - the white fins between the bays: rounded ribs 1.45 m out, sloping out
    to 2.3 m at their foot on the sidewalk; the corner's own fin;
  - the arched towers: their shaft (the picture's recessed balconies), a
    half-round head with the fan window standing over the roof, the pillars
    down to the sidewalk;
  - the windows between the bands and the shop fronts (set back 0.35 m
    under the first band): straightened crops of the picture, bay by bay;
  - on the roofs: parapets, pergolas, the glazed penthouses, a railing.
Model frame (Blender, z up, metres): the corner's foot at the origin; the
wings along layout DIR['L'] / DIR['R'] (the picture's camera frame: it looks
along +y), their fronts facing the camera. Hidden sides: plain walls.

    blender -b --python tools/build_immeuble_angle.py -- <out.glb> [--render shot.png]
--render: <shot>_pic.png from the picture's solved camera, <shot>_blend.png
(50/50 with the picture), <shot>_air.png (3/4 aerial).
"""
import sys, os, math, json, random
import bpy, bmesh
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
TEX = os.path.abspath('assets/models8/immeuble_angle')
LAY = json.load(open(os.path.join(TEX, 'layout.json')))
UP = Vector((0, 0, 1))
bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
DIR = {k: Vector(v) for k, v in LAY['DIR'].items()}
NRM = {k: Vector(v) for k, v in LAY['NORMAL'].items()}
LEN, LEVELS = LAY['LEN'], LAY['LEVELS']
DEPTH = 14.0
SET = LAY['SHOP_SET']


def P(wing, s, w, z):
    return DIR[wing] * s + NRM[wing] * w + UP * z


def left_end(wing, s0, s1):
    """The panel's picture-left end first (the left wing runs leftward in the picture)."""
    return (s1, s0) if wing == 'L' else (s0, s1)


# --- Mesh helpers ----------------------------------------------------------------------------------
meshes, MATS = {}, {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, tile=(3.0, 1.9), want=None):
    bm = bm_of(key)
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    if want is not None and f.normal.dot(Vector(want)) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    if uvs is None:
        nn = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(nn.z) > 0.7: uv = (c.x / 4, c.y / 4)
            else:
                h = Vector((-nn.y, nn.x, 0))
                h = h.normalized() if h.length > 1e-6 else Vector((1, 0, 0))
                uv = ((c.x * h.x + c.y * h.y) / tile[0], c.z / tile[1])
            l[lay].uv = uv
    else:
        at_ = dict(zip(vs, uvs))
        for l in f.loops: l[lay].uv = at_[l.vert]
    return f


def panel(key, wing, s0, s1, z0, z1, w):
    """A picture panel on the front (its texture: picture-left end at u = 0)."""
    a, b = left_end(wing, s0, s1)
    face(key, [P(wing, a, w, z0), P(wing, b, w, z0), P(wing, b, w, z1), P(wing, a, w, z1)],
         uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=NRM[wing])


def quad(key, wing, s0, s1, w0, w1, z0, z1):
    """A box in the wing's frame (s along, w out, z up)."""
    v = [P(wing, s, w, z) for z in (z0, z1) for w in (w0, w1) for s in (s0, s1)]
    ctr = sum(v, Vector()) / 8
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        q = [v[i] for i in f]
        face(key, q, want=sum(q, Vector()) / 4 - ctr)


def sweep(key, wing, s0, s1, profile, u_len, caps=None):
    """A profile [(w, z)...] swept along a wing from s0 to s1 (caps: material of its ends)."""
    lens = [0.0]
    for (w0, z0), (w1, z1) in zip(profile, profile[1:]): lens.append(lens[-1] + math.hypot(w1 - w0, z1 - z0))
    tot = lens[-1] or 1
    for k in range(len(profile) - 1):
        (wa, za), (wb, zb) = profile[k], profile[k + 1]
        q = [P(wing, s0, wa, za), P(wing, s1, wa, za), P(wing, s1, wb, zb), P(wing, s0, wb, zb)]
        out = NRM[wing] * (zb - za) - UP * (wb - wa)
        if out.length < 1e-9: continue
        face(key, q, uvs=[(s0 / u_len, lens[k] / tot), (s1 / u_len, lens[k] / tot), (s1 / u_len, lens[k + 1] / tot), (s0 / u_len, lens[k + 1] / tot)],
             want=out)
    if caps:
        for s, sgn in ((s0, -1), (s1, 1)):
            face(caps, [P(wing, s, w, z) for w, z in profile], want=DIR[wing] * sgn)


def load(name):
    img = bpy.data.images.load(os.path.join(TEX, name)); img.pack()
    return img


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0: b.inputs['Specular IOR Level'].default_value = 0.2
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = load(tex)
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


MATS['wall'] = mat('ia_wall', tex='plaster.jpg', rough=0.9)
MATS['fin'] = mat('ia_wall_fin', tex='plaster.jpg', rough=0.85)
MATS['soffit'] = mat('ia_wall_soffit', (0.78, 0.77, 0.74), 0.9)
MATS['band'] = mat('ia_band', tex='band.jpg', rough=0.55)
MATS['bandcap'] = mat('ia_band_end', (0.25, 0.66, 0.78), 0.55)
MATS['bed'] = mat('ia_planter_leaves', (0.10, 0.22, 0.06), 0.95)
MATS['flower'] = mat('ia_planter_flowers', (0.62, 0.03, 0.04), 0.9)
MATS['flower2'] = mat('ia_planter_flowers2', (0.85, 0.08, 0.08), 0.9)
MATS['roof'] = mat('ia_roof', (0.66, 0.65, 0.62), 0.95)
MATS['rail'] = mat('ia_railing', (0.82, 0.83, 0.84), 0.4, 0.6)
MATS['pergola'] = mat('ia_pergola', (0.86, 0.84, 0.79), 0.8)
MATS['penthouse'] = mat('ia_glass_penthouse', tex='penthouse.jpg', rough=0.2)
MATS['plinth'] = mat('ia_plinth', (0.80, 0.78, 0.74), 0.9)
for f in sorted(os.listdir(TEX)):
    if f.startswith(('shop_', 'win_', 'tower')) and f.endswith('.jpg'):
        MATS[f[:-4]] = mat('ia_' + f[:-4] + ('_glass' if f.startswith('shop_') else ''), tex=f, rough=0.5)

TOWERS = LAY['TOWERS'].get('L', [])
TW = LAY['TOWER_W']
in_tower = lambda wing, s: wing == 'L' and any(a - 0.05 <= s <= b + 0.05 for a, b, _ in TOWERS)

# --- Walls, shop fronts, windows --------------------------------------------------------------------
for wing in ('L', 'R'):
    lv = LEVELS[wing]; G = lv['bands'][0][0]; top = lv['top']; Lw = LEN[wing]
    # the upper front (plaster), its ground floor set back, the soffit between
    face('wall', [P(wing, 0, 0, G), P(wing, Lw, 0, G), P(wing, Lw, 0, top), P(wing, 0, 0, top)], want=NRM[wing])
    face('soffit', [P(wing, 0, -SET, G), P(wing, Lw, -SET, G), P(wing, Lw, 0, G), P(wing, 0, 0, G)], want=-UP)
    face('wall', [P(wing, 0, -SET, 0), P(wing, Lw, -SET, 0), P(wing, Lw, -SET, G), P(wing, 0, -SET, G)], want=NRM[wing])
    for name, s0, s1 in LAY['SHOPS'].get(wing, []):
        panel(name, wing, s0, s1, 0.0, G, -SET + 0.02)
    if wing == 'R':
        face('plinth', [P(wing, 30.6, -SET + 0.03, 0), P(wing, Lw, -SET + 0.03, 0), P(wing, Lw, -SET + 0.03, 0.5), P(wing, 30.6, -SET + 0.03, 0.5)], want=NRM[wing])
    # windows, between a band's top and the next one's bottom
    for kind, s0, s1 in LAY['BAYS'][wing]:
        for fl in (1, 2):
            z0, z1 = lv['bands'][fl - 1][1], lv['bands'][fl][0]
            if kind == 'east':
                # (the east end's narrow bays: the picture's bay, one per 4.5 m)
                n = max(1, round((s1 - s0) / 4.5)); step = (s1 - s0) / n
                for i in range(n):
                    panel(f'win_east_{fl}', wing, s0 + i * step + 0.1, s0 + (i + 1) * step - 0.1, z0, z1, 0.02)
            else:
                panel(f'win_{kind}_{fl}', wing, s0, s1, z0, z1, 0.02)

# --- The balcony bands, the flowers ----------------------------------------------------------------------
def band_profile(z0, z1):
    h = z1 - z0
    return [(0.0, z0), (0.85, z0), (1.12, z0 + 0.14 * h), (1.25, z0 + 0.42 * h), (1.25, z1 - 0.1), (1.16, z1), (0.0, z1)]


for wing in ('L', 'R'):
    lv = LEVELS[wing]; Lw = LEN[wing]
    cuts = sorted([(a, b) for a, b, _ in TOWERS]) if wing == 'L' else []
    spans, cur = [], 0.0
    for a, b in cuts:
        spans.append((cur, a)); cur = b
    spans.append((cur, Lw))
    for z0, z1 in lv['bands']:
        for a, b in spans:
            if b - a > 0.3: sweep('band', wing, a, b, band_profile(z0, z1), u_len=4.4, caps='bandcap')

rnd = random.Random(7)
for wing in ('L', 'R'):
    lv = LEVELS[wing]
    for level, s0, s1 in LAY['FLOWERS'].get(wing, []):
        zt = lv['bands'][level][1]
        # the planter's bed (dark leaves), then the geranium heads over it
        sweep('bed', wing, s0 + 0.1, s1 - 0.1, [(1.1, zt), (1.1, zt + 0.22), (0.95, zt + 0.32), (0.45, zt + 0.32), (0.35, zt + 0.2), (0.35, zt)], u_len=2.0)
        n = int((s1 - s0) * 7)
        bm = None
        for i in range(n):
            s = rnd.uniform(s0 + 0.2, s1 - 0.2)
            key = 'flower' if rnd.random() < 0.6 else 'flower2'
            bm = bm_of(key)
            r = rnd.uniform(0.09, 0.16)
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
            c = P(wing, s, rnd.uniform(0.45, 1.05), zt + 0.3 + rnd.uniform(0.0, 0.12))
            for v in res['verts']:
                v.co.z *= 0.75; v.co += c

# --- Fins -------------------------------------------------------------------------------------------------------
def fin(wing, s, half, top, z_knee, d_top=1.35, d_foot=1.95, n=8):
    """A rounded rib: depth d_top above z_knee, sloping out to d_foot at its foot."""
    def ring(dep, z):
        pts = [P(wing, s - half, 0, z)]
        for k in range(n + 1):
            a = math.pi * k / n
            pts.append(P(wing, s - half * math.cos(a), dep - half + half * math.sin(a), z))
        pts.append(P(wing, s + half, 0, z))
        return pts
    rings = [ring(d_foot, 0.0), ring(d_foot, 0.45), ring(d_top, z_knee), ring(d_top, top)]
    for ra, rb in zip(rings, rings[1:]):
        for k in range(len(ra) - 1):
            q = [ra[k], ra[k + 1], rb[k + 1], rb[k]]
            face('fin', q, uvs=[(k * 0.08, ra[k].z / 1.9), ((k + 1) * 0.08, ra[k].z / 1.9), ((k + 1) * 0.08, rb[k].z / 1.9), (k * 0.08, rb[k].z / 1.9)],
                 want=(q[0] + q[1]) / 2 - P(wing, s, 0.2, ra[k].z))
    face('fin', rings[-1], want=UP)


for wing in ('L', 'R'):
    lv = LEVELS[wing]
    for s, half in LAY['FINS'][wing]:
        if wing == 'L' and s < 0.01: continue          # (the corner's fin: below)
        fin(wing, s, half, lv['top'] + 0.5, lv['bands'][0][1])
# the corner's fin: a round column on the bisector, up past the higher wing
bis = (NRM['L'] + NRM['R']).normalized()
r, n = 0.62, 20
for k in range(n):
    a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
    c = bis * 1.0
    q0 = c + Vector((math.cos(a0), math.sin(a0), 0)) * r; q1 = c + Vector((math.cos(a1), math.sin(a1), 0)) * r
    ztop = LEVELS['L']['top'] + 0.9
    face('fin', [q0, q1, q1 + UP * ztop, q0 + UP * ztop], uvs=[(k / n, 0), ((k + 1) / n, 0), ((k + 1) / n, ztop / 1.9), (k / n, ztop / 1.9)],
         want=Vector((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0)))
face('fin', [bis * 1.0 + Vector((math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n), 0)) * r + UP * (LEVELS['L']['top'] + 0.9) for k in range(n)], want=UP)

# --- The arched towers --------------------------------------------------------------------------------------
for i, (s0, s1, shaft_top) in enumerate(TOWERS):
    wing = 'L'; G = LEVELS[wing]['bands'][0][0]
    half = (s1 - s0) / 2; sm = (s0 + s1) / 2
    panel(f'tower{i}_shaft', wing, s0, s1, G, shaft_top, TW)
    k = 16
    pts, uv = [], []
    for j in range(k + 1):
        a = math.pi * j / k
        u = -half * math.cos(a)                      # (s offset, picture-left end = larger s on L)
        pts.append(P(wing, sm - u, TW, shaft_top + half * math.sin(a)))
        uv.append(((u + half) / (2 * half), math.sin(a)))
    face(f'tower{i}_fan', pts, uvs=uv, want=NRM[wing])
    # the head's rim going back over the roof, its back
    back = -4.0
    for j in range(k):
        a0, a1 = math.pi * j / k, math.pi * (j + 1) / k
        pa = (sm + half * math.cos(a0), shaft_top + half * math.sin(a0)); pb = (sm + half * math.cos(a1), shaft_top + half * math.sin(a1))
        q = [P(wing, pa[0], TW, pa[1]), P(wing, pb[0], TW, pb[1]), P(wing, pb[0], back, pb[1]), P(wing, pa[0], back, pa[1])]
        face('fin', q, want=P(wing, (pa[0] + pb[0]) / 2 - sm, 0, (pa[1] + pb[1]) / 2 - shaft_top))
    face('wall', [P(wing, sm + half * math.cos(math.pi * j / k), back, shaft_top + half * math.sin(math.pi * j / k)) for j in range(k + 1)], want=-NRM[wing])
    # the shaft's sides, and the pillars down to the sidewalk at its edges
    for s in (s0, s1):
        sg = 1 if s == s1 else -1
        face('wall', [P(wing, s, 0, G), P(wing, s, TW, G), P(wing, s, TW, shaft_top), P(wing, s, 0, shaft_top)], want=DIR[wing] * sg)
        quad('fin', wing, s - 0.25 if sg > 0 else s, s if sg > 0 else s + 0.25, -SET, TW, 0.0, G)
    # a frame round the fan
    for j in range(k):
        a0, a1 = math.pi * j / k, math.pi * (j + 1) / k
        ro, ri = half, half - 0.28
        q = [P(wing, sm + ro * math.cos(a0), TW + 0.06, shaft_top + ro * math.sin(a0)), P(wing, sm + ro * math.cos(a1), TW + 0.06, shaft_top + ro * math.sin(a1)),
             P(wing, sm + ri * math.cos(a1), TW + 0.06, shaft_top + ri * math.sin(a1)), P(wing, sm + ri * math.cos(a0), TW + 0.06, shaft_top + ri * math.sin(a0))]
        face('fin', q, want=NRM[wing])

# --- Roofs, hidden sides ------------------------------------------------------------------------------------
for wing in ('L', 'R'):
    lv = LEVELS[wing]; top = lv['top']; Lw = LEN[wing]
    face('roof', [P(wing, 0, 0, top), P(wing, Lw, 0, top), P(wing, Lw, -DEPTH, top), P(wing, 0, -DEPTH, top)], want=UP)
    face('wall', [P(wing, 0, -DEPTH, 0), P(wing, Lw, -DEPTH, 0), P(wing, Lw, -DEPTH, top), P(wing, 0, -DEPTH, top)], want=-NRM[wing])
    face('wall', [P(wing, Lw, -SET, 0), P(wing, Lw, -DEPTH, 0), P(wing, Lw, -DEPTH, top), P(wing, Lw, 0, top)], want=DIR[wing])
    face('wall', [P(wing, Lw, -SET, 0), P(wing, Lw, 0, G := lv['bands'][0][0]), P(wing, Lw, 0, top), P(wing, Lw, -SET, top)], want=DIR[wing]) if False else None
    # the parapet, set back a little
    quad('wall', wing, 0.0, Lw, -0.5, -0.2, top, top + 0.45)
# (the right wing's roof is lower: the left wing's side wall over it is the left wing's end at s = 0, hidden by
# the corner's column at the front; its back part shows over the right roof)
face('wall', [P('L', 0, -DEPTH, LEVELS['R']['top']), P('L', 0, -0.0, LEVELS['R']['top']), P('L', 0, 0, LEVELS['L']['top']), P('L', 0, -DEPTH, LEVELS['L']['top'])], want=-DIR['L'])

TOPR = LEVELS['R']['top']; TOPL = LEVELS['L']['top']
# railing along the right roof
for z in (TOPR + 0.6, TOPR + 1.05):
    sweep('rail', 'R', 1.0, 34.0, [(-0.6, z - 0.04), (-0.6, z + 0.04), (-0.68, z + 0.04), (-0.68, z - 0.04), (-0.6, z - 0.04)], u_len=2.0)
for s in range(1, 35, 2):
    quad('rail', 'R', s - 0.03, s + 0.03, -0.68, -0.6, TOPR, TOPR + 1.1)


def pergola(wing, s, half, w0, w1, base):
    for u in (-half, half):
        for w in (w0, w1):
            quad('pergola', wing, s + u - 0.15, s + u + 0.15, w - 0.15, w + 0.15, base, base + 2.6)
    for w in (w0, w1):
        quad('pergola', wing, s - half - 0.5, s + half + 0.5, w - 0.12, w + 0.12, base + 2.6, base + 2.9)
    k = int(half * 2 / 0.6)
    for i in range(k + 1):
        ss = s - half + i * (2 * half / k)
        quad('pergola', wing, ss - 0.06, ss + 0.06, w1 - 0.6, w0 + 0.6, base + 2.9, base + 3.1)


pergola('L', 30.5, 3.0, -2.0, -4.6, TOPL)
pergola('L', 14.0, 3.4, -2.2, -4.8, TOPL)
pergola('R', 49.0, 3.0, -1.6, -4.2, TOPR)


def block(wing, s0, s1, w0, w1, z0, z1, key_front):
    face(key_front, [P(wing, s0, w0, z0), P(wing, s1, w0, z0), P(wing, s1, w0, z1), P(wing, s0, w0, z1)],
         uvs=[(0, 0), (1, 0), (1, 1), (0, 1)] if key_front == 'penthouse' else None, want=NRM[wing])
    face('wall', [P(wing, s0, w1, z0), P(wing, s1, w1, z0), P(wing, s1, w1, z1), P(wing, s0, w1, z1)], want=-NRM[wing])
    for s, sg in ((s0, -1), (s1, 1)):
        face(key_front, [P(wing, s, w0, z0), P(wing, s, w1, z0), P(wing, s, w1, z1), P(wing, s, w0, z1)],
             uvs=[(0, 0), (0.35, 0), (0.35, 1), (0, 1)] if key_front == 'penthouse' else None, want=DIR[wing] * sg)
    face('roof', [P(wing, s0, w0, z1), P(wing, s1, w0, z1), P(wing, s1, w1, z1), P(wing, s0, w1, z1)], want=UP)


block('R', 4.0, 17.0, -1.6, -8.5, TOPR, TOPR + 2.7, 'penthouse')
block('R', 19.0, 26.0, -2.5, -8.0, TOPR, TOPR + 2.3, 'wall')
block('R', 27.0, 33.0, -1.8, -6.0, TOPR, TOPR + 1.9, 'penthouse')
block('L', 1.0, 4.0, -2.5, -7.0, TOPL, TOPL + 1.6, 'wall')

# --- Objects ------------------------------------------------------------------------------------------------------
root = bpy.data.objects.new('immeuble_angle', None); coll.objects.link(root)
for key, bm in meshes.items():
    me = bpy.data.meshes.new('ia_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('ia_' + key, me); coll.objects.link(o); o.parent = root
meshes.clear()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG')
nf = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print('written', out, nf, 'faces,', os.path.getsize(out) // 1000, 'kB')

if RENDER:
    sc = bpy.context.scene
    gm = bpy.data.meshes.new('g'); gb = bmesh.new()
    gb.faces.new([gb.verts.new(v) for v in ((-120, -90, -0.02), (120, -90, -0.02), (120, 120, -0.02), (-120, 120, -0.02))]); gb.to_mesh(gm)
    go = bpy.data.objects.new('ground', gm); coll.objects.link(go); gm.materials.append(mat('g', (0.62, 0.6, 0.57), 0.95))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 3.2; sun.rotation_euler = (0.85, 0.15, 0.35)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    names = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in names else 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'Standard'
    base = os.path.splitext(os.path.abspath(RENDER))[0]
    CAM = LAY['CAM']
    fwd = Vector((math.cos(CAM['yaw']) * math.cos(CAM['pitch']), math.sin(CAM['yaw']) * math.cos(CAM['pitch']), -math.sin(CAM['pitch'])))
    # the picture's camera
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.lens = CAM['f_px'] / CAM['W'] * 36
    cam.location = Vector(CAM['C'])
    cam.rotation_euler = fwd.to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = CAM['W'] // 2, CAM['H'] // 2
    sc.render.filepath = base + '_pic.png'
    bpy.ops.render.render(write_still=True)
    # a 3/4 aerial
    cam.data.lens = 22
    eye, tgt = Vector((14, -48, 34)), Vector((0, 16, 2))
    cam.location = eye; cam.rotation_euler = (tgt - eye).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 1200, 800
    sc.render.filepath = base + '_air.png'
    bpy.ops.render.render(write_still=True)
    print('rendered', base)
