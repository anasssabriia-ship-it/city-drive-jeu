# Cage à bouteilles de gaz (butane 12 kg) devant un hanout — modèle procédural, fait maison.
# blender -b --python tools/cage_gaz/build.py -- assets/cage_gaz/cage_gaz.glb [render_dir]
# Origine : centre du pied, Z haut, face avant (porte) vers -Y. Dimensions réelles en mètres.
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = argv[0] if argv else 'assets/cage_gaz/cage_gaz.glb'
render_dir = argv[1] if len(argv) > 1 else None
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

W, D, H = 1.10, 0.62, 1.45      # cage
FOOT = 0.05                       # pieds
SHELF = 0.74                      # étagère du milieu
T = 0.03                          # tube carré

# ---------- matériaux ----------
def mat(name, color, rough=0.6, metal=0.0, image=None, mask=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if image:
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = image
        mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1
        nt.links.new(tex.outputs['Color'], mix.inputs[1]); mix.inputs[2].default_value = (*color, 1)
        # le multiply est perdu à l'export glTF : la teinte est déjà dans l'image (voir grille())
        nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
        if mask:
            rnd = nt.nodes.new('ShaderNodeMath'); rnd.operation = 'ROUND'
            nt.links.new(tex.outputs['Alpha'], rnd.inputs[0]); nt.links.new(rnd.outputs[0], b.inputs['Alpha'])
    m.use_backface_culling = False if mask else True
    return m

def grille_image(color, px=64, wire=7):
    """Une maille de 5 cm : fil soudé (couleur peinte, un peu sale), trou transparent."""
    a = np.zeros((px, px, 4), np.float32)
    c = np.array(color, np.float32)
    for i in range(wire):
        shade = 0.75 + 0.35 * math.sin(math.pi * (i + 0.5) / wire)   # fil rond
        a[:, i, :3] = c * shade; a[i, :, :3] = c * shade
        a[:, i, 3] = 1; a[i, :, 3] = 1
    noise = np.random.default_rng(3).random((px, px, 1)).astype(np.float32)
    a[..., :3] *= 0.85 + 0.25 * noise
    img = bpy.data.images.new('cg_grille', px, px, alpha=True)
    img.pixels = a.ravel(); img.pack()
    return img

GREEN = (0.10, 0.27, 0.19)
M_FRAME = mat('cg_cadre_metal', GREEN, 0.55, 0.4)
M_GRID = mat('cg_grillage_metal', (1, 1, 1), 0.6, 0.4, grille_image(GREEN), mask=True)
M_ROOF = mat('cg_toit_tole_metal', (0.55, 0.57, 0.58), 0.45, 0.8)
M_PLATE = mat('cg_plancher_metal', (0.30, 0.31, 0.30), 0.7, 0.6)
M_LOCK = mat('cg_cadenas_laiton', (0.75, 0.58, 0.25), 0.35, 1.0)
M_VALVE = mat('cg_robinet_laiton', (0.70, 0.55, 0.28), 0.4, 1.0)
BOTTLE_COLORS = [(0.08, 0.22, 0.62), (0.80, 0.25, 0.08), (0.10, 0.45, 0.20), (0.62, 0.64, 0.66)]
M_BOTTLES = [mat(f'cg_bouteille_{i}', c, 0.38, 0.3) for i, c in enumerate(BOTTLE_COLORS)]
M_COLLAR = mat('cg_collerette_metal', (0.35, 0.36, 0.37), 0.5, 0.7)

bm = bmesh.new()
uv = bm.loops.layers.uv.new('UVMap')
mats = []
def mi(m):
    if m not in mats: mats.append(m)
    return mats.index(m)

def box(x0, x1, y0, y1, z0, z1, m):
    vs = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                     (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        face = bm.faces.new([vs[i] for i in f]); face.material_index = mi(m)
        for l in face.loops:   # UV simple : projection selon la normale
            co = l.vert.co; n = face.normal
            l[uv].uv = (co.y, co.z) if abs(n.x) > .5 else (co.x, co.z) if abs(n.y) > .5 else (co.x, co.y)

def bar(a, b, m, t=T):
    """Tube carré entre a et b (alignés sur un axe)."""
    lo = [min(a[i], b[i]) - t / 2 for i in range(3)]; hi = [max(a[i], b[i]) + t / 2 for i in range(3)]
    box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], m)

def panel(corners, m, cell=0.05):
    """Panneau de grillage (quad) ; UV en mailles de 5 cm."""
    vs = [bm.verts.new(c) for c in corners]
    face = bm.faces.new(vs); face.material_index = mi(m)
    w = (Vector(corners[1]) - Vector(corners[0])).length / cell
    h = (Vector(corners[3]) - Vector(corners[0])).length / cell
    for l, (u, v) in zip(face.loops, ((0, 0), (w, 0), (w, h), (0, h))):
        l[uv].uv = (u, v)

x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
zb, zt = FOOT, FOOT + H
# pieds
for x in (x0, x1):
    for y in (y0, y1):
        box(x - .02, x + .02, y - .02, y + .02, 0, zb, M_FRAME)
# montants et cadres
for x in (x0, x1):
    for y in (y0, y1):
        bar((x, y, zb), (x, y, zt), M_FRAME)
for z in (zb, SHELF, zt):
    bar((x0, y0, z), (x1, y0, z), M_FRAME); bar((x0, y1, z), (x1, y1, z), M_FRAME)
    bar((x0, y0, z), (x0, y1, z), M_FRAME); bar((x1, y0, z), (x1, y1, z), M_FRAME)
# plancher et étagère (tôle)
box(x0, x1, y0, y1, zb + T / 2, zb + T / 2 + .006, M_PLATE)
box(x0, x1, y0, y1, SHELF + T / 2, SHELF + T / 2 + .006, M_PLATE)
# grillage : côtés, dos, toit intérieur
i = 0.004
panel([(x0 + i, y0, zb), (x0 + i, y1, zb), (x0 + i, y1, zt), (x0 + i, y0, zt)], M_GRID)
panel([(x1 - i, y1, zb), (x1 - i, y0, zb), (x1 - i, y0, zt), (x1 - i, y1, zt)], M_GRID)
panel([(x1, y1 - i, zb), (x0, y1 - i, zb), (x0, y1 - i, zt), (x1, y1 - i, zt)], M_GRID)
# porte avant (deux battants, cadre propre, charnières, moraillon + cadenas)
yd = y0 - 0.025
mid = 0.0
for (a, b) in ((x0 + .02, mid - .008), (mid + .008, x1 - .02)):
    bar((a, yd, zb + .03), (b, yd, zb + .03), M_FRAME, .022); bar((a, yd, zt - .03), (b, yd, zt - .03), M_FRAME, .022)
    bar((a, yd, zb + .03), (a, yd, zt - .03), M_FRAME, .022); bar((b, yd, zb + .03), (b, yd, zt - .03), M_FRAME, .022)
    bar((a, yd, SHELF), (b, yd, SHELF), M_FRAME, .022)
    panel([(a, yd + .003, zb + .03), (b, yd + .003, zb + .03), (b, yd + .003, zt - .03), (a, yd + .003, zt - .03)], M_GRID)
for x in (x0 + .005, x1 - .005):
    for z in (zb + .25, zt - .25):
        box(x - .012, x + .012, yd - .012, yd + .012, z - .05, z + .05, M_FRAME)
zl = SHELF + .1
box(-.05, .05, yd - .03, yd - .012, zl - .025, zl + .025, M_FRAME)      # moraillon
box(-.022, .022, yd - .05, yd - .03, zl - .075, zl - .02, M_LOCK)       # corps du cadenas
for s in (-1, 1):
    box(s * .016 - .004, s * .016 + .004, yd - .044, yd - .036, zl - .02, zl + .01, M_LOCK)
box(-.02, .02, yd - .044, yd - .036, zl + .006, zl + .014, M_LOCK)
# toit en tôle, débordant, un peu en pente vers l'arrière
ov = .06
zf, zr = zt + .07, zt + .03
for k in range(8):    # tôle ondulée (8 ondes, pans inclinés)
    xa = x0 - ov + (W + 2 * ov) * k / 8; xb = x0 - ov + (W + 2 * ov) * (k + .5) / 8; xc = x0 - ov + (W + 2 * ov) * (k + 1) / 8
    for (p, q, dz1, dz2) in ((xa, xb, 0, .015), (xb, xc, .015, 0)):
        vs = [bm.verts.new(v) for v in ((p, y0 - ov, zf + dz1), (q, y0 - ov, zf + dz2), (q, y1 + ov, zr + dz2), (p, y1 + ov, zr + dz1))]
        f = bm.faces.new(vs); f.material_index = mi(M_ROOF)
        for l in f.loops: l[uv].uv = (l.vert.co.x, l.vert.co.y)
        vs2 = [bm.verts.new(v.co.copy() - Vector((0, 0, .002))) for v in reversed(vs)]
        f2 = bm.faces.new(vs2); f2.material_index = mi(M_ROOF)
        for l in f2.loops: l[uv].uv = (l.vert.co.x, l.vert.co.y)
for x in (x0, x1):   # supports du toit
    box(x - .015, x + .015, y0 - .015, y0 + .015, zt, zf, M_FRAME)
    box(x - .015, x + .015, y1 - .015, y1 + .015, zt, zr, M_FRAME)

# ---------- bouteille de butane 12 kg (tour) ----------
SEG = 24
PROFILE = [(0.0, 0.0), (0.128, 0.0), (0.128, 0.04), (0.135, 0.045), (0.145, 0.06), (0.15, 0.09), (0.15, 0.25),
           (0.15, 0.40), (0.145, 0.43), (0.13, 0.46), (0.10, 0.485), (0.06, 0.50), (0.025, 0.505),
           (0.022, 0.53), (0.016, 0.535), (0.016, 0.56), (0.0, 0.56)]
COLLAR = [(0.098, 0.495), (0.104, 0.495), (0.104, 0.575), (0.098, 0.575)]   # anneau de protection (boucle fermée)

def lathe(profile, origin, yaw, m_of, closed=False):
    rings = []
    for r, z in profile:
        if r == 0:
            rings.append([bm.verts.new(origin + Vector((0, 0, z)))]); continue
        rings.append([bm.verts.new(origin + Vector((r * math.cos(yaw + 2 * math.pi * k / SEG),
                                                   r * math.sin(yaw + 2 * math.pi * k / SEG), z))) for k in range(SEG)])
    n = len(rings)
    for a in range(n if closed else n - 1):
        A, B = rings[a], rings[(a + 1) % n]
        m = m_of(a)
        for k in range(SEG):
            k2 = (k + 1) % SEG
            if len(A) == 1: vs = [A[0], B[k2], B[k]]
            elif len(B) == 1: vs = [A[k], A[k2], B[0]]
            else: vs = [A[k], A[k2], B[k2], B[k]]
            try: f = bm.faces.new(vs)
            except ValueError: continue
            f.material_index = mi(m)
            for l, kk in zip(f.loops, range(len(vs))):
                l[uv].uv = (k / SEG, a / n)

def bottle(x, y, z, color_mat):
    o = Vector((x, y, z)); yaw = random.uniform(0, 2 * math.pi)
    lathe(PROFILE, o, yaw, lambda a: M_VALVE if a >= 12 else (M_PLATE if a == 0 else color_mat))
    lathe(COLLAR, o, yaw, lambda a: M_COLLAR, closed=True)

pos = (-0.35, 0.0, 0.35)
COLS = [[0, 1, 2], [3, 0]]   # bleu, orange, vert / gris, bleu (une place vide en haut)
for row, (z, slots) in enumerate(((zb + T / 2 + .006, pos), (SHELF + T / 2 + .006, pos[:2]))):
    for k, x in enumerate(slots):
        bottle(x + random.uniform(-.02, .02), random.uniform(-.04, .04), z, M_BOTTLES[COLS[row][k]])

me = bpy.data.meshes.new('cage_gaz')
bm.normal_update(); bm.to_mesh(me); bm.free()
for m in mats: me.materials.append(m)
for p in me.polygons: p.use_smooth = False
obj = bpy.data.objects.new('cage_gaz', me); sc.collection.objects.link(obj)
# bouteilles lisses, cadre plat : lissage auto par angle
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
except Exception: bpy.ops.object.shade_auto_smooth(angle=math.radians(35))

os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='AUTO', use_selection=True)
print('written', out, os.path.getsize(out) // 1024, 'ko', 'tris', sum(len(p.vertices) - 2 for p in me.polygons),
      'bbox', [round(v, 3) for v in (min(v.co.x for v in me.vertices), max(v.co.x for v in me.vertices),
                                      min(v.co.y for v in me.vertices), max(v.co.y for v in me.vertices),
                                      max(v.co.z for v in me.vertices))])

if render_dir:
    os.makedirs(render_dir, exist_ok=True)
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = 1000, 1000
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.8, .84, .9, 1)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(45), 0, math.radians(-30))
    g = bpy.data.meshes.new('g'); g.from_pydata([(-5, -5, 0), (5, -5, 0), (5, 5, 0), (-5, 5, 0)], [], [(0, 1, 2, 3)])
    gm = bpy.data.materials.new('sol'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.55, .52, .48, 1)
    g.materials.append(gm); sc.collection.objects.link(bpy.data.objects.new('g', g))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    for name, eye, look, lens in (('face', (1.4, -2.6, 1.3), (0, 0, .75), 40), ('detail', (.55, -.9, 1.2), (0, -.1, .9), 35),
                                  ('haut', (-1.5, -1.8, 2.6), (0, 0, .6), 35)):
        cam.location = eye; cam.data.lens = lens
        cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(render_dir, f'cage_gaz_{name}.png'); bpy.ops.render.render(write_still=True)
