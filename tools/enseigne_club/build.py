"""Le panneau de beach club de l'image de l'utilisateur (2026-11-08) : cinq poteaux bleus carrés en escalier sur un socle
en béton, un drapeau suspendu en haut de chacun (+ un sur le plus haut), l'ovale « Riviera Space / BEACH CLUB » sur les
poteaux, le tableau (illustration, activités, photos) dans son cadre blanc en dessous. Textures :
tools/enseigne_club/textures.py. Origine : au sol, au milieu du socle ; face vers -Y (Blender) = +Z du glTF.
    blender -b --python tools/enseigne_club/build.py -- <out.glb> [--render shot.png]"""
import bpy, bmesh, math, os, sys
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]; out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); TEX = os.path.join(ROOT, 'assets/enseigne_club')
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name, col=(1, 1, 1), rough=.6, metal=0., tex=None, two=False, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = not two
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, tex) if not tex.startswith('/') else tex); t.image.pack()
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha: m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'CLIP'
    return m
M = {'bleu': mat('ens_poteau_bleu', (0.02, 0.07, 0.32), .45, 0.), 'beton': mat('ens_socle_beton', (0.55, 0.53, 0.5), .9, tex=os.path.join(ROOT, 'assets/textures/sidewalk/curb_grey.jpg')),
     'blanc': mat('ens_cadre_blanc', (0.9, 0.9, 0.88), .4, .2), 'inox': mat('ens_inox', (0.75, 0.76, 0.78), .3, .9),
     'ovale': mat('ens_ovale', tex='ovale.png', alpha=True), 'ovale_dos': mat('ens_ovale_dos', (0.09, 0.12, 0.22), .5),
     'tableau': mat('ens_tableau', tex='tableau.jpg', rough=.35)}
FL = ['maroc', 'france', 'uk', 'espagne', 'allemagne', 'usa']
for f in FL: M['fl_' + f] = mat('ens_drapeau_' + f, tex=f'drapeau_{f}.png', rough=.8, two=True)
bms = {}
def bm(k): return bms.setdefault(k, bmesh.new())
def face(k, pts, uvs=None):
    b = bm(k); vs = [b.verts.new(Vector(p)) for p in pts]; f = b.faces.new(vs); lay = b.loops.layers.uv.verify()
    for l, v in zip(f.loops, vs):
        l[lay].uv = uvs[vs.index(v)] if uvs else ((v.co.x + v.co.y) / 1.5, v.co.z / 1.5)
    return f
def box(k, x0, x1, y0, y1, z0, z1):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for q in ((0, 1, 5, 4), (3, 2, 6, 7), (2, 0, 4, 6), (1, 3, 7, 5), (4, 5, 7, 6), (0, 2, 3, 1)): face(k, [v[i] for i in q])
# socle
box('beton', -1.35, 1.35, -0.4, 0.4, 0.0, 0.28); box('beton', -1.4, 1.4, -0.45, 0.45, 0.24, 0.3)
# poteaux en escalier
POST = [(-0.86, 5.4), (-0.43, 5.85), (0.0, 6.3), (0.43, 6.75), (0.86, 7.2)]
for x, h in POST:
    box('bleu', x - 0.065, x + 0.065, -0.065, 0.065, 0.3, h); box('bleu', x - 0.075, x + 0.075, -0.075, 0.075, h, h + 0.03)
# drapeaux suspendus : une barre courte depuis le poteau, le tissu tombe, un peu ondulé
def flag(key, x, top, w=0.5, l=1.15, side=-1, phase=0.):
    box('inox', x - 0.02, x + 0.02, -0.02 - 0.0, 0.02, top - 0.06, top - 0.02)
    xs = x + side * 0.09; NU, NV = 8, 10
    for i in range(NU):
        for j in range(NV):
            def P(u, v):
                return (xs + side * u * w, -0.12 + 0.05 * math.sin(u * 5 + v * 3 + phase), top - 0.1 - v * l * (1 - 0.06 * u))
            u0, u1, v0, v1 = i / NU, (i + 1) / NU, j / NV, (j + 1) / NV
            face(key, [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], [(u0, 1 - v0), (u1, 1 - v0), (u1, 1 - v1), (u0, 1 - v1)])
    b = bm('inox'); bmesh.ops.create_cone(b, cap_ends=True, segments=8, radius1=.012, radius2=.012, depth=w + .05,
        matrix=__import__('mathutils').Matrix.Translation((xs + side * w / 2, -0.12, top - 0.1)) @ __import__('mathutils').Matrix.Rotation(math.pi / 2, 4, 'Y'))
for (x, h), f, ph in zip(POST, FL[:5], (0.3, 1.1, 2.0, 0.7, 1.6)): flag('fl_' + f, x, h - 0.05, phase=ph)
flag('fl_usa', POST[-1][0], POST[-1][1] - 0.05, side=1, phase=2.4)
# l'ovale sur les poteaux
OX, OZ, OW, OH = 0.0, 3.55, 2.5, 1.0
N = 48
ring = [(OX + OW / 2 * math.cos(2 * math.pi * k / N), OZ + OH / 2 * math.sin(2 * math.pi * k / N)) for k in range(N)]
for y, key, flip in ((-0.13, 'ovale', False), (-0.09, 'ovale_dos', True)):
    pts = [(x, y, z) for x, z in ring]
    uvs = [((x - OX) / OW + 0.5, (z - OZ) / OH + 0.5) for x, z in ring]
    f = face(key, pts[::-1] if flip else pts, uvs[::-1] if flip else uvs)
for k in range(N):                                         # (sa tranche)
    (xa, za), (xb, zb) = ring[k], ring[(k + 1) % N]
    face('blanc', [(xa, -0.13, za), (xb, -0.13, zb), (xb, -0.09, zb), (xa, -0.09, za)])
# le tableau dans son cadre
TX0, TX1, TZ0, TZ1 = -1.18, 1.18, 0.75, 2.55
box('blanc', TX0 - 0.08, TX1 + 0.08, -0.16, -0.08, TZ0 - 0.08, TZ1 + 0.08)
face('tableau', [(TX0, -0.165, TZ0), (TX1, -0.165, TZ0), (TX1, -0.165, TZ1), (TX0, -0.165, TZ1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
for z in (TZ0 - 0.2, TZ1 + 0.18):
    box('inox', -1.0, 1.0, -0.08, -0.065, z - 0.03, z + 0.03)
root = bpy.data.objects.new('enseigne_club', None); bpy.context.scene.collection.objects.link(root)
for k, b in bms.items():
    for f in b.faces: f.normal_update()
    bmesh.ops.recalc_face_normals(b, faces=[f for f in b.faces]) if k in ('bleu', 'beton', 'blanc', 'inox') else None
    me = bpy.data.meshes.new('ens_' + k); b.to_mesh(me); me.materials.append(M[k])
    o = bpy.data.objects.new('ens_' + k, me); bpy.context.scene.collection.objects.link(o); o.parent = root
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out, os.path.getsize(out) // 1000, 'kB')
if RENDER:
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 700, 1100
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.9, 0.92, 0.95, 1)
    sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sun.data.energy = 3; sun.rotation_euler = (math.radians(50), 0, math.radians(-30)); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (-2.6, -8.5, 2.6); cam.rotation_euler = (Vector((0, 0, 3.3)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 40
    sc.render.filepath = RENDER; bpy.ops.render.render(write_still=True)
