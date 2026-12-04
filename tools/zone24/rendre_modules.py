"""Vignettes des modules du quartier populaire (zone #24, Bourgogne) pour la liste illustrée (2026-11-30) :
pour chaque glb donné, rendu Eevee trois-quarts avant + élévation de face, sol clair, soleil incliné.
    blender -b --python tools/zone24/rendre_modules.py -- <dossier sortie> <glb> [<glb> ...]
-> <sortie>/<nom>_r.png (trois-quarts), <nom>_f.png (face)"""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; os.makedirs(OUT, exist_ok=True)
for f in a[1:]:
    nom = os.path.basename(f)[:-4]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 720, 540; sc.render.film_transparent = False
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.92, 0.93, 0.95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
    bpy.ops.import_scene.gltf(filepath=f)
    objs = [o for o in sc.objects if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) / 2; t = mx - mn; R = max(t.x, t.y, t.z)
    bpy.ops.mesh.primitive_plane_add(size=R * 6, location=(c.x, c.y, mn.z - 0.01))
    m = bpy.data.materials.new('sol'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (0.75, 0.75, 0.74, 1); sc.objects[-1].data.materials.append(m)
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 3.5; so = bpy.data.objects.new('s', s); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(35))
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    # glTF importé : façade du module en z = 0 du glTF = y = 0 de Blender, immeuble vers +y (glTF -z) -> on regarde depuis -y
    for suf, d, ortho in (('r', Vector((-0.75, -1.3, 0.75)), False), ('f', Vector((0, -1, 0.12)), True)):
        d.normalize()
        if ortho: cam.type = 'ORTHO'; cam.ortho_scale = max(t.x, t.z) * 1.15; co.location = c + d * R * 3
        else: cam.type = 'PERSP'; cam.lens = 35; co.location = c + d * R * 1.9
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, nom + '_' + suf + '.png'); bpy.ops.render.render(write_still=True)
    print('RENDU', nom)
