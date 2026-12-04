# Café Aria (2026-12-01) : retire du modèle les « clients » cuits (silhouettes floues) pour les remplacer par de vrais
# piétons assis (ACasaRue). Règle : dans la terrasse (sous 2 m), composantes plus basses que 2 m (pas les colonnes ni
# les parasols), faces entre 0,42 et 1,85 m du sol dont la couleur n'est pas sombre (les chaises et tables sont
# sombres, les clients clairs / colorés) ; les bornes blanches du bord (petites composantes posées au sol) restent.
# Écrit assets/godot/angle_cafe_light.glb (original : angle_cafe_light.glb.avant_rue) et aria/personnes.json
# (centres des amas retirés, coordonnées Unreal cm).
#   blender -b -P tools/rues_facades/aria/retirer_clients.py [-- --essai]
import bpy, bmesh, json, sys, os, shutil, math
import numpy as np
J = r'C:\dev\game'
SRC = J + r'\assets\godot\angle_cafe_light.glb'
SAUV = SRC + '.avant_rue'
if not os.path.exists(SAUV): shutil.copy2(SRC, SAUV)
essai = '--essai' in sys.argv
S = 33.687671661377; SOL = -0.328
M = [2.65293097496033, 0, 33.5830497741699, 0, 0, 33.687671661377, 0, 0, -33.5830497741699, 0, 2.65293097496033, 0, -10.625129699707, 11.0001001358032, -103.412399291992, 1]
def unreal(bx, by, bz):
    gx, gy, gz = bx, bz, -by
    return ((M[12] + gx * M[0] + gy * M[4] + gz * M[8]) * 100, (M[14] + gx * M[2] + gy * M[6] + gz * M[10]) * 100, (M[13] + gx * M[1] + gy * M[5] + gz * M[9]) * 100)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SAUV)
o = bpy.data.objects['rebuilt']
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
print('[aria] matrice', [list(r) for r in o.matrix_world])
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
img = next(n.image for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type == 'TEX_IMAGE')
W, H = img.size; px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)
bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
uvl = bm.loops.layers.uv.active
h = lambda z: (z - SOL) * S
import colorsys
def couleur(f):
    u = sum(l[uvl].uv.x for l in f.loops) / len(f.loops); v = sum(l[uvl].uv.y for l in f.loops) / len(f.loops)
    r, g, bl, _ = px[min(H - 1, max(0, int(v * H))), min(W - 1, max(0, int(u * W)))]
    return colorsys.rgb_to_hsv(float(r), float(g), float(bl))
# (la couleur ne suffit pas : les clients sont faits de nombreuses petites faces sombres de l'atlas)
# Zone de la terrasse relevée sur la vue de dessus (aria/dessus.png, 1000 px = 1 unité du modèle), un peu en retrait
# du bord (colonnes, bornes) ; on y retire tout ce qui est entre 0,7 et 2,25 m (le modèle est à ~1,25 x l'échelle réelle) (bustes et têtes des clients cuits ;
# les dossiers des chaises sont un peu rognés, les vrais clients assis les cachent).
from mathutils import Vector
PIX = [(95, 500), (125, 760), (380, 905), (640, 905), (870, 760), (905, 490), (870, 455), (820, 560), (720, 640),
       (600, 690), (420, 685), (300, 650), (200, 600), (140, 470)]
POLY = [((px_ / 1000) - 0.5, 0.5 - py_ / 1000) for px_, py_ in PIX]
def dedans(x, y):
    r = False; n = len(POLY)
    for i in range(n):
        (x1, y1), (x2, y2) = POLY[i], POLY[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): r = not r
    return r
retirer = []; tetes = {}
for f in bm.faces:
    c = f.calc_center_median(); hz = h(c.z)
    if 0.7 < hz < 2.25 and dedans(c.x, c.y):
        hh, sa, va = couleur(f)
        if sa < 0.15 and va > 0.4: continue                  # poteaux des parasols (blancs)
        retirer.append(f)
        if hz > 1.0:
            k = (int(math.floor(c.x * S / 0.2)), int(math.floor(c.y * S / 0.2))); tetes[k] = tetes.get(k, 0) + 1
bmesh.ops.delete(bm, geom=retirer, context='FACES_ONLY')
bm.to_mesh(o.data); bm.free()
pers_b = []
for k, n in sorted(tetes.items(), key=lambda kv: -kv[1]):   # places : maxima espacés de 0,65 m
    if n < 6: break
    x, y = (k[0] + 0.5) * 0.2 / S, (k[1] + 0.5) * 0.2 / S
    if all(math.hypot(x - a_, y - b_) * S > 0.65 for a_, b_ in pers_b): pers_b.append((x, y))
pers = []
for x, y in pers_b:
    p = unreal(x, y, SOL); pers.append({'x': round(p[0], 1), 'y': round(p[1], 1), 'z': round(p[2], 1)})
json.dump(pers, open(J + r'\tools\rues_facades\aria\personnes.json', 'w'), indent=1)
print('[aria] faces retirées', len(retirer), 'personnes', len(pers))
if not essai:
    bpy.ops.export_scene.gltf(filepath=SRC, export_format='GLB')
    print('[aria] écrit', SRC)
