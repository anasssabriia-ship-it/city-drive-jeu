"""Vue de dessus orthographique du scan de sol de l'utilisateur (resultats_codex/ground_vegetation.glb, 3,8 x 4,1 m) :
couleur (émission) et hauteur (z du scan), carré inscrit de 2,5 m (tourné de 45°) sur 2048 px -> sol_couleur.png, sol_hauteur.png.
    blender -b -P tools/el_hank/sol_dessus.py"""
import bpy
from pathlib import Path
D = Path(r'C:\dev\game\tools\el_hank')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\resultats_codex\ground_vegetation.glb')
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 2.5   # (scan tourné de 45° : cadre tourné, carré inscrit)
co = bpy.data.objects.new('c', cam); bpy.context.scene.collection.objects.link(co); co.location = (-0.25, 0, 5); co.rotation_euler = (0, 0, 0.7854)
sc = bpy.context.scene; sc.camera = co
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x = sc.render.resolution_y = 2048; sc.view_settings.view_transform = 'Standard'
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0, 0, 0)
def rendre(mode, sortie):
    for o in objs:
        for s in o.material_slots:
            nt = s.material.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
            em = nt.nodes.new('ShaderNodeEmission')
            if mode == 'couleur':
                tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); nt.links.new(tex.outputs['Color'], em.inputs['Color'])
            else:
                geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
                mr.inputs['From Min'].default_value = -0.09; mr.inputs['From Max'].default_value = 0.09
                nt.links.new(geo.outputs['Position'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], em.inputs['Color'])
            nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    sc.render.filepath = str(D / sortie); bpy.ops.render.render(write_still=True)
rendre('couleur', 'sol_couleur.png'); rendre('hauteur', 'sol_hauteur.png')
print('OK')
