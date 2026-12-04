"""Touche Claude — Calypso V3 : part du GLB V23 (Codex) et retravaille la géométrie.

blender -b -t 4 --python tools/touche_claude/calypso_v3/build.py
Sortie : assets/models_touche_claude/calypso_v3/calypso_v3_claude.glb
Repère Blender après import : X le long de la façade avant (0..28), façade avant en y=0
(rue vers -Y), façade latérale du club en x=28 (rue vers +X), Z vers le haut.
"""
import sys, math
from pathlib import Path
from collections import defaultdict
import bpy, bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'assets/all_new_models_v23/calypso_v3/calypso_affine_3d_v3.glb'
OUT = ROOT / 'assets/models_touche_claude/calypso_v3'
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / 'tools'))
from building_3d_common import Building  # helpers only (box/text/railing...), rien n'est écrit par lui

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
obj = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
b = Building.__new__(Building); b.key = 'calypso_v3_claude'; b.out = OUT
b.groups = defaultdict(list); b.checks = []

def lin(rgb):
    return tuple((v/255/12.92 if v/255 <= .04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def find_mat(prefix):
    return next(m for m in bpy.data.materials if m.name.startswith(prefix))

steel = find_mat('Menuiserie anthracite')
white = find_mat('Enduit photo ivoire')
blue = find_mat('Bandeau bleu fidèle')
noir = b.mat('Couvertine noire Calypso', lin((22, 23, 25)), .55, .1)
membrane = b.mat('Etancheite sombre toiture', lin((58, 58, 60)), .9)
gris_cta = b.mat('Caisson CTA gris', lin((96, 98, 100)), .5, .3)
blanc_pur = b.mat('Lettres blanches totem', lin((240, 240, 236)), .5)
bleu_vif = b.mat('Bardage bleu voisin', lin((20, 92, 170)), .55, .05)

# ---------------------------------------------------------------- 1. toiture
# Référence : toit plat invisible, arête noire épaisse. Le gris clair du V23
# attirait l'oeil : membrane sombre + couvertine noire en débord sur 4 côtés.
roof = obj['Toiture_club']
for slot in roof.material_slots:
    if slot.material and slot.material.name.startswith('Etancheite grise'):
        slot.material = membrane
X0, X1, Y0, Y1, ZC = -0.30, 28.35, -0.35, 18.05, 7.98
for name, loc, dims in [
        ('Couvertine avant', ((X0+X1)/2, Y0+.2, ZC+.13), (X1-X0, .40, .30)),
        ('Couvertine latérale', (X1-.2, (Y0+Y1)/2, ZC+.13), (.40, Y1-Y0, .30)),
        ('Couvertine gauche', (X0+.2, (Y0+Y1)/2, ZC+.13), (.40, Y1-Y0, .30)),
        ('Couvertine arrière', ((X0+22)/2, Y1-.2, ZC+.13), (22-X0, .40, .30))]:
    b.box(name, loc, dims, noir, 'Couvertines_club')
# goutte d'eau : larmier fin sous la couvertine, côté rues
b.box('Larmier avant', ((X0+X1)/2, Y0+.03, ZC-.06), (X1-X0, .06, .14), noir, 'Couvertines_club')
b.box('Larmier latéral', (X1-.03, (Y0+Y1)/2, ZC-.06), (.06, Y1-Y0, .14), noir, 'Couvertines_club')
# toiture sans équipements saillants (la référence n'en montre aucun au-dessus
# de la couvertine) : seulement une trappe basse, cachée depuis la rue.
b.box('Trappe de toit', (14, 9, 8.09), (1.2, 1.2, .2), gris_cta, 'Equipements_toiture', .02)

# ---------------------------------------------------- 2. marquise en pente
# Référence : grande marquise en tôle nervurée qui descend de la façade vers le
# bandeau bleu, avec un angle en croupe conique (pas un plateau horizontal).
RISE, DEPTH, CX, CY = 0.95, 4.0, 28.0, 0.0
def dist_wall(x, y):
    if x <= CX and y <= CY: return CY - y
    if x >= CX and y >= CY: return x - CX
    if x > CX and y < CY: return math.hypot(x-CX, y-CY)
    return 0.0
def lift(x, y):
    return RISE * (1 - min(1.0, dist_wall(x, y)/DEPTH))
for name in ('Marquises', 'Nervures_marquises', 'Bandeaux_bleus', 'Lanterneaux', 'Poteaux_marquises'):
    me = obj[name].data
    for v in me.vertices:
        w = obj[name].matrix_world @ v.co
        v.co.z += lift(w.x, w.y)  # objets sans rotation/échelle (vérifié à l'inspection)
    me.update()
# deux arêtiers de la croupe (couvre-joints couleur tôle), comme sur la référence
tole = find_mat('Tôle gris beige')
for a in (-math.pi*3/8, -math.pi/8):
    p0 = Vector((CX, CY, 3.42+RISE+.03)); p1 = Vector((CX+4.0*math.cos(a), CY+4.0*math.sin(a), 3.42+.03))
    b.rod('Couvre-joint arêtier', p0, p1, .05, tole, 'Couvre_joints_marquise', 8)
b.box('Solin marquise avant', (15.0, -.06, 3.42+RISE+.05), (26.0, .12, .16), steel, 'Couvre_joints_marquise')
b.box('Solin marquise latérale', (28.06, 9.0, 3.42+RISE+.05), (.12, 18.0, .16), steel, 'Couvre_joints_marquise')

# ------------------------------------------------------- 3. totem CALYPSO
for o in [o for o in bpy.context.scene.objects if o.name.startswith('Totem_Calypso')]:
    bpy.data.objects.remove(o, do_unlink=True)
ang = math.pi/4
n = Vector((math.sin(ang), -math.cos(ang), 0))       # normale de la face visible
c = Vector((28.35, -0.35, 0))
Z0, Z1 = 3.70, 8.75
b.box('Totem noir', (c.x, c.y, (Z0+Z1)/2), (1.45, .50, Z1-Z0), noir, 'Totem_Calypso', .02, ang)
t = Vector((math.cos(ang), math.sin(ang), 0))
for s in (-1, 1):
    p = c + n*.255 + t*(s*.64)
    b.box('Filet blanc totem', (p.x, p.y, (Z0+Z1)/2), (.04, .02, Z1-Z0-.3), blanc_pur, 'Totem_Calypso', 0, ang)
for i, ch in enumerate('CALYPSO'):
    p = c + n*.262
    b.text('Lettre totem', ch, (p.x, p.y, 8.20 - i*.64), .74, blanc_pur, 'Totem_Calypso', angle=ang)
for o in b.groups['Totem_Calypso']:
    if o.type == 'MESH' and o.name.startswith('Lettre'):
        o.data.materials.clear(); o.data.materials.append(blanc_pur)
b.box('Chapeau totem', (c.x, c.y, Z1+.04), (1.55, .60, .08), steel, 'Totem_Calypso', 0, ang)

# ------------------------------------------- 4. commerces voisins articulés
# Bandeaux saillants et couvertine du R+2 blanc, balcon filant, cadre bleu du
# dernier immeuble (bleu vif de la référence), volume haut blanc décroché.
XF = 31.90  # façade rue des commerces
for z, h, dep in [(3.05, .22, .35), (6.50, .16, .25), (10.0, .30, .45)]:
    b.box('Bandeau saillant', (XF+dep/2-.05, 26.7, z+h/2), (dep, 17.4, h), white, 'Bandeaux_commerces', .02)
b.box('Couvertine pignon', (26.95, 18.0-.12, 10.15), (9.9, .45, .30), white, 'Bandeaux_commerces', .02)
b.box('Couvertine acrotère haut', (24.2, 18.12, 12.75), (4.6, .40, .18), white, 'Bandeaux_commerces', .02)
# Balcon filant prolongé au R+1
b.box('Dalle balcon filant', (32.30, 28.2, 6.05), (1.0, 5.0, .14), white, 'Balcon_filant')
b.railing((32.78, 25.75), (32.78, 30.6), 6.15, steel, height=.95, horizontal=4, group='Balcon_filant')
b.box('Nez de dalle balcon', (32.80, 24.4, 5.97), (.06, 12.6, .22), white, 'Balcon_filant')
# Immeuble bleu (dernière travée) : cadre saillant bleu + joues
YB0, YB1 = 30.85, 35.40
b.box('Cadre bleu haut', (XF+.22, (YB0+YB1)/2, 9.55), (.48, YB1-YB0, .50), bleu_vif, 'Immeuble_bleu', .02)
b.box('Cadre bleu bas', (XF+.22, (YB0+YB1)/2, 3.45), (.48, YB1-YB0, .30), bleu_vif, 'Immeuble_bleu', .02)
for y in (YB0+.18, YB1-.18):
    b.box('Joue bleue', (XF+.22, y, 6.45), (.48, .36, 6.3), bleu_vif, 'Immeuble_bleu', .02)
b.box('Fin bleu central', (XF+.18, (YB0+YB1)/2, 6.45), (.36, .14, 5.7), bleu_vif, 'Immeuble_bleu')
b.box('Store bleu R+1', (XF+.55, 32.6, 6.30), (.06, 2.4, .5), blue, 'Immeuble_bleu')

# ------------------------------------------------------------------- export
for o in list(bpy.context.scene.objects):
    if o.type == 'FONT':
        bpy.data.objects.remove(o, do_unlink=True)
for group, obs in b.groups.items():
    obs = [o for o in obs if o.name in bpy.context.scene.objects]
    for ob in obs:
        bpy.context.view_layer.objects.active = ob
        for mod in list(ob.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join(); obs[0].name = group
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in meshes:  # normales cohérentes après les nouvelles boîtes/lettres
    if o.name in b.groups:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
tris = sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons)
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = [round(min(p[i] for p in pts), 2) for i in range(3)]; hi = [round(max(p[i] for p in pts), 2) for i in range(3)]
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(OUT/'calypso_v3_claude.glb'), export_format='GLB',
                          use_selection=True, export_apply=True, export_yup=True)
print('EXPORTED', tris, 'triangles bounds', lo, hi, flush=True)
