"""Vue de dessus orthographique du scan de pavés (resultats_codex/ground_bricks_02_scan.glb), couleur seule, 4096 px.
    blender -b -P tools/trottoir_villas/vue_dessus.py"""
import bpy, math
from pathlib import Path
D = Path(r'C:\dev\game\tools\trottoir_villas')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\resultats_codex\ground_bricks_02_scan.glb')
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in objs:                                           # couleur pure (émission) : pas d'ombre ni de lumière
    for s in o.material_slots:
        m = s.material; nt = m.node_tree
        tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(tex.outputs['Color'], em.inputs['Color'])
        nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
import mathutils
pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
print('BORNES', min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 8.0
co = bpy.data.objects.new('c', cam); bpy.context.scene.collection.objects.link(co)
cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
# axe « haut » du scan : la plus petite étendue
ext = {'x': max(xs) - min(xs), 'y': max(ys) - min(ys), 'z': max(zs) - min(zs)}
print('ETENDUES', ext)
haut = min(ext, key=ext.get)
if haut == 'z': co.location = (cx, cy, max(zs) + 5); co.rotation_euler = (0, 0, 0)
elif haut == 'y': co.location = (cx, max(ys) + 5, (min(zs) + max(zs)) / 2); co.rotation_euler = (-math.pi / 2, math.pi, 0)
else: co.location = (max(xs) + 5, cy, (min(zs) + max(zs)) / 2); co.rotation_euler = (0, math.pi / 2, 0)
sc = bpy.context.scene; sc.camera = co
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x = sc.render.resolution_y = 4096
sc.view_settings.view_transform = 'Standard'
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0, 0, 0)
sc.render.filepath = str(D / 'dessus.png'); bpy.ops.render.render(write_still=True)
print('OK dessus 8 m x 8 m')
