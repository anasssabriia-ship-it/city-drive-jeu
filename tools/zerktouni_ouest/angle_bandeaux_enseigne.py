"""Blender : enseigne du café posée sur angle_bandeaux (façade glTF z = 0 vers +z, x 0..17,1 m, rez-de-chaussée 0..~4 m) :
panneau de 8 x 1,5 m au-dessus des rideaux de la travée du café (x 0,6..8,6), 12 cm devant la façade, caisson sombre.
    blender -b --python angle_bandeaux_enseigne.py -- <entrée.glb> <sortie.glb> <enseigne.png>"""
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]; src, dst, png = a
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
X0, X1, Z0, Z1, AV = 0.6, 8.6, 4.15, 5.35, 0.14            # (m, glTF : x, y haut, z avant) -> Blender (x, -z, y)
def boite(nom, x0, x1, y0, y1, z0, z1, mat):
    me = bpy.data.meshes.new(nom); V = [(x, -z, y) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(V, [], F); me.materials.append(mat); ob = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(ob); return ob
cais = bpy.data.materials.new('enseigne_caisson'); cais.use_nodes = True
cais.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.02, 0.05, 0.035, 1)
boite('enseigne_caisson', X0 - 0.08, X1 + 0.08, Z0 - 0.08, Z1 + 0.08, 0.0, AV, cais)
m = bpy.data.materials.new('enseigne_cafe'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(png); nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.5
me = bpy.data.meshes.new('enseigne_cafe')
me.from_pydata([(X0, -(AV + 0.01), Z0), (X1, -(AV + 0.01), Z0), (X1, -(AV + 0.01), Z1), (X0, -(AV + 0.01), Z1)], [], [(0, 1, 2, 3)])
uv = me.uv_layers.new(name='UVMap')
for i, l in enumerate(me.loops): uv.data[i].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][l.vertex_index]
me.materials.append(m); ob = bpy.data.objects.new('enseigne_cafe', me); bpy.context.scene.collection.objects.link(ob)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True, export_image_format='JPEG')
print('ECRIT', dst)
