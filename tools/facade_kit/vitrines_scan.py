"""Vrai verre sur les vitrines d'un scan allégé (2026-12-03) : devant chaque vitrine relevée (vitrines.py), une glace
transparente PBR (alpha 0,28 : l'intérieur de la boutique, net, reste visible ; reflets naturels du ciel et de la rue,
rugosité 0,04) à 2 cm devant la surface trouvée par lancers de rayons, avec un cadre alu sombre fin et des montants tous
les ~2 m. Les fenêtres et reprojections déjà faites sont gardées.
    blender -b --python tools/facade_kit/vitrines_scan.py -- <modèle.glb> <dossier kit> <sortie.glb>"""
import bpy, sys, json, statistics
from mathutils import Vector
sys.path.insert(0, 'C:/dev/game/tools/facade_kit')
import kit as K
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DK, OUT = a
I = json.load(open(DK + '/orthos/orthos.json')); L, P = I['L'], I['P']; VT = json.load(open(DK + '/vitrines.json'))
k = K.Kit('vitrines'); bpy.ops.import_scene.gltf(filepath=SRC); dg = bpy.context.evaluated_depsgraph_get()
k.couleur('glace', (0.08, 0.1, 0.11), rough=0.04, coat=0.6)
m = k.mats['glace'][0]; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = 0.28
try: m.surface_render_method = 'BLENDED'
except Exception: m.blend_method = 'BLEND'
k.couleur('alu_sombre', (0.12, 0.12, 0.13), rough=0.35, metal=0.85)
VUES = {'avant': (lambda u, z: Vector((u - L / 2, -6.0, z)), Vector((0, 1, 0))), 'arriere': (lambda u, z: Vector((L / 2 - u, P + 6.0, z)), Vector((0, -1, 0))),
        'gauche': (lambda u, z: Vector((-L / 2 - 6.0, P - u, z)), Vector((1, 0, 0))), 'droite': (lambda u, z: Vector((L / 2 + 6.0, u, z)), Vector((-1, 0, 0)))}
pose = 0
for v, (pt, ray) in VUES.items():
    nrm = -ray; d = Vector((-nrm.y, nrm.x, 0))
    for r in VT.get(v, []):
        hits = []
        for (fu, fz) in ((0.5, 0.5), (0.25, 0.3), (0.75, 0.3), (0.25, 0.7), (0.75, 0.7)):
            ok, loc, *_ = bpy.context.scene.ray_cast(dg, pt(r['u0'] + (r['u1'] - r['u0']) * fu, r['z0'] + (r['z1'] - r['z0']) * fz), ray, distance=60)
            if ok: hits.append(loc.dot(ray))
        if len(hits) < 3: continue
        prof = statistics.median(hits) - 0.02
        c0 = pt(r['u0'], 0); ow = c0 + ray * (prof - c0.dot(ray)); o = (ow.x, ow.y); dd = (d.x, d.y)
        W = r['u1'] - r['u0']; sens = 1 if (pt(r['u1'], 0) - pt(r['u0'], 0)).dot(d) > 0 else -1
        a0, a1 = (0.0, W) if sens > 0 else (-W, 0.0); z0, z1 = r['z0'], r['z1']
        k.quad(o, dd, a0, z0, a1, z1, 0.0, 'glace')
        for (u_a, u_b, za, zb) in ((a0, a0 + 0.05, z0, z1), (a1 - 0.05, a1, z0, z1), (a0, a1, z0, z0 + 0.06), (a0, a1, z1 - 0.05, z1)):
            k.boite(o, dd, u_a, za, u_b, zb, 0.0, 0.04, 'alu_sombre')
        nm = max(0, round(W / 2.0) - 1)
        for j in range(1, nm + 1):
            u = a0 + W * j / (nm + 1); k.boite(o, dd, u - 0.025, z0, u + 0.025, z1, 0.0, 0.04, 'alu_sombre')
        pose += 1
print('VITRINES posées', pose)
k.exporter(OUT)
