"""Export retraced road markings polygons from marquages_polys.json to a clean GLB
in exact Unreal/Casa world coordinates (same convention as tools/promenade_hassan2/blender_marquages.py:
Blender (x, -y, z) -> glTF (x, z, y) with +Z up -> Y up!)."""
import bpy, bmesh, json, sys
from pathlib import Path
from mathutils.geometry import tessellate_polygon

IN_JSON = Path(sys.argv[sys.argv.index('--') + 1])
OUT_GLB = Path(sys.argv[sys.argv.index('--') + 2])

D = json.loads(IN_JSON.read_text(encoding='utf8'))
z = float(D['z_marq'])
polys = D['polys']

bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new()
uv = bm.loops.layers.uv.new('UVMap')

tri_count = 0
for item in polys:
    ext = item['ext']
    holes = item.get('holes', [])
    rings = [[(p[0], -p[1], z) for p in ext]]
    for h in holes:
        if len(h) >= 3:
            rings.append([(p[0], -p[1], z) for p in h])
    # Flat list of all vertices across rings for tessellate_polygon
    flat_pts = [pt for ring in rings for pt in ring]
    tris = tessellate_polygon(rings)
    for a, b, c in tris:
        pa, pb, pc = flat_pts[a], flat_pts[b], flat_pts[c]
        # Ensure +Z upward winding
        cross_z = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0])
        if abs(cross_z) < 1e-7:
            continue
        if cross_z < 0:
            pb, pc = pc, pb
        va = bm.verts.new(pa)
        vb = bm.verts.new(pb)
        vc = bm.verts.new(pc)
        try:
            f = bm.faces.new((va, vb, vc))
            for l in f.loops:
                l[uv].uv = (l.vert.co.x * 0.2, l.vert.co.y * 0.2)
            tri_count += 1
        except ValueError:
            pass

bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
me = bpy.data.meshes.new('markings_white_quartiers_modifies')
bm.to_mesh(me)
bm.free()

mat = bpy.data.materials.new('M_r8jhh8')
mat.use_nodes = True
bsdf = mat.node_tree.nodes['Principled BSDF']
bsdf.inputs['Base Color'].default_value = (0.88, 0.88, 0.85, 1.0)
bsdf.inputs['Roughness'].default_value = 0.65
me.materials.append(mat)

obj = bpy.data.objects.new('markings_white_quartiers_modifies', me)
bpy.context.collection.objects.link(obj)

OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT_GLB), export_format='GLB', export_normals=True, export_texcoords=True)
print(f"EXPORTED GLB: {OUT_GLB} ({tri_count} tris, {OUT_GLB.stat().st_size/1024:.1f} KB)")
