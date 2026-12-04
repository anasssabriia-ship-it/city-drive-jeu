"""Bourgogne 4 (2026-11-27, tracé 3) : beige_climatiseurs raccourci pour les côtés d'îlot trop courts pour un immeuble entier
(34,6 m) : coupe en x = XC (plan, UV gardées), le bout droit est retiré ; le flanc droit d'origine (faces à x = 34,64 tournées
vers +x : enduit, fenêtres, climatiseurs) est recopié en x = XC, recoupé à la profondeur et à la hauteur gardées. L'angle
gauche (aile en retrait, balcons arrondis, côté gauche) est intact. Repère inchangé.
    blender -b --python tools/bourgogne4/beige_court.py -- <xc> <sortie.glb>"""
import bpy, bmesh, sys
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; XC = float(a[0]); DST = a[1]
SRC = 'C:/dev/game/assets/bourgonne/beige_climatiseurs.glb'; XD = 34.64
def charger():
    avant = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=SRC)
    new = [o for o in bpy.data.objects if o not in avant]; obs = [o for o in new if o.type == 'MESH']
    for o in obs:
        o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
    for o in [o for o in new if o.type != 'MESH']: bpy.data.objects.remove(o)
    return obs
bpy.ops.wm.read_factory_settings(use_empty=True)
obs = charger()
for o in obs:
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((XC, 0, 0)), plane_no=Vector((1, 0, 0)), clear_outer=True)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    if not o.data.polygons: bpy.data.objects.remove(o)
obs = [o for o in bpy.data.objects if o.type == 'MESH']
ys = [v.co.y for o in obs for v in o.data.vertices if abs(v.co.x - XC) < 0.05]; zs = [v.co.z for o in obs for v in o.data.vertices if abs(v.co.x - XC) < 0.05]
YMIN, YMAX, ZMAX = min(ys), max(ys), max(zs)
print('coupe : profondeur %.2f..%.2f, haut %.2f' % (YMIN, YMAX, ZMAX))
src = charger(); n = 0
for o in src:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    garde = set(f for f in bm.faces if f.calc_center_median().x > XD - 0.9 and f.normal.x > 0.85)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in garde], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if bm.faces:
        bmesh.ops.translate(bm, vec=Vector((XC - XD, 0, 0)), verts=bm.verts[:])
        for co, no in (((0, YMAX + 0.05, 0), (0, 1, 0)), ((0, 0, ZMAX + 0.05), (0, 0, 1)), ((0, YMIN - 0.05, 0), (0, -1, 0))):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector(co), plane_no=Vector(no), clear_outer=True)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        n += len(bm.faces); bm.to_mesh(o.data); o.name = 'flanc_coupe_' + o.name
    else: bpy.data.objects.remove(o); bm.free(); continue
    bm.free()
print('flanc recopié :', n, 'faces')
obs = [o for o in bpy.data.objects if o.type == 'MESH']
xs = [v.co.x for o in obs for v in o.data.vertices]
print('BORNES x %.2f..%.2f, %d faces' % (min(xs), max(xs), sum(len(o.data.polygons) for o in obs)))
for o in obs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=90)
print('COURT', DST)
