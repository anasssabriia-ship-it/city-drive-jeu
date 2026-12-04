"""The corniche coffee shop from the user's sheet (tools/cafe_corniche/reference.png), V3 method
(tools/PIPELINE_V3_SILHOUETTE.md): volumes from silhouette.json, then the street front (V2.3: real openings,
a texture per element cut from the sheet by prepare.py), then the projections (awnings, roof overhangs,
parapet, coping), the roof equipment and the signature elements.

Model frame (Blender, z up, metres): the street front along +x at y = 0 (the street toward -y), from x = 0
(the corniche end: the white block) to x = L (against the Restaurant le row: the glazed terrace).

    python3 tools/cafe_corniche/prepare.py
    blender -b --python tools/cafe_corniche/build.py -- assets/cafe_corniche/cafe.glb [--render <dir>]
"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
out = argv[0]
render_dir = argv[argv.index('--render') + 1] if '--render' in argv else None
ROOT = os.getcwd()
TEX = os.path.join(ROOT, 'assets/cafe_corniche/tex')
SIL = json.load(open(os.path.join(ROOT, 'tools/cafe_corniche/silhouette.json')))
L = float(os.environ.get('CAFE_L', '32.5'))      # (fitted on site: the Restaurant le row -> the corniche's railing end)
WB = SIL['plan']['white_block']; PIER = SIL['plan']['pier']; TER = SIL['plan']['terrace']
H, FLOOR, PARA = SIL['volumes']['white_block_height'], SIL['volumes']['floor_raised'], SIL['volumes']['parapet']
X_WB, X_PIER = WB['length'], WB['length'] + PIER['length']           # the white block 0..X_WB, the pier, the terrace to L
D = WB['depth']
bpy.ops.wm.read_factory_settings(use_empty=True)


def lin(c): return tuple((v / 255) ** 2.2 for v in c)


MATS = {}
def mat(name, color=(1, 1, 1), image=None, rough=0.8, metal=0.0, tint=None, emit=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new('cafe_' + name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(image)
        if tint:
            mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1; mx.inputs['B'].default_value = (*tint, 1)
            m.node_tree.links.new(t.outputs['Color'], mx.inputs['A']); m.node_tree.links.new(mx.outputs['Result'], b.inputs['Base Color'])
        else: m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if emit:
            m.node_tree.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    MATS[name] = m
    return m


T = lambda n: os.path.join(TEX, n)
STUCCO = mat('stuc_blanc', image=os.path.join(ROOT, 'assets/textures/v2/plaster.jpg'), tint=lin((246, 244, 238)), rough=.9)
BRICK = mat('brique_anthracite', image=T('brique.jpg'), rough=.9)
BLACK = mat('acier_noir', lin((28, 29, 31)), rough=.4, metal=.6)
GLASS = mat('vitrine', image=T('vitrine.jpg'), rough=.08, emit=.15)
SIGN = mat('enseigne', image=T('enseigne.jpg'), rough=.5, emit=.2)
TSIGN = mat('enseigne_terrasse', image=T('enseigne_terrasse.jpg'), rough=.5, emit=.2)
TGLASS = mat('vitrage_terrasse', image=T('vitrage_terrasse.jpg'), rough=.1)
AWNING = mat('store_noir', image=T('store.jpg'), rough=.85)
STONE = mat('pierre_beige', image=T('marches.jpg'), rough=.85)
CONCRETE = mat('beton', image=os.path.join(ROOT, 'assets/textures/v2/plaster.jpg'), tint=lin((168, 164, 156)), rough=.95)
GREEN = mat('panneau_olive', lin((86, 98, 46)), rough=.7)
ROOFM = mat('toit', lin((200, 192, 178)), rough=.95)
TROOF = mat('toit_metal', lin((58, 60, 63)), rough=.55, metal=.5)
DOME = mat('dome', lin((225, 228, 230)), rough=.2, metal=.1)
GREY = mat('gris_tech', lin((150, 152, 150)), rough=.6, metal=.3)
SOIL = mat('terre', lin((70, 55, 40)), rough=1)

objs = {}
def bm_for(m):
    if m.name not in objs: objs[m.name] = (bmesh.new(), m)
    b = objs[m.name][0]; return b, b.loops.layers.uv.verify()


def face(m, vs, uvs=None, scale=1.0):
    b, uvl = bm_for(m)
    f = b.faces.new([b.verts.new(Vector(v)) for v in vs])
    f.normal_update()
    if uvs is None:                                   # box mapping, metres / scale
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            l[uvl].uv = ((c.x if abs(n.x) < .7 else c.y) / scale, (c.z if abs(n.z) < .7 else c.y) / scale) if abs(n.z) < .7 else (c.x / scale, c.y / scale)
    else:
        for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    return f


def box(m, x0, x1, y0, y1, z0, z1, scale=1.0, skip=()):
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        if i in skip: continue
        (ax, ay), (bx, by) = P[i], P[(i + 1) % 4]
        face(m, [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)][::-1] if False else [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], scale=scale)
    face(m, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], scale=scale)
    if z0 > 0.01: face(m, [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], scale=scale)


def pane(m, x0, x1, y, z0, z1, flip=False):
    """a textured plane facing -y (the street) at y"""
    vs = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    face(m, vs if not flip else vs[::-1], [(0, 0), (1, 0), (1, 1), (0, 1)] if not flip else [(0, 1), (1, 1), (1, 0), (0, 0)][::-1])


# --- 1. volumes ------------------------------------------------------------------------------------------------------
# white block: its walls with the storefront opening cut (bays 0.9..4.15), stucco
BAYS = SIL['facade_bays']; bw, gap, bz0, bz1 = BAYS['width'], BAYS['gap'], BAYS['bottom'], BAYS['top']
REC = SIL['depths']['storefront_recess']
x_start = X_WB - (4 * bw + 3 * gap) - 0.8                        # the bays from the pier side
bays = [(x_start + i * (bw + gap), x_start + i * (bw + gap) + bw) for i in range(4)]
# front wall in pieces around the bays
xs = [0.0] + [v for b in bays for v in b] + [X_WB]
for i in range(0, len(xs) - 1):
    a, b = xs[i], xs[i + 1]
    inside_bay = any(abs(a - b0) < 1e-6 and abs(b - b1) < 1e-6 for b0, b1 in bays)
    if inside_bay:
        face(STUCCO, [(a, 0, 0), (b, 0, 0), (b, 0, bz0), (a, 0, bz0)], scale=2)
        face(STUCCO, [(a, 0, bz1), (b, 0, bz1), (b, 0, H), (a, 0, H)], scale=2)
        # the reveals of the opening
        for x in (a, b):
            face(STUCCO, [(x, 0, bz0), (x, REC, bz0), (x, REC, bz1), (x, 0, bz1)], scale=2)
        face(STUCCO, [(a, 0, bz1), (a, REC, bz1), (b, REC, bz1), (b, 0, bz1)], scale=2)
        face(STUCCO, [(a, REC, bz0), (a, 0, bz0), (b, 0, bz0), (b, REC, bz0)], scale=2)
    else:
        face(STUCCO, [(a, 0, 0), (b, 0, 0), (b, 0, H), (a, 0, H)], scale=2)
for (ax, ay), (bx, by) in [((X_WB, 0), (X_WB, D)), ((X_WB, D), (0, D)), ((0, D), (0, 0))]:
    face(STUCCO, [(ax, ay, 0), (bx, by, 0), (bx, by, H), (ax, ay, H)], scale=2)
face(ROOFM, [(0, 0, H - .05), (X_WB, 0, H - .05), (X_WB, D, H - .05), (0, D, H - .05)], scale=3)
# parapet and its coping (0.05 m out)
for (ax, ay), (bx, by) in [((0, 0), (X_WB, 0)), ((X_WB, 0), (X_WB, D)), ((X_WB, D), (0, D)), ((0, D), (0, 0))]:
    face(STUCCO, [(ax, ay, H), (bx, by, H), (bx, by, H + PARA), (ax, ay, H + PARA)], scale=2)
box(STUCCO, -.05, X_WB + .05, -.05, .25, H + PARA, H + PARA + .08, 2)
box(STUCCO, -.05, X_WB + .05, D - .25, D + .05, H + PARA, H + PARA + .08, 2)
box(STUCCO, -.05, .25, -.05, D + .05, H + PARA, H + PARA + .08, 2)
box(STUCCO, X_WB - .25, X_WB + .05, -.05, D + .05, H + PARA, H + PARA + .08, 2)
# the charcoal brick pier
box(BRICK, X_WB, X_PIER, -.15, D, 0, H + .1, 1.0)
# the terrace: two flat roofs (the far one higher), a glazed box in a black steel frame
TY0, TY1 = TER['setback_from_front'], TER['setback_from_front'] + TER['depth']
H1, H2 = SIL['volumes']['terrace_height']
xm = X_PIER + (L - X_PIER) * 0.45
for xa, xb, hh in ((X_PIER, xm, H2), (xm, L, H1)):
    box(TROOF, xa, xb, TY0 - .45, TY1 + .3, hh, hh + .22, 3)
    for xr in [xa + .25 + k * .5 for k in range(int((xb - xa - .3) / .5) + 1)]:   # standing seams
        box(TROOF, xr - .02, xr + .02, TY0 - .45, TY1 + .3, hh + .22, hh + .28)
    box(BLACK, xa, xb, TY0 - .47, TY0 - .43, hh - .25, hh + .22)                # fascia
    # glass walls: front and back, mullions every ~1.4 m
    n = max(1, round((xb - xa) / 1.4)); step = (xb - xa) / n
    for k in range(n):
        x0, x1 = xa + k * step, xa + (k + 1) * step
        pane(TGLASS, x0, x1, TY0, FLOOR * 0 + .5, hh)
        face(TGLASS, [(x1, TY1, .5), (x0, TY1, .5), (x0, TY1, hh), (x1, TY1, hh)], [(0, 0), (1, 0), (1, 1), (0, 1)])
        box(BLACK, x0 - .05, x0 + .05, TY0 - .06, TY0 + .06, .5, hh)
    box(BLACK, xa, xb, TY0 - .06, TY0 + .06, .45, .55)
    box(BLACK, xa, xb, TY0 - .06, TY0 + .06, hh - .08, hh)
face(TGLASS, [(L, TY0, .5), (L, TY1, .5), (L, TY1, H1), (L, TY0, H1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
box(CONCRETE, X_PIER, L, TY0, TY1, 0, .5, 2)                                     # its base
# the olive panel wall and the COFFEE SHOP sign box over the terrace
gx = X_PIER + (L - X_PIER) * 0.38
box(GREEN, gx, gx + 1.3, TY0 - .25, TY0 + .1, 0, H2 + .1, 2)
sx0, sx1 = X_PIER + (L - X_PIER) * 0.6, X_PIER + (L - X_PIER) * 0.6 + 2.6
box(BLACK, sx0, sx1, TY0 - .55, TY0 - .25, H1 + .22, H1 + 1.2)
pane(TSIGN, sx0 + .05, sx1 - .05, TY0 - .56, H1 + .27, H1 + 1.15)

# --- 2. the storefront (V2.3: real openings, a texture per element) ---------------------------------------------------
for i, (x0, x1) in enumerate(bays):
    m = SIGN if (i == len(bays) - 1 and BAYS['first_is_sign']) else GLASS      # (next to the brick pier, as on the sheet)
    pane(m, x0 + .08, x1 - .08, REC, bz0 + .08, bz1 - .08)
    # black frame
    box(BLACK, x0, x1, REC - .06, REC + .02, bz0, bz0 + .08); box(BLACK, x0, x1, REC - .06, REC + .02, bz1 - .08, bz1)
    box(BLACK, x0, x0 + .08, REC - .06, REC + .02, bz0, bz1); box(BLACK, x1 - .08, x1, REC - .06, REC + .02, bz0, bz1)
    # --- 3. projections: the awning over it (sloped, 1.0 m out)
    za, zb, out_ = bz1 + .95, bz1 + .2, 1.0
    face(AWNING, [(x0 - .1, 0, za), (x1 + .1, 0, za), (x1 + .1, -out_, zb), (x0 - .1, -out_, zb)], [(0, 1), (1, 1), (1, 0), (0, 0)])
    face(AWNING, [(x0 - .1, -out_, zb), (x1 + .1, -out_, zb), (x1 + .1, -out_, zb - .28), (x0 - .1, -out_, zb - .28)], [(0, 0), (1, 0), (1, .3), (0, .3)])
    for x in (x0 - .1, x1 + .1):
        face(AWNING, [(x, 0, za), (x, -out_, zb), (x, -out_, zb - .28), (x, 0, zb - .1)], [(0, 1), (1, 0), (1, 0), (0, 0)])

# the wide beige stone stair up to the storefront (to FLOOR), and the landing in front of the bays
sx_a, sx_b = .3, bays[2][1] + .3                                   # (the outer end's bays, as on the sheet)
nsteps = 5; run = .42
for k in range(nsteps):
    y0 = -run * (nsteps - k)
    box(STONE, sx_a, sx_b, y0, 0, 0, FLOOR * (k + 1) / nsteps, 1.5)
box(STONE, .3, X_WB, -.2, REC + .3, 0, FLOOR, 1.5)                                  # (the landing)
# planters (concrete) left of the stair, with soil (bushes: props)
planters = [(bays[2][1] + .45, X_WB - .1, -2.4, -.3, .8), (X_PIER + .3, X_PIER + (L - X_PIER) * .36, -1.6, TY0 - .55, .6),
            (X_PIER + (L - X_PIER) * .44, L - .3, -1.6, TY0 - .55, .6)]
for x0, x1, y0, y1, h in planters:
    box(CONCRETE, x0, x1, y0, y1, 0, h, 1.5)
    face(SOIL, [(x0 + .12, y0 + .12, h - .05), (x1 - .12, y0 + .12, h - .05), (x1 - .12, y1 - .12, h - .05), (x0 + .12, y1 - .12, h - .05)])
# black railings on the terrace planters' low wall
for x0, x1, y0, y1, h in planters[1:]:
    for x in [x0 + .1 + k * 1.6 for k in range(int((x1 - x0) / 1.6) + 1)]:
        box(BLACK, x - .025, x + .025, y0 + .05, y0 + .1, h, h + 1.0)
    box(BLACK, x0, x1, y0 + .03, y0 + .12, h + .95, h + 1.02)
    box(BLACK, x0, x1, y0 + .05, y0 + .1, h + .5, h + .54)

# --- 4. roof equipment, side wall details ---------------------------------------------------------------------------
bm, _ = bm_for(DOME)
bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=.95, matrix=Matrix.Translation((3.2, 2.6, H)))
for v in [v for v in bm.verts if v.co.z < H - .01]: v.co.z = H
box(GREY, 2.2, 4.2, 1.6, 3.6, H - .05, H + .25)
box(GREY, 7.0, 8.4, 5.5, 6.6, H - .05, H + .95); box(GREY, 9.4, 10.6, 6.0, 7.0, H - .05, H + .8)
for z in [x * .14 for x in range(8)]:                                             # the side's vent grille (x = 0 face)
    box(GREY, -.06, 0, 2.2, 4.0, 2.4 + z, 2.47 + z)
box(GREY, -.05, 0, 6.6, 7.6, 0, 2.2)                                               # service door
for z in [x * .3 for x in range(int((H + PARA) / .3))]:                            # roof ladder
    box(BLACK, -.25, -.2, 8.2, 8.8, z, z + .04)
box(BLACK, -.25, -.2, 8.18, 8.22, 0, H + PARA + .9); box(BLACK, -.25, -.2, 8.78, 8.82, 0, H + PARA + .9)

for name, (bm, m) in objs.items():
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = False
# outward normals (faces were drawn in any order)
for o in bpy.context.scene.objects:
    bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='JPEG')
print('written', out, os.path.getsize(out) // 1024, 'ko', 'tris', sum(len(o.data.polygons) for o in bpy.context.scene.objects))

if render_dir:
    os.makedirs(render_dir, exist_ok=True)
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = 1280, 760
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.85, .88, .92, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    gnd = bpy.data.meshes.new('g'); gnd.from_pydata([(-20, -20, 0), (60, -20, 0), (60, 30, 0), (-20, 30, 0)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new('g', gnd); sc.collection.objects.link(go)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    for name, eye, look, lens in (('hero', (2.0, -17, 3.2), (15, 3, 2.6), 26), ('front', (L / 2, -42, 3.0), (L / 2, 0, 3.0), 50), ('aerial', (-12, -22, 22), (14, 4, 1), 28)):
        cam.location = eye; cam.data.lens = lens
        d = Vector(look) - Vector(eye); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(render_dir, f'cafe_{name}.png'); bpy.ops.render.render(write_still=True)
    print('renders in', render_dir)
