"""Murs de végétation comme celui du Cabestan + bâtiments bas comme le bâtiment blanc de la Cascade (2026-11-23, tracés de
l'utilisateur, plan.json de plan.py) :
  - murs : modules du Cabestan (tools/build_cabestan_strip.py : masses de lierre en deux couches, palmiers éventails,
    bambous, ravenalas, portails en bronze sombre) le long de la ligne côté mer (2 portails) et autour du terrain aux
    palmiers (1 portail, côté de la grande route) ; posés derrière les trottoirs ;
  - bâtiments : volumes blancs à toit plat et acrotère, bande vitrée sombre, 3,4 à 4,4 m (cachés par le mur).
Sorties assets/el_hank_mur/murs.glb (+ .collision.glb) et batiments.glb, coordonnées du monde (repères à l'identité).
    blender -b --python tools/el_hank_mur/build.py -- assets/el_hank_mur/murs.glb"""
import sys, os, json, math
os.chdir(r'C:\dev\game')
SRC = open('tools/build_cabestan.py', encoding='utf8').read()
exec(SRC[:SRC.index('# --- The corten gate ---')])
from mathutils import Vector, Matrix
import bpy, bmesh
import numpy as np
BUSH_DENSITY = 1.0
_fan_leaf = fan_leaf
def fan_leaf(base, d, L, dark=False, n=12):
    return _fan_leaf(base, d, L, dark, n)
RNG = np.random.default_rng(1123)
S = open('tools/build_cabestan_strip.py', encoding='utf8').read()
exec(S[S.index('def smooth(pts, k=6):'):S.index('RAS = smooth(ras_line())')])
PL = json.load(open('tools/el_hank_mur/plan.json'))
def poser(P, kinds, portes):
    """modules le long de P (privé à droite), portails aux abscisses relatives « portes » (0..1)."""
    total = length(P); n = max(1, round(total / 8.15)); L = total / n - 0.15
    ports = {min(n - 1, int(round(f * n))) for f in portes}
    return lay(P, [('gate' if k in ports else 'green:' + kinds[k % len(kinds)], L) for k in range(n)], slack=1.0)
LL = np.array(PL['ligne'], float); LB = np.array(PL['boucle'], float)
print('ligne %.0f m, boucle %.0f m' % (length(LL), length(LB)))
poser(LL, ['palms', 'plain', 'bamboo', 'palms', 'ravenala', 'plain'], [0.33, 0.7])
# portail de la boucle : au milieu du côté le plus proche de la grande route (sud) -> abscisse relative du point le plus au sud
s_sud = 0.0; acc = 0.0; ymax = -1e9
for a, b in zip(LB, LB[1:]):
    if (a[1] + b[1]) / 2 > ymax: ymax = (a[1] + b[1]) / 2; s_sud = acc
    acc += float(np.linalg.norm(b - a))
poser(LB, ['plain', 'palms', 'plain', 'bamboo', 'plain', 'ravenala'], [s_sud / acc])
# --- export des murs
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(os.path.dirname(OUT), exist_ok=True)
for key, bm in meshes.items():
    me = bpy.data.meshes.new('ehm_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key]); coll.objects.link(bpy.data.objects.new('ehm_' + key, me))
for o in coll.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_image_format='AUTO')
nf = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
for o in list(coll.objects): bpy.data.objects.remove(o)
cbm = bmesh.new()
for M, (x0, x1, y0, y1, z0, z1) in COLLIDE:
    r = bmesh.ops.create_cube(cbm, size=1.0)
    bmesh.ops.scale(cbm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=r['verts'])
    bmesh.ops.translate(cbm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=r['verts'])
    bmesh.ops.transform(cbm, matrix=M, verts=r['verts'])
cme = bpy.data.meshes.new('ehm_collision'); cbm.to_mesh(cme); cbm.free()
cob = bpy.data.objects.new('ehm_collision', cme); coll.objects.link(cob); cob.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.splitext(OUT)[0] + '.collision.glb', export_format='GLB', use_selection=True)
bpy.data.objects.remove(cob)
print('murs', OUT, nf, 'faces,', len(COLLIDE), 'boîtes de collision')
# --- bâtiments blancs (Blender : x = jeu x, y = -jeu z)
white = mat('ehb_blanc', (0.86, 0.85, 0.81), 0.85); glass = mat('ehb_vitre', (0.05, 0.07, 0.08), 0.12, 0.3); roof = mat('ehb_toit', (0.62, 0.61, 0.58), 0.9)
bm = {k: bmesh.new() for k in ('blanc', 'vitre', 'toit')}
def mur_vertical(k, a, b, z0, z1, decal=0.0, n=None):
    v = [bm[k].verts.new((a[0] + (n[0] * decal if n is not None else 0), a[1] + (n[1] * decal if n is not None else 0), z0)),
         bm[k].verts.new((b[0] + (n[0] * decal if n is not None else 0), b[1] + (n[1] * decal if n is not None else 0), z0)),
         bm[k].verts.new((b[0] + (n[0] * decal if n is not None else 0), b[1] + (n[1] * decal if n is not None else 0), z1)),
         bm[k].verts.new((a[0] + (n[0] * decal if n is not None else 0), a[1] + (n[1] * decal if n is not None else 0), z1))]
    bm[k].faces.new(v)
for B in PL['batiments']:
    P = [(x, -z) for x, z in B['poly'][:-1]]; h = B['h']
    area2 = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    if area2 < 0: P = P[::-1]                                           # sens trigonométrique : normales vers l'extérieur
    for i in range(len(P)):
        a, b = np.array(P[i]), np.array(P[(i + 1) % len(P)]); t = b - a; Lt = np.linalg.norm(t)
        if Lt < 0.05: continue
        n = np.array([t[1], -t[0]]) / Lt
        mur_vertical('blanc', a, b, 0.0, h + 0.5)
        if Lt > 3: mur_vertical('vitre', a + t / Lt * 0.8, b - t / Lt * 0.8, 1.0, 2.4, 0.02, n)   # bande vitrée
    bm['toit'].faces.new([bm['toit'].verts.new((x, y, h)) for x, y in P])                    # toit plat (acrotère de 0,5 m)
for k, b_ in bm.items():
    bmesh.ops.recalc_face_normals(b_, faces=b_.faces) if k == 'toit' else None
    me = bpy.data.meshes.new('ehb_' + k); b_.to_mesh(me); b_.free()
    me.materials.append({'blanc': white, 'vitre': glass, 'toit': roof}[k]); o = bpy.data.objects.new('ehb_' + k, me); coll.objects.link(o)
for o in coll.objects: o.select_set(o.name.startswith('ehb_'))
bpy.ops.export_scene.gltf(filepath=os.path.join(os.path.dirname(OUT), 'batiments.glb'), export_format='GLB', use_selection=True)
print('bâtiments', len(PL['batiments']))
