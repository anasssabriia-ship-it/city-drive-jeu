"""Azur Hotel v3 -- touche Claude : part du GLB Hi3D affiné (Codex) et ajoute des pièces nettes
en géométrie (dalle de toit en débord, bandeau beige, nez de dalle autour du bandeau hôtel,
caissons d'enseignes et marquises du RDC).
blender -b -t 4 --python build.py
Repères (Blender, Z haut) : façade avant = +X, longueur sur Y (-15..15), hauteur Z 0..12.26."""
from pathlib import Path
import bpy
ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT/'assets/all_new_models_v23/azur_hotel_v3/azur_hotel_affine_v3.glb'
OUT = ROOT/'assets/models_touche_claude/azur_hotel_v3/azur_hotel_v3_claude.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))

def mat(name, rgb, rough=.6, metal=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m
DARK = mat('Claude anthracite', (.035, .038, .042), .5, .3)
BEIGE = mat('Claude enduit beige', (.50, .42, .32), .85)
ALU = mat('Claude aluminium', (.30, .31, .33), .35, .8)

def box(name, x0, x1, y0, y1, z0, z1, m):
    me = bpy.data.meshes.new(name)
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f); me.update(); me.validate()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o

def frame(name, x0, x1, y0, y1, z0, z1, t, m):
    """Cadre rectangulaire (4 barres) dans le plan YZ, profondeur x0..x1."""
    box(name+' haut', x0, x1, y0-t, y1+t, z1, z1+t, m)
    box(name+' bas', x0, x1, y0-t, y1+t, z0-t, z0, m)
    box(name+' g', x0, x1, y0-t, y0, z0, z1, m)
    box(name+' d', x0, x1, y1, y1+t, z0, z1, m)

# 1. Toiture : dalle sombre en débord (nette, épaisse comme la référence) + mince bandeau d'acrotère beige devant le maillage mou.
box('Dalle toit debord', -4.52, 3.75, -14.80, 12.40, 11.70, 12.30, DARK)
box('Bandeau acrotere beige', 3.30, 3.47, -14.62, 12.22, 11.08, 11.70, BEIGE)
box('Retour acrotere gauche', -4.40, 3.47, -14.72, -14.55, 11.08, 11.70, BEIGE)
box('Retour acrotere droit', -4.40, 3.47, 12.15, 12.30, 11.08, 11.70, BEIGE)
# 2. Bandeau vitré : appui et linteau nets (nez de dalle) + montants d'extrémité.
box('Linteau bande vitree', 2.95, 3.52, -14.62, 12.22, 10.98, 11.10, ALU)
box('Montant vitre droit', 2.95, 3.40, 11.22, 12.22, 8.50, 11.0, BEIGE)
# 3. Bandeau « AZUR HOTEL & SPA » : nez de dalle haut et bas en saillie (cadre le panneau).
box('Nez dalle haut bandeau hotel', 2.90, 4.22, -14.70, 12.30, 8.40, 8.56, DARK)
box('Nez dalle bas bandeau hotel', 2.90, 4.22, -14.70, 12.30, 6.80, 6.94, DARK)
box('Joue bandeau hotel droite', 3.60, 4.22, 12.14, 12.30, 6.94, 8.40, DARK)
# 4. RDC : caissons d'enseignes (cadres en relief) + marquises en saillie avec lambrequin.
signs = {  # nom: (x panneau, y0, y1, z0, z1, x du mur sous la marquise)
    'smoke':    (3.25, -12.17, -6.05, 3.77, 5.43, 2.70),
    'exchange': (4.38, -0.33, 4.41, 3.72, 4.83, 3.30),
    'mobile':   (4.16, 4.71, 9.84, 3.70, 4.73, 3.30),
}
for n, (xp, y0, y1, z0, z1, xw) in signs.items():
    frame(f'Caisson enseigne {n}', xp-.30, xp+.07, y0, y1, z0, z1, .09, DARK)
    zc = z0-.09
    xf = min(xp+.75, 4.72)  # reste proche de l'emprise du trottoir (X max 4.47)
    box(f'Marquise {n}', xw, xf, y0-.10, y1+.10, zc-.10, zc, DARK)
    box(f'Lambrequin {n}', xf-.07, xf, y0-.10, y1+.10, zc-.28, zc-.10, ALU)
# entrée hôtel (entre smoke et exchange) : marquise sombre continue
box('Marquise entree hotel', 2.80, 4.30, -5.95, -0.43, 3.48, 3.58, DARK)
box('Lambrequin entree hotel', 4.23, 4.30, -5.95, -0.43, 3.32, 3.48, ALU)

bpy.ops.object.select_all(action='DESELECT')
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_yup=True,
                          export_apply=True, export_draco_mesh_compression_enable=False)
print('EXPORTED', OUT)
