"""Silhouette kit — reusable Blender helpers for the « silhouette » step of the
building pipelines (see tools/PIPELINE_V3_SILHOUETTE.md).

Taken from the 2026-10-29 rework of the 24 Codex V2.3 buildings
(tools/touche_claude/<key>/build*.py), made independent of any pipeline:
every function only needs bpy and returns the created object.
Plan coordinates are Blender ones (X, Y on the ground, Z up, metres).

    import sys; sys.path.insert(0, 'tools')
    from silhouette_kit import *
    plan = rr_loop(0, 0, 24, 12, {'sw': 2.5, 'se': 2.5})
    prism('Corps', plan, 0, 11.6, enduit)
    cornice('Corniche', plan, 11.6, enduit, overhang=.6)       # débord + nez
"""
import math
import bpy
from mathutils import Vector


def mesh(name, verts, faces, mat=None, collection=None, smooth_angle=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    if mat:
        me.materials.append(mat)
    if smooth_angle is not None:      # rounded corners read as curves, flat faces stay flat
        for p in me.polygons:
            p.use_smooth = True
        if hasattr(me, 'set_sharp_from_angle'):
            me.set_sharp_from_angle(angle=math.radians(smooth_angle))
    return ob


# ---- plans --------------------------------------------------------------

def rr_loop(x0, y0, x1, y1, r, seg=8):
    """Rounded rectangle, CCW. r = {'sw','se','ne','nw': radius} (missing = sharp)."""
    pts = []
    for key, cx, cy, a0 in (('sw', x0, y0, 180), ('se', x1, y0, 270), ('ne', x1, y1, 0), ('nw', x0, y1, 90)):
        rad = r.get(key, 0)
        if rad <= 1e-6:
            pts.append((cx, cy))
            continue
        sx = 1 if key in ('sw', 'nw') else -1
        sy = 1 if key in ('sw', 'se') else -1
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + sx * rad + rad * math.cos(a), cy + sy * rad + rad * math.sin(a)))
    return pts


def miters(pts, closed=True):
    """Miter vector at each vertex, pointing right of travel (= outward for a CCW loop)."""
    p = [Vector(q[:2]) for q in pts]
    n = len(p)

    def en(i, j):
        d = (p[j] - p[i]).normalized()
        return Vector((d.y, -d.x))
    out = []
    for i in range(n):
        a = en(i - 1, i) if (i > 0 or closed) else None
        b = en(i, (i + 1) % n) if (i < n - 1 or closed) else None
        out.append(b if a is None else a if b is None else (a + b) / (1 + a.dot(b)))
    return out


def is_ccw(pts):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])) > 0


def offset(pts, d, closed=True):
    """Grow a plan polyline by d metres outward (negative = inward); keeps rounded corners round."""
    s = -1 if (closed and not is_ccw(pts)) else 1
    return [tuple(Vector(q[:2]) + m * d * s) for q, m in zip(pts, miters(pts, closed))]


# ---- volumes ------------------------------------------------------------

def prism(name, loop, z0, z1, mat=None, **k):
    """Closed extrusion of a CCW plan loop between z0 and z1."""
    n = len(loop)
    v = [(x, y, z0) for x, y in loop] + [(x, y, z1) for x, y in loop]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return mesh(name, v, f, mat, smooth_angle=35, **k)


def ring(name, outer, inner, z0, z1, mat=None, **k):
    """Band between two loops of the same vertex count (cornice, acrotère, nez de dalle)."""
    n = len(outer)
    assert n == len(inner)
    v = [(x, y, z0) for x, y in outer] + [(x, y, z1) for x, y in outer] + \
        [(x, y, z0) for x, y in inner] + [(x, y, z1) for x, y in inner]
    O0, O1, I0, I1 = 0, n, 2 * n, 3 * n
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [(O0 + i, O0 + j, O1 + j, O1 + i), (I0 + j, I0 + i, I1 + i, I1 + j),
              (O1 + i, O1 + j, I1 + j, I1 + i), (O0 + j, O0 + i, I0 + i, I0 + j)]
    return mesh(name, v, f, mat, smooth_angle=35, **k)


def sweep(name, pts, profile, mat=None, closed=True, z=0.0, **k):
    """Sweep a closed 2D profile [(offset_out, dz), ...] along a plan polyline:
    moulured cornices, drip edges, bandeaux that follow curves and folds."""
    s = -1 if (closed and not is_ccw(pts)) else 1
    mv = miters(pts, closed)
    kk = len(profile)
    v = [(p[0] + m.x * o * s, p[1] + m.y * o * s, z + dz) for p, m in zip(pts, mv) for o, dz in profile]
    rows = len(pts)
    f = []
    for i in range(rows if closed else rows - 1):
        a, c = i * kk, ((i + 1) % rows) * kk
        f += [(a + j, a + (j + 1) % kk, c + (j + 1) % kk, c + j) for j in range(kk)]
    if not closed:
        f += [tuple(range(kk)), tuple(range((rows - 1) * kk, rows * kk))]
    return mesh(name, v, f, mat, smooth_angle=35, **k)


def cornice(name, loop, z, mat=None, overhang=.6, height=.45, nose=.12, **k):
    """Corniche / couvertine en débord sur tout le pourtour: base au nu du mur,
    nez saillant de `overhang`, petit larmier dessous (ombre portée visible de loin)."""
    prof = [(-.05, 0), (overhang - nose, 0), (overhang - nose, -.06), (overhang, -.02),
            (overhang, height), (-.05, height)]
    return sweep(name, loop, prof, mat, closed=True, z=z, **k)


def slab_nose(name, loop, z, mat=None, overhang=.8, thick=.35, **k):
    """Dalle en porte-à-faux / nez de dalle épais (balcons filants, terrasses en gradins)."""
    return ring(name, offset(loop, overhang), offset(loop, -.05), z - thick, z, mat, **k)


def canopy(name, x0, x1, y_wall, z, depth=1.4, thick=.25, slope=.0, outward=-1, mat=None, **k):
    """Auvent / marquise plate ou en pente devant une façade d'axe X (outward = côté rue en Y)."""
    yw, yo = y_wall, y_wall + outward * depth
    zo = z - slope
    v = [(x0, yw, z), (x1, yw, z), (x1, yo, zo), (x0, yo, zo),
         (x0, yw, z + thick), (x1, yw, z + thick), (x1, yo, zo + thick), (x0, yo, zo + thick)]
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    if outward > 0:
        f = [tuple(reversed(q)) for q in f]
    return mesh(name, v, f, mat, **k)


def louvers(name, x0, x1, y, z0, z1, pitch=.35, blade=(.06, .45), gap=.5, outward=-1, mat=None, vertical=True, **k):
    """Caisson de lames détaché de la façade de `gap` m (brise-soleil, claustra bois)."""
    v, f = [], []
    w, d = blade
    yc = y + outward * (gap + d / 2)
    n = int((x1 - x0) / pitch) if vertical else int((z1 - z0) / pitch)
    for i in range(n + 1):
        o = len(v)
        if vertical:
            xa = x0 + i * pitch
            c = [(xa - w / 2, yc - d / 2), (xa + w / 2, yc - d / 2), (xa + w / 2, yc + d / 2), (xa - w / 2, yc + d / 2)]
            v += [(cx, cy, z0) for cx, cy in c] + [(cx, cy, z1) for cx, cy in c]
        else:
            za = z0 + i * pitch
            for zz in (za - w / 2, za + w / 2):
                v += [(x0, yc - d / 2, zz), (x1, yc - d / 2, zz), (x1, yc + d / 2, zz), (x0, yc + d / 2, zz)]
        f += [(o, o + 3, o + 2, o + 1), (o + 4, o + 5, o + 6, o + 7)] + \
             [(o + j, o + (j + 1) % 4, o + 4 + (j + 1) % 4, o + 4 + j) for j in range(4)]
    return mesh(name, v, f, mat, **k)


def text3d(name, body, loc, size, mat=None, depth=.18, rot=(math.pi / 2, 0, 0), align='CENTER'):
    """Lettres d'enseigne en relief, converties en maillage (le glTF n'exporte pas les textes).
    depth >= .15 m : en dessous les lettres disparaissent à 30 m."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body, cu.size, cu.extrude, cu.align_x = body, size, depth / 2, align
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    if mat:
        cu.materials.append(mat)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    out = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(out)
    out.matrix_world = ob.matrix_world
    bpy.data.objects.remove(ob)
    out.name = name
    return out


# ---- contrôles ----------------------------------------------------------

def bounds(objs=None):
    """Bounds from the real vertices (glTF accessor min/max are sometimes wrong)."""
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs or [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def single_user_meshes():
    """Instanced glTF parts share their mesh: modifiers then fail ('multi-user data')."""
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and o.data.users > 1:
            o.data = o.data.copy()
