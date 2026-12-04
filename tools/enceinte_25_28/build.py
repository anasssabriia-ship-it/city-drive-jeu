"""Enceinte #25..#28 (2026-11-25, annotations de l'utilisateur sur la carte : #25 le complexe (salle de sport), #26 le terrain
de foot entouré d'un grillage, #27 la station Shell, #28 le château d'eau ; « entre la station et le terrain un mur grand
ancien »). Construit en COORDONNÉES DU MONDE (Blender x = X carte, y = -Y carte) ce qui n'est pas un modèle déjà fait :
  - #26 : gazon synthétique sur tout le rectangle, terrain de 18 x 50 m tracé au centre (lignes, rond central, surfaces),
    deux buts ; grillage vert 4,5 m (barreaux 20 mm / 11 cm, poteaux tous les 2,5 m, 3 lisses) sur le pourtour, à 0,6 m du mur ;
  - mur ancien de 5 m (épaisseur 0,5 m) sur la limite #26 / #27, enduit usé, plaques tombées, soubassement en pierre ;
  - #27 : asphalte + places de parking marquées au nord et au sud de la piste de la station (la station elle-même est un
    repère : assets/station_shell/station_shell.glb).
2026-11-26 (annotations du 26, #3) : gazon = la texture des autres terrains du jeu (tools/build_pitches.py, photo
assets/textures/pitch/grass_photo.png à 5 px/m + bandes de tonte -> gazon_terrain.jpg, tools/bourgogne_retouches/textures.py),
sur tout #26 y compris #3 (ancien bout de la station) ; le mur entre terrain et station devient le mur végétalisé du GO SLOW
(tools/mur_vegetalise/build.py) : enduit à la chaux blanc cassé écaillé, chaperon fin, piliers en pierre beige tous les
~12 m, bougainvillée / lantana / feuillage (feuilles de l'Ixora) au-dessus ; 6 m de haut (au lieu de 5), même tracé.
Sauvegardes : build.py.avant_20261126, assets/enceinte_25_28/enceinte.glb.avant_20261126.
Positions : comparaisons/annotations_carte_20261125.json (lu dans la carte, tools/carte/lire_annotations_brave.py).
    blender -b --python tools/enceinte_25_28/build.py   -> assets/enceinte_25_28/enceinte.glb"""
import bpy, bmesh, json, math, random
import numpy as np
from mathutils import Vector
R = 'C:/dev/game/'; T = R + 'assets/enceinte_25_28/'
A = {a['num']: a for a in json.load(open(R + 'comparaisons/annotations_carte_20261125.json', encoding='utf8'))}
def rect(k):
    (x0, y0), (x1, y1) = A[k]['points']; return min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
bpy.ops.wm.read_factory_settings(use_empty=True)
lin = lambda c: tuple((v / 255) ** 2.2 for v in c)
def mat(nom, c=None, img=None, rough=0.8, metal=0.0):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if img:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img if ':' in img else T + img); t.image.pack(); m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = (*lin(c), 1)
    return m
M_GAZON = mat('gazon_terrain', img='gazon_terrain.jpg', rough=0.92); M_LIGNE = mat('ligne_blanche', (240, 240, 235), rough=0.7)
M_GRILLE = mat('grillage_vert', (30, 85, 45), rough=0.5, metal=0.3); M_MUR = mat('mv_enduit_chaux_ecaille', img=R + 'assets/mur_vegetalise/tex/enduit_ecaille.jpg', rough=0.93)
M_CHAP = mat('mv_chaperon', (236, 230, 220), rough=0.88); M_PIERRE = mat('mv_pierre_beige_blocs', img=R + 'assets/hotel_cloture/tex/pierre_ocre_blocs.jpg', rough=0.85)
M_ASPH = mat('asphalte_parking', (55, 55, 57), rough=0.95); M_BUT = mat('but_blanc', (245, 245, 245), rough=0.4)
M_BETON = mat('bordure_beton', (175, 172, 165), rough=0.9)
B = lambda x, y: (x, -y)                                                  # carte -> Blender
class Lot:
    def __init__(s, nom, m): s.bm = bmesh.new(); s.nom = nom; s.m = m; s.uvl = s.bm.loops.layers.uv.new()
    def boite(s, p0, p1, z0, z1, ep, uv=1.0):
        """prisme le long du segment p0 -> p1 (carte), épaisseur ep, de z0 à z1 ; UV en mètres / uv."""
        a, b = Vector((*B(*p0), 0)), Vector((*B(*p1), 0)); d = (b - a); L = d.length; d /= max(L, 1e-9); n = Vector((-d.y, d.x, 0)) * ep / 2
        V = [s.bm.verts.new(p) for p in (a - n + Vector((0, 0, z0)), b - n + Vector((0, 0, z0)), b + n + Vector((0, 0, z0)), a + n + Vector((0, 0, z0)),
                                          a - n + Vector((0, 0, z1)), b - n + Vector((0, 0, z1)), b + n + Vector((0, 0, z1)), a + n + Vector((0, 0, z1)))]
        for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
            fa = s.bm.faces.new([V[i] for i in f])
            for l in fa.loops:
                c = l.vert.co; t = (c - a).dot(d); l[s.uvl].uv = (t / uv, c.z / uv) if abs(fa.normal.z) < 0.5 else (c.x / uv, c.y / uv)
    def plaque(s, x0, x1, y0, y1, z, uv=4.0, entier=False):
        V = [s.bm.verts.new((*B(x, y), z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        fa = s.bm.faces.new(V)
        if fa.normal.z < 0: fa.normal_flip()
        for l in fa.loops:
            if entier: l[s.uvl].uv = ((l.vert.co.x - x0) / (x1 - x0), (-l.vert.co.y - y0) / (y1 - y0))   # (une image pour tout le rectangle)
            else: l[s.uvl].uv = (l.vert.co.x / uv, l.vert.co.y / uv)
    def quad(s, P, UV):
        fa = s.bm.faces.new([s.bm.verts.new(p) for p in P])
        for l, uv in zip(fa.loops, UV): l[s.uvl].uv = uv
    def fin(s):
        me = bpy.data.meshes.new(s.nom); s.bm.normal_update(); s.bm.to_mesh(me); s.bm.free(); me.materials.append(s.m)
        o = bpy.data.objects.new(s.nom, me); bpy.context.collection.objects.link(o); return o
Z0 = 0.0
# --- #26 terrain ---
x0, x1, y0, y1 = rect(26); g = Lot('terrain_gazon', M_GAZON); g.plaque(x0, x1, y0, y1, Z0 + 0.03, entier=True); g.fin()
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; LX, LY = 9.0, 25.0; e = 0.06; li = Lot('terrain_lignes', M_LIGNE); zl = Z0 + 0.035
for (a, b) in (((cx - LX, cy - LY), (cx + LX, cy - LY)), ((cx + LX, cy - LY), (cx + LX, cy + LY)), ((cx + LX, cy + LY), (cx - LX, cy + LY)),
               ((cx - LX, cy + LY), (cx - LX, cy - LY)), ((cx - LX, cy), (cx + LX, cy))):
    li.boite(a, b, zl, zl + 0.004, e)
for k in range(32):                                                       # rond central r = 3 m
    a1, a2 = 2 * math.pi * k / 32, 2 * math.pi * (k + 1) / 32
    li.boite((cx + 3 * math.cos(a1), cy + 3 * math.sin(a1)), (cx + 3 * math.cos(a2), cy + 3 * math.sin(a2)), zl, zl + 0.004, e)
for sgn in (-1, 1):                                                       # surfaces de réparation 10 x 6 m
    yb = cy + sgn * LY; yi = yb - sgn * 6
    for (a, b) in (((cx - 5, yb), (cx - 5, yi)), ((cx - 5, yi), (cx + 5, yi)), ((cx + 5, yi), (cx + 5, yb))): li.boite(a, b, zl, zl + 0.004, e)
li.fin()
bu = Lot('buts', M_BUT)
for sgn in (-1, 1):
    yb = cy + sgn * LY
    for xx in (cx - 1.5, cx + 1.5): bu.boite((xx, yb), (xx, yb + sgn * 0.08), Z0, Z0 + 2.0, 0.08)
    bu.boite((cx - 1.5, yb + sgn * 0.04), (cx + 1.5, yb + sgn * 0.04), Z0 + 1.96, Z0 + 2.04, 0.08)
bu.fin()
# grillage vert 4,5 m (le côté du mur est à 0,6 m du mur)
xm = rect(27)[0]; gr = Lot('grillage_terrain', M_GRILLE); H = 4.5
pts = [(x0 + 0.3, y0 + 0.3), (xm - 0.6, y0 + 0.3), (xm - 0.6, y1 - 0.3), (x0 + 0.3, y1 - 0.3), (x0 + 0.3, y0 + 0.3)]
for p, q in zip(pts, pts[1:]):
    p, q = Vector(p), Vector(q); L = (q - p).length; d = (q - p) / L
    for t in [i * 0.11 for i in range(int(L / 0.11) + 1)]:
        c = p + d * t; gr.boite((c.x - d.x * 0.01, c.y - d.y * 0.01), (c.x + d.x * 0.01, c.y + d.y * 0.01), Z0 + 0.3, Z0 + H, 0.02)
    for t in [i * 2.5 for i in range(int(L / 2.5) + 1)] + [L]:
        c = p + d * t; gr.boite((c.x - d.x * 0.03, c.y - d.y * 0.03), (c.x + d.x * 0.03, c.y + d.y * 0.03), Z0, Z0 + H + 0.1, 0.06)
    for z in (0.35, 2.4, H - 0.05): gr.boite(tuple(p), tuple(q), Z0 + z - 0.03, Z0 + z + 0.03, 0.04)
gr.fin()
mu = Lot('bordure_grillage', M_BETON)
for p, q in zip(pts, pts[1:]): mu.boite(p, q, Z0, Z0 + 0.3, 0.2)
mu.fin()
# --- mur végétalisé (comme au GO SLOW, tools/mur_vegetalise/build.py) sur la limite #26 / #27, 6 m ---
_, _, ya0, ya1 = rect(27); YA, YB = min(y0, ya0), max(y1, ya1); HM, EM = 6.0, 0.30
mm, ch, pi = Lot('mur_vegetalise_enduit', M_MUR), Lot('mur_vegetalise_chaperon', M_CHAP), Lot('mur_vegetalise_pierre', M_PIERRE)
def enduit(ya, yb, z0, z1, v0, v1):
    """pan d'enduit (texture 4 x 3 m, écaillée en bas, coulures en haut) : v de v0 à v1 entre z0 et z1, deux faces."""
    for sx in (-1, 1):
        xx = xm + sx * EM / 2; P = [Vector((xx, -ya, z0)), Vector((xx, -yb, z0)), Vector((xx, -yb, z1)), Vector((xx, -ya, z1))]
        UV = [(ya / 4, v0), (yb / 4, v0), (yb / 4, v1), (ya / 4, v1)]
        if sx > 0: P, UV = P[::-1], UV[::-1]
        mm.quad(P, UV)
nb = max(1, round((YB - YA) / 12.4)); bornes = [YA + (YB - YA) * k / nb for k in range(nb + 1)]
for k, (ya, yb) in enumerate(zip(bornes, bornes[1:])):
    a_, b_ = ya + (0.3 if k else 0.0), yb - (0.3 if k < nb - 1 else 0.0)
    enduit(a_, b_, Z0 - 0.15, Z0 + 1.65, -0.05, 0.55); enduit(a_, b_, Z0 + 1.65, Z0 + HM, 0.55, 1.0)
    ch.boite((xm, a_ - 0.02), (xm, b_ + 0.02), Z0 + HM, Z0 + HM + 0.05, EM + 0.06, uv=3.0)
for yy in bornes[1:-1]:                                                    # piliers en blocs de pierre beige
    pi.boite((xm, yy - 0.3), (xm, yy + 0.3), Z0 - 0.15, Z0 + HM + 0.15, 0.6, uv=1.2)
    pi.boite((xm, yy - 0.34), (xm, yy + 0.34), Z0 + HM + 0.15, Z0 + HM + 0.23, 0.68, uv=1.2)
for yy, sg in ((YA, 1), (YB, -1)):                                         # bouts du mur
    P = [Vector((xm - EM / 2, -yy, Z0)), Vector((xm + EM / 2, -yy, Z0)), Vector((xm + EM / 2, -yy, Z0 + HM)), Vector((xm - EM / 2, -yy, Z0 + HM))]
    mm.quad(P[::-1] if sg > 0 else P, [(0, 0), (.08, 0), (.08, 1), (0, 1)])
mm.fin(); ch.fin(); pi.fin()
# la végétation au-dessus (feuilles de l'Ixora, lod1, teintées comme tools/mur_vegetalise/build.py)
avant = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=R + 'assets/plants/ixora.glb'); new = [o for o in bpy.data.objects if o not in avant]; noms = [o.name for o in new]
for o in new:
    if o.type == 'MESH': mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
parts = [o for o in new if o.type == 'MESH' and o.name.startswith('lod1_') and 'leaf' in o.name]
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); vert = bpy.context.object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); vert.name = 'ixora_vert'
for nm in noms:
    o = bpy.data.objects.get(nm)
    if o is not None and o.name != vert.name: bpy.data.objects.remove(o)
def teinte(nom, couleur, part):
    g_ = vert.copy(); g_.data = vert.data.copy(); bpy.context.collection.objects.link(g_); g_.name = nom
    for i, m_ in enumerate(g_.data.materials):
        if m_ and 'leaf' in m_.name.lower() and m_.name.lower().endswith('01d'):
            c = m_.copy(); c.name = m_.name + '_' + nom
            for nd in c.node_tree.nodes:
                if nd.type == 'TEX_IMAGE' and nd.image:
                    im = nd.image.copy(); im.name = nd.image.name + '_' + nom
                    Wd, Hd = im.size; px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
                    lum = px[:, :3] @ np.array([.3, .59, .11], np.float32); kk = np.clip(.5 + 1.3 * lum, 0, 1.15)[:, None]
                    rg = np.random.default_rng(len(nom)); t_ = rg.random((max(2, Hd // 20), max(2, Wd // 20))).astype(np.float32)
                    t_ = np.kron(t_, np.ones((20, 20), np.float32)); t_ = np.pad(t_, ((0, max(0, Hd - t_.shape[0])), (0, max(0, Wd - t_.shape[1]))), mode='edge')[:Hd, :Wd].ravel()
                    mel = np.clip((t_ - (1 - part)) * 5, 0, 1)[:, None]
                    px[:, :3] = px[:, :3] * (1 - mel) + np.clip(np.array(couleur, np.float32) * kk, 0, 1) * mel
                    im.pixels = px.ravel().tolist(); im.pack(); nd.image = im
            g_.data.materials[i] = c
    return g_
GAB = {'vert': vert, 'bouga': teinte('bougainvillee', (.92, .12, .46), .7), 'lantana': teinte('lantana', (.98, .72, .12), .6)}
rnd = random.Random(26); nplantes = 0
def pose(g_, x, y, z, s_, sz=None):
    global nplantes
    o = g_.copy(); bpy.context.collection.objects.link(o); o.location = (x, -y, z); o.rotation_mode = 'XYZ'; o.rotation_euler = (0, 0, rnd.uniform(0, 6.283))
    o.scale = (s_, s_, s_ * (sz or rnd.uniform(.8, .95))); o.name = 'mur_vegetalise_plante'; nplantes += 1
yy = YA + 0.8
while yy < YB - 0.6:
    if rnd.random() < .7:
        ch_ = rnd.choices(['vert', 'bouga', 'lantana'], [.55, .33, .12])[0]
        pose(GAB[ch_], xm + rnd.uniform(-.15, .15), yy, Z0 + HM - .35 + rnd.uniform(0, .2), rnd.uniform(2.0, 2.7))
        if rnd.random() < .3:                                              # retombées d'un côté ou de l'autre
            pose(GAB[ch_], xm + rnd.choice((-1, 1)) * .3, yy + rnd.uniform(-.4, .4), Z0 + HM - 1.1 + rnd.uniform(0, .3), rnd.uniform(1.2, 1.6), sz=1.3)
    yy += rnd.uniform(1.1, 1.7)
for g_ in GAB.values(): bpy.data.objects.remove(g_)
print(nplantes, 'plantes sur le mur')
# --- #27 parking de la station : asphalte hors de la piste + places ---
sx0, sx1, sy0, sy1 = rect(27); pa = Lot('parking_station', M_ASPH); pa.plaque(sx0 + 0.3, sx1, sy0, sy1, Z0 + 0.02, uv=4.0); pa.fin()
pl = Lot('places_parking', M_LIGNE); scy = (sy0 + sy1) / 2
for (ya, yb_) in ((sy0 + 1.0, scy - 15.0), (scy + 15.0, sy1 - 1.0)):
    yy = ya
    while yy + 2.5 <= yb_:
        pl.boite((sx0 + 1.0, yy), (sx0 + 6.0, yy), Z0 + 0.025, Z0 + 0.03, 0.1); yy += 2.5
    pl.boite((sx0 + 1.0, ya), (sx0 + 1.0, yy - 2.5), Z0 + 0.025, Z0 + 0.03, 0.1)
pl.fin()
print('triangles :', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH'))
bpy.ops.export_scene.gltf(filepath=T + 'enceinte.glb', export_format='GLB', use_selection=False)
print('ENCEINTE OK')
