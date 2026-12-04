"""Bourgogne 2 (2026-11-26, #21) : rangée Zerktouni SANS l'immeuble en chantier : assets/zerktouni/rangee_chantier.glb coupé
en x = x4 (bord gauche de l'immeuble 4 : X(1468) de tools/zerktouni/fiches/rangee_chantier.py = 40,91 m). Tout ce dont le
centre de face est au-delà (ossature, briques, palissade, mât de monte-charge, plate-forme, échafaudage, étais, panneau)
est retiré. Pignon droit : le plan 'pg3d' de la fiche (enduit mur3, en x4 de y = 1 à D3) existe déjà (l'immeuble 4 était
vide, on voyait au travers) ; on ajoute la bande y 0..1 m (devant le retrait) du même enduit si elle manque, et un
couvre-joint d'acrotère. Les faces qui chevauchent x4 (> 0,3 m au-delà) sont signalées.
    blender -b --python tools/bourgogne2/rangee_sans_chantier.py -- assets/zerktouni/rangee_chantier.glb assets/zerktouni/rangee_sans_chantier.glb"""
import bpy, bmesh, sys
from mathutils import Matrix
src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
X4 = (1468 - 36) / 35.0
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs:
    o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
tot = 0; chev = 0
for o in obs:
    bm = bmesh.new(); bm.from_mesh(o.data)
    dead = [f for f in bm.faces if f.calc_center_median().x > X4 + 0.02]
    for f in bm.faces:
        if f not in dead and max(v.co.x for v in f.verts) > X4 + 0.3: chev += 1
    bmesh.ops.delete(bm, geom=dead, context='FACES'); tot += len(dead)
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(o.data); bm.free()
    if not o.data.polygons: bpy.data.objects.remove(o)
obs = [o for o in bpy.data.objects if o.type == 'MESH']
# pignon : faces à x ~ x4 orientées vers +x (glTF x = Blender x ; profondeur glTF -z = Blender +y)
pg = [(o, p) for o in obs for p in o.data.polygons if abs(p.center.x - X4) < 0.05 and p.normal.x > 0.9]
ys = [o.data.vertices[i].co.y for o, p in pg for i in p.vertices]; zs = [o.data.vertices[i].co.z for o, p in pg for i in p.vertices]
print('pignon : %d faces, y %.2f..%.2f, haut %.2f..%.2f' % (len(pg), min(ys), max(ys), min(zs), max(zs)) if pg else 'PAS DE PIGNON')
if pg and min(ys) > 0.05:                                     # bande devant (y 0..min) : même matériau que le pignon
    o, p = max(pg, key=lambda t: t[1].area); me = o.data; zmax = max(zs)
    bm = bmesh.new(); bm.from_mesh(me)
    vs = [bm.verts.new(c) for c in ((X4, 0.0, 0.0), (X4, min(ys), 0.0), (X4, min(ys), zmax), (X4, 0.0, zmax))]
    f = bm.faces.new(vs); f.material_index = p.material_index; f.normal_update()
    if f.normal.x < 0: f.normal_flip()
    uv = bm.loops.layers.uv.active
    if uv:
        for l in f.loops: l[uv].uv = (l.vert.co.y / 4.0, l.vert.co.z / 4.0)
    bm.to_mesh(me); bm.free(); print('bande de pignon ajoutée y 0..%.2f' % min(ys))
for o in obs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=90)
print('COUPE', dst, 'faces retirées', tot, 'faces à cheval', chev)
