"""La maison moderne blanche de la planche de l'utilisateur (~/Téléchargements/Planche architecturale d'une maison moderne
blanche.png, 2026-11-09, « le bâtiment abandonné, derrière le garde-corps », sur son palmier repère) et le mur végétal
posé sur ses 4 bornes (« le même mur avec des plantes comme motif que devant la Cascade »).
- la maison, sur le sable (3,34 m sous la promenade), façade vers le garde-corps : bloc gauche (7,2 m), tour inclinée
  (14 m) et son pas, bloc central (8,5 m) à l'extrémité en pente, rotonde de béton beige à deux niveaux vitrés et ses
  dalles en saillie ; fenêtres anthracite, fentes verticales, auvents blancs au-dessus des fenêtres ; terrasse dallée,
  son garde-corps (muret de pierre, poteaux et quatre lisses gris), agaves ; climatiseurs sur le toit ;
- le mur : celui de tools/touche_claude/cascade_amenagement/build.py (enduit et chaperon du cimetière, 4,4 m, panneau
  végétal sur la face extérieure), en boucle fermée sur les 4 bornes.
Repère : tools/maison_blanche/plan.json (palmier, axe de la corniche sud). Sortie : assets/maison_blanche/maison.glb,
mur_vegetal.glb, zone.json.
    blender -b --python tools/maison_blanche/build.py"""
import bpy, bmesh, json, math, os
from pathlib import Path
from mathutils import Vector
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent; OUT = ROOT / 'assets/maison_blanche'
PL = json.loads((HERE / 'plan.json').read_text())
KX, KZ = PL['K']; DX, DZ = PL['d']; NX, NZ = PL['n']; Z0 = PL['z_sable']
L_ = 26.0                                                    # (la façade)


def Wxy(x, y, z):
    """Coordonnées de la planche (x de gauche à droite sur la façade, y vers l'arrière, z au-dessus du sable) -> Blender."""
    u = L_ / 2 - x; v = y - 6.0
    gx = KX + DX * u + NX * v; gz = KZ + DZ * u + NZ * v
    return Vector((gx, -gz, Z0 + z))


def mat(name, color=(1, 1, 1), rough=.85, metal=0., tex=None, two=False, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = not two
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex)); t.image.pack()
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha: m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'CLIP'
    return m


bpy.ops.wm.read_factory_settings(use_empty=True)
A = ROOT / 'assets/azur_quartier'
MATS = {'blanc': mat('mb_enduit_blanc', tex=A / 'enduit_blanc.jpg'),
        'beige': mat('mb_beton_beige', tex=A / 'enduit_beige.jpg', rough=.9),
        'fenetre': mat('mb_fenetre_sombre', (0.06, 0.07, 0.08), .15, .5, two=True),
        'cadre': mat('mb_menuiserie_anthracite', (0.11, 0.115, 0.12), .45, .5),
        'dalle': mat('mb_dallage', (0.8, 0.74, 0.64), .9, tex=ROOT / 'assets/textures/sidewalk/curb_grey.jpg'),
        'pierre': mat('mb_muret_pierre', (0.78, 0.7, 0.58), .95, tex=ROOT / 'assets/textures/sidewalk/curb_grey.jpg'),
        'metal': mat('mb_garde_corps_gris', (0.45, 0.45, 0.46), .35, .8),
        'toit': mat('mb_toit', (0.74, 0.72, 0.68), .95),
        'agave': mat('mb_agave', (0.32, 0.45, 0.25), .7, two=True),
        'clim': mat('mb_climatiseur', (0.85, 0.85, 0.83), .5, .3)}
BM = {k: bmesh.new() for k in MATS}


def face(k, pts, tile=3.0, out=None):
    b = BM[k]; vs = [b.verts.new(p) for p in pts]; f = b.faces.new(vs); lay = b.loops.layers.uv.verify()
    f.normal_update()
    if out is not None and f.normal.dot(out) < 0: f.normal_flip(); f.normal_update()
    n = f.normal
    for l in f.loops:
        c = l.vert.co
        if abs(n.z) > .7: uv = (c.x / tile, c.y / tile)
        else:
            h = Vector((n.y, -n.x, 0)).normalized()
            uv = ((c.x * h.x + c.y * h.y) / tile, c.z / tile)
        l[lay].uv = uv
    return f


def prism(k, base, top, z0, z1, kt=None, tile=3.0):
    """Un prisme : base (x, y) à z0, top (x, y) à z1 (mêmes sommets, le haut peut être décalé : la tour inclinée)."""
    lo = [Wxy(x, y, z0) for x, y in base]; hi = [Wxy(x, y, z1) for x, y in top]
    c = sum(lo + hi, Vector()) / (2 * len(lo))
    for i in range(len(lo)):
        j = (i + 1) % len(lo); q = [lo[i], lo[j], hi[j], hi[i]]; face(k, q, tile, out=sum(q, Vector()) / 4 - c)
    face(kt or k, hi, tile, out=Vector((0, 0, 1))); face(k, lo, tile, out=Vector((0, 0, -1)))


def box(k, x0, x1, y0, y1, z0, z1, kt=None, tile=3.0):
    r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; prism(k, r, r, z0, z1, kt, tile)


def fenetre(x, z, w, h, y=0.0):
    """Une fenêtre sur la façade (y), cadre anthracite, vitre sombre en retrait."""
    box('cadre', x - w / 2 - .06, x + w / 2 + .06, y - .05, y + .02, z - .06, z + h + .06, tile=1)
    face('fenetre', [Wxy(x - w / 2, y - .055, z), Wxy(x + w / 2, y - .055, z), Wxy(x + w / 2, y - .055, z + h), Wxy(x - w / 2, y - .055, z + h)], out=Wxy(0, -1, 0) - Wxy(0, 0, 0))


def auvent(x, z, w, y=0.0):
    box('blanc', x - w / 2, x + w / 2, y - .5, y, z, z + .12)


# --- la terrasse dallée ---------------------------------------------------------------------------------------------
box('dalle', -2.0, 28.5, -4.5, 14.0, -.3, .2, tile=2.0)
# --- bloc gauche : x 0 .. 6, 7,2 m ; la tour inclinée x 6 .. 10,3 ; son pas derrière ; le bloc central x 8,3 .. 23
box('blanc', 0.0, 6.3, 0.0, 11.0, .2, 7.2, kt='toit')
box('blanc', -.1, 6.4, -.1, 11.1, 7.2, 7.45)                                          # (acrotère)
prism('blanc', [(6.0, -0.9), (10.3, -0.9), (10.3, 3.2), (6.0, 3.2)], [(7.5, 1.1), (10.3, 1.1), (10.3, 3.2), (7.5, 3.2)], .2, 14.0, kt='toit')
box('blanc', 10.3, 11.6, 1.2, 3.2, .2, 9.6, kt='toit')
box('blanc', 8.3, 20.0, 0.0, 11.5, .2, 8.5, kt='toit')
box('blanc', 8.2, 20.0, -.1, 11.6, 8.5, 8.75)
# (son extrémité en pente : de 8,5 m à x 20 jusqu'à 2,8 m à x 23,2)
lo = [(20.0, 0.0), (23.2, 0.0), (23.2, 11.5), (20.0, 11.5)]
pts = [Wxy(20.0, 0.0, .2), Wxy(23.2, 0.0, .2), Wxy(23.2, 0.0, 2.8), Wxy(20.0, 0.0, 8.5)]
face('blanc', pts, out=Wxy(0, -1, 0) - Wxy(0, 0, 0))
face('blanc', [Wxy(20.0, 11.5, .2), Wxy(23.2, 11.5, .2), Wxy(23.2, 11.5, 2.8), Wxy(20.0, 11.5, 8.5)], out=Wxy(0, 1, 0) - Wxy(0, 0, 0))
face('blanc', [Wxy(20.0, 0.0, 8.5), Wxy(23.2, 0.0, 2.8), Wxy(23.2, 11.5, 2.8), Wxy(20.0, 11.5, 8.5)], out=Vector((0, 0, 1)) + (Wxy(1, 0, 0) - Wxy(0, 0, 0)))
face('blanc', [Wxy(23.2, 0.0, .2), Wxy(23.2, 11.5, .2), Wxy(23.2, 11.5, 2.8), Wxy(23.2, 0.0, 2.8)], out=Wxy(1, 0, 0) - Wxy(0, 0, 0))
# (le bas en saillie devant la tour, deux pans)
box('blanc', 5.2, 9.4, -1.6, 0.0, .2, 2.7, kt='toit')
# --- la rotonde : béton beige, deux niveaux vitrés, dalles en saillie --------------------------------------------------
RC, RY, RR = 23.2, 4.2, 3.4
def anneau(k, r0, r1, z0, z1, a0=-math.pi / 2, a1=math.pi / 2, n=24, top=True):
    for i in range(n):
        t0 = a0 + (a1 - a0) * i / n; t1 = a0 + (a1 - a0) * (i + 1) / n
        P = lambda r, t, z: Wxy(RC + r * math.cos(t), RY - r * math.sin(t) * 1.0, z)
        face(k, [P(r1, t0, z0), P(r1, t1, z0), P(r1, t1, z1), P(r1, t0, z1)], out=P(r1, (t0 + t1) / 2, z0) - P(0, 0, z0))
        if top: face(k, [P(r0, t0, z1), P(r0, t1, z1), P(r1, t1, z1), P(r1, t0, z1)], out=Vector((0, 0, 1)))
        face(k, [P(r0, t0, z0), P(r0, t1, z0), P(r1, t1, z0), P(r1, t0, z0)], out=Vector((0, 0, -1)))
for z0, z1 in ((.2, .7), (3.5, 4.3), (7.4, 8.3)):
    anneau('beige', 0.0, RR + (.35 if z0 > 1 else 0.0), z0, z1)                     # (les dalles et l'allège)
for z0, z1 in ((.7, 3.5), (4.3, 7.4)):
    anneau('fenetre', 0.0, RR - .05, z0, z1, top=False)
    for i in range(9):                                                              # (meneaux anthracite)
        t = -math.pi / 2 + math.pi * i / 8
        p = (RC + (RR + .02) * math.cos(t), RY - (RR + .02) * math.sin(t))
        box('cadre', p[0] - .05, p[0] + .05, p[1] - .05, p[1] + .05, z0, z1, tile=1)
box('beige', RC - .2, RC + .1, RY - RR, RY + RR, .2, 8.3)                          # (son raccord au bloc)
# --- fenêtres, fentes, auvents (façade y = 0) -------------------------------------------------------------------
for x, z, w, h, sh in ((1.4, 4.4, .7, .7, True), (3.6, 3.6, .3, 1.9, False), (5.0, 4.8, .6, .6, False),
                       (2.6, .5, 1.0, 1.6, True), (4.6, .5, .9, 1.6, True), (12.6, 5.1, 1.5, .9, False),
                       (15.6, 4.2, .35, 2.6, False), (15.6, 2.9, .35, .35, False), (15.6, .5, .45, 2.0, False),
                       (11.0, .5, .9, 1.6, True), (17.8, .5, .9, 1.6, True), (18.6, 4.6, .9, .9, False)):
    yy = -1.6 if 5.2 < x < 9.4 and z < 2.7 else (0.0 if x < 6.0 or x > 10.3 else -.9)
    fenetre(x, z, w, h, yy)
    if sh: auvent(x, z + h + .25, w + .9, yy)
for y in (3.0, 7.5):                                                               # (côté gauche)
    face('cadre', [Wxy(-.04, y - .5, 4.5), Wxy(-.04, y + .5, 4.5), Wxy(-.04, y + .5, 5.3), Wxy(-.04, y - .5, 5.3)], out=Wxy(-1, 0, 0) - Wxy(0, 0, 0))
# --- toit : climatiseurs, petit édicule ---------------------------------------------------------------------------
box('clim', 13.5, 14.7, 6.0, 6.9, 8.5, 9.3); box('clim', 2.0, 3.0, 7.0, 7.8, 7.2, 7.9)
box('blanc', 16.0, 17.6, 7.5, 9.0, 8.5, 9.6, kt='toit')
# --- le garde-corps de la terrasse (y -4,4) : muret de pierre, poteaux et quatre lisses gris -----------------------
box('pierre', -2.0, 28.5, -4.5, -4.0, -.3, .7, tile=1.5)
x = -1.8
while x <= 28.4:
    box('metal', x - .06, x + .06, -4.31, -4.19, .7, 1.75, tile=1); x += 2.3
for z in (.95, 1.2, 1.45, 1.72):
    a, b = Wxy(-1.8, -4.25, z), Wxy(28.4, -4.25, z); d = b - a
    bmesh.ops.create_cone(BM['metal'], cap_ends=True, segments=8, radius1=.025, radius2=.025, depth=d.length,
                          matrix=__import__('mathutils').Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
# --- agaves devant (feuilles en lames) -----------------------------------------------------------------------
rng = np.random.default_rng(3)
for ax in (0.5, 4.0, 13.0, 19.5, 25.5):
    ay = -3.1; c = Wxy(ax, ay, .2)
    for i in range(16):
        t = i * 2.4 + rng.uniform(-.2, .2); L = rng.uniform(.9, 1.5); lean = rng.uniform(.5, 1.1)
        dvec = Vector((math.cos(t) * lean, math.sin(t) * lean, 1.0)).normalized()
        side = Vector((-math.sin(t), math.cos(t), 0)) * .09
        face('agave', [c - side, c + side, c + dvec * L], out=None)

objs = []
for k, b in BM.items():
    if not b.faces: continue
    me = bpy.data.meshes.new('mb_' + k); b.normal_update(); b.to_mesh(me); me.materials.append(MATS[k])
    o = bpy.data.objects.new('maison_blanche_' + k, me); bpy.context.collection.objects.link(o); objs.append(o)
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT / 'maison.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG')
print('written maison.glb', os.path.getsize(OUT / 'maison.glb') // 1024, 'ko')

# --- le mur végétal sur les 4 bornes (celui de la Cascade) -----------------------------------------------------
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
PARTS = ROOT / 'assets/cemetery_parts'; CAS = ROOT / 'assets/cascade_amenagement'
M2 = {'wall': mat('mv_wall', tex=PARTS / 'wall.png'), 'coping': mat('mv_coping', tex=PARTS / 'coping.png'),
      'vegetal': mat('mv_vegetal', rough=.95, tex=CAS / 'mur_vegetal.jpg')}
B2 = {k: bmesh.new() for k in M2}
CEN = None
def quad(k, vs, uvs):
    b = B2[k]; f = b.faces.new([b.verts.new(v) for v in vs]); lay = b.loops.layers.uv.verify()
    for l, uv in zip(f.loops, uvs): l[lay].uv = uv
    f.normal_update()
    if CEN is not None and abs(f.normal.z) < .5:                                # (faces verticales : celle de dehors vers dehors)
        c = f.calc_center_median(); outw = Vector((c.x - CEN.x, c.y - CEN.y, 0))
        inner = k == 'wall' and QUAD_INNER[0]
        if (f.normal.dot(outw) < 0) != inner: f.normal_flip()
    elif f.normal.z < 0 and k == 'coping': f.normal_flip()
QUAD_INNER = [False]
G = lambda x, z, y: Vector((x, -z, y))
R = np.array(PL['bornes'], float)
if np.cross(R[1] - R[0], R[2] - R[1]) < 0: R = R[::-1]                           # (sens trigonométrique en x, z)
def offset(ring, d):
    n = len(ring); out = []
    for i in range(n):
        p, a, b = ring[i], ring[i - 1], ring[(i + 1) % n]
        t1 = (p - a) / np.linalg.norm(p - a); t2 = (b - p) / np.linalg.norm(b - p)
        n1 = np.array([-t1[1], t1[0]]); n2 = np.array([-t2[1], t2[0]]); m = n1 + n2; m /= np.linalg.norm(m)
        out.append(p + m * d / max(.35, float(m @ n1)))
    return np.array(out)
WALL_T, WALL_H, YB = 0.45, 4.4, PL['promenade_z']
FACE, BACK = offset(R, 0.0), offset(R, WALL_T)
if np.linalg.norm(BACK - R.mean(0), axis=1).mean() > np.linalg.norm(FACE - R.mean(0), axis=1).mean():   # (l'épaisseur vers l'intérieur)
    R = R[::-1]; FACE, BACK = offset(R, 0.0), offset(R, WALL_T)
VEG_H = WALL_H - 0.25; VEG_L = VEG_H * 2216 / 416; s = 0.0
CEN = Vector((float(R.mean(0)[0]), float(-R.mean(0)[1]), 0))
for i in range(len(FACE)):
    f1, f2 = FACE[i], FACE[(i + 1) % len(FACE)]; b1, b2 = BACK[i], BACK[(i + 1) % len(FACE)]
    Ls = float(np.linalg.norm(f2 - f1)); y0, y1, yc = YB - .3, YB + WALL_H, YB + WALL_H + .18
    u1, u2 = s / 9.0, (s + Ls) / 9.0
    QUAD_INNER[0] = False; quad('wall', [G(*f1, y0), G(*f2, y0), G(*f2, y1), G(*f1, y1)], [(u1, -.07), (u2, -.07), (u2, 1), (u1, 1)])
    QUAD_INNER[0] = True; quad('wall', [G(*b2, y0), G(*b1, y0), G(*b1, y1), G(*b2, y1)], [(u2, -.07), (u1, -.07), (u1, 1), (u2, 1)]); QUAD_INNER[0] = False
    fo = f1 + (f1 - b1) / WALL_T * .08; fo2 = f2 + (f2 - b2) / WALL_T * .08
    bo = b1 + (b1 - f1) / WALL_T * .08; bo2 = b2 + (b2 - f2) / WALL_T * .08
    quad('coping', [G(*fo, y1), G(*fo2, y1), G(*fo2, yc), G(*fo, yc)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)])
    quad('coping', [G(*bo2, y1), G(*bo, y1), G(*bo, yc), G(*bo2, yc)], [(u2, 0), (u1, 0), (u1, 1), (u2, 1)])
    quad('coping', [G(*fo, yc), G(*fo2, yc), G(*bo2, yc), G(*bo, yc)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)])
    quad('coping', [G(*fo, y1), G(*bo, y1), G(*bo2, y1), G(*fo2, y1)], [(u1, 0), (u1, 1), (u2, 1), (u2, 0)])
    g1 = f1 + (f1 - b1) / WALL_T * .04; g2 = f2 + (f2 - b2) / WALL_T * .04
    v1, v2 = s / VEG_L, (s + Ls) / VEG_L
    quad('vegetal', [G(*g1, YB), G(*g2, YB), G(*g2, YB + VEG_H), G(*g1, YB + VEG_H)], [(v1, 0), (v2, 0), (v2, 1), (v1, 1)])
    s += Ls
for k, b in B2.items():
    me = bpy.data.meshes.new('mv_' + k); b.normal_update(); b.to_mesh(me); me.materials.append(M2[k])
    bpy.context.collection.objects.link(bpy.data.objects.new('mur_vegetal_' + k, me))
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT / 'mur_vegetal.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG')
print('written mur_vegetal.glb', round(s, 1), 'm')
# la zone : rien de la carte sous la maison ni dans l'enclos
foot = [[KX + DX * (L_ / 2 - x) + NX * (y - 6.0), KZ + DZ * (L_ / 2 - x) + NZ * (y - 6.0)] for x, y in ((-2.5, -5.0), (29.0, -5.0), (29.0, 14.5), (-2.5, 14.5))]
r2 = lambda P: [[round(float(a), 2), round(float(b), 2)] for a, b in P]
json.dump({'_doc': "tools/maison_blanche/build.py : la maison blanche (sur le sable) et l'enclos du mur végétal : objets de la carte retirés",
           'replace': [r2(foot), r2(R)], 'clearProps': [r2(foot), r2(R)], 'closedRoads': [], 'noTrees': True}, open(OUT / 'zone.json', 'w'))
