"""Builds the Casablanca Twin Center (boulevard Zerktouni) for the game, from
reference pictures: two white towers with a grid of windows down the middle
of their main faces and columns of windows by the corners of the others, a
frieze of triangles at the top, a canopy over the entrances; low terraced
wings in a V with ribbon windows and the "Casablanca Twin Center" sign;
stairs between the towers. Footprints and heights from the city tiles
(OpenStreetMap). Run in Blender:

    blender -b --python tools/build_twin_center.py -- assets/twin_center.glb

Model units: meters, origin on the ground at game (ORIGIN_X, ORIGIN_Z) (the
landmark anchor in src/main.js). Game coordinates (x, z) below; Blender's
x is game x, Blender's y is -z, Blender's z is up.
"""
import sys, math
import bpy, bmesh
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
ORIGIN_X, ORIGIN_Z = 86.0, 1990.0

# Footprints (game x, z), from the tiles
TOWER_W = [(48.8, 1964.0), (74.5, 1961.2), (77.2, 1987.8), (51.8, 1990.5)]
TOWER_E = [(97.8, 1957.2), (124.8, 1961.0), (120.8, 1990.8), (93.8, 1987.0)]
TOWER_H = 115.0
APEX = [(89.2, 2006.2), (111.5, 2023.8), (89.8, 2050.2), (66.5, 2027.2)]
WING_E = [(142.5, 1967.8), (147.2, 1970.0), (146.8, 1977.5), (111.8, 2023.2), (98.0, 2012.5), (106.5, 2000.2), (114.2, 2003.5)]
WING_W = [(4.6, 1964.3), (16.3, 1962.7), (82.0, 2012.0), (70.5, 2023.5)]
LINK = [(77.0, 1963.0), (97.0, 1959.0), (94.0, 1987.0), (77.2, 1987.8)]  # between the towers

FLOOR = 3.6

bpy.ops.wm.read_factory_settings(use_empty=True)


import numpy as np

RNG = np.random.default_rng(7)


def noise(n, cells):
    """Smooth value noise, n x n, tileable, `cells` lattice cells across."""
    g = RNG.random((cells, cells))
    x = np.arange(n) * cells / n
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    j = (i + 1) % cells
    a = g[i][:, i] * (1 - f)[None, :] + g[i][:, j] * f[None, :]
    b = g[j][:, i] * (1 - f)[None, :] + g[j][:, j] * f[None, :]
    return a * (1 - f)[:, None] + b * f[:, None]


def grain(n):
    return 0.5 * noise(n, 8) + 0.3 * noise(n, 32) + 0.2 * RNG.random((n, n))


def image(name, rgb):
    """numpy (h, w, 3) sRGB 0..1, row 0 at the bottom -> packed Blender image."""
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def concrete_texture(n=1024, size=4.0, dots=True):
    """Off-white concrete, 4 m x 4 m: grain, stains, panel joints every 2 m
    (and every 1.2 m in height), rows of small dots on the panels."""
    g = grain(n)
    v = 0.70 + 0.06 * (g - 0.5) - 0.05 * np.clip(noise(n, 4) - 0.6, 0, 1)
    ppm = n / size
    yy, xx = np.mgrid[0:n, 0:n] / ppm
    joint = (np.abs(((xx + 1.0) % 2.0) - 1.0) < 0.012) | (np.abs(((yy + 0.6) % 1.2) - 0.6) < 0.012)
    v = np.where(joint, v * 0.82, v)
    if dots:
        dx = ((xx % 0.4) - 0.2) ** 2 + ((yy % 0.6) - 0.3) ** 2
        v = np.where(dx < 0.022 ** 2, v * 0.72, v)
    rgb = np.stack([v * 1.0, v * 0.985, v * 0.955], -1)
    return rgb


def glass_texture(w=512, h=1024):
    """Tinted glass, 8 m x 14.4 m (4 floors): sky reflection fading down
    each pane, blinds drawn at random heights, a few lit or dark panes."""
    rgb = np.zeros((h, w, 3))
    base = np.array([0.20, 0.36, 0.44])
    floors, cols = 4, 4
    fh, cw = h // floors, w // cols
    for f in range(floors):
        for c in range(cols):
            y0, x0 = f * fh, c * cw
            t = np.linspace(0, 1, fh)[:, None]  # 0 bottom -> 1 top
            pane = base * (0.75 + 0.35 * t) + RNG.normal(0, 0.03, 3)
            pane = np.broadcast_to(pane[:, None, :], (fh, cw, 3)).copy()
            blind = RNG.random() * 0.6
            if blind > 0.1:
                pane[int(fh * (1 - blind)):, :] = pane[int(fh * (1 - blind)):, :] * 0.45 + np.array([0.55, 0.55, 0.52]) * 0.4
            if RNG.random() < 0.15:
                pane *= 0.6
            rgb[y0:y0 + fh, x0:x0 + cw] = pane
    # diagonal reflection streaks
    yy, xx = np.mgrid[0:h, 0:w]
    rgb += 0.06 * (np.sin((xx * 0.8 + yy) / 37.0) > 0.85)[..., None]
    return rgb


def paving_texture(n=512, size=4.0):
    g = grain(n)
    v = 0.66 + 0.08 * (g - 0.5)
    ppm = n / size
    yy, xx = np.mgrid[0:n, 0:n] / ppm
    joint = (np.abs((xx % 1.0) - 0.5) > 0.49) | (np.abs((yy % 0.5) - 0.25) > 0.24)
    v = np.where(joint, v * 0.8, v)
    return np.stack([v, v * 0.98, v * 0.94], -1)


def mat(name, color, rough, metal=0.0, tex=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    b = nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = nodes.new('ShaderNodeTexImage')
        t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


# Texture sizes in meters (u, v), for the planar UVs
TEX_SIZE = {'concrete': (4.0, 4.0), 'frame': (4.0, 4.0), 'glass': (8.0, 14.4), 'steps': (4.0, 4.0)}
MATS = {
    'concrete': mat('twin_concrete', (1, 1, 1), 0.85, tex=image('twin_concrete', concrete_texture())),
    'frame': mat('twin_frame', (1, 1, 1), 0.6, tex=image('twin_frame', concrete_texture(512, dots=False) * 0.92)),
    'glass': mat('twin_glass', (1, 1, 1), 0.12, 0.5, tex=image('twin_glass', glass_texture())),
    'dark': mat('twin_dark', (0.06, 0.07, 0.08), 0.5),
    'steps': mat('twin_steps', (1, 1, 1), 0.9, tex=image('twin_steps', paving_texture())),
}
meshes = {k: bmesh.new() for k in MATS}


def B(x, z, y=0.0):
    """Game (x, z) and height y -> Blender, relative to the origin."""
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), y))


def ccw(poly):
    """Polygon (game x, z) as Blender 2D points, counterclockwise seen from above."""
    pts = [B(x, z).xy for x, z in poly]
    area = sum(pts[i].x * pts[i - 1].y - pts[i - 1].x * pts[i].y for i in range(len(pts)))
    return pts if area < 0 else pts[::-1]


def inset(pts, d):
    """Moves each edge of a ccw polygon inward by d (simple polygons, small d)."""
    n = len(pts)
    lines = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        t = (b - a).normalized()
        nrm = Vector((-t.y, t.x))  # inward for ccw
        lines.append((a + nrm * d, t))
    res = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        den = t1.x * t2.y - t1.y * t2.x
        if abs(den) < 1e-6:
            res.append(p2)
            continue
        s = ((p2.x - p1.x) * t2.y - (p2.y - p1.y) * t2.x) / den
        res.append(p1 + t1 * s)
    return res


def prism(key, pts, z0, z1):
    bm = meshes[key]
    lo = [bm.verts.new((p.x, p.y, z0)) for p in pts]
    hi = [bm.verts.new((p.x, p.y, z1)) for p in pts]
    bm.faces.new(hi)
    bm.faces.new(lo[::-1])
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


def box(key, origin, u, v, w):
    """Box from a corner and three edge vectors."""
    bm = meshes[key]
    c = [origin + u * i + v * j + w * k for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    vs = [bm.verts.new(p) for p in c]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def quad(key, a, b, c, d):
    bm = meshes[key]
    bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])


def tri(key, a, b, c):
    bm = meshes[key]
    bm.faces.new([bm.verts.new(p) for p in (a, b, c)])


UP = Vector((0, 0, 1))


def window_grid(p0, t, nrm, x0, x1, z0, z1, cols, recess=0.35):
    """Glass band on a facade (from x0 to x1 along t, z0 to z1 high), with
    mullions every column and floor slabs, and a frame around it."""
    w = x1 - x0
    # glass, set back in the wall
    a = p0 + t * x0 + nrm * 0.02
    quad('glass', a + UP * z0, a + t * w + UP * z0, a + t * w + UP * z1, a + UP * z1)
    fin = 0.4
    for i in range(cols + 1):
        x = x0 + w * i / cols - fin / 2
        box('frame', p0 + t * x + UP * z0, t * fin, nrm * recess, UP * (z1 - z0))
    z = z0
    while z < z1 - 0.1:
        box('frame', p0 + t * x0 + UP * z, t * w, nrm * recess, UP * 0.55)
        z += FLOOR
    box('frame', p0 + t * x0 + UP * (z1 - 0.3), t * w, nrm * recess, UP * 0.3)
    # frame: two pilasters and a lintel standing out
    f = 0.7
    box('concrete', p0 + t * (x0 - f) + UP * (z0 - 0.6), t * f, nrm * (recess + 0.25), UP * (z1 - z0 + 1.2))
    box('concrete', p0 + t * x1 + UP * (z0 - 0.6), t * f, nrm * (recess + 0.25), UP * (z1 - z0 + 1.2))
    box('concrete', p0 + t * (x0 - f) + UP * z1, t * (w + 2 * f), nrm * (recess + 0.25), UP * 0.6)


def tower(poly, height):
    pts = ccw(poly)
    prism('concrete', pts, 0.0, height)
    # roof: parapet and a small machine room
    prism('concrete', inset(pts, 0.0), height, height + 1.2)
    prism('steps', inset(pts, 0.6), height + 0.2, height + 0.25)
    prism('concrete', inset(pts, 7.0), height, height + 4.5)
    # The two faces most across the V (north and south) carry the central
    # band; the other two the columns by the corners.
    n = len(pts)
    faces = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        t2 = (b - a)
        faces.append((a, b, abs(t2.x) > abs(t2.y)))
    for a, b, main in faces:
        t = Vector((*(b - a).normalized(), 0))
        nrm = Vector((t.y, -t.x, 0))  # outward for ccw
        p0 = Vector((a.x, a.y, 0))
        w = (b - a).length
        top = height - 8.0
        if main:
            bw = w * 0.42
            window_grid(p0, t, nrm, (w - bw) / 2, (w + bw) / 2, 7.2, top, 5)
            # lobby glass and canopy over the entrance
            quad('glass', p0 + t * (w * 0.25) + nrm * 0.02, p0 + t * (w * 0.75) + nrm * 0.02,
                 p0 + t * (w * 0.75) + nrm * 0.02 + UP * 5.0, p0 + t * (w * 0.25) + nrm * 0.02 + UP * 5.0)
            box('concrete', p0 + t * (w * 0.2) + UP * 5.2, t * (w * 0.6), nrm * 2.4, UP * 0.5)
        else:
            sw = w * 0.2
            window_grid(p0, t, nrm, 1.6, 1.6 + sw, 7.2, top, 3)
            window_grid(p0, t, nrm, w - 1.6 - sw, w - 1.6, 7.2, top, 3)
        # frieze: a row of triangles under the top
        k = 7 if main else 8
        for i in range(k):
            cx = w * (i + 0.5) / k
            s = min(1.1, w / k * 0.4)
            c = p0 + t * cx + nrm * 0.03 + UP * (height - 2.2)
            tri('dark', c - t * s + UP * s * 0.9, c + UP * -s * 0.9, c + t * s + UP * s * 0.9)
        # cornice under the frieze
        box('concrete', p0 - t * 0.3 + UP * (height - 4.4), t * (w + 0.6), nrm * 0.45, UP * 0.5)


def wing(poly, height, sign_at=None):
    """Terraced wing: setbacks with ribbon windows, parapets."""
    pts = ccw(poly)
    levels = [(0.0, 4.2, 0.0), (4.2, 7.6, 1.6), (7.6, height, 3.2)] if height > 8 else [(0.0, 3.4, 0.0), (3.4, height, 1.4)]
    for z0, z1, d in levels:
        p = inset(pts, d)
        prism('concrete', p, z0, z1)
        prism('glass', inset(p, -0.04), z0 + 0.9, z0 + 2.6)
        prism('frame', inset(p, -0.12), z1 - 0.35, z1)
    if sign_at:
        (x, z), yaw, size = sign_at
        bpy.ops.object.text_add(location=B(x, z, height * 0.62))
        txt = bpy.context.object
        txt.data.body = 'Casablanca\nTwin Center'
        txt.data.align_x = 'CENTER'
        txt.data.size = size
        txt.data.extrude = 0.06
        txt.rotation_euler = (math.pi / 2, 0, yaw)
        txt.data.materials.append(MATS['dark'])


def stairs(a, b, depth_dir, height, steps):
    """Flight of steps on the edge a-b (Blender points), going up toward depth_dir."""
    rise = height / steps
    run = 0.35
    t = b - a
    for i in range(steps):
        box('steps', a + depth_dir * (i * run), t, depth_dir * (steps - i) * run, UP * (rise * (i + 1)))


tower(TOWER_W, TOWER_H + 3.0)
tower(TOWER_E, TOWER_H)
wing(APEX, 6.6)
wing(WING_E, 10.4, sign_at=((147.4, 1973.8), math.radians(-90 + 56), 1.8))
wing(WING_W, 10.4, sign_at=((10.4, 1963.5), math.radians(-90 - 52), 1.8))
# Link between the towers: a terrace 4 m up, reached by wide stairs from the
# north (the open side of the V)
LH = 4.0
link = ccw(LINK)
prism('concrete', link, 0.0, LH)
prism('glass', inset(link, -0.04), 0.6, 3.2)
# In front of the link's north edge, climbing toward it (game +z)
a, b = B(78.5, 1962.5).to_3d(), B(95.5, 1959.2).to_3d()
t = (b - a).normalized()
d = Vector((t.y, -t.x, 0))
steps = 26  # 15 cm risers
start = a - d * (steps * 0.35)
stairs(start, start + (b - a), d, LH, steps)

def planar_uvs(bm, su, sv):
    """UVs in meters: walls by their horizontal direction and height (floors
    line up with the 7.2 m start of the window bands), tops seen from above."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        if abs(n.z) > 0.7:
            for l in f.loops:
                l[uv].uv = (l.vert.co.x / su, l.vert.co.y / sv)
        else:
            t = Vector((-n.y, n.x, 0)).normalized()
            for l in f.loops:
                l[uv].uv = (l.vert.co.dot(t) / su, (l.vert.co.z - 7.2) / sv)


coll = bpy.context.scene.collection
for key, bm in meshes.items():
    me = bpy.data.meshes.new('twin_' + key)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE:
        planar_uvs(bm, *TEX_SIZE[key])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('twin_' + key, me)
    coll.objects.link(o)
# Signs: text to mesh, joined with the dark parts
for o in list(coll.objects):
    if o.type == 'FONT':
        for x in coll.objects: x.select_set(False)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.convert(target='MESH')
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='JPEG')
tris = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', tris)
