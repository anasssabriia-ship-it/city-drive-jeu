"""Bourgogne 2 (2026-11-26, #19) : mur d'enceinte BLANC à portail, « comme le lycée, avec une porte, sans rien écrire sur la
porte ». Repris du lycée Chaouki (tools/build_lycee_chaouki.py, assets/lycee_chaouki.glb : seul lycée du jeu à portail ;
le lycée Ibn Abdellah n'a qu'une clôture de jardinières) :
  - le portail bleu du modèle Hi3D (nœud 'lycee_gate', maillage et texture tels quels, 7,8 m) au milieu du côté boulevard ;
    l'entrée à enseigne « الثانوية التأهيلية شوقي » (nœud 'lycee_entrance') n'est PAS reprise : aucune inscription ;
  - de part et d'autre, 14 m de muret à grilles bleues entre piliers à chapeaux bleus (wall_run(..., True) du lycée), puis le
    mur plein blanc 2,4 m à couvertine et piliers tous les ~4 m (solid_wall du lycée), retours nord et sud jusqu'au bâtiment
    gardé derrière ; matériaux lycee_wall / lycee_railing / lycee_blue du GLB du lycée.
Chemin, sol, milieu du portail : assets/bourgogne2/mur_19.json (tools/bourgogne2/placer.py). GLB en coordonnées du monde
(repère identité) -> assets/bourgogne2/mur_19.glb.
    blender -b --python tools/bourgogne2/mur_19.py"""
import bpy, bmesh, json, math
from mathutils import Vector, Matrix
R = 'C:/dev/game/'; P = json.load(open(R + 'assets/bourgogne2/mur_19.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R + 'assets/lycee_chaouki.glb')
gate = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('lycee_gate'))
gate.data = gate.data.copy(); gate.data.transform(gate.matrix_world); gate.parent = None; gate.matrix_world = Matrix.Identity(4)
MATS = {k: bpy.data.materials.get('lycee_' + k) for k in ('wall', 'railing', 'blue')}
for o in [o for o in bpy.data.objects if o is not gate]: bpy.data.objects.remove(o)
B = lambda p, h=0.0: Vector((p[0], -p[1], h))                           # jeu (x, y sud) -> Blender
UP = Vector((0, 0, 1)); Y0 = P['sol']
# repère du lycée (jeu) : u le long du boulevard Zerktouni, v vers lui (façade du portail vers +v)
Ub = B((0.7912, 0.6116)); Vb = B((-0.6116, 0.7912))
vs = [v.co for v in gate.data.vertices]; us = [c.dot(Ub) for c in vs]; vv = [c.dot(Vb) for c in vs]; hs = [c.z for c in vs]
uc, vc, h0 = (min(us) + max(us)) / 2, (min(vv) + max(vv)) / 2, min(hs); GW = max(us) - min(us)
n = Vector((P['normale'][0], P['normale'][1])); t = Vector((n.y, -n.x))     # (t, n) même orientation que (U, V)
Tb, Nb = B(t), B(n); Pg = B(P['portail'], Y0)
M = Matrix.Identity(4)
for i in range(3):
    M.col[i][:3] = Tb * Ub[i] + Nb * Vb[i] + UP * UP[i]                 # (base orthonormée : composantes sur U, V, haut)
M.col[3][:3] = Pg - Tb * uc - Nb * vc - UP * (h0 + 0.03)
gate.data.transform(M); gate.name = 'mur19_portail'
# (152 000 triangles à sommets non partagés dans le modèle Hi3D -> sommets soudés puis réduit à ~30 %, UV gardées)
bm = bmesh.new(); bm.from_mesh(gate.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005); bm.to_mesh(gate.data); bm.free()
bpy.context.view_layer.objects.active = gate; md = gate.modifiers.new('d', 'DECIMATE'); md.ratio = 0.3
bpy.ops.object.modifier_apply(modifier='d'); print('portail : %d faces' % len(gate.data.polygons))
print('portail %.2f m de large' % GW)

meshes = {k: bmesh.new() for k in MATS}
def box(k, o, a, b, c, tex=4.0):
    bm = meshes[k]; uv = bm.loops.layers.uv.verify()
    pts = [o + a * i + b * j + c * kk for kk in (0, 1) for j in (0, 1) for i in (0, 1)]; v = [bm.verts.new(p) for p in pts]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        fc = bm.faces.new([v[i] for i in f]); fc.normal_update()
        nn = fc.normal; ax = max(range(3), key=lambda i: abs(nn[i]))
        for l in fc.loops:
            co = l.vert.co; q = [co[i] for i in range(3) if i != ax]; l[uv].uv = (q[0] / tex, q[1] / tex)
def quad(k, a, b, c, d):
    bm = meshes[k]; uv = bm.loops.layers.uv.verify(); fc = bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])
    for l, w in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = w
def plein(a, b):
    """mur plein blanc 2,4 m + couvertine, piliers ~4 m (solid_wall du lycée)"""
    tt = (b - a).normalized(); nn = Vector((-tt.y, tt.x, 0)); L = (b - a).length
    box('wall', a - nn * 0.15 - UP * 0.2, b - a, nn * 0.3, UP * 2.6); box('wall', a - nn * 0.2 + UP * 2.4, b - a, nn * 0.4, UP * 0.1)
    k = max(1, round(L / 4.0))
    for i in range(k + 1):
        c = a + (b - a) * (i / k); box('wall', c - tt * 0.25 - nn * 0.25 - UP * 0.2, tt * 0.5, nn * 0.5, UP * 2.75)
def grilles(a, b):
    """muret 0,9 m + panneaux de grille bleue entre piliers à chapeau bleu (wall_run(..., True) du lycée)"""
    tt = (b - a).normalized(); nn = Vector((-tt.y, tt.x, 0)); L = (b - a).length
    box('wall', a - nn * 0.15 - UP * 0.2, b - a, nn * 0.3, UP * 0.9); k = max(1, round(L / 2.5)); st = (b - a) / k
    for i in range(k + 1):
        p = a + st * i; box('wall', p - tt * 0.25 - nn * 0.25 - UP * 0.2, tt * 0.5, nn * 0.5, UP * 2.6)
        box('blue', p - tt * 0.1 - nn * 0.1 + UP * 2.4, tt * 0.2, nn * 0.2, UP * 0.25, tex=1.0)
        if i < k:
            q = p + UP * 0.7; quad('railing', q + tt * 0.25, q + st - tt * 0.25, q + st - tt * 0.25 + UP * 1.5, q + tt * 0.25 + UP * 1.5)
C = [B(p, Y0) for p in P['chemin']]                                     # retour nord-ouest, côté boulevard, retour sud-ouest
plein(C[0], C[1]); plein(C[2], C[3])
a, b = C[1], C[2]; e = (b - a).normalized(); L = (b - a).length; m = (Pg - a).dot(e); g0, g1 = m - GW / 2 - 0.3, m + GW / 2 + 0.3
RG = 14.0
plein(a, a + e * max(0.5, g0 - RG)); grilles(a + e * max(0.5, g0 - RG), a + e * g0)
grilles(a + e * g1, a + e * min(L - 0.5, g1 + RG)); plein(a + e * min(L - 0.5, g1 + RG), b)
for s_ in (g0, g1):                                                     # piliers du portail (plus forts, chapeau bleu)
    c = a + e * s_; nn = Vector((-e.y, e.x, 0))
    box('wall', c - e * 0.35 - nn * 0.35 - UP * 0.2, e * 0.7, nn * 0.7, UP * 3.3); box('blue', c - e * 0.4 - nn * 0.4 + UP * 3.1, e * 0.8, nn * 0.8, UP * 0.25, tex=1.0)
for k, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('mur19_' + k); bm.normal_update(); bm.to_mesh(me); me.materials.append(MATS[k])
    bpy.context.collection.objects.link(bpy.data.objects.new('mur19_' + k, me))
for im in bpy.data.images:                                              # (atlas 8192 du modèle Hi3D : 2048 suffit pour un portail)
    if im.size[0] > 2048: im.scale(2048, 2048 * im.size[1] // im.size[0]); print('texture', im.name, 'réduite à 2048')
for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=R + 'assets/bourgogne2/mur_19.glb', export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=90)
print('MUR19 écrit, portail à %.1f m du bout sud, %d m de mur côté boulevard' % (m, L))
