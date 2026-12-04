# Rendu Blender des seuls îlots candidats de l'auvent (couleur au hasard par îlot) : dessus, face, côtés, dessous.
import bpy, bmesh, json, os, sys, math, random
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
S = 33.687; Z0 = -0.3144
iles = set(int(k) for k in json.load(open(r'C:\dev\game\tools\bache_aria\iles_auvent.json')))
comp = np.load(r'C:\dev\game\tools\terrasse_aria\comp_glb.npy')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\godot\angle_cafe_light.glb.avant_terrasse')
o = bpy.data.objects['rebuilt']; me = o.data
garde = np.isin(comp[:len(me.vertices)], list(iles))
mode = argv[1] if len(argv) > 1 else 'iles'
if mode == 'iles':
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not garde[v.index]], context='VERTS'); bm.to_mesh(me); bm.free()
    ca = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = ca
    # couleur par îlot : recalcul des composantes sur le maillage réduit
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    cols = [0.0]*(len(me.vertices)*4); vu = set()
    for v in bm.verts:
        if v.index in vu: continue
        r, g, b_ = random.random(), random.random(), random.random(); pile = [v]; vu.add(v.index)
        while pile:
            a = pile.pop(); cols[a.index*4:a.index*4+4] = [r, g, b_, 1]
            for e in a.link_edges:
                w = e.other_vert(a)
                if w.index not in vu: vu.add(w.index); pile.append(w)
    ca.data.foreach_set('color', cols); bm.free()
for ob in list(bpy.data.objects):
    if ob.parent is None: ob.scale = (S, S, S); ob.location = (0, 0, -Z0*S)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'VERTEX' if mode == 'iles' else 'TEXTURE'
sc.render.resolution_x = 1800; sc.render.resolution_y = 1100
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
def vue(nom, p, t, ortho=None):
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho: cam.data.ortho_scale = ortho
    else: cam.data.lens = 24
    cam.location = p; cam.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_start = 0.05; cam.data.clip_end = 200
    sc.render.filepath = os.path.join(OUT, nom + '.png'); bpy.ops.render.render(write_still=True)
vue('dessus', (0, -7, 30), (0, -6.99, 0), 34)
vue('face', (0, -40, 4.5), (0, 0, 4.5), 34)
vue('cote_g', (-40, -6, 4.5), (0, -6, 4.5), 22)
vue('dessous', (0, -9, 0.5), (0, -9, 6), None)
vue('persp2', (16, -24, 11), (2, -9, 4.5), None)
vue('face_pres', (0, -24, 4.2), (0, -10, 4.8), None)
vue('persp', (-14, -26, 9), (0, -8, 4), None)
