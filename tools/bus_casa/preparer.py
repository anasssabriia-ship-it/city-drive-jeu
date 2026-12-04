"""Bus Casabus (2026-11-22) : bus de l'utilisateur (resultats_codex/city_bus_-_rigged__-5236.glb) -> modèle du jeu.
Pose de repos figée (armature des portes appliquée), ombre au sol retirée, livrée T_Casabus_C.png (livree.py) sur
la caisse (facteur de couleur brun du modèle remis à 1), roues regroupées en WheelFL/FR/RL/RR, avant vers +X,
gauche vers +Y, sol à z = 0, centre entre les essieux. Sorties : assets/cars/casabus.glb (modèle complet)
et tools/bus_casa/normalise.glb (entrée de tools/unreal/voiture_squelette.py).
    blender -b -P tools/bus_casa/preparer.py"""
import bpy, math
from mathutils import Matrix, Vector
from pathlib import Path
ICI = Path(r'C:\dev\game\tools\bus_casa')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\resultats_codex\city_bus_-_rigged__-5236.glb')
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and 'Shadow' in o.name]: bpy.data.objects.remove(o)
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.material_slots]: bpy.data.objects.remove(o)   # (Icosphere d'aide)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
# portes : verre sombre comme sur la photo (le modèle les laisse en gris clair uni)
for m in bpy.data.materials:
    if m.name == 'Roaz5236_IntDoors':
        bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value = (0.02, 0.025, 0.03, 1); bs.inputs['Roughness'].default_value = 0.1
# pose de repos figée, transformations appliquées dans le monde
for o in meshes:
    for md in list(o.modifiers):
        if md.type == 'ARMATURE':
            bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=md.name)
    mw = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix()
for o in [o for o in bpy.context.scene.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
# livrée
img = bpy.data.images.load(str(ICI / 'T_Casabus_C.png')); img.name = 'T_Casabus_C'
for m in bpy.data.materials:
    if m.name == 'RoAZ_5236':
        nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for n in list(nt.nodes):
            if n.type == 'MIX' or n.type == 'MIX_RGB' or n.type == 'MATH' or n.type == 'VECT_MATH': pass
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
        for l in list(bs.inputs['Base Color'].links): nt.links.remove(l)
        nt.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value = 0.35; bs.inputs['Metallic'].default_value = 0.0
def centre(o):
    ps = [v.co for v in o.data.vertices]; return Vector([(min(p[k] for p in ps) + max(p[k] for p in ps)) / 2 for k in range(3)])
roues = {o: centre(o) for o in meshes if o.name.startswith('Wheel_')}
assert len(roues) == 4, [o.name for o in meshes]
print('objets', [(o.name, [s.material.name for s in o.material_slots if s.material]) for o in meshes])
miroirs = next(o for o in meshes if any(s.material and s.material.name == 'Mirrors' for s in o.material_slots))
mid = sum(roues.values(), Vector()) / 4; av = centre(miroirs) - mid
# axe de la longueur : celui où les rétroviseurs s'écartent le plus du milieu des roues (au sol : le plus bas des 3 autres)
ax = max(range(3), key=lambda k: abs(av[k]))
dirv = Vector((0, 0, 0)); dirv[ax] = 1 if av[ax] > 0 else -1
print('axe longueur', ax, dirv, 'milieu roues', mid)
# rotation qui envoie dirv sur +X en gardant le haut vers +Z (après l'import glTF, z est le haut)
rot = Matrix.Rotation(-math.atan2(dirv.y, dirv.x), 4, 'Z')
for o in meshes: o.data.transform(rot @ Matrix.Translation(-mid))
bas = min((o.matrix_world @ v.co).z for o in roues for v in o.data.vertices)
for o in meshes: o.data.transform(Matrix.Translation((0, 0, -bas)))
for o, c in list(roues.items()):
    c = centre(o); o.name = 'Wheel' + ('F' if c.x > 0 else 'R') + ('L' if c.y > 0 else 'R')
for o in meshes:
    if not o.name.startswith('Wheel'): o.name = 'Caisse_' + o.name[:20]
xs = [v.co.x for o in meshes for v in o.data.vertices]; ys = [v.co.y for o in meshes for v in o.data.vertices]; zs = [v.co.z for o in meshes for v in o.data.vertices]
print('BUS longueur %.2f largeur %.2f hauteur %.2f' % (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)), {o.name: tuple(round(x, 2) for x in centre(o)) for o in roues})
for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=str(ICI / 'normalise.glb'), export_format='GLB', use_selection=True)
bpy.ops.export_scene.gltf(filepath=r'C:\dev\game\assets\cars\casabus.glb', export_format='GLB', use_selection=True, export_image_format='JPEG')
# aperçu (3/4 avant gauche, comme la photo)
sc = bpy.context.scene; cam = bpy.data.cameras.new('c'); cam.lens = 35; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co)
co.location = (9, 13, 3.2); d = Vector((0, 0, 1.4)) - co.location; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sun.data.energy = 4; sun.rotation_euler = (0.8, 0.2, 0.9); sc.collection.objects.link(sun)
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.6, 0.65, 0.7)
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.view_settings.view_transform = 'Standard'
sc.render.filepath = r'C:\dev\game\comparaisons\bus_casa_20261122\apercu_avant.png'; bpy.ops.render.render(write_still=True)
co.location = (-10, -12, 3.2); d = Vector((0, 0, 1.4)) - co.location; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = r'C:\dev\game\comparaisons\bus_casa_20261122\apercu_arriere.png'; bpy.ops.render.render(write_still=True)
