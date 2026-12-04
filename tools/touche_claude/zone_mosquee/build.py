"""Zone around the Hassan II mosque, the user's marks of 2026-10-30
(comparaisons/zone_mosquee_20261030/annotations_utilisateur.png):

- blue: a wall all round the large lot east of the mediatheque (the dome, the
  fields), the cemetery's wall (tools/build_cemetery.py: 4.4 m white rendered
  wall, its photo texture, a coping) set 0.8 m inside the sidewalks' inner
  edge (read on the game's own sidewalks, zones.json: never on a sidewalk);
- pink: two gates, their iron leaves wide open inward (the east inner
  street's mouth, near the south-west corner);
- the user's two Wydad graffiti (assets/zone_mosquee/tag_*.png, prep_tags.py)
  three times each on the wall's street face;
- green: a lawn (the city's grass, retextured in game) whose trees are props
  (the villa quarter's ficus): assets/zone_mosquee/jardin.props.json.

    blender -b -t 4 --python tools/touche_claude/zone_mosquee/build.py
"""
import json, math
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'assets/zone_mosquee'
Z = json.loads((HERE / 'zones.json').read_text())
PARTS = ROOT / 'assets/cemetery_parts'

INSET, WALL_T, WALL_H = 0.8, 0.45, 4.4
RNG = np.random.default_rng(1937)

bpy.ops.wm.read_factory_settings(use_empty=True)


def W(x, z, y=0.0):
    return Vector((x, -z, y))                  # game (x, y, z) -> Blender


def mat(name, color=(1, 1, 1), rough=.9, metal=0., tex=None, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            m.blend_method = 'CLIP' if hasattr(m, 'blend_method') else None
            try: m.surface_render_method = 'DITHERED'
            except Exception: pass
    return m


MATS = {
    'wall': mat('zm_wall', tex=PARTS / 'wall.png'),
    'coping': mat('zm_coping', tex=PARTS / 'coping.png'),
    'iron': mat('zm_iron', (0.10, 0.20, 0.14), .5, .6),
    'tag_8mai': mat('zm_tag_8mai', rough=.7, tex=OUT / 'tag_8mai.png', alpha=True),
    'tag_wydad': mat('zm_tag_wydad', rough=.7, tex=OUT / 'tag_wydad.png', alpha=True),
    'lawn': mat('+.Map-2-Landuse', (0.3, 0.45, 0.2)),
}
meshes = {k: bmesh.new() for k in MATS}
UVS = {k: bm.loops.layers.uv.new() for k, bm in meshes.items()}


def quad(key, vs, uvs):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(v) for v in vs])
    for l, uv in zip(f.loops, uvs): l[UVS[key]].uv = uv
    return f


def box(key, o, a, b, c):
    """Box origin o, edges a, b, c (UV: planar on its faces, 1 m)."""
    bm = meshes[key]
    vs = [bm.verts.new(o + a * i + b * j + c * k) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        face = bm.faces.new([vs[i] for i in f])
        for l in face.loops: l[UVS[key]].uv = (l.vert.co.x + l.vert.co.y, l.vert.co.z)


# --- the wall's line: the lot outline, offset inward ---------------------------------------
L = np.array(Z['lot'], float)
sgn = -1 if 0.5 * np.sum(L[:, 0] * np.roll(L[:, 1], -1) - np.roll(L[:, 0], -1) * L[:, 1]) < 0 else 1


def offset(ring, d):
    n = len(ring); out = []
    for i in range(n):
        p, a, b = ring[i], ring[i - 1], ring[(i + 1) % n]
        t1 = (p - a) / np.linalg.norm(p - a); t2 = (b - p) / np.linalg.norm(b - p)
        n1 = np.array([-t1[1], t1[0]]) * sgn; n2 = np.array([-t2[1], t2[0]]) * sgn
        m = n1 + n2; m /= np.linalg.norm(m)
        out.append(p + m * d / max(.35, float(m @ n1)))
    return np.array(out)


FACE = offset(L, INSET)                  # street face
BACK = offset(L, INSET + WALL_T)
seg = np.roll(FACE, -1, 0) - FACE; ln = np.hypot(*seg.T); S0 = np.r_[0, np.cumsum(ln)]; TOTAL = S0[-1]


def at(s):
    s %= TOTAL; i = int(np.searchsorted(S0, s, 'right') - 1); u = (s - S0[i]) / ln[i]
    f = FACE[i] + seg[i] * u; b = BACK[i] + (np.roll(BACK, -1, 0)[i] - BACK[i]) * u
    t = seg[i] / ln[i]; n = np.array([-t[1], t[0]]) * sgn
    return f, b, t, n, i


# gates: at each user's mark; where a street enters the lot there (its mouth,
# road and sidewalks crossing the wall's line), the gate spans it
MASK = np.load(HERE / 'lot_mask.npy'); MR, MX0, MZ0 = 0.5, 40.0, -180.0


def blocked(p):
    i, j = int((p[1] - MZ0) / MR), int((p[0] - MX0) / MR)
    return 0 <= i < MASK.shape[0] and 0 <= j < MASK.shape[1] and MASK[i, j] in (1, 2)


ss = np.arange(0, TOTAL, .25)
hit = [s for s in ss if blocked(at(s)[1])]          # the wall's inner face line
mouths, a = [], None
for s in hit:
    if a is None: a = b = s
    elif s - b > 1.0: mouths.append((a, b)); a = b = s
    else: b = s
if a is not None: mouths.append((a, b))
mouths = [(a, b) for a, b in mouths if b - a > 3]
gates = []
for gx, gz in Z['gates_user']:
    d = [np.hypot(*(at(s)[0] - (gx, gz))) for s in ss]
    s = ss[int(np.argmin(d))]
    near = [(a, b) for a, b in mouths if a - 15 < s < b + 15]
    gates.append((near[0][0] - .6, near[0][1] + .6) if near else (s - 2.5, s + 2.5))
print('mouths', [(round(a, 1), round(b, 1)) for a, b in mouths])
gates.sort()

# runs of wall between the gates, vertex by vertex (mitred corners, continuous)
cuts = sorted([0.0, TOTAL] + [x for g in gates for x in g])
runs = []
for a, b in zip(cuts[:-1], cuts[1:]):
    mid = (a + b) / 2
    if any(g0 < mid < g1 for g0, g1 in gates): continue
    runs.append((a, b))
# the run that wraps around s = 0 joined
if len(runs) > 1 and runs[0][0] == 0.0 and runs[-1][1] == TOTAL:
    runs = [(runs[-1][0], runs[0][1] + TOTAL)] + runs[1:-1]


def run_points(a, b):
    ss = [a] + [S0[i] + k * TOTAL for k in (0, 1) for i in range(len(FACE)) if a < S0[i] + k * TOTAL < b] + [b]
    return [(s, *at(s)[:2]) for s in sorted(ss)]


for a, b in runs:
    pts = run_points(a, b)
    for (s1, f1, b1), (s2, f2, b2) in zip(pts[:-1], pts[1:]):
        y0, y1, yc = -0.3, WALL_H, WALL_H + 0.18
        u1, u2 = s1 / 9.0, s2 / 9.0
        quad('wall', [W(*f1, y0), W(*f2, y0), W(*f2, y1), W(*f1, y1)], [(u1, -0.07), (u2, -0.07), (u2, 1), (u1, 1)])  # street face
        quad('wall', [W(*b2, y0), W(*b1, y0), W(*b1, y1), W(*b2, y1)], [(u2, -0.07), (u1, -0.07), (u1, 1), (u2, 1)])  # inside face
        # coping: 8 cm over each side
        fo = f1 + (f1 - b1) / WALL_T * .08; fo2 = f2 + (f2 - b2) / WALL_T * .08
        bo = b1 + (b1 - f1) / WALL_T * .08; bo2 = b2 + (b2 - f2) / WALL_T * .08
        quad('coping', [W(*fo, y1), W(*fo2, y1), W(*fo2, yc), W(*fo, yc)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)])
        quad('coping', [W(*bo2, y1), W(*bo, y1), W(*bo, yc), W(*bo2, yc)], [(u2, 0), (u1, 0), (u1, 1), (u2, 1)])
        quad('coping', [W(*fo, yc), W(*fo2, yc), W(*bo2, yc), W(*bo, yc)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)])
        quad('coping', [W(*fo, y1), W(*bo, y1), W(*bo2, y1), W(*fo2, y1)], [(u1, 0), (u1, 1), (u2, 1), (u2, 0)])
    # ends: piers a little higher than the wall
    for s in (a, b):
        f, bk, t, n, _ = at(s)
        d = 1 if s == a else -1
        o = f - t * (0.35 if d == 1 else 0.35) * 0 + (t * 0 if d == 1 else -t * 0.7)
        box('wall', W(*(f + (0 if d == 1 else -0.7) * t - n * 0.15), -0.3), Vector((*(t * .7 * (1, -1)), 0)), Vector((*(n * (WALL_T + .3) * (1, -1)), 0)), Vector((0, 0, WALL_H + .9)))
        box('coping', W(*(f + (-0.1 if d == 1 else -0.8) * t - n * 0.25), WALL_H + .6), Vector((*(t * .9 * (1, -1)), 0)), Vector((*(n * (WALL_T + .5) * (1, -1)), 0)), Vector((0, 0, .25)))

# open gates: two iron leaves per gate, swung 100 deg inward against the wall
for g0, g1 in gates:
    width = g1 - g0
    for k, s in enumerate((g0, g1)):
        f, bk, t, n, _ = at(s)
        hinge = f + n * (WALL_T + 0.1)
        sign = 1 if k == 0 else -1                       # leaf from each pier toward the gate's middle, then opened
        ang = math.radians(100) * sign
        dirv = t * sign
        c, si = math.cos(ang), math.sin(ang)
        # rotate the closing direction inward (toward n)
        leaf = dirv * c + n * si * sign
        leaf /= np.linalg.norm(leaf)
        Lw = min(width / 2, 5.5)
        H = 3.5 if width < 8 else 3.0
        e = lambda v: Vector((v[0], -v[1], 0))
        o = W(*hinge, 0.05)
        box('iron', o, e(leaf * Lw), e(np.array([-leaf[1], leaf[0]]) * .06), Vector((0, 0, .12)))
        box('iron', o + Vector((0, 0, H - .2)), e(leaf * Lw), e(np.array([-leaf[1], leaf[0]]) * .06), Vector((0, 0, .12)))
        box('iron', o + Vector((0, 0, H * .5)), e(leaf * Lw), e(np.array([-leaf[1], leaf[0]]) * .06), Vector((0, 0, .08)))
        for q in np.arange(0.0, Lw, 0.16):
            box('iron', o + e(leaf * q), e(leaf * .03), e(np.array([-leaf[1], leaf[0]]) * .06), Vector((0, 0, H)))

# tags: three of each on the street face, spread along the wall, away from gates and corners
sizes = {'tag_8mai': (4.0, 4.0 * 940 / 1024), 'tag_wydad': (6.2, 6.2 * 604 / 1024)}
spots, s = [], 30.0
step = TOTAL / 6
for k in range(6):
    s = 25 + k * step
    for _ in range(60):
        key = 'tag_8mai' if k % 2 == 0 else 'tag_wydad'
        w, h = sizes[key]
        ok = all(not (g0 - 3 < s + d < g1 + 3) for g0, g1 in gates for d in (0, w))
        i0, i1 = at(s)[4], at(s + w)[4]
        if ok and i0 == i1 and ln[i0] > w + 2: break       # on one straight stretch
        s += 4
    spots.append((key, s))
for key, s in spots:
    w, h = sizes[key]
    f1, _, t, n, _ = at(s); f2 = f1 + t * w
    out = -n * 0.02                                       # just off the street face
    y0 = 0.35 + RNG.uniform(0, .5)
    quad(key, [W(*(f1 + out), y0), W(*(f2 + out), y0), W(*(f2 + out), y0 + h), W(*(f1 + out), y0 + h)],
         [(0, 0), (1, 0), (1, 1), (0, 1)])


def export(keys, path, name):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    coll = bpy.context.scene.collection
    for key in keys:
        bm = meshes[key]
        if not bm.faces: continue
        me = bpy.data.meshes.new(name + '_' + key); bm.normal_update(); bm.to_mesh(me)
        me.materials.append(MATS[key])
        coll.objects.link(bpy.data.objects.new(name + '_' + key, me))
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_apply=True)
    print('written', path, path.stat().st_size // 1024, 'ko')


export(['wall', 'coping', 'iron', 'tag_8mai', 'tag_wydad'], OUT / 'mur_lot.glb', 'mur_lot')

# --- the garden --------------------------------------------------------------------------------
G = np.array(Z['garden'], float)
bm = meshes['lawn']
f = bm.faces.new([bm.verts.new(W(x, z, 0.06)) for x, z in G])
bmesh.ops.triangulate(bm, faces=[f])
for face in bm.faces:
    face.normal_update()
    if face.normal.z < 0: face.normal_flip()
export(['lawn'], OUT / 'jardin.glb', 'map_5osm_vegetation_jardin')


def inside(x, z, poly):
    c = False
    for i in range(len(poly)):
        (xi, zi), (xj, zj) = poly[i], poly[i - 1]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi: c = not c
    return c


def edge_dist(x, z, poly):
    d = 1e9
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]; ab = b - a; t = np.clip(((x, z) - a) @ ab / (ab @ ab), 0, 1)
        d = min(d, np.hypot(*((x, z) - (a + ab * t))))
    return d


trees = []
lo, hi = G.min(0), G.max(0)
for _ in range(4000):
    x, z = RNG.uniform(lo, hi)
    if not inside(x, z, G) or edge_dist(x, z, G) < 3.0: continue
    if any(math.hypot(x - a, z - b) < 7.5 for _, a, _, b, _ in trees): continue
    kind = 'ficus_villa_free' if RNG.random() < .7 else 'ficus_villa_small_free'
    trees.append([kind, round(x, 2), 0.06, round(z, 2), round(float(RNG.uniform(-3.14, 3.14)), 2)])
json.dump(trees, open(OUT / 'jardin.props.json', 'w'))
print('garden trees', len(trees), 'wall length', round(TOTAL, 1), 'gates', [(round(a, 1), round(b, 1)) for a, b in gates], 'tags', [(k, round(s, 1)) for k, s in spots])
