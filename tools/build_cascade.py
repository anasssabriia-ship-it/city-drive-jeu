"""The Cascade restaurant's frontage, after the user's picture
tools/reality/sources/models6/cascade.jpeg (textures and plant cards:
tools/prep_cascade_tex.py), at real size:
  - the white wooden portico over the entrance: two panelled square posts,
    a planked frieze, a pitched roof running back, its gable to the street
    with the « CASCADE » black 3D letters and the round logo, a lamp under
    the eaves;
  - the white picket gate between its posts, the threshold slab;
  - the long low white wall either side, its tapered white posts and two
    blue round rails between them;
  - the planting behind it (the picture's leaves: crossed leaf cards over
    dark cores, the picture's planting cut out as cards), a yellow croton;
  - two white square planters with their leaf relief (the picture's),
    round dark clipped shrubs in them;
  - the second, smaller white pavilion further along (flat roof, posts).
Model coordinates: x along the street (the far end, as in the picture, to
-x), y back from the wall's street face (y = 0), z up.

    blender -b --python tools/build_cascade.py -- <out.glb> [--render shot.png]

--render: a picture from the user's viewpoint (Cycles), the pavement drawn
for it only.
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
TEX = os.path.abspath('assets/models6/cascade')
RNG = np.random.default_rng(5)
UP = Vector((0, 0, 1))
FONT = '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf'

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection


# --- Helpers (as tools/build_cabestan.py) ------------------------------------------------------------
def load(path):
    img = bpy.data.images.load(path); img.pack()
    return img


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, alpha=False, cull=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = cull
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0:
        b.inputs['Specular IOR Level'].default_value = 0.2
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
    return m


meshes, MATS = {}, {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, tile=1.0, want=None):
    bm = bm_of(key)
    vs = [bm.verts.new(Vector(p)) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    if want is not None and f.normal.dot(Vector(want)) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    if uvs is None:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > 0.7: uv = (c.x, c.y)
            else:
                hh = Vector((n.x, n.y, 0)).normalized()
                uv = (c.x * -hh.y + c.y * hh.x, c.z)
            l[lay].uv = (uv[0] / tile, uv[1] / tile)
    else:
        at = dict(zip(vs, uvs))
        for l in f.loops: l[lay].uv = at[l.vert]
    return f


def box(key, x0, x1, y0, y1, z0, z1, tile=1.0, skip=()):
    v = [Vector((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    ctr = sum(v, Vector()) / 8
    for k, f in enumerate(((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))):
        if k in skip: continue                   # (0 bottom, 1 top, 2 front -y, 3 back, 4 -x, 5 +x)
        q = [v[i] for i in f]
        face(key, q, tile=tile, want=sum(q, Vector()) / 4 - ctr)


def tapered(key, x, y, z0, z1, w0, w1, d0, d1, tile=1.0, uvq=None):
    """A post narrowing upward: w (along x), d (along y), its front face's uvs uvq (4)."""
    lo = [Vector((x + a * w0 / 2, y + b * d0 / 2, z0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hi = [Vector((x + a * w1 / 2, y + b * d1 / 2, z1)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    c = Vector((x, y, (z0 + z1) / 2))
    for i in range(4):
        j = (i + 1) % 4
        q = [lo[i], lo[j], hi[j], hi[i]]
        face(key, q, uvs=uvq if (i == 0 and uvq) else None, tile=tile, want=sum(q, Vector()) / 4 - c)
    face(key, hi, tile=tile, want=UP)


def bar(key, a, b, r=0.02, seg=10):
    ax = (b - a); ax.normalize()
    side = ax.cross(UP); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(ax).normalized()
    ring = lambda c: [c + (side * math.cos(2 * math.pi * i / seg) + up * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]
    r0, r1 = ring(a), ring(b)
    for i in range(seg):
        j = (i + 1) % seg
        face(key, [r0[i], r0[j], r1[j], r1[i]], uvs=[(i / seg, 0), ((i + 1) / seg, 0), ((i + 1) / seg, 1), (i / seg, 1)],
             want=(r0[i] + r0[j]) / 2 - a)


def clumps(key, x0, x1, y0, y1, z0, z1, r=(0.3, 0.6), density=3.0, core=True, shell=False):
    """A foliage mass: a dark core, clumps of three crossed leaf cards over its
    surface toward the street (leaves_<key>.png); shell: all round (a shrub)."""
    leaf = 'leaves_' + key
    if leaf not in MATS:
        MATS[leaf] = mat('cas_' + leaf, (1, 1, 1), 0.85, tex=load(os.path.join(TEX, leaf + '.png')), alpha=True, cull=False)
    m = (r[0] + r[1]) / 2 * 0.55
    if core:
        box('core', x0 + m, x1 - m, y0 + m, y1 - (0 if not shell else m), z0, max(z0 + 0.1, z1 - m))
    dst = bm_of(leaf); lay = dst.loops.layers.uv.verify()
    area = (x1 - x0) * (z1 - z0) + 2 * (y1 - y0) * (z1 - z0) + (x1 - x0) * (y1 - y0) * (2 if shell else 1)
    n = int(area / (((r[0] + r[1]) / 2) ** 2) * density) + 4
    for _ in range(n):
        side = RNG.choice(5, p=[0.4, 0.25, 0.12, 0.12, 0.11] if shell else [0.55, 0.15, 0.15, 0.15, 0.0])
        rr = RNG.uniform(*r)
        if side == 0: c = Vector((RNG.uniform(x0, x1), y0 + RNG.uniform(-0.1, 0.3) * rr, RNG.uniform(z0, z1)))
        elif side == 1: c = Vector((RNG.uniform(x0, x1), RNG.uniform(y0, y1), z1 + RNG.uniform(-0.2, 0.1) * rr))
        elif side == 2: c = Vector((x0 + RNG.uniform(-0.1, 0.3) * rr, RNG.uniform(y0, y1), RNG.uniform(z0, z1)))
        elif side == 3: c = Vector((x1 - RNG.uniform(-0.1, 0.3) * rr, RNG.uniform(y0, y1), RNG.uniform(z0, z1)))
        else: c = Vector((RNG.uniform(x0, x1), y1 - RNG.uniform(-0.1, 0.3) * rr, RNG.uniform(z0, z1)))
        base = Matrix.Rotation(RNG.uniform(0, math.pi), 4, 'Z') @ Matrix.Rotation(RNG.uniform(-0.4, 0.4), 4, 'X')
        flip = RNG.random() < 0.5
        for R3 in (Matrix.Identity(4), Matrix.Rotation(math.pi / 3, 4, 'Z'), Matrix.Rotation(math.pi / 2, 4, 'X')):
            M = base @ R3
            q = [c + (M @ Vector((a, 0, b))).to_3d() * rr for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            q = [Vector((p.x, p.y, max(p.z, z0 - 0.02))) for p in q]
            f = dst.faces.new([dst.verts.new(p) for p in q])
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
            if flip: uv = [(1 - a, b) for a, b in uv]
            for l, t in zip(f.loops, uv): l[lay].uv = t


def ball(key, c, r, rz):
    """A clipped shrub: a lumpy ball (its texture the picture's leaves)."""
    bm_ = bmesh.new()
    bmesh.ops.create_icosphere(bm_, subdivisions=3, radius=1.0)
    for v in bm_.verts:
        p = v.co
        k = 1 + 0.07 * math.sin(p.x * 11 + p.y * 7) + 0.06 * math.sin(p.z * 13 + p.x * 5) + RNG.uniform(-0.03, 0.03)
        v.co = c + Vector((p.x * r, p.y * r, max(p.z, -0.6) * rz)) * k
    dst = bm_of(key); lay = dst.loops.layers.uv.verify()
    vm = {v: dst.verts.new(v.co) for v in bm_.verts}
    for f in bm_.faces:
        nf = dst.faces.new([vm[v] for v in f.verts])
        for l in nf.loops:
            d = (l.vert.co - c)
            l[lay].uv = ((math.atan2(d.y, d.x) / math.pi + 1) * 1.5, d.z / 0.6 + 0.5)
    bm_.free()


def card(name, x0, x1, y, z0, z1, u=(0, 1)):
    """A cut-out of the picture's planting, standing parallel to the wall."""
    key = 'card_' + name
    if key not in MATS:
        MATS[key] = mat('cas_' + key, (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'cards', name + '.png')), alpha=True, cull=False)
    face(key, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], uvs=[(u[0], 0), (u[1], 0), (u[1], 1), (u[0], 1)])


# --- Materials ---------------------------------------------------------------------------------
MATS['planks'] = mat('cas_planks', (1, 1, 1), 0.75, tex=load(os.path.join(TEX, 'planks.jpg')))
MATS['wood'] = mat('cas_wood', (1, 1, 1), 0.75, tex=load(os.path.join(TEX, 'wall.jpg')))
MATS['white'] = mat('cas_white', (0.86, 0.87, 0.88), 0.7)
MATS['wall'] = mat('cas_wall', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'wall.jpg')))
MATS['wpost'] = mat('cas_wpost', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'wpost.jpg')))
MATS['planter'] = mat('cas_planter', (1, 1, 1), 0.7, tex=load(os.path.join(TEX, 'planter.jpg')))
MATS['blue'] = mat('cas_blue', (0.10, 0.25, 0.62), 0.35, 0.3)
MATS['black'] = mat('cas_black', (0.04, 0.04, 0.045), 0.45)
MATS['metal'] = mat('cas_metal', (0.45, 0.46, 0.48), 0.4, 0.8)
MATS['core'] = mat('cas_core', (0.12, 0.18, 0.07), 0.95)
MATS['stone'] = mat('cas_stone', (0.62, 0.63, 0.64), 0.6)
MATS['roofgrey'] = mat('cas_roofgrey', (0.62, 0.64, 0.66), 0.7)
MATS['shrubball'] = mat('cas_shrubball', (1, 1, 1), 0.95, tex=load(os.path.join(TEX, 'shrub.jpg')))
MATS['shrubcore'] = mat('cas_shrubcore', (0.05, 0.09, 0.04), 0.95)
MATS['leaves_shrub'] = mat('cas_leaves_shrub', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'leaves_shrub.png')), alpha=True, cull=False)
MATS['croton'] = mat('cas_croton', (0.85, 0.62, 0.08), 0.6, cull=False)

# --- The portico --------------------------------------------------------------------------------------
# (built straight, then turned PYAW about its middle: in the picture its gable faces the street's
# corner, toward the near end of the wall; its posts lean in a little)
PYAW = math.radians(float(os.environ.get('CAS_YAW', '28')))
before = {k: len(bm.verts) for k, bm in meshes.items()}
PX0, PX1 = -1.55, 1.55          # its posts' centres along the street
PW = 0.48                        # a post's side
PH = 3.15                        # posts' height
DEPTH = 8.0                      # the roof running back: a long flat canopy
FR = 0.62                        # the frieze band: a deep flat board
PY = 0.75                        # the portico set back from the wall's face (the picture: the near wall in front of its post)
for x in (PX0, PX1):
    # the post: a plain plinth, its panelled shaft (the picture's), a capital block
    box('white', x - PW / 2 - 0.03, x + PW / 2 + 0.03, PY - PW / 2, PY + PW / 2 + 0.06, 0.12, 0.42)
    for k, (dx, dy, want) in enumerate(((0, -1, (0, -1, 0)), (1, 0, (1, 0, 0)), (0, 1, (0, 1, 0)), (-1, 0, (-1, 0, 0)))):
        a = Vector((x + (-PW / 2 if dy == -1 else PW / 2 if dy == 1 else dx * PW / 2), -0.05 + (dy * PW / 2 if dy else -PW / 2), 0))
    # the shaft: white boards, a raised moulding framing a sunk panel on each face
    cy = PY
    box('wood', x - PW / 2, x + PW / 2, cy - PW / 2, cy + PW / 2, 0.42, PH - 0.2, tile=0.9)
    MZ0, MZ1, MW, MT = 0.62, PH - 0.42, 0.05, 0.025
    for sx, sy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        if sy:                                   # faces along x
            yf = cy + sy * (PW / 2 + MT / 2)
            for a0, a1 in ((x - PW / 2 + 0.06, x - PW / 2 + 0.06 + MW), (x + PW / 2 - 0.06 - MW, x + PW / 2 - 0.06)):
                box('white', a0, a1, yf - MT / 2, yf + MT / 2, MZ0, MZ1)
            for z0 in (MZ0, MZ1 - MW):
                box('white', x - PW / 2 + 0.06, x + PW / 2 - 0.06, yf - MT / 2, yf + MT / 2, z0, z0 + MW)
        else:
            xf = x + sx * (PW / 2 + MT / 2)
            for a0, a1 in ((cy - PW / 2 + 0.06, cy - PW / 2 + 0.06 + MW), (cy + PW / 2 - 0.06 - MW, cy + PW / 2 - 0.06)):
                box('white', xf - MT / 2, xf + MT / 2, a0, a1, MZ0, MZ1)
            for z0 in (MZ0, MZ1 - MW):
                box('white', xf - MT / 2, xf + MT / 2, cy - PW / 2 + 0.06, cy + PW / 2 - 0.06, z0, z0 + MW)
    box('white', x - PW / 2 - 0.06, x + PW / 2 + 0.06, PY - PW / 2 - 0.06, PY + PW / 2 + 0.06, PH - 0.2, PH)
    # the gate's hinge plates
    box('metal', x + (PW / 2 if x < 0 else -PW / 2) - 0.01, x + (PW / 2 if x < 0 else -PW / 2) + 0.01, PY + 0.15, PY + 0.23, 0.55, 0.7)
# the frieze: a planked box over the posts, running back
FX0, FX1 = PX0 - PW / 2 - 0.25, PX1 + PW / 2 + 0.25
FY0, FY1 = PY - 0.55, DEPTH
FZ0, FZ1 = PH, PH + FR
for (a, b, want, L) in (((FX0, FY0), (FX1, FY0), (0, -1, 0), FX1 - FX0), ((FX1, FY0), (FX1, FY1), (1, 0, 0), FY1 - FY0),
                        ((FX1, FY1), (FX0, FY1), (0, 1, 0), FX1 - FX0), ((FX0, FY1), (FX0, FY0), (-1, 0, 0), FY1 - FY0)):
    face('planks', [(a[0], a[1], FZ0), (b[0], b[1], FZ0), (b[0], b[1], FZ1), (a[0], a[1], FZ1)],
         uvs=[(0, 0), (L / 2.6, 0), (L / 2.6, 1), (0, 1)], want=want)
face('white', [(FX0, FY0, FZ0), (FX1, FY0, FZ0), (FX1, FY1, FZ0), (FX0, FY1, FZ0)], want=(0, 0, -1))        # its soffit
# the pediment: the gable (planks) set over the frieze, the roof's two slopes, its eaves trim
PITCH = math.radians(15)
EO = 0.18                                                    # eaves overhang
RX0, RX1, RY0 = FX0 - EO, FX1 + EO, FY0 - 0.45
ridge = FZ1 + (RX1 - RX0) / 2 * math.tan(PITCH)
mx = (RX0 + RX1) / 2
gable = [(RX0 + 0.12, RY0 + 0.25, FZ1), (RX1 - 0.12, RY0 + 0.25, FZ1), (mx, RY0 + 0.25, ridge - 0.08)]
face('planks', gable, uvs=[(0, 0), ((RX1 - RX0) / 2.6, 0), ((RX1 - RX0) / 5.2, (ridge - FZ1) / 0.62)], want=(0, -1, 0))
face('white', [(RX0, RY0 + 0.2, FZ1 - 0.06), (RX1, RY0 + 0.2, FZ1 - 0.06), (RX1, FY1 + EO, FZ1 - 0.06), (RX0, FY1 + EO, FZ1 - 0.06)], want=(0, 0, -1))
box('white', RX0, RX1, RY0 + 0.15, FY1 + EO, FZ1 - 0.08, FZ1)                             # the cornice slab
for side in (-1, 1):
    xe = RX0 if side < 0 else RX1
    q = [(xe, RY0, FZ1), (mx, RY0, ridge), (mx, FY1 + EO, ridge), (xe, FY1 + EO, FZ1)]
    face('roofgrey', q, tile=1.5, want=(side * math.sin(PITCH), 0, math.cos(PITCH)))
    face('white', [(xe, RY0, FZ1), (mx, RY0, ridge), (mx, RY0, ridge - 0.14), (xe, RY0, FZ1 - 0.14)], want=(0, -1, 0))   # the raking trim
    box('white', min(xe, mx) - 0.02, max(xe, mx) + 0.02, RY0, RY0 + 0.02, FZ1, FZ1 + 0.01)
for side in (-1, 1):
    xe = RX0 if side < 0 else RX1
    face('white', [(xe, RY0, FZ1 - 0.14), (mx, RY0, ridge - 0.14), (mx, RY0 + 0.25, ridge - 0.14), (xe, RY0 + 0.25, FZ1 - 0.14)], want=(0, 0, -1))
# the gable's back (the ridge end at the back), closed
face('white', [(RX0, FY1 + EO, FZ1), (RX1, FY1 + EO, FZ1), (mx, FY1 + EO, ridge)], want=(0, 1, 0))

# the « CASCADE » letters and the logo, black, standing out of the frieze's front
def text_obj(body, size, x, z, depth):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body
    cu.font = bpy.data.fonts.load(FONT); cu.size = size; cu.extrude = depth / 2; cu.align_x = 'LEFT'
    cu.space_character = 0.92
    ob = bpy.data.objects.new('t', cu); coll.objects.link(ob)
    ob.rotation_euler = (math.radians(90), 0, 0)
    ob.location = (x, FY0 - depth / 2 - 0.01, z)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.transform(ob.matrix_world)
    bpy.data.objects.remove(ob)
    return me


LET_H = 0.36
txt = text_obj('CASCADE', LET_H / 0.72, FX0 + 0.62, FZ0 + (FR - LET_H) / 2 + 0.01, 0.07)
xs = [v.co.x for v in txt.vertices]
scale_x = (FX1 - 0.12 - (FX0 + 0.62)) / (max(xs) - min(xs))
for v in txt.vertices: v.co.x = FX0 + 0.62 + (v.co.x - min(xs)) * min(1.0, scale_x)
# the logo: a ring and its swirl, on a disc, at the frieze's left end
LC = Vector((FX0 + 0.33, FY0 - 0.045, FZ0 + FR / 2))
bml = bmesh.new()
for r0, r1, y0, y1 in ((0.20, 0.27, 0.0, 0.07), (0.0, 0.20, 0.03, 0.06)):
    n = 40
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        P = lambda r, a, y: LC + Vector((r * math.cos(a), -y, r * math.sin(a)))
        for y in (y0, y1):
            if r0 > 0:
                bml.faces.new([bml.verts.new(P(r0, a0, y)), bml.verts.new(P(r1, a0, y)), bml.verts.new(P(r1, a1, y)), bml.verts.new(P(r0, a1, y))])
            else:
                bml.faces.new([bml.verts.new(LC + Vector((0, -y, 0))), bml.verts.new(P(r1, a0, y)), bml.verts.new(P(r1, a1, y))])
        bml.faces.new([bml.verts.new(P(r1, a0, y0)), bml.verts.new(P(r1, a1, y0)), bml.verts.new(P(r1, a1, y1)), bml.verts.new(P(r1, a0, y1))])
swirl = text_obj('ß', 0.42, LC.x - 0.12, LC.z - 0.15, 0.03)
for v in swirl.vertices: v.co.y = FY0 - 0.08 - (v.co.y - (FY0 - 0.025)) * 0.3
bmesh.ops.recalc_face_normals(bml, faces=bml.faces[:])
logo_me = bpy.data.meshes.new('logo'); bml.to_mesh(logo_me); bml.free()
for me in (txt, logo_me):
    me.materials.clear(); me.materials.append(MATS['black'])
    coll.objects.link(bpy.data.objects.new('cas_sign', me))
swirl.materials.clear(); swirl.materials.append(MATS['white'])
coll.objects.link(bpy.data.objects.new('cas_logo_swirl', swirl))
# the lamp under the eaves
bar('white', Vector((mx - 0.75, RY0 + 0.32, FZ1 + 0.30)), Vector((mx - 0.75, RY0 + 0.05, FZ1 + 0.30)), 0.09, 14)

PCENTER = Vector((0, PY, 0))
ROT = Matrix.Translation(PCENTER) @ Matrix.Rotation(PYAW, 4, 'Z') @ Matrix.Translation(-PCENTER)
for k, bm in meshes.items():
    bm.verts.ensure_lookup_table()
    for v in bm.verts[before.get(k, 0):]:
        lean = 0.012 * v.co.z * (-1 if v.co.x > 0 else 1) if abs(v.co.x) < 2.2 and v.co.z < PH else 0.0
        v.co.x += lean
        v.co = ROT @ v.co
for o in coll.objects:
    if o.name.startswith('cas_sign') or o.name.startswith('cas_logo'):
        o.data.transform(ROT)
before = {k: len(bm.verts) for k, bm in meshes.items()}

# --- The picket gate, the threshold --------------------------------------------------------------
GX0, GX1 = PX0 + PW / 2 + 0.03, PX1 - PW / 2 - 0.03
GY = PY + 0.17
box('white', GX0, GX1, GY, GY + 0.04, 0.32, 0.42)
box('white', GX0, GX1, GY, GY + 0.04, 1.12, 1.22)
n = 12
for i in range(n):
    x0 = GX0 + (GX1 - GX0) * i / n + 0.02; x1 = x0 + (GX1 - GX0) / n - 0.05
    top = 1.45 + 0.04 * math.sin(math.pi * i / (n - 1))
    box('white', x0, x1, GY - 0.03, GY, 0.18, top)
    face('white', [(x0, GY - 0.03, top), (x1, GY - 0.03, top), ((x0 + x1) / 2, GY - 0.03, top + 0.06)], want=(0, -1, 0))
box('metal', (GX0 + GX1) / 2 - 0.02, (GX0 + GX1) / 2 + 0.02, GY - 0.05, GY, 0.8, 0.9)
# a second gate leaf beyond, set back (the picture: behind the right post)
for i in range(6):
    x0 = PX1 + PW / 2 + 0.1 + 0.2 * i; x1 = x0 + 0.15
    box('white', x0, x1, PY + 1.12, PY + 1.15, 0.9, 1.55)
box('stone', PX0 - PW / 2 - 0.1, PX1 + PW / 2 + 0.1, -0.3, PY + 0.4, 0, 0.12, tile=1.2)

for k, bm in meshes.items():
    bm.verts.ensure_lookup_table()
    for v in bm.verts[before.get(k, 0):]: v.co = ROT @ v.co

# --- The low wall, its posts and blue rails ------------------------------------------------------------
WH, WT = 0.72, 0.42              # the wall's height and its top's depth
CAP = 0.06
SEGS = [(-24.0, PX0 - PW / 2), (PX1 + PW / 2, 8.5)]
POST_STEP = 2.15
for x0, x1 in SEGS:
    L = x1 - x0
    face('wall', [(x0, 0, 0), (x1, 0, 0), (x1, 0, WH), (x0, 0, WH)], uvs=[(0, 0), (L / 2.8, 0), (L / 2.8, 1), (0, 1)], want=(0, -1, 0))
    box('white', x0, x1, -0.04, WT, WH, WH + CAP, tile=1.0, skip=(0,))                      # its coping, a little proud
    box('white', x0, x1, 0.02, WT, 0, WH, skip=(0, 1, 2))
    # its posts, tapered, the picture's face on the street side
    n = max(1, round(L / POST_STEP))
    xs = [x0 + 0.35 + (L - 0.7) * k / n for k in range(n + 1)]
    for k, x in enumerate(xs):
        tapered('wpost', x, 0.2, WH + CAP, WH + CAP + 0.98, 0.46, 0.34, 0.38, 0.28, uvq=[(0, 0), (1, 0), (1, 1), (0, 1)])
        if k < len(xs) - 1:
            for zr in (WH + CAP + 0.26, WH + CAP + 0.55):
                bar('blue', Vector((x + 0.2, 0.2, zr)), Vector((xs[k + 1] - 0.2, 0.2, zr)), 0.032, 10)
    # the planting behind (crossed leaf clumps), cards of the picture's planting
    for s in np.arange(x0, x1, 3.0):
        e = min(x1, s + 3.0)
        kind = 'green' if RNG.random() < 0.6 else 'mixed'
        near = 0.5 if 0 < s < 6 else 0.0                         # (the lush planting right of the portico: taller)
        clumps(kind, s, e, WT + 0.05, WT + 1.1 + near, WH, WH + RNG.uniform(0.6, 1.1) + near * 0.9, r=(0.22, 0.42 + near * 0.15), density=1.6)
for k, s in enumerate(np.arange(-24.0, PX0 - 1.0, 6.0)):
    card('plants_left', s, s + 6.0, WT + 0.3, WH - 0.05, WH + 1.3, u=((k % 3) / 3, (k % 3 + 1) / 3))
# bare twiggy shrubs behind the wall (the picture's dark branches, left of the portico)
clumps('shrub', -4.6, -2.4, WT + 0.4, WT + 1.6, WH + 0.2, WH + 1.9, r=(0.35, 0.6), density=1.4, core=False)
# the yellow croton by the right post
for k in range(14):
    a = 2 * math.pi * k / 14 + RNG.uniform(-0.2, 0.2); el = RNG.uniform(0.3, 1.1)
    base = Vector((3.6, WT + 0.7, WH + 1.25))
    d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
    t = d.cross(UP).normalized() if d.cross(UP).length > 1e-3 else Vector((1, 0, 0))
    L = RNG.uniform(0.35, 0.55)
    face('croton', [base - t * 0.06, base + t * 0.06, base + d * L + t * 0.03, base + d * L - t * 0.03])

# --- The two planters and their clipped shrubs ---------------------------------------------------------------
def planter(cx, cy, w0=0.62, w1=0.78, h=0.86):
    lo = [Vector((cx + a * w0 / 2, cy + b * w0 / 2, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hi = [Vector((cx + a * w1 / 2, cy + b * w1 / 2, h)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    c = Vector((cx, cy, h / 2))
    for i in range(4):
        j = (i + 1) % 4
        q = [lo[i], lo[j], hi[j], hi[i]]
        face('planter', q, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=sum(q, Vector()) / 4 - c)
    box('white', cx - w1 / 2, cx + w1 / 2, cy - w1 / 2, cy + w1 / 2, h, h + 0.04, skip=(0,))
    ball('shrubcore', Vector((cx, cy, h + 0.3)), 0.4, 0.34)
    for k in range(70):                                  # leaf clumps all over a ball (the picture's leaves)
        d = Vector((RNG.normal(), RNG.normal(), abs(RNG.normal()) * 0.8 + 0.1)).normalized()
        c = Vector((cx, cy, h + 0.3)) + Vector((d.x * 0.42, d.y * 0.42, d.z * 0.36))
        rr = RNG.uniform(0.13, 0.2)
        base = Matrix.Rotation(RNG.uniform(0, math.pi), 4, 'Z') @ Matrix.Rotation(RNG.uniform(-0.6, 0.6), 4, 'X')
        dst = bm_of('leaves_shrub'); lay = dst.loops.layers.uv.verify()
        for R3 in (Matrix.Identity(4), Matrix.Rotation(math.pi / 2, 4, 'Z'), Matrix.Rotation(math.pi / 2, 4, 'X')):
            M = base @ R3
            q = [c + (M @ Vector((a, 0, b))).to_3d() * rr for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f = dst.faces.new([dst.verts.new(p) for p in q])
            for l, t in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[lay].uv = t


planter(-2.85, -0.5)
planter(0.45, -0.25)

# --- The second pavilion, further along ------------------------------------------------------------------
QX0, QX1, QY0, QY1, QH = -15.5, -8.5, 0.9, 6.0, 2.55
for x in (QX0 + 0.3, QX0 + 2.7, QX1 - 2.7, QX1 - 0.3):
    box('white', x - 0.22, x + 0.22, QY0, QY0 + 0.44, WH + CAP, QH)
    box('white', x - 0.22, x + 0.22, QY1 - 0.44, QY1, WH + CAP, QH)
box('white', QX0 - 0.3, QX1 + 0.3, QY0 - 0.3, QY1 + 0.3, QH, QH + 0.42, tile=1.0)          # the fascia
box('white', QX0 - 0.42, QX1 + 0.42, QY0 - 0.42, QY1 + 0.42, QH + 0.42, QH + 0.5, tile=1.0)  # its cornice
box('white', QX0, QX1, QY1 - 0.05, QY1, WH + CAP, QH)                                        # its back, closed
# a glazed screen inside it (the picture's grey panes)
MATS['glass'] = mat('cas_glass', (0.55, 0.58, 0.60), 0.15, 0.1)
box('glass', QX0 + 0.5, QX1 - 0.5, QY0 + 1.4, QY0 + 1.45, WH + CAP, QH - 0.1)

# --- The street (render only) --------------------------------------------------------------------------------
STREET = []
if RENDER:
    MATS['pave'] = mat('cas_pave', (0.16, 0.17, 0.18), 0.08, tex=None)
    MATS['curb'] = mat('cas_curb', (0.55, 0.55, 0.53), 0.6)
    face('pave', [(-30, -6.0, 0.0), (12, -6.0, 0.0), (12, 0.0, 0.0), (-30, 0.0, 0.0)], want=UP)
    box('curb', -30, 12, -6.2, -6.0, -0.15, 0.0)
    STREET = ['pave', 'curb']

# --- Objects ---------------------------------------------------------------------------------------------
for key, bm in meshes.items():
    me = bpy.data.meshes.new('cas_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('cas_' + key, me))
for o in coll.objects: o.select_set(o.name.split('cas_')[-1] not in STREET)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out, sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH' and o.select_get()), 'faces')

# --- The render, from the picture's viewpoint ------------------------------------------------------------------
if RENDER:
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam)
    CAM = [float(v) for v in os.environ.get('CAS_CAM', '4.0,-3.8,1.45,-3.0,2.0,2.3,20,-3').split(',')]
    cam.data.lens = CAM[6]
    cam.location = CAM[:3]
    q = (Vector(CAM[3:6]) - cam.location).to_track_quat('-Z', 'Y')
    if len(CAM) > 7:                                    # (a roll, degrees: the picture is tilted)
        q = q @ Matrix.Rotation(math.radians(CAM[7]), 4, 'Z').to_quaternion()
    cam.rotation_euler = q.to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 2.4; sun.data.angle = 0.3
    sun.rotation_euler = Vector((0.3, -0.6, -1.0)).to_track_quat('-Z', 'Y').to_euler()
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bgn = world.node_tree.nodes['Background']; bgn.inputs['Color'].default_value = (0.92, 0.93, 0.95, 1); bgn.inputs['Strength'].default_value = 1.25
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 96; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 893
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = os.path.abspath(RENDER)
    bpy.ops.render.render(write_still=True)
    print('rendered', RENDER)
