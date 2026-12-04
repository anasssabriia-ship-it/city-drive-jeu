"""Coupe propre de notre beige_climatiseurs v5 en x = 25.0 m -> assets/bourgogne4/beige_court.glb.
Conserve l'angle gauche arrondi (16 segs), l'entresol vitre bleu courbe, la faille courbe et la pergola,
et referme proprement le flanc droit en recopiant la facade droite (x = 34.60 m) en x = 25.0 m."""
import bpy, bmesh, sys
from pathlib import Path
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index('--') + 1:]
SRC = a[0]
XC = float(a[1])
DST = a[2]
XD = 34.60


def charger():
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=SRC)
    new = [o for o in bpy.data.objects if o not in avant]
    obs = [o for o in new if o.type == 'MESH']
    for o in obs:
        o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    for o in [o for o in new if o.type != 'MESH']:
        bpy.data.objects.remove(o)
    return obs


bpy.ops.wm.read_factory_settings(use_empty=True)
obs = charger()
for o in obs:
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        plane_co=Vector((XC, 0, 0)),
        plane_no=Vector((1, 0, 0)),
        clear_outer=True,
    )
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    if not o.data.polygons:
        bpy.data.objects.remove(o)

obs = [o for o in bpy.data.objects if o.type == 'MESH']
ys = [v.co.y for o in obs for v in o.data.vertices if abs(v.co.x - XC) < 0.08]
zs = [v.co.z for o in obs for v in o.data.vertices if abs(v.co.x - XC) < 0.08]
YMIN, YMAX, ZMAX = min(ys), max(ys), max(zs)
print(f'COUPE beige_court: x={XC:.2f}, y=[{YMIN:.2f}, {YMAX:.2f}], z_max={ZMAX:.2f}')

# Copy right flank (x > XD - 0.85, facing +X) and translate to x = XC
src = charger()
n_copied = 0
for o in src:
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    garde = {f for f in bm.faces if f.calc_center_median().x > XD - 0.85 and f.normal.x > 0.70}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in garde], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if bm.faces:
        bmesh.ops.translate(bm, vec=Vector((XC - XD, 0, 0)), verts=bm.verts[:])
        for co, no in (
            ((0, YMAX + 0.05, 0), (0, 1, 0)),
            ((0, 0, ZMAX + 0.05), (0, 0, 1)),
            ((0, YMIN - 0.05, 0), (0, -1, 0)),
        ):
            bmesh.ops.bisect_plane(
                bm,
                geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                plane_co=Vector(co),
                plane_no=Vector(no),
                clear_outer=True,
            )
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        n_copied += len(bm.faces)
        bm.to_mesh(o.data)
        o.name = 'flanc_coupe_' + o.name
    else:
        bpy.data.objects.remove(o)
    bm.free()

print(f'FLANC RECOPIE: {n_copied} faces')
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs:
    o.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=DST,
    export_format='GLB',
    use_selection=True,
    export_image_format='JPEG',
    export_image_quality=86,
)
kb = Path(DST).stat().st_size / 1024.0
xs = [v.co.x for o in obs for v in o.data.vertices]
print(f'EXPORTED {DST} | {kb:.1f} KB | X=[{min(xs):.2f}, {max(xs):.2f}]')
