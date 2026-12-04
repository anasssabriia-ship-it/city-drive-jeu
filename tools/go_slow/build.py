"""Le bâtiment GO SLOW (le chantier GO DEEP de Codex, version refine du 2026-11-11, lettres refaites) et le mur végétal
de la Cascade, sur les traits de l'utilisateur (traits.py -> traits.json, capture 2026-11-11_14-45).
- bleu : l'angle nord-est de l'emprise = l'angle de la tour noire, façade le long du trait vers le sud-ouest, côté rue ;
- vert : le mur végétal (enduit et chaperon du cimetière, 4,4 m, panneau végétal côté rue), du bâtiment aux toits
  rouges jusqu'à l'angle du GO SLOW.
Sortie : assets/go_slow/{go_slow,mur_vegetal}.glb (coordonnées du monde), zone.json.
    blender -b --python tools/go_slow/build.py"""
import os, bpy, json, math, sys, importlib.util
from pathlib import Path
from mathutils import Matrix, Vector
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent; OUT = ROOT / 'assets/go_slow'
OUT.mkdir(exist_ok=True)
TR = json.loads((HERE / 'traits.json').read_text())
SRC = ROOT / 'assets/models_touche_claude/go_deep_chantier_refine/go_deep_chantier_refine.glb'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'

# --- l'emprise : angle C, façade F (vers le sud-ouest), n vers l'intérieur du terrain
B = np.array(TR['bleu']); C = (B[1] + B[2]) / 2
F = B[3] - C; F /= np.linalg.norm(F)
n = B[0] - C; n -= F * (n @ F); n /= np.linalg.norm(n)
print('angle', C.round(2), 'F', F.round(3), 'n', n.round(3))

if os.environ.get('GO_SLOW_MUR_SEUL') != '1':   # (2026-11-16 : le mur seul, sans refaire le bâtiment ni ses lettres)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SRC))
    # --- GO DEEP. -> GO SLOW. (mêmes police, taille, saillie et place que les lettres de Claude)
    old = bpy.data.objects['GO_DEEP_lettres_extrudees']; mat = old.data.materials[0]
    pts = [old.matrix_world @ v.co for v in old.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    bpy.data.objects.remove(old)
    cu = bpy.data.curves.new('GO_SLOW', 'FONT'); cu.body = 'GO SLOW.'; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.size = 1; cu.extrude = .18; cu.bevel_depth = .008; cu.bevel_resolution = 2; cu.font = bpy.data.fonts.load(BOLD)
    ob = bpy.data.objects.new('GO_SLOW_lettres_extrudees', cu); bpy.context.collection.objects.link(ob)
    ob.rotation_euler = (math.pi / 2, 0, 0); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target='MESH'); ob = bpy.context.object; ob.data.materials.append(mat); ob.select_set(False)
    bpy.context.view_layer.update()
    def fit():
        q = [ob.matrix_world @ v.co for v in ob.data.vertices]
        a = Vector([min(p[i] for p in q) for i in range(3)]); b = Vector([max(p[i] for p in q) for i in range(3)])
        return a, b
    a, b = fit(); ob.scale.x *= (hi.x - lo.x) / (b.x - a.x); ob.scale.y *= (hi.z - lo.z) / (b.z - a.z); bpy.context.view_layer.update()
    a, b = fit(); ob.location += (lo + hi) / 2 - (a + b) / 2; bpy.context.view_layer.update()
    a, b = fit(); print('lettres', [round(x, 2) for x in a], [round(x, 2) for x in b], 'avant', [round(x, 2) for x in lo], [round(x, 2) for x in hi])

    # --- pose dans le monde : le modèle a sa façade vers -Y Blender, x le long de la façade, la tour à x -27
    # jeu (x, z) -> Blender (x, -z). Façade -> côté rue (-n) ; +x local -> F ; angle de la tour (-27.35, -0.3) -> C
    f3 = Vector((F[0], -F[1], 0)); s3 = Vector((n[0], -n[1], 0))          # (+y local = vers l'intérieur = n)
    R = Matrix(((f3.x, s3.x, 0), (f3.y, s3.y, 0), (0, 0, 1)))
    assert R.determinant() > 0, R.determinant()
    corner = Vector((C[0], -C[1], 0))
    T = Matrix.Translation(corner - R @ Vector((-27.35, -0.3, 0))) @ R.to_4x4()
    for o in bpy.context.scene.objects:
        if o.parent is None: o.matrix_world = T @ o.matrix_world
    for o in bpy.context.scene.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / 'go_slow.glb'), export_format='GLB', use_selection=True, export_image_format='AUTO')
    print('go_slow.glb', (OUT / 'go_slow.glb').stat().st_size // 1024, 'ko')
W = lambda u, v: C + F * u + n * v
foot = [W(-.3, -1.0), W(57.7, -1.0), W(57.7, 17.8), W(-.3, 17.8)]

# --- le mur végétal : la fonction mur() de tools/cafe_vagues/build.py
src = (ROOT / 'tools/cafe_vagues/build.py').read_text()
ns = {'__file__': str(ROOT / 'tools/cafe_vagues/build.py')}
head = src.split('bpy.ops.wm.read_factory_settings(use_empty=True)')[0]
exec(head, ns)
exec('PARTS = ROOT / "assets/cemetery_parts"; CAS = ROOT / "assets/cascade_amenagement"\n' + src[src.index('def mur('):src.index('# le côté rue du trait jaune')], ns)
P = np.array(TR['vert'], float)
P[-1] = C + n * .25                                   # (le bout collé à la tour, derrière la façade)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
# le trait va du nord-est au sud-ouest : la rue est à sa gauche (-tz, tx) -> vegetal_side = +1
t = P[-1] - P[0]; print('gauche', np.array([-t[1], t[0]]) / np.linalg.norm(t), '(la rue est vers -z)')
# (2026-11-16 : remis comme avant, motif végétal ; le mur à changer était un autre)
L = ns['mur'](OUT / 'mur_vegetal.glb', P, 4.4, .45, vegetal_side=1, name='gs_mur_vegetal')
print('mur végétal', round(L, 1), 'm')

r2 = lambda Q: [[round(float(x), 2), round(float(y), 2)] for x, y in Q]
mur_band = list(ns['offset'](P, 1.0, closed=False)) + list(ns['offset'](P, -1.0, closed=False))[::-1]
json.dump({'_doc': 'tools/go_slow/build.py : bâtiment GO SLOW et mur végétal (2026-11-11)',
           'replace': [r2(foot)], 'clearProps': [r2(foot), r2(mur_band)], 'closedRoads': [], 'noTrees': True},
          open(OUT / 'zone.json', 'w'), ensure_ascii=False)
print('zone.json')
