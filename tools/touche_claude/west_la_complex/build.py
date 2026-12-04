"""Touche Claude : West L.A / Auto Nejma.
Part du GLB V23 (Codex) et remplace/ajoute des volumes pour coller à la planche :
 - restaurant : 3e niveau en briques en retrait (tour gauche plus haute), auvent noir
   de toit-terrasse, pavillon vitré, garde-corps verre, parapets briques, enseigne WEST
   sur la marquise, néon chaud sous le bandeau, enseignes/ampoules plus lumineuses ;
 - showroom : grand auvent ovale débordant (chapeau) sur un étage vitré en retrait,
   étoile Mercedes surélevée sur mât, bloc d'angle bleu nuit à droite avec lettres
   Auto Nejma, lames argentées claires au lieu de bronze, pergola bois supprimée.
blender -b -t 4 --python build.py
"""
import bpy, bmesh, math, json, sys
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'assets/all_new_models_v23/west_la_complex/west_la_complex_3d_v2.glb'
OUT = ROOT / 'assets/models_touche_claude/west_la_complex'
OUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
sc = bpy.context.scene
OB = {o.name: o for o in sc.objects if o.type == 'MESH'}

def bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return (Vector([min(p[i] for p in pts) for i in range(3)]),
            Vector([max(p[i] for p in pts) for i in range(3)]))

# Offsets of the separate parts, measured exactly as tools/all_new_models_v23/variants.py did.
PART_OFFSET = {}
for pre in ('R_', 'S_'):
    lo, hi = bounds([o for n, o in OB.items() if n.startswith(pre)])
    PART_OFFSET[pre] = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))

M = bpy.data.materials
def m(name): return M[name]
def bsdf(mt): return next(n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

# ---------------------------------------------------------------- materials
for name, strength in (('Lettres WEST orange', 4.0), ('Ampoules chaudes', 4.5)):
    bsdf(m(name)).inputs['Emission Strength'].default_value = strength
lam = bsdf(m('Lames bronze clair'))          # louvres: bronze -> clear silver aluminium
lam.inputs['Base Color'].default_value = (.66, .68, .70, 1); lam.inputs['Metallic'].default_value = .75
lam.inputs['Roughness'].default_value = .28
navy = bsdf(m('Facade Auto Nejma bleu nuit'))
navy.inputs['Base Color'].default_value = (.018, .035, .07, 1); navy.inputs['Roughness'].default_value = .35
smoke = bpy.data.materials.new('Verre fume pavillon'); smoke.use_nodes = True
b = bsdf(smoke); b.inputs['Base Color'].default_value = (.05, .075, .095, 1)
b.inputs['Metallic'].default_value = .55; b.inputs['Roughness'].default_value = .1
white_under = bpy.data.materials.new('Sous-face auvent blanc'); white_under.use_nodes = True
b = bsdf(white_under); b.inputs['Base Color'].default_value = (.82, .82, .80, 1); b.inputs['Roughness'].default_value = .6
# Brick texture is a little dull/dark compared to the reference: warm it up.
for img in bpy.data.images:
    if 'brique' in img.name.lower():
        import numpy as np
        px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
        px[:, 0] = np.clip(px[:, 0] * 1.30 + .02, 0, 1)
        px[:, 1] = np.clip(px[:, 1] * 1.12, 0, 1)
        px[:, 2] = np.clip(px[:, 2] * 1.02, 0, 1)
        img.pixels[:] = px.ravel(); img.update(); img.pack()
        print('BRIQUE eclaircie', img.name)

# Texel density of the existing brick walls, so new brick uses the same scale.
def texel_scale(obj, matname):
    me = obj.data; uvl = me.uv_layers.active.data; idx = [i for i, s in enumerate(me.materials) if s and s.name == matname]
    num = den = 0
    for p in me.polygons:
        if p.material_index not in idx: continue
        for k in range(p.loop_total):
            a = p.loop_start + k; c = p.loop_start + (k + 1) % p.loop_total
            va = me.vertices[me.loops[a].vertex_index].co; vc = me.vertices[me.loops[c].vertex_index].co
            den += (va - vc).length; num += (uvl[a].uv - uvl[c].uv).length
    return num / den if den else .3
BRICK_UV = texel_scale(OB['R_Murs'], 'Brique rouge brun'); print('BRICK texel', BRICK_UV)

# ---------------------------------------------------------------- primitives
NEW = {}
def _obj(group, bm, mat, uvmode='world', uvs=BRICK_UV):
    me = bpy.data.meshes.new(group)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            co = l.vert.co
            if uvmode == 'world':
                if abs(n.z) >= max(abs(n.x), abs(n.y)): l[uv].uv = (co.x * uvs, co.y * uvs)
                elif abs(n.x) >= abs(n.y): l[uv].uv = (co.y * uvs, co.z * uvs)
                else: l[uv].uv = (co.x * uvs, co.z * uvs)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(group, me); sc.collection.objects.link(o)
    me.materials.append(mat); NEW.setdefault(group, []).append(o); return o

def box(group, lo, hi, mat, uvs=BRICK_UV):
    bm = bmesh.new(); r = bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector([lo[i] + (v.co[i] + .5) * (hi[i] - lo[i]) for i in range(3)])
    bm.normal_update(); return _obj(group, bm, mat, uvs=uvs)

def quad(group, pts, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; f = bm.faces.new(vs); bm.normal_update()
    lay = bm.loops.layers.uv.verify()
    for l, u in zip(f.loops, uv): l[lay].uv = u
    return _obj(group, bm, mat, uvmode='keep')

def rod(group, a, c, r, mat, n=8):
    a, c = Vector(a), Vector(c); d = c - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=d.length)
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + c) / 2) @ rot, verts=bm.verts)
    bm.normal_update(); return _obj(group, bm, mat)

def prism(group, poly, z0, z1, mat_side, mat_top=None, mat_bot=None, uvs=BRICK_UV):
    """Closed vertical prism from a convex CCW 2D polygon."""
    bm = bmesh.new(); n = len(poly)
    lo = [bm.verts.new((x, y, z0)) for x, y in poly]; hi = [bm.verts.new((x, y, z1)) for x, y in poly]
    for i in range(n):
        j = (i + 1) % n; f = bm.faces.new((lo[i], lo[j], hi[j], hi[i])); f.material_index = 0
    ft = bm.faces.new(hi); ft.material_index = 1 if mat_top else 0
    fb = bm.faces.new(list(reversed(lo))); fb.material_index = 2 if mat_bot else 0
    bm.normal_update(); o = _obj(group, bm, mat_side, uvs=uvs)
    o.data.materials.append(mat_top or mat_side); o.data.materials.append(mat_bot or mat_side)
    return o

def text(group, body, center, size, mat, normal, extrude=.05):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    o = bpy.data.objects.new(group, cu); sc.collection.objects.link(o)
    n = Vector(normal).normalized(); up = Vector((0, 0, 1)); t = up.cross(n)
    R = Matrix((t, up, n)).transposed().to_4x4()
    o.matrix_world = Matrix.Translation(Vector(center) + n * extrude) @ R
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target='MESH'); o = bpy.context.object; o.select_set(False)
    o.data.materials.clear(); o.data.materials.append(mat); NEW.setdefault(group, []).append(o); return o

def delete(name):
    bpy.data.objects.remove(OB.pop(name), do_unlink=True)

brick, cream, black, metal = m('Brique rouge brun'), m('Enduit creme'), m('Structure acier noir'), m('Aluminium argente')
glassrail, bulb, orange, chrome = m('Garde corps vitres'), m('Ampoules chaudes'), m('Lettres WEST orange'), m('Chrome etoile')
upperglass, deck, whitel, navym = m('Vitrages etage'), m('Toiture gravier'), m('Lettres blanches'), m('Facade Auto Nejma bleu nuit')

# ================================================================ RESTAURANT
for n in ('R_Acroteres', 'R_Volumes_toiture', 'R_Equipements_toiture'): delete(n)
# remove the roof shrub that would sit inside the new top storey
veg = OB['R_Vegetation']; bm = bmesh.new(); bm.from_mesh(veg.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 12.5 and v.co.x < 15 and v.co.y > 13], context='VERTS')
bm.to_mesh(veg.data); bm.free()

Z0 = 12.7; YB = 24.3
# Stepped brick top storey: taller left tower + main block, cream copings.
box('R_Etage_briques', (0.02, 13.6, Z0), (5.3, YB, 17.5), brick)
box('R_Etage_briques', (5.3, 15.0, Z0), (14.4, YB, 16.0), brick)
box('R_Etage_briques', (2.0, 18.0, 17.5), (3.4, 19.4, 18.6), brick)          # chimney
box('R_Couvertines', (-0.13, 13.45, 17.5), (5.45, YB + .15, 17.7), cream)
box('R_Couvertines', (5.3, 14.85, 16.0), (14.55, YB + .15, 16.2), cream)
box('R_Couvertines', (1.9, 17.9, 18.6), (3.5, 19.5, 18.75), black)
# brick piers on the main block front (relief)
for x in (5.45, 9.85, 14.25):
    box('R_Etage_briques', (x - .2, 14.75, Z0), (x + .2, 15.0, 16.0), brick)

def window_y(x0, x1, z0, z1, y, out=-1):
    """Window on a wall plane y facing -Y (out=-1) : black frame + photo glass."""
    yf = y + out * .06
    box('R_Huisseries_haut', (x0 - .12, min(y, yf), z0 - .12), (x1 + .12, max(y, yf), z1 + .12), black)
    yg = y + out * .09
    quad('R_Vitrages_haut', [(x0, yg, z0), (x1, yg, z0), (x1, yg, z1), (x0, yg, z1)] if out < 0 else
         [(x1, yg, z0), (x0, yg, z0), (x0, yg, z1), (x1, yg, z1)], upperglass)
    box('R_Huisseries_haut', (x0 - .2, min(y, y + out * .25), z0 - .26), (x1 + .2, max(y, y + out * .25), z0 - .12), cream)  # sill
    box('R_Huisseries_haut', ((x0 + x1) / 2 - .04, min(y, yg) - .01, z0), ((x0 + x1) / 2 + .04, max(y, yg) + .01, z1), black)  # mullion

window_y(1.0, 4.3, 13.4, 16.6, 13.6)
for a, c in ((6.0, 9.2), (10.4, 13.6)): window_y(a, c, 13.4, 15.4, 15.0)
# left face windows of the tower (facing -X)
for y0 in (16.0, 20.0):
    box('R_Huisseries_haut', (-.04, y0 - .12, 13.28), (0.02, y0 + 2.62, 16.72), black)
    quad('R_Vitrages_haut', [(-.07, y0 + 2.5, 13.4), (-.07, y0, 13.4), (-.07, y0, 16.6), (-.07, y0 + 2.5, 16.6)], upperglass)
# black flat canopy over the roof terrace (in front of the main block)
box('R_Auvent_toit', (5.3, 11.0, 15.55), (14.4, 15.0, 15.75), black)
for x in (5.7, 10.0, 14.0): rod('R_Auvent_toit', (x, 11.25, Z0), (x, 11.25, 15.55), .07, black)
for i in range(16):   # festoon of bulbs under the canopy edge
    x = 5.6 + i * .58; box('R_Eclairage_toit', (x - .06, 11.0, 15.38), (x + .06, 11.12, 15.52), bulb)
# glazed pavilion on the right of the roof
P0, P1 = (16.0, 16.4), (21.6, YB - .3)
gz0, gz1 = Z0, 15.2
quad('R_Pavillon', [(P0[0], P0[1], gz0), (P1[0], P0[1], gz0), (P1[0], P0[1], gz1), (P0[0], P0[1], gz1)], upperglass)
quad('R_Pavillon', [(P1[0], P0[1], gz0), (P1[0], P1[1], gz0), (P1[0], P1[1], gz1), (P1[0], P0[1], gz1)], upperglass)
quad('R_Pavillon', [(P0[0], P1[1], gz0), (P0[0], P0[1], gz0), (P0[0], P0[1], gz1), (P0[0], P1[1], gz1)], upperglass)
quad('R_Pavillon', [(P1[0], P1[1], gz0), (P0[0], P1[1], gz0), (P0[0], P1[1], gz1), (P1[0], P1[1], gz1)], upperglass)
box('R_Pavillon', (P0[0] - .4, P0[1] - .6, gz1), (P1[0] + .4, P1[1] + .3, gz1 + .25), metal, uvs=.25)
for x in (P0[0], P1[0]):
    for y in (P0[1], P1[1]): box('R_Pavillon', (x - .08, y - .08, gz0), (x + .08, y + .08, gz1), black)
for x in (17.4, 18.8, 20.2): box('R_Pavillon', (x - .04, P0[1] - .05, gz0), (x + .04, P0[1] + .02, gz1), black)
# roof perimeter: glass railing at the front, brick parapets on sides/back
quad('R_Garde_corps_toit', [(0.3, 8.55, Z0 + .05), (21.7, 8.55, Z0 + .05), (21.7, 8.55, Z0 + 1.0), (0.3, 8.55, Z0 + 1.0)], glassrail)
rod('R_Garde_corps_toit', (0.3, 8.55, Z0 + 1.02), (21.7, 8.55, Z0 + 1.02), .04, black)
for x in (0.3, 4.6, 8.9, 13.2, 17.5, 21.7): rod('R_Garde_corps_toit', (x, 8.55, Z0), (x, 8.55, Z0 + 1.02), .035, black)
box('R_Parapets', (0.02, 8.35, Z0), (0.32, 13.6, Z0 + .9), brick)
box('R_Parapets', (21.68, 8.35, Z0), (21.98, YB, Z0 + .9), brick)
box('R_Parapets', (14.4, YB - .3, Z0), (21.68, YB, Z0 + .9), brick)
box('R_Parapets', (-0.06, 8.3, Z0 + .9), (0.4, 13.6, Z0 + 1.02), cream)
box('R_Parapets', (21.6, 8.3, Z0 + .9), (22.06, YB + .06, Z0 + 1.02), cream)
box('R_Parapets', (14.4, YB - .38, Z0 + .9), (21.6, YB + .06, Z0 + 1.02), cream)
# Second illuminated WEST sign standing on the front marquise (left), as on the sheet.
box('R_Enseigne_marquise', (1.0, 0.95, 5.01), (6.4, 1.2, 6.25), black)
text('R_Enseigne_marquise', 'WEST', (3.7, 0.95, 5.72), .78, orange, (0, -1, 0), .06)
text('R_Enseigne_marquise', 'CAFE & RESTAURANT', (3.7, 0.95, 5.22), .22, orange, (0, -1, 0), .03)
# warm neon strip under the black first-floor fascia + uplights on the brick piers
box('R_Eclairage_neon', (-0.25, 4.45, 7.62), (22.25, 4.55, 7.71), bulb)
for x in (1.1, 6.0, 11.3, 17.0, 21.0): box('R_Eclairage_neon', (x - .12, 7.5, 8.12), (x + .12, 7.6, 8.24), bulb)

# ================================================================ SHOWROOM
for n in ('S_Pergola_toit', 'S_Auvent_rond', 'S_Enseignes'): delete(n)
OB['S_Equipements_toiture'].location.z += 2.2                 # machines go on the new canopy
OB['S_Etoile_toit'].location.z += 2.9                         # star raised high on its mast
rod('S_Etoile_toit_mat', (33.8, 4.5, 10.4), (33.8, 4.5, 13.6), .16, chrome, 12)

CX = 44.5
def stadium(d, nseg=48):
    """Showroom outline (same formula as tools/west_la_v2/build.py) offset by d."""
    L, R, FY, BY, RX, FRY, BRY = 31 - d, 58 + d, 10, 28, 13.5 + d, 10 + d, 8 + d
    pts = [(CX + RX * math.cos(math.pi + i * math.pi / nseg), FY + FRY * math.sin(math.pi + i * math.pi / nseg)) for i in range(nseg + 1)]
    pts += [(R, FY + (BY - FY) * i / 12) for i in range(1, 12)]
    pts += [(CX + RX * math.cos(i * math.pi / nseg), BY + BRY * math.sin(i * math.pi / nseg)) for i in range(nseg + 1)]
    pts += [(L, BY - (BY - FY) * i / 12) for i in range(1, 12)]
    return pts

# recessed smoked-glass rooftop storey
inner = stadium(-3.4); n = len(inner)
for i in range(n):
    A, B = inner[i], inner[(i + 1) % n]
    quad('S_Etage_toit_vitre', [(A[0], A[1], 10.4), (B[0], B[1], 10.4), (B[0], B[1], 12.3), (A[0], A[1], 12.3)], smoke)
    if i % 3 == 0: rod('S_Etage_toit_ossature', (A[0], A[1], 10.4), (A[0], A[1], 12.3), .06, black, 6)
# large overhanging oval canopy ("hat") — silver edge, gravel top, white soffit
prism('S_Grand_auvent', stadium(-1.3), 12.3, 12.62, metal, deck, white_under, uvs=.12)
prism('S_Grand_auvent', stadium(-1.15), 12.22, 12.3, metal, None, white_under, uvs=.12)   # thin drip lip
prism('S_Grand_auvent', stadium(-5.0), 12.62, 12.95, metal, metal, None, uvs=.12)      # domed crown step
# slender columns from terrace to canopy at the front
for t in (.18, .34, .5, .66, .82):
    a = math.pi + t * math.pi; x = CX + (13.5 - 2.2) * math.cos(a); y = 10 + (10 - 2.2) * math.sin(a)
    rod('S_Etage_toit_ossature', (x, y, 10.4), (x, y, 12.22), .09, chrome, 10)

# dark navy corner block on the right (front right curve + right side + rear right)
base = stadium(0)
def navy_seg(A, B, d0=0.0, d1=.32, z0=4.15, z1=10.6):
    nrm = Vector((B[1] - A[1], A[0] - B[0], 0)).normalized()
    a0 = Vector((A[0], A[1], 0)) + nrm * d0; b0 = Vector((B[0], B[1], 0)) + nrm * d0
    a1 = Vector((A[0], A[1], 0)) + nrm * d1; b1 = Vector((B[0], B[1], 0)) + nrm * d1
    quad('S_Bloc_bleu_nuit', [(a1.x, a1.y, z0), (b1.x, b1.y, z0), (b1.x, b1.y, z1), (a1.x, a1.y, z1)], navym)
    quad('S_Bloc_bleu_nuit', [(a0.x, a0.y, z1), (a1.x, a1.y, z1), (b1.x, b1.y, z1), (b0.x, b0.y, z1)], navym)
    quad('S_Bloc_bleu_nuit', [(a0.x, a0.y, z0), (b0.x, b0.y, z0), (b1.x, b1.y, z0), (a1.x, a1.y, z0)], navym)
    return nrm
navy_idx = [i for i in range(len(base)) if base[i][0] >= 52.6 and base[(i + 1) % len(base)][0] >= 52.6]
for i in navy_idx: navy_seg(base[i], base[(i + 1) % len(base)])
for i in (navy_idx[0], ):     # end caps where the block starts (front) and ends (rear)
    A = base[i]; B = base[i + 1]; nrm = Vector((B[1] - A[1], A[0] - B[0], 0)).normalized()
    p0 = Vector((A[0], A[1], 0)); p1 = p0 + nrm * .32
    quad('S_Bloc_bleu_nuit', [(p0.x, p0.y, 4.15), (p1.x, p1.y, 4.15), (p1.x, p1.y, 10.6), (p0.x, p0.y, 10.6)], navym)
last = navy_idx[-1] + 1; A = base[last]; B = base[last - 1]
nrm = Vector((A[1] - B[1], B[0] - A[0], 0)).normalized(); p0 = Vector((A[0], A[1], 0)); p1 = p0 + nrm * .32
quad('S_Bloc_bleu_nuit', [(p1.x, p1.y, 4.15), (p0.x, p0.y, 4.15), (p0.x, p0.y, 10.6), (p1.x, p1.y, 10.6)], navym)
# silver edge trim on top of the navy block and a silver vertical fin where it starts
A = base[navy_idx[0]]; nrm = Vector((base[navy_idx[0] + 1][1] - A[1], A[0] - base[navy_idx[0] + 1][0], 0)).normalized()
p = Vector((A[0], A[1], 0)) + nrm * .2
rod('S_Bloc_bleu_nuit_chrome', (p.x, p.y, 4.15), (p.x, p.y, 10.6), .12, chrome, 10)
# Auto Nejma letters on the navy block (front-right curve and right side)
k = navy_idx[len(navy_idx) // 5]; A, B = base[k], base[k + 1]
nrm = Vector((B[1] - A[1], A[0] - B[0], 0)).normalized(); mid = (Vector((A[0], A[1], 7.6)) + Vector((B[0], B[1], 7.6))) / 2 + nrm * .33
text('S_Enseignes_lettres', 'Auto Nejma', mid, .62, whitel, nrm, .04)
text('S_Enseignes_lettres', 'Auto Nejma', (58.33, 19.0, 7.6), .95, whitel, (1, 0, 0), .04)
# star emblem plate next to the side lettering
bpy.ops.object.select_all(action='DESELECT')

# ---------------------------------------------------------------- join & export
for g, objs in NEW.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = g; o.data.name = g
    OB[g] = o
bpy.ops.object.select_all(action='DESELECT')
# recalc normals outward for closed new meshes
for g in NEW:
    o = OB[g]; bm = bmesh.new(); bm.from_mesh(o.data)
    if not g.startswith(('R_Vitrages_haut', 'R_Pavillon', 'R_Garde_corps_toit', 'S_Etage_toit_vitre', 'S_Bloc_bleu_nuit')):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()

glb = OUT / 'west_la_complex_claude.glb'
for o in sc.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=str(glb), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
print('EXPORT', glb, glb.stat().st_size)
parts = []
for pre, name in (('R_', 'west_la_restaurant_claude.glb'), ('S_', 'auto_nejma_showroom_claude.glb')):
    objs = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith(pre)]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True); o.location += PART_OFFSET[pre]
    bpy.ops.export_scene.gltf(filepath=str(OUT / name), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
    for o in objs: o.location -= PART_OFFSET[pre]
    parts.append(dict(file=name, translation_blender_zup=[round(v, 4) for v in PART_OFFSET[pre]]))
    print('PART', name, list(PART_OFFSET[pre]))
(OUT / 'parts.json').write_text(json.dumps(parts, indent=2) + '\n')
