"""The corniche coffee shop from the user's sheet (tools/cafe_corniche/reference.png), V3 method
(tools/PIPELINE_V3_SILHOUETTE.md): volumes from silhouette.json, the street front (V2.3: real openings), the
projections (awnings, roof overhangs, parapet, coping), roof equipment and signature elements.

v2 (2026-11-03, the user: « the windows are odd, the terrace must be on the left and the entrance on the right »):
the sheet's order seen from the street (terrace left, brick pier, sign bay, three windows, the stair at the right
end); windows are real glass (materials named *glass*: the game gives them the sky's reflection and a room behind,
src/landmarkLook.js) split by black mullions and a transom, the round logo as a decal on them; the terrace's glass
the same, its black steel frame, a dark ribbed roof. (v1: build_v1.py)

Model frame (Blender, z up, metres): the street front along +x at y = 0 (the street toward -y), x = 0 at the
corniche end (left seen from the street), x = L against the Restaurant le row (right).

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
L = float(os.environ.get('CAFE_L', '27.8'))      # (fitted on site: the corniche's railing end -> the Restaurant le row)
WB = SIL['plan']['white_block']; PIER = SIL['plan']['pier']; TER = SIL['plan']['terrace']
H, FLOOR, PARA = SIL['volumes']['white_block_height'], SIL['volumes']['floor_raised'], SIL['volumes']['parapet']
D = WB['depth']
XW1 = L; XW0 = L - WB['length']                   # the white block (right)
XP0, XP1 = XW0 - PIER['length'], XW0              # the brick pier
XT0, XT1 = 0.0, XP0                               # the terrace (left)
bpy.ops.wm.read_factory_settings(use_empty=True)


def lin(c): return tuple((v / 255) ** 2.2 for v in c)


MATS = {}
def mat(name, color=(1, 1, 1), image=None, rough=0.8, metal=0.0, tint=None, alpha=False):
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
        if alpha: m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    MATS[name] = m
    return m


T = lambda n: os.path.join(TEX, n)
STUCCO = mat('stucco_blanc', image=os.path.join(ROOT, 'assets/textures/v2/plaster.jpg'), tint=lin((246, 244, 238)), rough=.9)
BRICK = mat('brick_anthracite', image=T('brique.jpg'), rough=.9)
BLACK = mat('steel_noir', lin((28, 29, 31)), rough=.4, metal=.6)
GLASS = mat('glass_vitrine', lin((40, 48, 52)), rough=.05, metal=.2)
TGLASS = mat('glass_terrasse', lin((40, 48, 52)), rough=.05, metal=.2)
# (v3, 2026-11-09, l'utilisateur : « refine ce coffee : l'écriture "coffee shop", les fenêtres, les escaliers ») :
# inscriptions redessinées nettes (enseignes_v3.py), vitrine = la 3e baie de la planche agrandie x4 (photo opaque, sans
# l'effet verre du jeu qui la rendait bleue et vide), médaillon gravé net par-dessus, escalier de pierre à nez de marche.
LOGO = mat('logo_vitrine', image=T('logo_v3.png'), rough=.4, alpha=True)
SIGN = mat('sign_enseigne', image=T('enseigne_v3.jpg'), rough=.5)
TSIGN = mat('sign_terrasse', image=T('enseigne_terrasse_v3.jpg'), rough=.5)
AWNING = mat('store_noir', image=T('store_v3.jpg'), rough=.85)
STONE = mat('stair_pierre_beige', image=T('marches_v3.jpg'), rough=.85)
NOSE = mat('stair_nez_pierre', image=T('marches_v3.jpg'), tint=lin((200, 190, 172)), rough=.7)
VITRINE = mat('vitrine_photo', image=T('vitrine_v3.jpg'), rough=.15)
CONCRETE = mat('concrete', image=os.path.join(ROOT, 'assets/textures/v2/plaster.jpg'), tint=lin((168, 164, 156)), rough=.95)
GREEN = mat('clad_olive', lin((86, 98, 46)), rough=.7)
ROOFM = mat('roof_membrane', lin((200, 192, 178)), rough=.95)
TROOF = mat('roof_metal', lin((58, 60, 63)), rough=.55, metal=.5)
DOME = mat('dome_lanterneau', lin((225, 228, 230)), rough=.2, metal=.1)
GREY = mat('metal_gris', lin((150, 152, 150)), rough=.6, metal=.3)
SOIL = mat('soil', lin((70, 55, 40)), rough=1)

objs = {}
def bm_for(m):
    if m.name not in objs: objs[m.name] = (bmesh.new(), m)
    b = objs[m.name][0]; return b, b.loops.layers.uv.verify()


def face(m, vs, uvs=None, scale=1.0):
    b, uvl = bm_for(m)
    f = b.faces.new([b.verts.new(Vector(v)) for v in vs])
    f.normal_update()
    if uvs is None:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            l[uvl].uv = ((c.x if abs(n.x) < .7 else c.y) / scale, c.z / scale) if abs(n.z) < .7 else (c.x / scale, c.y / scale)
    else:
        for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    return f


def box(m, x0, x1, y0, y1, z0, z1, scale=1.0):
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        (ax, ay), (bx, by) = P[i], P[(i + 1) % 4]
        face(m, [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], scale=scale)
    face(m, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], scale=scale)
    if z0 > 0.01: face(m, [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], scale=scale)


def pane(m, x0, x1, y, z0, z1):
    face(m, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def frame(x0, x1, y, z0, z1, w=.07, d=.08):
    box(BLACK, x0, x1, y - d, y + .02, z0, z0 + w); box(BLACK, x0, x1, y - d, y + .02, z1 - w, z1)
    box(BLACK, x0, x0 + w, y - d, y + .02, z0, z1); box(BLACK, x1 - w, x1, y - d, y + .02, z0, z1)


# --- the white block (right): stucco walls, the storefront opening, parapet, coping ---------------------------------
BAYS = SIL['facade_bays']; bw, gap, bz0, bz1 = BAYS['width'], BAYS['gap'], BAYS['bottom'], BAYS['top']
REC = SIL['depths']['storefront_recess']
bays = [(XW0 + .8 + i * (bw + gap), XW0 + .8 + i * (bw + gap) + bw) for i in range(4)]     # the sign bay first, by the pier
xs = [XW0] + [v for b in bays for v in b] + [XW1]
for a, b in zip(xs[:-1], xs[1:]):
    if any(abs(a - b0) < 1e-6 and abs(b - b1) < 1e-6 for b0, b1 in bays):
        face(STUCCO, [(a, 0, 0), (b, 0, 0), (b, 0, bz0), (a, 0, bz0)], scale=2)
        face(STUCCO, [(a, 0, bz1), (b, 0, bz1), (b, 0, H), (a, 0, H)], scale=2)
        for x in (a, b): face(STUCCO, [(x, 0, bz0), (x, REC, bz0), (x, REC, bz1), (x, 0, bz1)], scale=2)
        face(STUCCO, [(a, 0, bz1), (a, REC, bz1), (b, REC, bz1), (b, 0, bz1)], scale=2)
        face(STUCCO, [(a, REC, bz0), (a, 0, bz0), (b, 0, bz0), (b, REC, bz0)], scale=2)
    else:
        face(STUCCO, [(a, 0, 0), (b, 0, 0), (b, 0, H), (a, 0, H)], scale=2)
for (ax, ay), (bx, by) in [((XW1, 0), (XW1, D)), ((XW1, D), (XW0, D)), ((XW0, D), (XW0, 0))]:
    face(STUCCO, [(ax, ay, 0), (bx, by, 0), (bx, by, H), (ax, ay, H)], scale=2)
face(ROOFM, [(XW0, 0, H - .05), (XW1, 0, H - .05), (XW1, D, H - .05), (XW0, D, H - .05)], scale=3)
for (ax, ay), (bx, by) in [((XW0, 0), (XW1, 0)), ((XW1, 0), (XW1, D)), ((XW1, D), (XW0, D)), ((XW0, D), (XW0, 0))]:
    face(STUCCO, [(ax, ay, H), (bx, by, H), (bx, by, H + PARA), (ax, ay, H + PARA)], scale=2)
for x0, x1, y0, y1 in ((XW0 - .05, XW1 + .05, -.05, .25), (XW0 - .05, XW1 + .05, D - .25, D + .05), (XW0 - .05, XW0 + .25, -.05, D + .05), (XW1 - .25, XW1 + .05, -.05, D + .05)):
    box(STUCCO, x0, x1, y0, y1, H + PARA, H + PARA + .08, 2)
# the storefront: the sign board, then glass bays (transom, the logo decal), black frames, awnings
for i, (x0, x1) in enumerate(bays):
    if i == 0:
        pane(SIGN, x0 + .07, x1 - .07, REC - .01, bz0 + .07, bz1 - .07)
    else:
        # la vitrine d'un seul tenant (comme la planche), une baie sur deux en miroir ; le médaillon au tiers haut
        u0, u1 = (1, 0) if i % 2 == 0 else (0, 1)
        face(VITRINE, [(x0 + .06, REC, bz0 + .06), (x1 - .06, REC, bz0 + .06), (x1 - .06, REC, bz1 - .06), (x0 + .06, REC, bz1 - .06)],
             [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])
        lc, lz, lr = (x0 + x1) / 2, bz0 + (bz1 - bz0) * .66, min(.55, (x1 - x0) * .3)
        pane(LOGO, lc - lr, lc + lr, REC - .015, lz - lr, lz + lr)
    frame(x0, x1, REC, bz0, bz1, w=.06, d=.1)
    box(BLACK, x0 - .04, x1 + .04, REC - .14, REC + .02, bz0 - .05, bz0 + .03)          # (appui de fenêtre noir)
    za, zb, out_ = bz1 + .95, bz1 + .2, 1.0
    face(AWNING, [(x0 - .1, 0, za), (x1 + .1, 0, za), (x1 + .1, -out_, zb), (x0 - .1, -out_, zb)], [(0, 1), (1, 1), (1, 0), (0, 0)])
    face(AWNING, [(x0 - .1, -out_, zb), (x1 + .1, -out_, zb), (x1 + .1, -out_, zb - .28), (x0 - .1, -out_, zb - .28)], [(0, 0), (1, 0), (1, .3), (0, .3)])
    for x in (x0 - .1, x1 + .1):
        face(AWNING, [(x, 0, za), (x, -out_, zb), (x, -out_, zb - .28), (x, 0, zb - .1)], [(0, 1), (1, 0), (1, 0), (0, 0)])
# the wide stair at the right end, the landing, the planter by the pier
# (v3) six marches de pierre beige, contremarches de 15 cm, nez de marche plus clair qui avance de 3 cm, joue de
# stuc à l'extrémité droite ; le palier sous les vitrines
nsteps, run = 6, .38
sa, sb_ = bays[2][0] - .3, XW1
for k in range(nsteps):
    z1 = FLOOR * (k + 1) / nsteps; y0 = -run * (nsteps - k)
    box(STONE, sa, sb_, y0, 0, 0, z1 - .04, 1.2)
    box(NOSE, sa, sb_, y0 - .03, y0 + .06, z1 - .04, z1, 1.2)
box(STONE, XW0 + .3, XW1, -.2, REC + .3, 0, FLOOR, 1.2)
box(STUCCO, XW1 - .25, XW1 + .05, -run * nsteps - .1, -.2, 0, FLOOR + .25, 2)                 # (joue de l'escalier)
planters = [(XW0 - .1, bays[2][0] - .55, -2.4, -.3, .8)]
# --- the brick pier ----------------------------------------------------------------------------------------------------
box(BRICK, XP0, XP1, -.15, D, 0, H + .1, 1.0)
# --- the terrace (left) ------------------------------------------------------------------------------------------------
TY0, TY1 = TER['setback_from_front'], TER['setback_from_front'] + TER['depth']
H1, H2 = SIL['volumes']['terrace_height']
xm = XT0 + (XT1 - XT0) * 0.55
for xa, xb, hh in ((XT0, xm, H1), (xm, XT1, H2)):
    box(TROOF, xa, xb, TY0 - .45, TY1 + .3, hh, hh + .22, 3)
    for xr in [xa + .25 + k * .5 for k in range(int((xb - xa - .3) / .5) + 1)]:
        box(TROOF, xr - .02, xr + .02, TY0 - .45, TY1 + .3, hh + .22, hh + .28)
    box(BLACK, xa, xb, TY0 - .47, TY0 - .43, hh - .25, hh + .22)
    n = max(1, round((xb - xa) / 1.5)); step = (xb - xa) / n
    for k in range(n):
        x0, x1 = xa + k * step, xa + (k + 1) * step
        pane(TGLASS, x0 + .04, x1 - .04, TY0, .55, hh - .02)
        face(TGLASS, [(x1 - .04, TY1, .55), (x0 + .04, TY1, .55), (x0 + .04, TY1, hh - .02), (x1 - .04, TY1, hh - .02)], [(0, 0), (1, 0), (1, 1), (0, 1)])
        box(BLACK, x0 - .05, x0 + .05, TY0 - .06, TY0 + .06, .5, hh)
        box(BLACK, x0 - .05, x0 + .05, TY1 - .06, TY1 + .06, .5, hh)
    for y in (TY0, TY1):
        box(BLACK, xa, xb, y - .06, y + .06, .45, .55); box(BLACK, xa, xb, y - .06, y + .06, hh - .08, hh)
        box(BLACK, xa, xb, y - .05, y + .05, 2.25, 2.3)
face(TGLASS, [(XT0, TY1, .55), (XT0, TY0, .55), (XT0, TY0, H1 - .02), (XT0, TY1, H1 - .02)], [(0, 0), (1, 0), (1, 1), (0, 1)])
box(BLACK, XT0 - .06, XT0 + .06, TY0, TY1, .45, .55); box(BLACK, XT0 - .06, XT0 + .06, TY0, TY1, H1 - .08, H1)
box(CONCRETE, XT0, XT1, TY0, TY1, 0, .5, 2)
gx = XT0 + (XT1 - XT0) * 0.62
box(GREEN, gx, gx + 1.3, TY0 - .25, TY0 + .1, 0, H2 + .1, 2)
sx0 = XT0 + (XT1 - XT0) * 0.32; sx1 = sx0 + 2.6
box(BLACK, sx0, sx1, TY0 - .55, TY0 - .25, H1 + .22, H1 + 1.2)
pane(TSIGN, sx0 + .05, sx1 - .05, TY0 - .56, H1 + .27, H1 + 1.15)
planters += [(XT0 + .3, XT0 + (XT1 - XT0) * .58, -1.6, TY0 - .55, .6), (XT0 + (XT1 - XT0) * .7, XT1 - .2, -1.6, TY0 - .55, .6)]
for i, (x0, x1, y0, y1, h) in enumerate(planters):
    box(CONCRETE, x0, x1, y0, y1, 0, h, 1.5)
    face(SOIL, [(x0 + .12, y0 + .12, h - .05), (x1 - .12, y0 + .12, h - .05), (x1 - .12, y1 - .12, h - .05), (x0 + .12, y1 - .12, h - .05)])
    if i == 0: continue
    for x in [x0 + .1 + k * 1.6 for k in range(int((x1 - x0) / 1.6) + 1)]:
        box(BLACK, x - .025, x + .025, y0 + .05, y0 + .1, h, h + 1.0)
    box(BLACK, x0, x1, y0 + .03, y0 + .12, h + .95, h + 1.02); box(BLACK, x0, x1, y0 + .05, y0 + .1, h + .5, h + .54)
json.dump([[x0, x1, y0, y1, h] for x0, x1, y0, y1, h in planters], open(os.path.join(ROOT, 'assets/cafe_corniche/planters.json'), 'w'))
# --- roof equipment, the right side wall (vent, door, ladder) -------------------------------------------------------------
bm, _ = bm_for(DOME)
bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=.95, matrix=Matrix.Translation((XW0 + 3.2, 2.6, H)))
for v in [v for v in bm.verts if v.co.z < H - .01]: v.co.z = H
box(GREY, XW0 + 2.2, XW0 + 4.2, 1.6, 3.6, H - .05, H + .25)
box(GREY, XW0 + 7.0, XW0 + 8.4, 5.5, 6.6, H - .05, H + .95); box(GREY, XW0 + 9.4, XW0 + 10.6, 6.0, 7.0, H - .05, H + .8)
for z in [x * .14 for x in range(8)]:
    box(GREY, XW1, XW1 + .06, 2.2, 4.0, 2.4 + z, 2.47 + z)
box(GREY, XW1, XW1 + .05, 6.6, 7.6, 0, 2.2)
for z in [x * .3 for x in range(int((H + PARA) / .3))]:
    box(BLACK, XW1 + .2, XW1 + .25, 8.2, 8.8, z, z + .04)
box(BLACK, XW1 + .2, XW1 + .25, 8.18, 8.22, 0, H + PARA + .9); box(BLACK, XW1 + .2, XW1 + .25, 8.78, 8.82, 0, H + PARA + .9)

for name, (bm, m) in objs.items():
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
for o in bpy.context.scene.objects:
    bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='AUTO')
print('written', out, os.path.getsize(out) // 1024, 'ko', 'faces', sum(len(o.data.polygons) for o in bpy.context.scene.objects))

if render_dir:
    os.makedirs(render_dir, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = 1280, 760
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.85, .88, .92, 1)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    g = bpy.data.meshes.new('g'); g.from_pydata([(-20, -20, 0), (60, -20, 0), (60, 30, 0), (-20, 30, 0)], [], [(0, 1, 2, 3)]); sc.collection.objects.link(bpy.data.objects.new('g', g))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    for name, eye, look, lens in (('hero', (L + 3, -17, 3.2), (L - 15, 3, 2.6), 26), ('aerial', (L + 12, -22, 22), (L - 14, 4, 1), 28)):
        cam.location = eye; cam.data.lens = lens
        cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(render_dir, f'cafe_{name}.png'); bpy.ops.render.render(write_still=True)
