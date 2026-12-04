"""Rendus de contrôle pour l'affinage du quartier populaire (2026-12-02) : façade (ortho), trois-quarts, gros plan
rez-de-chaussée, toit vu d'en haut. Eevee, soleil incliné, ciel clair.
    blender -b --python tools/zone24_affine/rendre.py -- <dossier sortie ABSOLU> <glb> [<glb> ...]
-> <sortie>/<nom>_f.png, _r.png, _rdc.png, _toit.png"""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(a[0]); os.makedirs(OUT, exist_ok=True)
VUES = os.environ.get('VUES', 'f,r,rdc,toit').split(',')
for f in a[1:]:
    nom = os.path.basename(f)[:-4]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.80, 0.85, 0.92, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(f))
    objs = [o for o in sc.objects if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) / 2; t = mx - mn; R = max(t.x, t.y, t.z)
    bpy.ops.mesh.primitive_plane_add(size=R * 6, location=(c.x, c.y, mn.z - 0.01))
    m = bpy.data.materials.new('sol'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (0.55, 0.55, 0.54, 1); sc.objects[-1].data.materials.append(m)
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 3.2; so = bpy.data.objects.new('s', s); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-30))
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    # façade en y = 0 de Blender (z = 0 du glTF), immeuble vers +y -> on regarde depuis -y
    for v in VUES:
        if v == 'f':
            sc.render.resolution_x = 1400; sc.render.resolution_y = int(1400 * min(1.6, max(0.5, t.z / max(t.x, 1))))
            rx, ry = sc.render.resolution_x, sc.render.resolution_y; cam.type = 'ORTHO'; cam.ortho_scale = (max(t.x, t.z * rx / ry) if rx >= ry else max(t.z, t.x * ry / rx)) * 1.05
            co.location = Vector((c.x, mn.y - 30, c.z)); co.rotation_euler = (math.radians(90), 0, 0)
        elif v == 'r':
            sc.render.resolution_x, sc.render.resolution_y = 1200, 900
            d = Vector((-0.75, -1.3, 0.75)).normalized(); cam.type = 'PERSP'; cam.lens = 35; co.location = c + d * R * 1.9
            co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        elif v == 'rdc':
            sc.render.resolution_x, sc.render.resolution_y = 1400, 560
            cam.type = 'ORTHO'; cam.ortho_scale = max(t.x, 1) * 1.02
            zc = mn.z + cam.ortho_scale * 560 / 1400 / 2 - 0.2
            co.location = Vector((c.x, mn.y - 30, zc)); co.rotation_euler = (math.radians(90), 0, 0)
        elif v == 'toit':
            sc.render.resolution_x, sc.render.resolution_y = 1200, 900
            tgt = Vector((c.x, c.y, mx.z - 2.5)); d = Vector((0.35, -0.9, 1.1)).normalized(); cam.type = 'PERSP'; cam.lens = 30
            co.location = tgt + d * max(t.x, t.y) * 1.2; co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, nom + '_' + v + '.png'); bpy.ops.render.render(write_still=True)
    print('RENDU', nom)
