"""Sand dunes, then a beach going down under the sea, from the seafront
railing by the Cascade (tools/place_corniche_sw.py) to Anfa Place, between
the railings / the police station and the ocean (2026-10-29, the user's:
« en te basant sur ce modèle, fais des dunes de sable (et après l'océan)
depuis les garde-corps près de la Cascade jusqu'à Anfa Place »).

The sand is « Eroded sand edge on Rügen beach » (hhdev, Sketchfab,
CC BY 4.0), made ready by tools/prep_dunes_scan.py (assets/dunes_corniche/):
its trampled dry sand on the dunes, its smooth wet sand on the beach, and its
eroded edge (the little sand cliff) laid in runs along the dunes' foot.

The land line: the railing from the Cabestan's wall past the Cascade (in
front of it: 9 m out) round the roundabout to the police station, then the
railings by the McDonald's (tools/place_corniche_mcdo.py: the one from the
station west, then the beach railing down to z 440, by Anfa Place), all
recomputed by tools/dunes_lines.py; the sand starts in their low wall.
Across it (d: metres out from the line, u: along it):
  - dunes: a ridged noise along the shore, crests 1.2 to 3 m over a sand
    plateau, low against the wall (0.33 m);
  - their foot: a drop of ~0.7 m down to the beach, steep where the scan's
    eroded edge stands (its pieces, x2), gentle elsewhere;
  - the beach: 13 to 18 m down to the water (-0.35) at Dw (~30 m out, at
    least 10 m past the city's own coast, read from the tiles), then on down
    under the sea (12 %) for 14 m: no hole nor step at the water's edge;
  - over the city's ground (the old seafront strip) the sand never lower
    than 8 cm over it; both ends tapered over 45 m to that.
  - marram grass tufts (crossed cards, alpha mask) on the dunes.

    blender -b -t 4 --python tools/build_dunes_corniche.py -- assets/dunes_corniche.glb

Writes <out>.glb (game coordinates: a landmark at the origin) and <out>.json
(replace + noTrees: the map's trees and buildings on the old strip).
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import dunes_lines as DL

out = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
DIR = 'assets/dunes_corniche'
INFO = json.load(open(f'{DIR}/scan_info.json'))
RNG = np.random.default_rng(29102026)
GRID = 0.5
SEA = -0.35
# the white building behind the Cascade (tools/touche_claude/cascade_amenagement): the sand flat under it (0.1 m), eased over 3 m round it
FLAT_FILE = 'assets/cascade_amenagement/batiment.json'
FLAT = [np.array(q, float) for q in json.load(open(FLAT_FILE))['flat']] if os.path.exists(FLAT_FILE) else []


def flat_dist(P):
    """Distance of points P (n, 2) outside the flat footprints (0 inside; inf without any)."""
    best = np.full(len(P), np.inf)
    for F in FLAT:
        c = F.mean(0); d = np.zeros(len(P))
        for i in range(4):
            a, b = F[i], F[(i + 1) % 4]
            t = (b - a) / np.linalg.norm(b - a); n = np.array([t[1], -t[0]])
            if np.dot(c - a, n) > 0: n = -n                 # (outward)
            d = np.maximum(d, (P - a) @ n)
        best = np.minimum(best, np.maximum(d, 0))
    return best


# --- the land line ---------------------------------------------------------------------------
def resample(Q, step=1.0):
    L = DL.length(Q)
    return np.array([DL.at(Q, s) for s in np.arange(0, L, step)] + [Q[-1]])


SW = DL.corniche_sw()
MC = DL.corniche_mcdo()
CORN = SW['CORN']                                       # (south-west to north-east)
c0, c1 = SW['cascade']
ss = np.arange(SW['L'], 0, -1.0)                        # (from the wall's end down to the station)
pts = []
for s in ss:
    p = DL.at(CORN, s)
    a, b = DL.at(CORN, max(0.0, s - 0.5)), DL.at(CORN, min(SW['L'], s + 0.5))
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([t[1], -t[0]])
    if np.dot(n, [-1, -1]) < 0: n = -n
    # in the low wall (0.25 m out), or in front of the Cascade (its 8.5 m deep footprint)
    bump = (np.clip((s - (c0 - 4)) / 4, 0, 1) * np.clip(((c1 + 4) - s) / 4, 0, 1))
    bump = bump * bump * (3 - 2 * bump)
    # (2026-10-31: the sand up to the corniche in front of the Cascade too, flat under its frontage
    # and the white building behind it, tools/touche_claude/cascade_amenagement: the coast straight)
    if FLAT: bump = 0.0
    pts.append(p + n * (0.25 + 8.6 * bump))
chain1 = MC['users'][0][::-1]                           # (the station's railing, east to west)
LINE = np.vstack([np.array(pts), resample(chain1, 1.0)[1:], resample(MC['BEACH'], 1.0)[1:]])
# (a little smoothing: no kink where the pieces meet)
LINE = DL.smooth(LINE, 2)
# DUNES_SCOPE=cascade (2026-10-30, the user: « sans passer bcp de temps, sur la corniche où se
# trouve la Cascade »): only the railing past the Cascade, not on to Anfa Place
if os.environ.get('DUNES_SCOPE') == 'cascade':
    LINE = DL.smooth(np.array(pts), 2)
SEG_A, SEG_B = LINE[:-1], LINE[1:]
SEG_L = np.linalg.norm(SEG_B - SEG_A, axis=1)
SEG_U0 = np.concatenate([[0], np.cumsum(SEG_L)[:-1]])
LTOT = float(SEG_L.sum())
SEG_T = (SEG_B - SEG_A) / SEG_L[:, None]
SEG_N = np.stack([-SEG_T[:, 1], SEG_T[:, 0]], 1)        # (the right of the way: the sea)
U_CORNER = float(len(pts) - 1) if os.environ.get('DUNES_SCOPE') != 'cascade' else 1e9                          # (the station's corner: no edge pieces round it)
print('LINE %.0f m, %d points' % (LTOT, len(LINE)))


def project(P):
    """Nearest point of the line for points P (n, 2): u (along it), d (out to the sea, signed), the normal."""
    U = np.empty(len(P)); D = np.empty(len(P)); NN = np.empty((len(P), 2))
    for i0 in range(0, len(P), 4000):
        Q = P[i0:i0 + 4000]
        rel = Q[:, None, :] - SEG_A[None]
        tt = np.clip((rel * SEG_T[None]).sum(2), 0, SEG_L[None])
        foot = SEG_A[None] + tt[..., None] * SEG_T[None]
        dist = np.linalg.norm(Q[:, None, :] - foot, axis=2)
        k = dist.argmin(1)
        r = np.arange(len(Q))
        U[i0:i0 + 4000] = SEG_U0[k] + tt[r, k]
        side = np.sign((rel[r, k] * SEG_N[k]).sum(1))
        D[i0:i0 + 4000] = dist[r, k] * np.where(side == 0, 1, side)
        NN[i0:i0 + 4000] = SEG_N[k]
    return U, D, NN


def line_at(u):
    k = np.clip(np.searchsorted(SEG_U0, u, side='right') - 1, 0, len(SEG_L) - 1)
    return SEG_A[k] + SEG_T[k] * (u - SEG_U0[k])[..., None] if np.ndim(u) else SEG_A[k] + SEG_T[k] * (u - SEG_U0[k]), SEG_T[k], SEG_N[k]


# --- noise ------------------------------------------------------------------------------------
_perm = RNG.permutation(256); _perm = np.concatenate([_perm, _perm])
_ang = RNG.uniform(0, 2 * np.pi, 256); _grad = np.stack([np.cos(_ang), np.sin(_ang)], 1)


def perlin(x, y):
    xi, yi = np.floor(x).astype(int) & 255, np.floor(y).astype(int) & 255
    xf, yf = x - np.floor(x), y - np.floor(y)
    f = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
    u, v = f(xf), f(yf)

    def g(ix, iy, dx, dy):
        h = _perm[_perm[ix] + iy]
        return _grad[h, 0] * dx + _grad[h, 1] * dy
    n00, n10 = g(xi, yi, xf, yf), g(xi + 1, yi, xf - 1, yf)
    n01, n11 = g(xi, yi + 1, xf, yf - 1), g(xi + 1, yi + 1, xf - 1, yf - 1)
    return (n00 * (1 - u) + n10 * u) * (1 - v) + (n01 * (1 - u) + n11 * u) * v      # (about -0.7..0.7)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


ALONG = np.array([-0.70, 0.71]); ALONG /= np.linalg.norm(ALONG)   # (the shore's mean way, north-east to south-west)
ACROSS = np.array([-ALONG[1], ALONG[0]])


# --- the city's ground (old seafront strip): where its land ends, from the tiles -------------
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in ('tile_-3_0', 'tile_-3_-1'):
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(f'assets/casablanca_tiles/{f}.glb'))
X0, Z0 = float(LINE[:, 0].min() - 80), float(LINE[:, 1].min() - 80)
NX, NZ = int(LINE[:, 0].max() + 80 - X0), int(LINE[:, 1].max() + 80 - Z0)
gx, gz = np.meshgrid(X0 + np.arange(NX) + 0.5, Z0 + np.arange(NZ) + 0.5)
_, gd, _ = project(np.stack([gx.ravel(), gz.ravel()], 1))
gd = gd.reshape(NZ, NX)
LAND = np.zeros((NZ, NX), bool)
dg = bpy.context.evaluated_depsgraph_get()
for j, i in zip(*np.nonzero((gd > -1) & (gd < 70))):
    ok, loc, nor, idx, ob, _ = bpy.context.scene.ray_cast(dg, Vector((gx[j, i], -gz[j, i], 200)), Vector((0, 0, -1)))
    if ok:
        mats = ob.data.materials
        m = mats[ob.data.polygons[idx].material_index].name if mats else ''
        LAND[j, i] = 'Natural' not in m
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for me_ in list(bpy.data.meshes): bpy.data.meshes.remove(me_)
# (a little grown: the sand covers its ragged edge)
LANDG = LAND.copy()
for dj in (-1, 0, 1):
    for di in (-1, 0, 1): LANDG |= np.roll(np.roll(LAND, dj, 0), di, 1)


def on_land(P):
    i = np.clip((P[:, 0] - X0).astype(int), 0, NX - 1); j = np.clip((P[:, 1] - Z0).astype(int), 0, NZ - 1)
    return LANDG[j, i]


# the old coast's distance from the line, per metre of u
UU = np.arange(0, LTOT + 1, 1.0)
COAST = np.zeros(len(UU))
for k, u in enumerate(UU):
    p, t, n = line_at(u)
    ds = np.arange(0, 70, 0.5)
    q = p[None] + n[None] * ds[:, None]
    land = LAND[np.clip((q[:, 1] - Z0).astype(int), 0, NZ - 1), np.clip((q[:, 0] - X0).astype(int), 0, NX - 1)]
    COAST[k] = ds[np.nonzero(land)[0].max()] if land.any() else 0.0
COAST = np.array([np.median(COAST[max(0, k - 4):k + 5]) for k in range(len(COAST))])
print('COAST: the city ground %.0f..%.0f m out of the line' % (COAST.min(), COAST.max()))


def smooth1(a, k):
    return np.array([a[max(0, i - k):i + k + 1].mean() for i in range(len(a))])


# --- the profile's parameters along u ---------------------------------------------------------
n1 = perlin(UU / 90.0, np.full_like(UU, 3.3))
n2 = perlin(UU / 45.0, np.full_like(UU, 7.7))
DW = np.maximum(31.0 + 5.0 * n1, COAST + 10.0)
DW = smooth1(DW, 40)
BEACH_W = 15.5 + 3.0 * n2
HS = 0.42 + 0.10 * perlin(UU / 30.0, np.full_like(UU, 1.9))
TAPER = smoothstep(0, 45, UU) * smoothstep(0, 45, LTOT - UU)
# the eroded foot: in runs, ~1/5 of the way, none round the station's corner nor near the ends
ero = (perlin(UU / 22.0, np.full_like(UU, 5.1)) > 0.08) & (TAPER > 0.99) & (np.abs(UU - U_CORNER) > 45)
ERO = smooth1(ero.astype(float), 3)
WR = 0.7 + (3.8 - 0.7) * (1 - ERO)
DS = DW - BEACH_W
COAST_S = smooth1(COAST, 6)


def param(a, u): return np.interp(u, UU, a)


def height(P, U=None, D=None):
    """The sand's height at points P (game x, z)."""
    if U is None: U, D, _ = project(P)
    tt = param(TAPER, U); dw = param(DW, U)
    ds = np.minimum(param(DS, U), dw - 6.0)
    wr = param(WR, U); hs = param(HS, U) * tt
    bt = 0.08 + 0.42 * tt
    hb0 = 0.08 + 0.25 * tt
    pa, pb = P @ ALONG, P @ ACROSS
    # dunes: ridges along the shore, some cross ones, crest heights 1..2.6 m
    r1 = np.clip(1 - np.abs(perlin(pa / 30.0, pb / 11.0)) * 2.4, 0, 1) ** 1.6
    r2 = np.clip(1 - np.abs(perlin(pa / 13.0 + 40, pb / 17.0)) * 2.4, 0, 1) ** 2
    blob = perlin(pa / 9.0 + 17, pb / 7.0 + 3) * 0.5 + 0.5
    f = np.clip(0.65 * r1 + 0.25 * r2 + 0.25 * blob - 0.08, 0, 1)
    A = 0.5 + 0.7 * np.clip(perlin(pa / 110.0 + 9, pb / 50.0) * 1.2 + 0.5, 0, 1)
    plateau = bt + hs * (1 - smoothstep(ds - wr, ds, D))
    base = hb0 + (plateau - hb0) * smoothstep(0.0, 4.0, D)
    dunes = A * f * smoothstep(0.8, 6.0, D) * (1 - smoothstep(ds - wr - 6.0, ds - wr - 1.6, D)) * tt
    land_side = base + dunes
    beach = SEA + (bt - SEA) * np.clip((dw - D) / np.maximum(dw - ds, 1.0), 0, 1) ** 0.85
    beach = np.where(D > dw, SEA - 0.12 * (D - dw), beach)
    h = np.where(D <= ds, land_side, beach)
    h = np.where(on_land(P), np.maximum(h, 0.08), h)
    fk = smoothstep(1.0, 4.0, flat_dist(P))
    h = 0.05 + (h - 0.05) * fk
    return h, U, D, ds, dw


# --- the terrain mesh: a 0.5 m grid along the shore ---------------------------------------------
pa_all, pb_all = LINE @ ALONG, LINE @ ACROSS
A0, A1 = pa_all.min() - 30, pa_all.max() + 30
B0, B1 = pb_all.min() - 75, pb_all.max() + 75     # (2026-10-31: was + 5, the beach cut short where the line runs furthest out, by the Cascade)
na, nb = int((A1 - A0) / GRID) + 1, int((B1 - B0) / GRID) + 1
ga, gb = np.meshgrid(A0 + np.arange(na) * GRID, B0 + np.arange(nb) * GRID)
GP = ga[..., None] * ALONG + gb[..., None] * ACROSS                # (nb, na, 2) game x, z
GPf = GP.reshape(-1, 2)
# (only near the line first: the rest is far off)
near = np.zeros(len(GPf), bool)
for i0 in range(0, len(GPf), 20000):
    Q = GPf[i0:i0 + 20000]
    near[i0:i0 + 20000] = np.min(np.linalg.norm(Q[:, None, :] - LINE[None, ::5], axis=2), 1) < 75
idx = np.nonzero(near)[0]
U = np.full(len(GPf), -1.0); D = np.full(len(GPf), -99.0)
U[idx], D[idx], _ = project(GPf[idx])
dwv = np.full(len(GPf), 0.0); dwv[idx] = param(DW, U[idx])
inside = near & (D > -0.6) & (D < dwv + 14.0) & (U > 0.05) & (U < LTOT - 0.05)
H = np.zeros(len(GPf))
H[inside], _, _, DSV, _ = height(GPf[inside], U[inside], D[inside])
dsv = np.full(len(GPf), 0.0); dsv[inside] = DSV
# the edge in the wall: the vertices short of it put on it
Pv = GPf.copy()
sn = inside & (D < 0.0)
_, _, NN = project(GPf[sn])
Pv[sn] = GPf[sn] - NN * D[sn][:, None]
ins = inside.reshape(nb, na)
cell = ins[:-1, :-1] & ins[1:, :-1] & ins[:-1, 1:] & ins[1:, 1:]
vid = -np.ones(len(GPf), int); vid[inside] = np.arange(inside.sum())
jj, ii = np.nonzero(cell)
q = [(jj * na + ii), (jj * na + ii + 1), ((jj + 1) * na + ii + 1), ((jj + 1) * na + ii)]
faces = np.stack([vid[k] for k in q], 1)
verts = np.stack([Pv[inside, 0], -Pv[inside, 1], H[inside]], 1)
# beach (1) / dunes (0): by the face's middle, from its d against the foot
fd = D[q[0]] * 0.25 + D[q[1]] * 0.25 + D[q[2]] * 0.25 + D[q[3]] * 0.25
fds = (dsv[q[0]] + dsv[q[1]] + dsv[q[2]] + dsv[q[3]]) / 4
fmat = (fd > fds - 0.15).astype(int)
# (faces wound counter-clockwise seen from above in Blender: checked below)
print('GRID %d x %d, %d vertices, %d quads' % (na, nb, len(verts), len(faces)))

me = bpy.data.meshes.new('dunes')
me.from_pydata(verts.tolist(), [], faces.tolist())
me.polygons.foreach_set('material_index', fmat)
me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
me.update()
nz = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', nz)
if (nz.reshape(-1, 3)[:, 2] < 0).mean() > 0.5: me.flip_normals()
dunes = bpy.data.objects.new('dunes_sand', me); bpy.context.scene.collection.objects.link(dunes)


def tex_material(name, img, nimg, tile, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(img))
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(os.path.abspath(nimg)); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough
    m.use_backface_culling = True
    m['tile'] = tile
    return m


DRY = tex_material('sand_dunes', f'{DIR}/sand_dry.jpg', f'{DIR}/sand_dry_n.jpg', INFO['tiles']['dry']['metres'], 0.95)
WET = tex_material('sand_beach', f'{DIR}/sand_wet.jpg', f'{DIR}/sand_wet_n.jpg', INFO['tiles']['wet']['metres'], 0.8)
me.materials.append(DRY); me.materials.append(WET)

# decimated: flat beach and sea floor need far fewer triangles than the dunes
nt0 = len(me.polygons) * 2
dm = dunes.modifiers.new('dec', 'DECIMATE'); dm.ratio = min(1.0, 110000 * max(1.0, LTOT / 542) / nt0)   # (the Cascade stretch's density); dm.use_collapse_triangulate = True
bpy.context.view_layer.objects.active = dunes
dunes.select_set(True)
bpy.ops.object.modifier_apply(modifier='dec')
print('TERRAIN %d -> %d triangles' % (nt0, len(me.polygons)))

# UVs (along the shore: the scan's rows along it) and the colours (wet near the water, drifts of tone)
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
PV = np.stack([co[:, 0], -co[:, 1]], 1)
Uv, Dv, _ = project(PV)
_, _, _, dsv2, dwv2 = height(PV, Uv, Dv)
pa, pb = PV @ ALONG, PV @ ACROSS
tone = 0.93 + 0.07 * np.clip(perlin(pa / 23.0 + 3, pb / 19.0) * 1.5, -1, 1)
wet = smoothstep(dwv2 - 9.0, dwv2 - 0.5, Dv)
under = smoothstep(dwv2, dwv2 + 4.0, Dv)
foot = smoothstep(dsv2 + 3.0, dsv2, Dv) * (Dv > dsv2 - 0.3)                # (the dry upper beach, lighter)
# (the dunes' foot a little darker, damp: their dry sand meets the beach's wet one in the same tone)
dfoot = smoothstep(dsv2 - 3.5, dsv2, Dv) * (Dv <= dsv2 + 0.3)
shade = tone * (1 - 0.30 * wet - 0.25 * under - 0.14 * dfoot) + 0.04 * foot
warm = np.stack([shade * 1.0, shade * 0.93, shade * 0.80], 1)          # (the Atlantic's golden sand: the scan's is greyer)
col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
col.data.foreach_set('color', np.concatenate([np.clip(warm, 0, 1), np.ones((len(warm), 1))], 1).ravel())
me.color_attributes.active_color = col
uvl = me.uv_layers.new(name='UVMap')
li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
pm = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', pm)
ls = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_start', ls)
lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt)
loop_mat = np.repeat(pm, lt)
tiles = np.array([INFO['tiles']['dry']['metres'], INFO['tiles']['wet']['metres']])
uv = np.stack([pa[li] / tiles[loop_mat, 0], pb[li] / tiles[loop_mat, 1]], 1)
uvl.data.foreach_set('uv', uv.ravel())
me.update()

# --- the eroded edge: the scan's pieces in runs along the dunes' foot ---------------------------
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(f'{DIR}/edge_pieces.glb'))
PIECES = sorted([o for o in bpy.data.objects if o not in before and o.type == 'MESH'], key=lambda o: o.name)
for o in [o for o in bpy.data.objects if o not in before and o.type != 'MESH']: bpy.data.objects.remove(o)
for o in PIECES:
    o.parent = None; o.matrix_world = Matrix.Identity(4)
    # (their imported custom normals would not turn with them: dropped, smooth shading instead)
    bpy.context.view_layer.objects.active = o
    for x in bpy.context.scene.objects: x.select_set(x is o)
    if o.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
PL = INFO['pieces'][0]['length']; STEP0 = INFO['edge_height']
SC = 2.0                                                    # (x2: a 2.8 m piece, its edge 0.5..0.9 m)
runs, cur = [], []
for k, e in enumerate(ERO > 0.99):
    if e: cur.append(UU[k])
    elif cur: runs.append((cur[0], cur[-1])); cur = []
if cur: runs.append((cur[0], cur[-1]))
edge_objs = []
for (ua, ub) in runs:
    if ub - ua < SC * PL: continue
    n_ = int((ub - ua) / (SC * PL * 0.93))
    us = np.linspace(ua, ub - SC * PL * 0.93, n_) if n_ > 1 else np.array([ua])
    for k, u0 in enumerate(us):
        src = PIECES[RNG.integers(len(PIECES))]
        o = bpy.data.objects.new(f'edge_{len(edge_objs)}', src.data.copy()); bpy.context.scene.collection.objects.link(o)
        p, t, nrm = line_at(u0)
        ds = float(param(DS, u0)); bt = 0.5; hs = float(param(HS, u0))
        X3 = Vector((t[0], -t[1], 0)); Y3 = Vector((-nrm[0], nrm[1], 0))        # (y: to the land, the upper sand)
        flip = X3.cross(Y3).z < 0
        if flip: X3 = -X3
        base = p + nrm * (ds + 0.25 + (0.04 if k % 2 else 0.0))
        if flip: base = base + t * SC * PL
        M = Matrix((X3 * SC, Y3 * SC, Vector((0, 0, hs / STEP0)))).transposed().to_4x4()
        # 12 cm over the sand it stands on (not in the same plane: no shadow acne), its cut rim
        # 0.3 m down into it (no gap seen under it)
        M.translation = Vector((base[0], -base[1], bt + 0.12))
        bm_ = bmesh.new(); bm_.from_mesh(o.data)
        for v in bm_.verts:
            if v.is_boundary: v.co.z -= 0.15
        bm_.to_mesh(o.data); bm_.free()
        o.data.transform(M)
        # the run's two ends: the piece let down onto the sand over 1.2 m
        mco = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', mco); mco = mco.reshape(-1, 3)
        Pp = np.stack([mco[:, 0], -mco[:, 1]], 1)
        uq, dq, _ = project(Pp)
        hq = height(Pp, uq, dq)[0]
        s = np.zeros(len(mco))
        if k == 0: s = np.maximum(s, smoothstep(u0 + 1.4, u0, uq))
        if k == len(us) - 1:
            ue = u0 + SC * PL
            s = np.maximum(s, smoothstep(ue - 1.4, ue, uq))
        mco[:, 2] = mco[:, 2] * (1 - s) + (hq + 0.03) * s
        o.data.vertices.foreach_set('co', mco.ravel()); o.data.update()
        edge_objs.append(o)
for o in PIECES: bpy.data.objects.remove(o)
print('EDGE %d runs, %d pieces' % (len([r for r in runs if r[1] - r[0] >= SC * PL]), len(edge_objs)))
# (one mesh per piece kind would be shared; they are bent at the runs' ends: joined, one per material)
by_mat = {}
for o in edge_objs: by_mat.setdefault(o.data.materials[0].name, []).append(o)
for name, objs in by_mat.items():
    for x in bpy.context.scene.objects: x.select_set(x in objs)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); objs[0].name = 'dune_' + name; objs[0].data.name = 'dune_' + name
    objs[0].data.materials[0].use_backface_culling = True

# --- marram grass: crossed cards on the dunes -------------------------------------------------
TW, TH = 256, 256
img = np.zeros((TH, TW, 4), np.float32)
yy, xx = np.mgrid[0:TH, 0:TW]
for b_ in range(70):
    x0 = TW / 2 + RNG.normal(0, TW * 0.08); lean = RNG.normal(0, 0.55); hgt = RNG.uniform(0.45, 0.98) * TH
    w0 = RNG.uniform(1.6, 3.2)
    tt_ = np.clip((TH - 1 - yy) / hgt, 0, 1)                   # (0 at the root, 1 at the tip)
    xc = x0 + lean * (TH - 1 - yy) * (0.4 + 0.6 * tt_) ** 1.5 * 0.9
    m_ = (np.abs(xx - xc) < w0 * (1 - tt_) + 0.6) & ((TH - 1 - yy) < hgt)
    g_ = RNG.uniform(0.75, 1.1)
    c_ = np.array([0.42, 0.45, 0.22]) * g_ * (1 - tt_[..., None] * 0.15) + np.array([0.30, 0.24, 0.10]) * tt_[..., None] * RNG.uniform(0.3, 1.0)
    img[m_, :3] = c_[m_]; img[m_, 3] = 1
gimg = bpy.data.images.new('oyat', TW, TH, alpha=True)
gimg.pixels.foreach_set(img[::-1].ravel())
gimg.file_format = 'PNG'; gimg.pack()
GM = bpy.data.materials.new('oyat'); GM.use_nodes = True; GM.use_backface_culling = False
nt = GM.node_tree; b = nt.nodes['Principled BSDF']
t = nt.nodes.new('ShaderNodeTexImage'); t.image = gimg
rnd = nt.nodes.new('ShaderNodeMath'); rnd.operation = 'ROUND'
nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], rnd.inputs[0])
nt.links.new(rnd.outputs[0], b.inputs['Alpha']); b.inputs['Roughness'].default_value = 0.9
try: GM.surface_render_method = 'DITHERED'
except Exception: pass
cand = RNG.uniform([A0, B0], [A1, B1], (int(60000 * max(1.0, LTOT / 542)), 2))
CP = cand[:, :1] * ALONG + cand[:, 1:] * ACROSS
cu, cd, _ = project(CP)
cds = param(DS, cu) - param(WR, cu)
dens = perlin(CP @ ALONG / 14.0, CP @ ACROSS / 14.0)
keep = (cd > 2.0) & (cd < cds - 1.2) & (cu > 20) & (cu < LTOT - 20) & (param(TAPER, cu) > 0.6) & (dens > 0.05)
CP = CP[keep][:int(520 * max(1.0, LTOT / 542))]
CP = CP[flat_dist(CP) > 2.0]                            # (no tufts on the building's pad)
ch = height(CP)[0]
bm = bmesh.new(); uvb = bm.loops.layers.uv.verify()
for (x, z), h in zip(CP, ch):
    s_ = RNG.uniform(0.7, 1.25); a0 = RNG.uniform(0, np.pi)
    for c_ in range(3):
        a = a0 + c_ * np.pi / 3
        dx, dz = math.cos(a) * 0.55 * s_, math.sin(a) * 0.55 * s_
        v = [bm.verts.new((x - dx, -(z - dz), h - 0.05)), bm.verts.new((x + dx, -(z + dz), h - 0.05)),
             bm.verts.new((x + dx, -(z + dz), h + 0.85 * s_)), bm.verts.new((x - dx, -(z - dz), h + 0.85 * s_))]
        f_ = bm.faces.new(v)
        for l, uv_ in zip(f_.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]): l[uvb].uv = uv_
gme = bpy.data.meshes.new('dune_oyat'); bm.to_mesh(gme); bm.free()
gme.materials.append(GM)
grass = bpy.data.objects.new('dune_oyat', gme); bpy.context.scene.collection.objects.link(grass)
print('OYAT %d tufts' % len(CP))

# --- export ----------------------------------------------------------------------------------
for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO',
                          export_image_quality=88, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
tri = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')
print('WRITTEN', out, '%.1f MB' % (os.path.getsize(out) / 1e6), tri, 'triangles')

# --- what it replaces: the map's trees and buildings on the old strip ---------------------------
polys = []
for u0 in np.arange(0, LTOT, 15.0):
    u1 = min(LTOT, u0 + 15.0)
    a0, _, na_ = line_at(u0); a1, _, nb_ = line_at(u1)
    c0_, c1_ = float(param(COAST_S, u0)) + 2, float(param(COAST_S, u1)) + 2
    poly = [a0 + na_ * 0.6, a1 + nb_ * 0.6, a1 + nb_ * c1_, a0 + na_ * c0_]
    polys.append([[round(float(x), 2), round(float(z), 2)] for x, z in poly])
json.dump({'_doc': 'tools/build_dunes_corniche.py: the dunes and beach from the Cascade to Anfa Place',
           'replace': polys, 'noTrees': True}, open(os.path.splitext(out)[0] + '.json', 'w'), indent=1)
# (for the checks: the line, the coast, the foot, the water's edge)
if os.environ.get('DUNES_DEBUG'):
    json.dump({'line': LINE.round(2).tolist(), 'u': UU.tolist(), 'coast': COAST_S.round(2).tolist(), 'dw': DW.round(2).tolist(),
               'ds': DS.round(2).tolist(), 'taper': TAPER.round(3).tolist(), 'ero': ERO.round(2).tolist()},
              open(os.path.join(os.environ['DUNES_DEBUG'], 'dunes_debug.json'), 'w'))
