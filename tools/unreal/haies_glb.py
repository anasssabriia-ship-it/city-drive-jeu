"""Haies modélisées (2026-11-14) à la place des instances tree_10 / tree_11 ajoutées par nos plans : en jeu, ces instances
ajoutées apparaissaient à plus de 10 m de haut (celles d'origine de la corniche sont au sol, cause non trouvée). Chaque
haie du plan (x, z, lacet, échelle k, sorte) devient un bloc texturé de la même taille (tree_10 : 2,04 x 0,64 x 0,47 m,
tree_11 : 2,04 x 0,99 x 0,87 m, fois k), dessus bombé et un peu irrégulier. Un glb par plan, en coordonnées du monde.
    blender -b --python tools/unreal/haies_glb.py"""
import bpy, bmesh, json, math, random
from mathutils import Vector
R = 'C:/dev/game/'
# (source des haies, glb, mur le long duquel les aligner : fichier + clé de la polyligne)
SOURCES = [(R + 'tools/mur_foret/plan.json', R + 'assets/mur_foret/haies.glb', (R + 'tools/mur_foret/plan.json', 'mur')),
           (R + 'assets/hotel_cloture/_vegetation_cloture.json', R + 'assets/hotel_cloture/haies.glb', (R + 'tools/hotel_cloture/plan.json', 'cloture')),
           (R + 'tools/mur_vegetalise/instances.json', R + 'assets/mur_vegetalise/haies.glb', (R + 'tools/mur_vegetalise/plan.json', 'ligne')),
           (R + 'tools/mur_vegetalise/instances_go_slow.json', R + 'assets/mur_vegetalise/haies_go_slow.glb', (R + 'tools/mur_vegetalise/plan_go_slow.json', 'ligne'))]
import numpy as np
DIM = {'tree_10': (2.04, .64, .47), 'tree_11': (2.04, .99, .87)}
TEX = R + 'assets/models_touche_claude/escalier_cloture_paysager/textures/haie.jpg'
rnd = random.Random(5)
for src, out, (fm, cle) in SOURCES:
    MUR = np.array(json.load(open(fm))[cle], float)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = bpy.data.materials.new('haie_taillee_corniche'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .95
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX); t.image.pack()
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); n = 0
    for x, z, yaw, k, so in json.load(open(src))['buissons']:
        if so not in DIM: continue
        L, W, H = (d * k for d in DIM[so]); H *= rnd.uniform(.9, 1.1); n += 1
        # (le lacet au hasard faisait traverser le mur aux haies longues) : parallèle au tronçon de mur le plus proche,
        # épaisseur réduite pour rester à 0,3 m du mur
        a0, b0 = MUR[:-1], MUR[1:]; d_ = b0 - a0; tt = np.clip(((np.array([x, z]) - a0) * d_).sum(1) / (d_ * d_).sum(1), 0, 1)
        pr = a0 + d_ * tt[:, None]; dist = np.hypot(*(pr - [x, z]).T); i0 = int(dist.argmin())
        tg = d_[i0] / np.linalg.norm(d_[i0]); W = max(.5, min(W, 2 * (dist[i0] - .3)))
        c, s = float(tg[0]), float(-tg[1])
        def P(a, w, h):                       # repère de la haie : a le long (x local), w en travers ; jeu (x, z) -> Blender (x, -z)
            gx = x + c * a + s * w; gz = z - s * a + c * w
            return bm.verts.new((gx, -gz, h))
        # section : bas droit, épaules arrondies (5 points), extrudée le long
        prof = [(-W / 2, 0), (W / 2, 0), (W / 2, H * .78), (W * .32, H), (-W * .32, H), (-W / 2, H * .78)]
        A_ = [P(-L / 2, w, h + .2) for w, h in prof]; B_ = [P(L / 2, w, h + .2) for w, h in prof]
        for i in range(len(prof)):
            j = (i + 1) % len(prof)
            f = bm.faces.new([A_[i], A_[j], B_[j], B_[i]])
            for l, (u, v) in zip(f.loops, [(0, i * .4), (0, (i + 1) * .4), (L, (i + 1) * .4), (L, i * .4)]): l[uv].uv = (u / 1.2, v * H / 1.2)
        for ring in (A_, B_[::-1]):
            f = bm.faces.new(ring)
            for l in f.loops: l[uv].uv = (l.vert.co.x / 1.2, l.vert.co.z / 1.2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new('haies'); bm.to_mesh(me); me.materials.append(m)
    o = bpy.data.objects.new('haies', me); bpy.context.collection.objects.link(o)
    o.select_set(True); bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True)
    print('HAIES', n, '->', out)
