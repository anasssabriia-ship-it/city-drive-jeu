"""Builds the corniche promenade between the boulevard and the sea, from the
Hassan II Mosque to the west roundabout, as on the satellite picture
(tools/promenade.json, read off tools/reality/sources/corniche_satellite.png
fitted on the game's roads): light paving from the railing to the
boulevard's sidewalk, two planted bands cut by transverse and diagonal paths,
and a blue-grey cycle path with white edges, dashes and bidirectional bicycle
symbols (garden reference supplied on 2026-11-17). It keeps the wave pergolas of
the promenade (tools/reality/sources/pergola_corniche.jpg) at the places
marked on tools/reality/sources/corniche_pergolas.png: white slats on two
curved beams rising from the ground to 4.6 m and curling down at the other
end, white posts, sculpted beige benches under it.

The promenade lies just over the city tiles' ground (their paths and lawns
stay under it); the game keeps its scattered plants off it (src/main.js).

Writes:
  <out>.glb          the model (game coordinates: anchor at the origin)
  <out>.props.json   the tall palms along the boulevard in the east part

    blender -b --python tools/build_promenade.py -- assets/promenade.glb
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
DATA = json.load(open(os.environ.get('CASA_PROMENADE_PLAN', 'tools/promenade.json')))
# Explicit surface heights also keep the old tile lawns below the new paving in Unreal,
# where the original web renderer's polygon depth offset is not imported.
Y_PAVE = DATA.get('surface_y', 0.15)
Y_LAWN = DATA.get('lawn_y', 0.18)
Y_BIKE = DATA.get('bike_y', 0.20)
BIKE_W = 3.0

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(3)


def G(x, z, h=0.0):
    return Vector((x, -z, h))


def tex_mat(name, path, rough=0.9, color=(1, 1, 1)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    if path:
        img = bpy.data.images.load(os.path.abspath(path))
        img.pack()
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = img
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


def image(name, rgb):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def bike_tex(w=128, h=256):
    """Cycle path, 3 m across x 6 m along: blue resin with grain, white
    edge lines, a dashed white middle line (3 m painted, 3 m not)."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    g = RNG.random((h, w))
    rgb = np.array([0.14, 0.28, 0.37]) * (0.92 + 0.12 * g)[..., None]
    edge = (xx < 0.035) | (xx > 0.965)
    dash = (np.abs(xx - 0.5) < 0.017) & (yy < 0.5)
    rgb[edge | dash] = (0.93, 0.93, 0.92)
    return rgb


def plain_mat(name, color, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


MATS = {
    'pave': tex_mat('prom_pave', 'assets/textures/v2/paving.jpg', 0.85, (1.0, 0.80, 0.72)),   # (2026-11-21 : beige rosé de l'image de l'utilisateur, avant 1,0 / 0,92 / 0,80)
    'lawn': tex_mat('prom_lawn', 'assets/textures/road/grass.jpg', 0.95),
    'bike': None,
    'white': plain_mat('prom_white', (0.93, 0.93, 0.91), 0.45),
    'curb': plain_mat('prom_curb', (0.80, 0.79, 0.76), 0.8),
    'bench': tex_mat('prom_bench', 'assets/textures/v2/plaster.jpg', 0.8, (0.92, 0.86, 0.74)),
    # (2026-11-21) terre sous les pergolas (image de l'utilisateur), tools/promenade_hassan2
    'terre': tex_mat('prom_terre', 'assets/textures/soil/soil.jpg', 0.95, (0.78, 0.62, 0.52)),
}
MATS['bike'] = bpy.data.materials.new('prom_bike')
MATS['bike'].use_nodes = True
_t = MATS['bike'].node_tree.nodes.new('ShaderNodeTexImage')
_t.image = image('prom_bike', bike_tex())
MATS['bike'].node_tree.links.new(_t.outputs['Color'], MATS['bike'].node_tree.nodes['Principled BSDF'].inputs['Base Color'])
MATS['bike'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.7
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))


def planar(bm, size):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / size, l.vert.co.y / size)


# --- Paving: strips between the railing and the sidewalk ---------------------------------
# (2026-10-31, user: the paving stopped 5-8 m short of the railing, a grey strip of map
# ground between: its sea edge now runs under the railing's curb, read off
# assets/railings.json; its outline gets a skirt down into the ground, so no dark gap
# under the slab shows at its ends)
RAIL_SEGS = []
for flat in json.load(open('assets/railings.json'))['lines']:
    p = np.array(flat, float).reshape(-1, 3)[:, [0, 2]] / 100
    RAIL_SEGS += list(zip(p[:-1], p[1:]))


def railing_z(x, n, reach=12.0):
    """z of the railing north of the paving's edge n at x (the nearest), or n with none within reach."""
    best = n
    for a, b in RAIL_SEGS:
        if not (min(a[0], b[0]) <= x <= max(a[0], b[0])) or a[0] == b[0]: continue
        z = a[1] + (x - a[0]) / (b[0] - a[0]) * (b[1] - a[1])
        if n - reach <= z <= n + 0.5 and (best == n or z > best): best = z
    return best


cols = DATA['columns']
bm = meshes['pave']
prev = None
step = 2
road_edge = np.array(DATA.get('paving_road_edge', []), dtype=float)
for k in range(0, len(cols), step):
    x, n, s = cols[k]
    if len(road_edge):
        s = float(np.interp(x, road_edge[:, 0], road_edge[:, 1]))
    a, b = bm.verts.new(G(x, railing_z(x, n), Y_PAVE)), bm.verts.new(G(x, s, Y_PAVE))
    if prev and x - prev[0] <= step + 0.5:
        bm.faces.new((prev[1], prev[2], b, a))
    prev = (x, a, b)
for e in [e for e in bm.edges if e.is_boundary]:
    f = e.link_faces[0]
    v1, v2 = e.verts
    w1, w2 = bm.verts.new(v1.co - Vector((0, 0, Y_PAVE + 0.1))), bm.verts.new(v2.co - Vector((0, 0, Y_PAVE + 0.1)))
    away = (v1.co + v2.co) / 2 - f.calc_center_median()
    side = bm.faces.new((v1, v2, w2, w1))
    side.normal_update()
    if side.normal.dot(away) < 0: side.normal_flip()
planar(bm, 3.0)

# --- Lawns ------------------------------------------------------------------------------
bm = meshes['lawn']
for poly in DATA.get('lawn_triangles', DATA['lawns']):
    vs = [bm.verts.new(G(x, z, Y_LAWN)) for x, z in poly]
    try:
        f = bm.faces.new(vs)
    except ValueError:
        continue
bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
for f in bm.faces:
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
planar(bm, 4.0)
# a low curb around each lawn
for poly in DATA['lawns']:
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        p, q = G(x0, z0, Y_PAVE), G(x1, z1, Y_PAVE)
        if (q - p).length < 0.2: continue
        bm2 = meshes['curb']
        vs = [bm2.verts.new(v) for v in (p, q, q + UP * 0.1, p + UP * 0.1)]
        bm2.faces.new(vs)

# --- (2026-11-21) Earth under the pergolas: a soil patch over the lawn, with a low edge -------------
for poly in DATA.get('terre', []):
    bm = meshes['terre']
    vs = [bm.verts.new(G(x, z, Y_LAWN + 0.012)) for x, z in poly[:-1]]
    try:
        f = bm.faces.new(vs)
        bmesh.ops.triangulate(bm, faces=[f], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    except ValueError:
        pass
    for (x0, z0), (x1, z1) in zip(poly, poly[1:]):
        p, q = G(x0, z0, Y_PAVE), G(x1, z1, Y_PAVE)
        if (q - p).length < 0.2: continue
        bm2 = meshes['curb']
        bm2.faces.new([bm2.verts.new(v) for v in (p, q, q + UP * (Y_LAWN - Y_PAVE + 0.03), p + UP * (Y_LAWN - Y_PAVE + 0.03))])
if meshes['terre'].faces:
    for f in meshes['terre'].faces:
        f.normal_update()
        if f.normal.z < 0: f.normal_flip()
    planar(meshes['terre'], 3.0)

# --- Cycle path ---------------------------------------------------------------------------
pts = [Vector((x, -z, 0)) for x, z in DATA['bike']]
bm = meshes['bike']
uv = bm.loops.layers.uv.verify()
dist = 0.0
prev = None
for i, p in enumerate(pts):
    t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
    nrm = Vector((-t.y, t.x, 0)) * (BIKE_W / 2)
    if i: dist += (p - pts[i - 1]).length
    a, b = bm.verts.new(p - nrm + UP * Y_BIKE), bm.verts.new(p + nrm + UP * Y_BIKE)
    if prev:
        f = bm.faces.new((prev[0], prev[1], b, a))
        for l, q in zip(f.loops, ((0, prev[2] / 6), (1, prev[2] / 6), (1, dist / 6), (0, dist / 6))): l[uv].uv = q
    prev = (a, b, dist)


# --- Wave pergolas -------------------------------------------------------------------------
def box_along(key, a, b, w, h, up=UP):
    """Bar from a to b, w wide (horizontal) and h high."""
    d = b - a
    side = d.cross(up).normalized() * (w / 2)
    top = side.cross(d).normalized() * (h / 2)
    if top.z < 0: top = -top
    bm = meshes[key]
    c = [a - side - top, a + side - top, a + side + top, a - side + top]
    vs = [bm.verts.new(v) for v in c] + [bm.verts.new(v + d) for v in c]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([vs[i] for i in f])


def cylinder(key, base, r, h, n=12):
    bm = meshes[key]
    lo = [bm.verts.new(base + Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0))) for i in range(n)]
    hi = [bm.verts.new(v.co + UP * h) for v in lo]
    bm.faces.new(hi)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


def profile(u):
    """Height of the canopy along it (u 0..1): from the ground up in a long
    curve, a flat top, then a curl down at the far end."""
    rise = 0.5 - 0.5 * math.cos(math.pi * min(u / 0.48, 1.0))
    fall = 0.5 - 0.5 * math.cos(math.pi * max(0.0, (u - 0.78) / 0.22))
    return 0.15 + 4.45 * rise - 1.9 * fall + 0.25 * math.sin(math.pi * min(max((u - 0.48) / 0.3, 0), 1))


def bench(origin, t, n, length=3.0):
    """Sculpted bench: a seat block whose end sweeps up into a wave, beige."""
    bm = meshes['bench']
    steps = 14
    rows = []
    for i in range(steps + 1):
        u = i / steps
        s = u * length
        top = 0.45 + 0.55 * max(0.0, (u - 0.62) / 0.38) ** 2              # the end sweeps up
        back = 0.70 - 0.25 * max(0.0, (u - 0.62) / 0.38)                   # and narrows
        base = origin + t * s
        rows.append([bm.verts.new(base + n * (-0.35) + UP * 0.0), bm.verts.new(base + n * (back - 0.35) + UP * 0.0),
                     bm.verts.new(base + n * (back - 0.35) + UP * top), bm.verts.new(base + n * (-0.35) + UP * top)])
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(4):
            bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])


def pergola(cx, cz, tangent, length=24.0, width=4.4, flip=False):
    t = Vector((tangent[0], -tangent[1], 0)).normalized()
    if flip: t = -t
    n = Vector((-t.y, t.x, 0))
    c = Vector((cx, -cz, Y_PAVE))
    start = c - t * (length / 2)
    pt = lambda u, side: start + t * (u * length) + n * (side * width / 2) + UP * profile(u)
    N = 70
    for side in (-1, 1):                                             # the two curved beams
        for i in range(N):
            box_along('white', pt(i / N, side), pt((i + 1) / N, side), 0.14, 0.22)
    for k in range(int(length / 0.42)):                              # slats across
        u = (k + 0.5) / int(length / 0.42)
        a, b = pt(u, -1) + n * (-0.08), pt(u, 1) + n * 0.08
        box_along('white', a, b, 0.07, 0.06)
    for u in np.arange(0.36, 1.0, 0.13):                             # posts on both sides
        for side in (-1, 1):
            base = start + t * (u * length) + n * (side * width / 2)
            cylinder('white', base, 0.09, profile(u) - 0.1)
    cylinder('white', start + t * 0.6 + n * (-width / 2 + 0.3), 0.12, 0.6)   # stub at the low end
    for k, u in enumerate((0.40, 0.58, 0.76)):                         # benches under it
        o = start + t * (u * length) + n * (0.9 if k % 2 else -1.3)
        bench(o, t if k % 2 else -t, n if k % 2 else -n)


cols_x = np.array([c[0] for c in cols])
cols_n = np.array([c[1] for c in cols])
for k, (x, z) in enumerate(DATA['pergolas']):
    i = int(np.clip(np.searchsorted(cols_x, x), 3, len(cols_x) - 4))
    dx = cols_x[i + 3] - cols_x[i - 3]
    dz = cols_n[i + 3] - cols_n[i - 3]
    tangent = (dx / math.hypot(dx, dz), dz / math.hypot(dx, dz))
    pergola(x, z, tangent, flip=False)


# --- Tall palms along the boulevard, east part ----------------------------------------------
PROPS = []
for x, n, s in cols[::1]:
    if -560 < x < -145 and int(x) % 9 == 0:
        k = int(np.clip(np.searchsorted(cols_x, x), 2, len(cols_x) - 3))
        dx, dz = cols_x[k + 2] - cols_x[k - 2], DATA['columns'][k + 2][2] - DATA['columns'][k - 2][2]
        L = math.hypot(dx, dz)
        nx, nz = -dz / L, dx / L                       # pointing into the promenade (north)
        if nz > 0: nx, nz = -nx, -nz
        PROPS.append(['palm_tall_free', round(x + nx * 2.5, 2), 0.0, round(s + nz * 2.5, 2), 0.0])


# --- White bicycle symbols and directional arrows, in both lanes -------------------------------
# Flat geometry: the markings remain legible close up, without increasing the
# texture resolution or replacing the geographically fitted cycle alignment.
arc = np.r_[0.0, np.cumsum([float((b-a).length) for a,b in zip(pts,pts[1:])])]
def cycle_at(s):
    k = int(np.clip(np.searchsorted(arc,s)-1,0,len(pts)-2))
    a,b = pts[k],pts[k+1]
    return a.lerp(b,float((s-arc[k])/max(arc[k+1]-arc[k],1e-6))), (b-a).normalized()

for s in np.arange(35,arc[-1]-20,48):
    origin, tangent = cycle_at(float(s))
    for direction in (-1,1):
        t=tangent*direction; n=UP.cross(t)
        base=origin+n*.73+UP*(Y_BIKE+.006)
        def p(x,y): return base+t*x+n*y
        def line(a,b): box_along('white',p(*a),p(*b),.055,.004)
        for cx in (-.43,.43):
            outer=[];inner=[]
            for k in range(24):
                theta=2*math.pi*k/24
                outer.append(meshes['white'].verts.new(p(cx+.24*math.cos(theta),.24*math.sin(theta))))
                inner.append(meshes['white'].verts.new(p(cx+.19*math.cos(theta),.19*math.sin(theta))))
            for k in range(24):
                j=(k+1)%24;meshes['white'].faces.new((outer[k],outer[j],inner[j],inner[k]))
        for a,b in [((-.43,0),(-.12,.35)),((-.12,.35),(.18,0)),((.18,0),(-.43,0)),
                    ((-.12,.35),(.25,.35)),((.25,.35),(.18,0)),((.25,.35),(.43,0)),
                    ((-.12,.35),(-.18,.43)),((-.31,.43),(-.04,.43)),
                    ((.43,0),(.33,.53)),((.33,.53),(.52,.56)),
                    ((1.4,.08),(2.6,.08)),((2.6,.08),(2.2,.39)),((2.6,.08),(2.2,-.23))]:line(a,b)

# --- Export -------------------------------------------------------------------------------------
coll = bpy.context.scene.collection
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('prom_' + key)
    if key in ('white', 'bench'):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in ('white', 'bench'):
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            for l in f.loops: l[uv].uv = (l.vert.co.x / 2 + l.vert.co.z / 2, l.vert.co.y / 2 + l.vert.co.z / 2)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('prom_' + key, me))
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True,
                          export_image_format='JPEG', export_jpeg_quality=88, export_yup=True)
json.dump(PROPS, open(os.path.splitext(out)[0] + '.props.json', 'w'))
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces, 'palms', len(PROPS), 'pergolas', len(DATA['pergolas']))
