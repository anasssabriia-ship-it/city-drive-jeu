"""Sand dunes, then a beach going down under the sea, all along the corniche to the Aksal mall (2026-11-02, the
user: « ajoute des dunes de sable tout au long de cette corniche comme on a fait avant à côté de la Cascade »):
tools/build_dunes_corniche.py's dunes (its profile, its noise, the Rügen scan's sand, the marram grass), laid
along the corniche's sea edge (the oleander hedge's kerb: tools/build_corniche_mall.py, <zone.json> 'sea_edge')
instead of the Cascade's railing. Across it (d: metres out from that edge, u: along it):
  - dunes: ridges along the shore, crests up to ~2.5 m over a low sand plateau (0.33 m against the kerb);
  - their foot: ~0.7 m down to the beach;
  - the beach: down to the water (-0.35) at DW (~31 m out, at least 10 m past the city's own coast), then
    on down under the sea for 14 m;
  - over the city's ground the sand never lower than 8 cm over it; tapered over 40 m at both ends and round
    the side roads that cross the corniche (no sand on them).
The mesh is laid out in (u, d) directly (no projection of a big grid: 2.7 km of a winding coast), cut in
400 m pieces, each its own landmark (sand + grass), seamless (shared rows).

    blender -b --python tools/build_dunes_mall.py -- assets/corniche_mall

Writes <out>/dunes_<k>.glb and <out>/dunes.json (replace + noTrees: the map's trees and buildings on the old
strip; 'chunks').
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
ZONE = json.load(open(os.path.join(out, 'zone.json')))
DIR = 'assets/dunes_corniche'
INFO = json.load(open(f'{DIR}/scan_info.json'))
RNG = np.random.default_rng(2112026)
SEA = -0.35
CHUNK = 400.0

E = np.array(ZONE['sea_edge'], float)                          # u, x, z, to the sea
gaps = ZONE['gaps']
u_start = max(g[1] for g in gaps if g[0] < 1.0) + 2.0 if any(g[0] < 1.0 for g in gaps) else 0.0
u_end = min([ZONE['end']] + [g[0] for g in gaps if g[1] - g[0] > 50 and g[0] > 100]) - 2.0   # (the corniche's end: the junctions by the mall)
inner = [g for g in gaps if g[0] > u_start and g[1] < u_end]
sel = (E[:, 0] >= u_start) & (E[:, 0] <= u_end)
LINE = E[sel, 1:3]
k_ = 3
LINE = np.array([LINE[max(0, i - k_):i + k_ + 1].mean(0) for i in range(len(LINE))])
UU = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(LINE, axis=0), axis=1))])
LTOT = float(UU[-1])
UE = E[sel, 0]                                                # (the corniche's own u, for its gaps)
T = np.gradient(LINE, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
NRM = np.c_[-T[:, 1], T[:, 0]]
# (toward the sea: away from the corniche, whose curb lies inland of its sea edge)
plan = json.load(open('tools/corniche_mall_plan.json'))
C = np.array(plan['curb'])
mid = len(LINE) // 2
ci = np.argmin(np.linalg.norm(C - LINE[mid], axis=1))
if np.dot(NRM[mid], LINE[mid] - C[ci]) < 0: NRM = -NRM
for _ in range(20):                                            # (normals smoothed: no fan-out folds on bends)
    NRM = np.array([NRM[max(0, i - 6):i + 7].mean(0) for i in range(len(NRM))]); NRM /= np.linalg.norm(NRM, axis=1)[:, None]
GAPU = [(float(np.interp(a, UE, UU)), float(np.interp(b, UE, UU))) for a, b in inner]
print('DUNES line %.0f m (corniche u %.0f..%.0f), side roads at %s' % (LTOT, u_start, u_end, [(round(a), round(b)) for a, b in GAPU]))


def smooth1(a, k):
    return np.array([a[max(0, i - k):i + k + 1].mean() for i in range(len(a))])


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# --- noise (as tools/build_dunes_corniche.py) ----------------------------------------------------
_perm = RNG.permutation(256); _perm = np.concatenate([_perm, _perm])


def perlin(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    xi = np.floor(x).astype(int) & 255; yi = np.floor(y).astype(int) & 255
    xf = x - np.floor(x); yf = y - np.floor(y)

    def g(ix, iy, dx, dy):
        h = _perm[_perm[ix] + iy] & 3
        return np.where(h == 0, dx + dy, np.where(h == 1, -dx + dy, np.where(h == 2, dx - dy, -dx - dy)))
    u = xf * xf * xf * (xf * (xf * 6 - 15) + 10); v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)
    n00 = g(xi, yi, xf, yf); n10 = g(xi + 1, yi, xf - 1, yf); n01 = g(xi, yi + 1, xf, yf - 1); n11 = g(xi + 1, yi + 1, xf - 1, yf - 1)
    return (n00 * (1 - u) + n10 * u) * (1 - v) + (n01 * (1 - u) + n11 * u) * v


# --- the profile's parameters along u (tools/build_dunes_corniche.py's) -------------------------------
COAST = np.array([np.median(E[sel, 3][max(0, k - 4):k + 5]) for k in range(len(UU))])
COAST = smooth1(np.clip(COAST, 0, 70), 6)
n1 = perlin(UU / 90.0, np.full_like(UU, 3.3)); n2 = perlin(UU / 45.0, np.full_like(UU, 7.7))
DW = smooth1(np.maximum(31.0 + 5.0 * n1, COAST + 10.0), 40)
BEACH_W = 15.5 + 3.0 * n2
HS = 0.42 + 0.10 * perlin(UU / 30.0, np.full_like(UU, 1.9))
TAPER = smoothstep(0, 40, UU) * smoothstep(0, 40, LTOT - UU)
for a, b in GAPU:
    TAPER *= 1 - smoothstep(a - 40, a - 6, UU) * smoothstep(b + 40, b + 6, UU)     # (down to nothing at a side road)
ero = (perlin(UU / 22.0, np.full_like(UU, 5.1)) > 0.08) & (TAPER > 0.99)
ERO = smooth1(ero.astype(float), 3)
WR = 0.7 + (3.8 - 0.7) * (1 - ERO)
DS = np.minimum(DW - BEACH_W, DW - 6.0)


def param(a, u): return np.interp(u, UU, a)


def in_gap(u, pad=0.0):
    return any(a - pad <= u <= b + pad for a, b in GAPU)


def height(U, D):
    """The sand's height at (u, d): tools/build_dunes_corniche.py's height(), its noise in (u, d)."""
    tt = param(TAPER, U); dw = param(DW, U); ds = param(DS, U)
    wr = param(WR, U); hs = param(HS, U) * tt
    bt = 0.08 + 0.42 * tt
    hb0 = 0.08 + 0.25 * tt
    pa, pb = U, D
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
    h = np.where(D < param(COAST, U) + 1.0, np.maximum(h, 0.08), h)      # (over the city's ground: never under it)
    return h, ds, dw


def point(U, D):
    x = np.interp(U, UU, LINE[:, 0]); z = np.interp(U, UU, LINE[:, 1])
    nx = np.interp(U, UU, NRM[:, 0]); nz = np.interp(U, UU, NRM[:, 1])
    return np.stack([x + nx * D, z + nz * D], -1)


# --- materials ---------------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)


def tex_material(name, img, nimg, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(img))
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(os.path.abspath(nimg)); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough
    m.use_backface_culling = True
    return m


DRY = tex_material('sand_dunes', f'{DIR}/sand_dry.jpg', f'{DIR}/sand_dry_n.jpg', 0.95)
WET = tex_material('sand_beach', f'{DIR}/sand_wet.jpg', f'{DIR}/sand_wet_n.jpg', 0.8)
TILE = np.array([INFO['tiles']['dry']['metres'], INFO['tiles']['wet']['metres']])

# marram grass (the same card as at the Cascade)
TW, TH = 256, 256
img = np.zeros((TH, TW, 4), np.float32)
yy, xx = np.mgrid[0:TH, 0:TW]
for b_ in range(70):
    x0 = TW / 2 + RNG.normal(0, TW * 0.08); lean = RNG.normal(0, 0.55); hgt = RNG.uniform(0.45, 0.98) * TH
    w0 = RNG.uniform(1.6, 3.2)
    tt_ = np.clip((TH - 1 - yy) / hgt, 0, 1)
    xc = x0 + lean * (TH - 1 - yy) * (0.4 + 0.6 * tt_) ** 1.5 * 0.9
    m_ = (np.abs(xx - xc) < w0 * (1 - tt_) + 0.6) & ((TH - 1 - yy) < hgt)
    g_ = RNG.uniform(0.75, 1.1)
    c_ = np.array([0.42, 0.45, 0.22]) * g_ * (1 - tt_[..., None] * 0.15) + np.array([0.30, 0.24, 0.10]) * tt_[..., None] * RNG.uniform(0.3, 1.0)
    img[m_, :3] = c_[m_]; img[m_, 3] = 1
gimg = bpy.data.images.new('oyat', TW, TH, alpha=True)
gimg.pixels.foreach_set(img[::-1].ravel()); gimg.file_format = 'PNG'; gimg.pack()
GM = bpy.data.materials.new('oyat'); GM.use_nodes = True; GM.use_backface_culling = False
nt = GM.node_tree; b = nt.nodes['Principled BSDF']
t = nt.nodes.new('ShaderNodeTexImage'); t.image = gimg
rnd = nt.nodes.new('ShaderNodeMath'); rnd.operation = 'ROUND'
nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], rnd.inputs[0])
nt.links.new(rnd.outputs[0], b.inputs['Alpha']); b.inputs['Roughness'].default_value = 0.9
try: GM.surface_render_method = 'DITHERED'
except Exception: pass

# --- the sand, piece by piece --------------------------------------------------------------------
STEP = 0.8                                                     # (CHUNK a whole number of rows: the pieces share their edge row)
US = np.arange(0.0, LTOT, STEP); US = np.append(US, LTOT)
made = []
total = 0
for ci_, ua in enumerate(np.arange(0.0, LTOT, CHUNK)):
    ub = min(LTOT, ua + CHUNK)
    k0, k1 = int(round(ua / STEP)), min(len(US) - 1, int(round(ub / STEP)))
    rows = [u for u in US[k0:k1 + 1] if not in_gap(u, 2.0)]
    if len(rows) < 2: continue
    verts, faces, fmat, cols, uvs_v = [], [], [], [], []
    row_idx = []
    for u in rows:
        ds = float(param(DS, u)); dw = float(param(DW, u))
        D = np.concatenate([np.arange(0.0, ds + 2.0, 0.5), np.arange(ds + 2.0, dw, 1.5), np.arange(dw, dw + 14.01, 3.5)])
        D = np.unique(np.round(D, 3))
        row_idx.append((len(verts), len(D)))
        U_ = np.full(len(D), u)
        h, dsv, dwv = height(U_, D)
        P = point(U_, D)
        for (x, z), hh in zip(P, h): verts.append((x, -z, hh))
        tone = 0.93 + 0.07 * np.clip(perlin(u / 23.0 + 3, D / 19.0) * 1.5, -1, 1)
        wet = smoothstep(dwv - 9.0, dwv - 0.5, D); under = smoothstep(dwv, dwv + 4.0, D)
        foot = smoothstep(dsv + 3.0, dsv, D) * (D > dsv - 0.3)
        dfoot = smoothstep(dsv - 3.5, dsv, D) * (D <= dsv + 0.3)
        shade = tone * (1 - 0.30 * wet - 0.25 * under - 0.14 * dfoot) + 0.04 * foot
        cols += np.stack([shade, shade * 0.93, shade * 0.80, np.ones_like(shade)], 1).tolist()
        uvs_v += [(u, d, ds) for d in D]
    # faces between consecutive rows (their d samples differ: a fan by d, stitched)
    for (i0, n0), (i1, n1) in zip(row_idx, row_idx[1:]):
        if abs(uvs_v[i1][0] - uvs_v[i0][0]) > 3.0: continue                # (a gap between them)
        a, b_ = 0, 0
        d0 = [uvs_v[i0 + k][1] for k in range(n0)]; d1 = [uvs_v[i1 + k][1] for k in range(n1)]
        while a < n0 - 1 or b_ < n1 - 1:
            if b_ >= n1 - 1 or (a < n0 - 1 and d0[a + 1] <= d1[b_ + 1]):
                tri = (i0 + a, i0 + a + 1, i1 + b_); a += 1
            else:
                tri = (i0 + a, i1 + b_ + 1, i1 + b_); b_ += 1
            faces.append(tri)
            dm = sum(uvs_v[v][1] for v in tri) / 3; dsm = sum(uvs_v[v][2] for v in tri) / 3
            fmat.append(int(dm > dsm - 0.15))
    me = bpy.data.meshes.new(f'dunes_{ci_}')
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set('material_index', np.array(fmat))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.update()
    nz = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', nz)
    if (nz.reshape(-1, 3)[:, 2] < 0).mean() > 0.5: me.flip_normals()
    me.materials.append(DRY); me.materials.append(WET)
    col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    col.data.foreach_set('color', np.clip(np.array(cols, np.float32), 0, 1).ravel())
    me.color_attributes.active_color = col
    uvl = me.uv_layers.new(name='UVMap')
    li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    pm = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', pm)
    lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt)
    lm = np.repeat(pm, lt)
    UVD = np.array(uvs_v)
    uvl.data.foreach_set('uv', np.stack([UVD[li, 0] / TILE[lm, 0], UVD[li, 1] / TILE[lm, 1]], 1).ravel())
    me.update()
    sand = bpy.data.objects.new(f'dunes_{ci_}', me); bpy.context.scene.collection.objects.link(sand)
    # marram grass tufts on the dunes (as at the Cascade: ~1 per m along)
    n_c = int((ub - ua) * 1.6)
    cu = RNG.uniform(ua, ub, n_c * 3); cd = RNG.uniform(2.0, 40.0, n_c * 3)
    dens = perlin(cu / 14.0, cd / 14.0)
    keep = (cd < param(DS, cu) - param(WR, cu) - 1.2) & (param(TAPER, cu) > 0.6) & (dens > 0.05) & np.array([not in_gap(u, 6) for u in cu])
    cu, cd = cu[keep][:n_c], cd[keep][:n_c]
    ch = height(cu, cd)[0]; CP = point(cu, cd)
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
    gme = bpy.data.meshes.new(f'dune_oyat_{ci_}'); bm.to_mesh(gme); bm.free(); gme.materials.append(GM)
    grass = bpy.data.objects.new(f'dune_oyat_{ci_}', gme); bpy.context.scene.collection.objects.link(grass)
    for o in bpy.context.scene.objects: o.select_set(o in (sand, grass))
    path = os.path.join(out, f'dunes_{ci_}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='AUTO',
                              export_image_quality=88, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
    nt_ = len(me.polygons) + len(gme.polygons) * 2
    total += nt_; made.append(f'dunes_{ci_}.glb')
    print('PIECE', ci_, '%.0f..%.0f' % (ua, ub), nt_, 'triangles', len(CP), 'tufts', os.path.getsize(path) // 1000, 'kB')
    bpy.data.objects.remove(sand); bpy.data.objects.remove(grass)
print('DUNES written', len(made), 'pieces', total, 'triangles')

# --- what it replaces: the map's trees and buildings on the old strip (and its ground cut out: its beach paths
# stood over the sand) (the corniche's edge to the coast + 2 m)
polys = []
for u0 in np.arange(0, LTOT, 15.0):
    u1 = min(LTOT, u0 + 15.0)
    if in_gap((u0 + u1) / 2, 2.0): continue
    c0_, c1_ = float(param(COAST, u0)) + 2, float(param(COAST, u1)) + 2
    poly = [point(u0, 0.4), point(u1, 0.4), point(u1, max(c1_, 1.0)), point(u0, max(c0_, 1.0))]
    polys.append([[round(float(x), 2), round(float(z), 2)] for x, z in poly])
json.dump({'_doc': 'tools/build_dunes_mall.py: the dunes and beach along the corniche to the Aksal mall (the map\'s trees and buildings on the old strip gone)',
           'replace': polys, 'noTrees': True, 'cut': polys, 'chunks': made}, open(os.path.join(out, 'dunes.json'), 'w'), indent=1)
