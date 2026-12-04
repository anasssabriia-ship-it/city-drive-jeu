"""The sand of « Eroded sand edge on Rügen beach » (hhdev, Sketchfab, CC BY 4.0;
a RealityScan block of 1 000 008 triangles, 4 x 5 m, one 1024 px texture),
made into what tools/build_dunes_corniche.py lays along the corniche:
  - two repeatable sand textures, colour + normal map, cut from its top view:
    the trampled dry sand above the edge (sand_dry*.jpg) and the smooth wet
    sand below it (sand_wet*.jpg); its baked light flattened (colour divided
    by its blur), made seamless by patch blending (the tile blended with
    itself shifted by half, variance kept), the normal map from a height map
    ray-cast on the scan;
  - three pieces of its eroded edge (the little sand cliff), ~1.4 m long
    each: cut out of the scan (its box sides and bottom dropped), welded,
    decimated to ~5 000 triangles, their colour and normals baked from the
    full scan (Cycles, EMISSION and NORMAL, selected to active).
The scan is loaded once; nothing of it is copied as it is into assets/.

    blender -b -t 4 --python tools/prep_dunes_scan.py -- <scan.glb> <out_dir>

Writes <out_dir>/sand_{dry,wet}{,_n}.jpg, edge_pieces.glb, scan_info.json and
the views of the scan used for the comparison sheet (scan_*.png).
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = os.path.abspath(args[0]), os.path.abspath(args[1])
os.makedirs(OUT, exist_ok=True)
PX = 0.004                         # height map / top view: 4 mm a pixel
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

# --- one mesh, transforms applied, welded --------------------------------------------------
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in bpy.context.scene.objects: o.select_set(False)
for o in meshes:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.join()
scan = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in [o for o in bpy.context.scene.objects if o.type == 'EMPTY']: bpy.data.objects.remove(o)
me = scan.data
n0 = len(me.polygons)
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
bm.to_mesh(me); bm.free()
print('SCAN', n0, 'faces ->', len(me.polygons), 'welded')

# --- aligned: its footprint's long side along x, the upper sand on +y, the lower sand at z 0 ----
co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
flat = co.reshape(-1)
pts2 = co[::5, :2]
best = None
for a in np.arange(0, 180, 0.25):
    r = math.radians(a); R = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])
    q = pts2 @ R.T
    w, h = np.ptp(q[:, 0]), np.ptp(q[:, 1])
    if best is None or w * h < best[0]: best = (w * h, a, w, h)
_, ang, w, h = best
if h > w: ang += 90
rot = Matrix.Rotation(math.radians(ang), 4, 'Z')
me.transform(rot); me.update()
me.vertices.foreach_get('co', flat)
mn, mx = co.min(0), co.max(0)
me.transform(Matrix.Translation(Vector((-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, 0)))); me.update()


def heightmap():
    me.vertices.foreach_get('co', flat)
    c = co.reshape(-1, 3); mn, mx = c.min(0), c.max(0)
    bvh = BVHTree.FromObject(scan, bpy.context.evaluated_depsgraph_get())
    nx, ny = int((mx[0] - mn[0]) / PX), int((mx[1] - mn[1]) / PX)
    H = np.full((ny, nx), np.nan, np.float32)
    top = mx[2] + 1
    for j in range(ny):                                      # (row 0: +y, as an image)
        y = mx[1] - (j + 0.5) * PX
        for i in range(nx):
            hit = bvh.ray_cast(Vector((mn[0] + (i + 0.5) * PX, y, top)), Vector((0, 0, -1)))
            if hit[0] is not None: H[j, i] = hit[0].z
    return H, mn, mx


H, mn, mx = heightmap()
ny, nx = H.shape
m = 0.08 / PX
inner = H[int(m):-int(m), int(m):-int(m)]
up_half, lo_half = np.nanmedian(inner[: inner.shape[0] // 2]), np.nanmedian(inner[inner.shape[0] // 2:])
if lo_half > up_half:                                   # (the upper sand to +y: turned half round)
    me.transform(Matrix.Rotation(math.pi, 4, 'Z')); me.update()
    H, mn, mx = heightmap()
inner = H[int(m):-int(m), int(m):-int(m)]
# the edge: per column, where the sand crosses the middle height (from the upper side down)
zu = float(np.nanpercentile(inner[: inner.shape[0] // 3], 50)); zl = float(np.nanpercentile(inner[-inner.shape[0] // 3:], 50))
# the edge: per column, the steepest drop between 45 and 80 % of the rows (smoothed over 6 cm)
edge_row = []
r_lo, r_hi = int(ny * 0.45), int(ny * 0.8)
for i in range(nx):
    c = H[:, max(0, i - 4):i + 5]
    c = np.nanmean(c, 1) if np.isfinite(c).any() else np.zeros(ny)
    c = np.convolve(np.nan_to_num(c, nan=float(np.nanmean(c))), np.ones(15) / 15, 'same')
    g = c[r_lo + 8:r_hi + 8] - c[r_lo - 8:r_hi - 8]
    edge_row.append(r_lo + int(np.argmin(g)))
edge_row = np.convolve(np.array(edge_row, np.float32), np.ones(9) / 9, 'same')
edge_row[:4] = edge_row[4]; edge_row[-4:] = edge_row[-5]
e0, e1 = int(edge_row.min()), int(edge_row.max())
zu = float(np.nanmedian(H[e0 - 80:e0 - 20, int(m):-int(m)]))
zl = float(np.nanmedian(H[e1 + 20:e1 + 80, int(m):-int(m)]))
edge_y = mx[1] - (edge_row + 0.5) * PX                   # (y of the edge, per column x)
me.transform(Matrix.Translation(Vector((0, 0, -zl)))); me.update()
H -= zl; zu -= zl; zl = 0.0
print('ALIGNED %.1f deg, %.2f x %.2f m, upper %.3f, lower 0, edge y %.2f..%.2f' % (ang, mx[0] - mn[0], mx[1] - mn[1], zu, edge_y.min(), edge_y.max()))
mn = np.array([mn[0], mn[1]]); mx = np.array([mx[0], mx[1]])

# --- its top view, flat-lit (the scan's texture as it is), on the height map's pixels --------
sc = bpy.context.scene
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(nx, ny) * PX
cam.location = ((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, 5); cam.rotation_euler = (0, 0, 0)
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = nx, ny
sc.render.filepath = os.path.join(OUT, 'scan_top.png')
bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(sc.render.filepath)
TOP = np.array(img.pixels[:], np.float32).reshape(ny, nx, 4)[::-1, :, :3]   # (row 0: +y)
np.savez_compressed(os.path.join(OUT, 'scan_maps.npz'), H=H, TOP=TOP)
if os.environ.get('MAPS_ONLY'): sys.exit(0)


def blur(a, r):
    """Box blur (3 passes), r pixels, along both axes, wrapped."""
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.concatenate([a.take(range(-r - 1, 0), ax), a, a.take(range(0, r), ax)], ax), ax)
            sl = [slice(None)] * a.ndim
            a = (c.take(range(2 * r + 1, c.shape[ax]), ax) - c.take(range(0, c.shape[ax] - 2 * r - 1), ax)) / (2 * r + 1)
    return a


def seamless(a):
    """Patch blending: the tile and itself shifted by half, weighted to hide both seams, variance kept."""
    ny_, nx_ = a.shape[:2]
    W = np.outer(np.sin(np.pi * (np.arange(ny_) + 0.5) / ny_), np.sin(np.pi * (np.arange(nx_) + 0.5) / nx_)) ** 0.6
    W = W.reshape(ny_, nx_, *([1] * (a.ndim - 2)))
    b = np.roll(np.roll(a, ny_ // 2, 0), nx_ // 2, 1)
    mu = a.mean((0, 1))
    return mu + ((a - mu) * W + (b - mu) * (1 - W)) / np.sqrt(W ** 2 + (1 - W) ** 2)


def save(a, path, size):
    a = np.clip(a, 0, 1).astype(np.float32)
    h_, w_ = a.shape[:2]
    im = bpy.data.images.new(os.path.basename(path), w_, h_)
    rgba = np.concatenate([a, np.ones((h_, w_, 1), np.float32)], 2)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.scale(*size)
    im.filepath_raw = path; im.file_format = 'JPEG'
    im.save(filepath=path, quality=90)
    return path


TILE = {}
for name, (r0, r1), size in [('dry', (int(m) + 4, e0 - int(0.3 / PX)), (1536, 512)),
                             ('wet', (e1 + int(0.12 / PX), ny - int(m) - 4), (2048, 512))]:
    c0, c1 = int(m) + 4, nx - int(m) - 4
    col = TOP[r0:r1, c0:c1].copy()
    hh = H[r0:r1, c0:c1].copy()
    hh = np.where(np.isnan(hh), np.nanmean(hh), hh)
    # the scan's light and slope flattened: colour over its blur, height minus its blur
    k = int(0.15 / PX)
    lum = col.mean(2, keepdims=True)
    col = col / np.maximum(blur(lum, k), 1e-3) * lum.mean()
    hh = hh - blur(hh, k)
    # the scan's stitch lines (straight along its rows) taken out: each row's and column's own mean removed
    for a_ in (hh, col):
        a_ -= a_.mean(1, keepdims=True) - a_.mean((0, 1)); a_ -= a_.mean(0, keepdims=True) - a_.mean((0, 1))
    # (what is left of them runs along the shore in the game: the swash lines of a wet beach)
    col, hh = seamless(col), seamless(hh)
    # normals from the height (OpenGL: green up); strength x1.5
    gy, gx = np.gradient(hh, PX)
    N = np.dstack([-gx * 1.5, gy * 1.5, np.ones_like(hh)])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    save(col, os.path.join(OUT, f'sand_{name}.jpg'), size)
    save(N * 0.5 + 0.5, os.path.join(OUT, f'sand_{name}_n.jpg'), size)
    TILE[name] = {'metres': [round((c1 - c0) * PX, 3), round((r1 - r0) * PX, 3)], 'mean_rgb': [round(float(v), 3) for v in col.mean((0, 1))]}
    print('TEX', name, TILE[name])

# --- the edge pieces ------------------------------------------------------------------------
xs = mn[0] + (np.arange(nx) + 0.5) * PX
PIECE_L, MARGIN_X = 1.4, 0.12
starts = np.linspace(mn[0] + MARGIN_X, mx[0] - MARGIN_X - PIECE_L, 3)
src_mat = me.materials[0]


def cut_piece(x0, x1, y0f, y1f, keep_name):
    """A copy of the scan inside x0..x1 and (per x) edge_y-y0f .. edge_y+y1f: its box sides and bottom dropped."""
    o = scan.copy(); o.data = me.copy(); o.name = keep_name; sc.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    ey = float(np.interp((x0 + x1) / 2, xs, edge_y))
    for p, nrm in [((x0, 0, 0), (-1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, ey - y0f, 0), (0, -1, 0)), ((0, ey + y1f, 0), (0, 1, 0))]:
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=p, plane_no=nrm, clear_outer=True)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.3 or f.calc_center_median().z < -0.3], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    # its two levels made flat (the scan's sand slopes away from the edge): the upper at zu, the lower at 0
    for v in bm.verts:
        y = v.co.y
        if y > ey + 0.1:
            v.co.z -= (float(np.interp(-y, -PROF_Y, PROF)) - zu) * float(np.clip((y - ey - 0.1) / 0.15, 0, 1))
        elif y < ey - 0.1:
            v.co.z -= float(np.interp(-y, -PROF_Y, PROF)) * float(np.clip((ey - 0.1 - y) / 0.15, 0, 1))
    bm.to_mesh(o.data); bm.free()
    return o, ey


PROF_Y = mx[1] - (np.arange(ny) + 0.5) * PX                         # (decreasing)
PROF = np.array([np.nanmedian(r[int(m):-int(m)]) if np.isfinite(r).any() else 0.0 for r in H])
PROF = np.convolve(np.nan_to_num(PROF), np.ones(25) / 25, 'same')


bake_imgs = []
pieces = []
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4
for k_, x0 in enumerate(starts):
    x1 = x0 + PIECE_L
    hi, ey = cut_piece(x0 - 0.03, x1 + 0.03, 0.37, 0.72, f'hi_{k_}')
    # its low mesh: a 64 x 40 grid seen from the beach side, 45 deg up (the top and the edge's face both
    # in view), each point cast onto the scan: clean triangles, no spikes (a decimated scan is all spikes);
    # its UVs that same view (one island: no bleeding when mipmapped)
    bvh = BVHTree.FromObject(hi, bpy.context.evaluated_depsgraph_get())
    hco = np.array([v.co[:] for v in hi.data.vertices])
    E2 = np.array([0, 1, 1]) / math.sqrt(2); DV = Vector((0, 1, -1)) / math.sqrt(2)
    hw = hco @ E2
    w0, w1 = float(np.percentile(hw, 0.5)), float(np.percentile(hw, 99.5))
    NXG, NWG = 64, 40
    gxs, gws = np.linspace(x0, x1, NXG), np.linspace(w0, w1, NWG)
    pos = np.full((NWG, NXG, 3), np.nan)
    for j_, w_ in enumerate(gws):
        for i_, x_ in enumerate(gxs):
            o_ = Vector((x_, 0, 0)) + Vector(E2 * w_) - DV * 3.0
            hit = bvh.ray_cast(o_, DV, 6.0)
            if hit[0] is not None: pos[j_, i_] = hit[0][:]
    # (the scan's holes, under its overhangs: filled along each column between the points round them)
    for i_ in range(NXG):
        okc = ~np.isnan(pos[:, i_, 0])
        if okc.sum() < 2: continue
        jv = np.nonzero(okc)[0]
        inner = (np.arange(NWG) > jv.min()) & (np.arange(NWG) < jv.max()) & ~okc
        for c_ in range(3):
            pos[inner, i_, c_] = np.interp(np.nonzero(inner)[0], jv, pos[jv, i_, c_])
    ok_ = ~np.isnan(pos[..., 0])
    vid_ = -np.ones((NWG, NXG), int); vid_[ok_] = np.arange(ok_.sum())
    fcs = []
    for j_ in range(NWG - 1):
        for i_ in range(NXG - 1):
            q_ = [vid_[j_, i_], vid_[j_, i_ + 1], vid_[j_ + 1, i_ + 1], vid_[j_ + 1, i_]]
            if min(q_) >= 0: fcs.append(q_)
    lme = bpy.data.meshes.new(f'edge_{k_}')
    lme.from_pydata(pos[ok_].tolist(), [], fcs)
    nz_ = np.empty(len(lme.polygons) * 3); lme.polygons.foreach_get('normal', nz_)
    if nz_.reshape(-1, 3)[:, 2].mean() < 0: lme.flip_normals()
    lme.polygons.foreach_set('use_smooth', np.ones(len(lme.polygons), bool))
    lo = bpy.data.objects.new(f'edge_{k_}', lme); sc.collection.objects.link(lo)
    # the cut's rim lowered 4 cm: it sinks into the sand it is laid on
    bm = bmesh.new(); bm.from_mesh(lme)
    for v in bm.verts:
        if v.is_boundary: v.co.z -= 0.04
    bm.to_mesh(lme); bm.free()
    uvl_ = lme.uv_layers.new(name='bake')
    gu, gv = np.meshgrid(np.linspace(0.01, 0.99, NXG), np.linspace(0.01, 0.99, NWG))
    vuv = np.stack([gu[ok_], gv[ok_]], 1)
    li_ = np.empty(len(lme.loops), int); lme.loops.foreach_get('vertex_index', li_)
    uvl_.data.foreach_set('uv', vuv[li_].ravel())
    mat = bpy.data.materials.new(f'edge_{k_}'); mat.use_nodes = True
    lo.data.materials.append(mat)
    nodes = mat.node_tree.nodes
    imgs = {}
    for kind in ('col', 'nor'):
        im = bpy.data.images.new(f'edge_{k_}_{kind}', 1024, 1024)
        if kind == 'nor': im.colorspace_settings.name = 'Non-Color'
        imgs[kind] = im
    tex = nodes.new('ShaderNodeTexImage')
    # source: emission = the scan's texture (its colour as it is)
    sm = hi.data.materials[0].copy(); hi.data.materials[0] = sm
    snodes = sm.node_tree.nodes
    stex = next(n for n in snodes if n.type == 'TEX_IMAGE')
    em = snodes.new('ShaderNodeEmission'); outn = next(n for n in snodes if n.type == 'OUTPUT_MATERIAL')
    sm.node_tree.links.new(stex.outputs['Color'], em.inputs['Color'])
    bsdf_out = outn.inputs['Surface'].links[0].from_socket if outn.inputs['Surface'].links else None
    for kind, btype in (('col', 'EMIT'), ('nor', 'NORMAL')):
        tex.image = imgs[kind]; nodes.active = tex
        if kind == 'col': sm.node_tree.links.new(em.outputs['Emission'], outn.inputs['Surface'])
        elif bsdf_out: sm.node_tree.links.new(bsdf_out, outn.inputs['Surface'])
        for o in sc.objects: o.select_set(o in (hi, lo))
        bpy.context.view_layer.objects.active = lo
        bpy.ops.object.bake(type=btype, use_selected_to_active=True, cage_extrusion=0.03, max_ray_distance=0.08, margin=8)
        if kind == 'col':
            # its colour brought to the dunes' (tools/build_dunes_corniche.py: the dry sand under its vertex
            # colours, golden): the scan's crust by the edge is whiter than its sand
            px = np.array(imgs[kind].pixels[:], np.float32).reshape(-1, 4)
            used = px[:, :3].sum(1) > 0.03
            target = np.array(TILE['dry']['mean_rgb']) * (np.array([1.0, 0.93, 0.80]) * 0.93) ** (1 / 2.2) * 0.95   # (x0.95: the dunes' deep normal map darkens them a little)
            px[:, :3] = px[:, :3] * (target / px[used, :3].mean(0))
            # (and its contrast eased: the white crust and the dark wet face toward the sand's tone)
            px[:, :3] = np.clip(target + (px[:, :3] - target) * 0.6, 0, 1)
            px[~used, :3] = target * 0.8                                  # (rays that missed the scan: shade)
            imgs[kind].pixels.foreach_set(px.ravel())
        if kind == 'nor':
            px = np.array(imgs[kind].pixels[:], np.float32).reshape(-1, 4)
            px[px[:, :3].sum(1) < 0.03, :3] = (0.5, 0.5, 1.0)
            imgs[kind].pixels.foreach_set(px.ravel())
        p = os.path.join(OUT, f'edge_{k_}_{kind}.png'); imgs[kind].filepath_raw = p; imgs[kind].file_format = 'PNG'; imgs[kind].save()
    # its game material: the baked colour, the baked normals
    for n in list(nodes):
        if n.type not in ('OUTPUT_MATERIAL', 'BSDF_PRINCIPLED'): nodes.remove(n)
    b = nodes['Principled BSDF']
    tc = nodes.new('ShaderNodeTexImage'); tc.image = imgs['col']
    tn = nodes.new('ShaderNodeTexImage'); tn.image = imgs['nor']
    nm = nodes.new('ShaderNodeNormalMap')
    mat.node_tree.links.new(tc.outputs['Color'], b.inputs['Base Color'])
    mat.node_tree.links.new(tn.outputs['Color'], nm.inputs['Color'])
    mat.node_tree.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.95
    bpy.data.objects.remove(hi)
    # its frame: x along the edge from 0, y = 0 on the edge (+y the upper sand), z 0 the lower sand
    lo.data.transform(Matrix.Translation(Vector((-x0, -ey, 0)))); lo.data.update()
    lo.location = (0, k_ * 2.0, 0)
    pieces.append({'name': lo.name, 'faces': len(lo.data.polygons), 'length': PIECE_L, 'upper': round(zu, 3)})
    print('PIECE', pieces[-1])

for o in sc.objects: o.select_set(o.name.startswith('edge_'))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'edge_pieces.glb'), export_format='GLB', use_selection=True,
                          export_image_format='JPEG', export_jpeg_quality=88)

# --- views of the scan for the comparison sheet --------------------------------------------
sc.render.engine = 'BLENDER_EEVEE'
for o in sc.objects:
    if o.name.startswith('edge_'): o.hide_render = True
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
cam.data.type = 'PERSP'; cam.data.lens = 35
sc.render.resolution_x, sc.render.resolution_y = 1000, 700
for nm_, eye in [('scan_persp', (-3.2, -4.6, 2.6)), ('scan_low', (0.4, -4.0, 0.9))]:
    cam.location = eye
    cam.rotation_euler = (Vector((0, 0.1, 0.2)) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, nm_ + '.png'); bpy.ops.render.render(write_still=True)
json.dump({'source': 'Eroded sand edge on Rügen beach (RealityScan) by hhdev, Sketchfab, CC BY 4.0',
           'faces_source': n0, 'aligned_deg': ang, 'size': [round(float(mx[0] - mn[0]), 3), round(float(mx[1] - mn[1]), 3)],
           'edge_height': round(zu, 3), 'tiles': TILE, 'pieces': pieces}, open(os.path.join(OUT, 'scan_info.json'), 'w'), indent=1)
print('DONE')
