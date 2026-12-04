"""(2026-12-04 soir, tools/zerktouni_ouest) copie de tools/zerktouni_roudani/blender_jardin.py + matières des enceintes (terrain, mur du collège,
porte, panneau, cour). Assemble les maillages des jardinières (tools/zerktouni_roudani/build/<nom>.npz, coordonnées du jeu = glTF : x, y haut, z)
en GLB (coordonnées du monde, repère à l'identité) avec les matériaux texturés (assets/zerktouni_roudani/textures).
'M_Casa_Gazon' garde ce nom (matériau gazon des terre-pleins dans Unreal, comme tools/grand_chantier/ilots_1_2.py).
    blender -b --python tools/zerktouni_roudani/blender_jardin.py -- <nom.npz> <sortie.glb> [<nom.npz> <sortie.glb> ...]"""
import bpy, sys
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; T = 'C:/dev/game/assets/zerktouni_roudani/textures/'
MATS = dict(beton=('beton', 'beton_n', (1, 1, 1), 0.85, 0.0), paillis=('paillis', 'paillis_n', (1, 1, 1), 0.95, 0.0),
            feuillage=('feuillage', 'feuillage_n', (0.86, 0.9, 0.82), 0.8, 0.0), feuillage_clair=('feuillage', 'feuillage_n', (1, 1, 1), 0.78, 0.0),
            feuillage_fonce=('feuillage', 'feuillage_n', (0.6, 0.68, 0.58), 0.82, 0.0), ecorce=('ecorce', 'ecorce_n', (1, 1, 1), 0.9, 0.0),
            metal_vert=(None, None, (0.03, 0.26, 0.08), 0.45, 0.4), M_Casa_Gazon=(None, None, (0.16, 0.32, 0.08), 0.95, 0.0),
            terrain=('C:/dev/game/assets/zerktouni_ouest/terrain', None, (1, 1, 1), 0.9, 0.0), blanc=(None, None, (0.9, 0.9, 0.88), 0.5, 0.0),
            enduit_blanc=(None, None, (0.86, 0.85, 0.81), 0.9, 0.0), bleu_college=(None, None, (0.04, 0.16, 0.5), 0.7, 0.0),
            bleu_fonce=(None, None, (0.02, 0.07, 0.25), 0.6, 0.0), panneau_college=('C:/dev/game/assets/zerktouni_ouest/panneau_college', None, (1, 1, 1), 0.6, 0.0),
            cour=('beton', 'beton_n', (0.92, 0.9, 0.86), 0.9, 0.0))
def materiau(nom):
    if nom in bpy.data.materials: return bpy.data.materials[nom]
    alb, nor, fac, rough, metal = MATS[nom]; m = bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if alb:
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load((alb if ':' in alb else T + alb) + '.jpg')
        if fac != (1, 1, 1):
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
            nt.links.new(tx.outputs['Color'], mx.inputs['A']); mx.inputs['B'].default_value = (*fac, 1); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
        else: nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
        if nor:
            tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(T + nor + '.jpg'); tn.image.colorspace_settings.name = 'Non-Color'
            nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    else: b.inputs['Base Color'].default_value = (*fac, 1)
    return m
for k in range(0, len(a), 2):
    src, dst = a[k], a[k + 1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    D = np.load(src); noms = sorted({x.split('__')[0] for x in D.files})
    for nom in noms:
        V = D[nom + '__V'].astype(float); F = D[nom + '__F']; UV = D[nom + '__UV']
        if len(F) == 0: continue
        Vb = np.c_[V[:, 0], -V[:, 2], V[:, 1]]                                # glTF (x, y haut, z) -> Blender (x, -z, y)
        me = bpy.data.meshes.new(nom); me.from_pydata(Vb.tolist(), [], F.tolist()); me.update()
        uv = me.uv_layers.new(name='UVMap'); li = np.array([l.vertex_index for l in me.loops], dtype=np.int64)
        uv.data.foreach_set('uv', UV[li].astype(np.float32).ravel())
        me.materials.append(materiau(nom))
        if nom.startswith('feuillage') or nom == 'ecorce':
            for p in me.polygons: p.use_smooth = True
        ob = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(ob)
    bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True, export_image_format='JPEG', export_apply=True)
    print('ECRIT', dst, sum(len(D[n + '__F']) for n in noms), 'triangles')
