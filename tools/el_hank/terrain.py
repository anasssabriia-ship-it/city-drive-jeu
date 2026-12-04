"""Grand terrain d'El Hank (intérieur de la boucle de route, terrain.json de l'analyse des chaussées), 2026-11-21 :
surface à 0,22 m (au-dessus des trottoirs des tuiles qui couvrent le terrain, 0,20), 1,5 m en retrait des routes, sans le parking (îlots de stationnement voisins
+ 10 m) ; matériau « sol_elhank » (texture du scan de l'utilisateur ground_vegetation.glb, sol_texture.py), UV en mètres / 2,4.
Sortie assets/el_hank/terrain.glb (coordonnées du monde, repère posé à l'identité).
    blender -b -P tools/el_hank/terrain.py"""
import bpy, bmesh, json
from pathlib import Path
import sys
sys.path.insert(0, r'C:\Users\anass\AppData\Local\Programs\Python\Python311\Lib\site-packages')
import shapely
from shapely.geometry import Polygon
ICI = Path(r'C:\dev\game\tools\el_hank'); OUT = Path(r'C:\dev\game\assets\el_hank'); OUT.mkdir(parents=True, exist_ok=True)
T = Polygon(json.loads((ICI / 'terrain.json').read_text())['terrain']).buffer(-1.5)
parking = Polygon([(-1725, -345), (-1600, -345), (-1600, -275), (-1725, -275)])    # (îlots de stationnement relevés)
T = T.difference(parking.buffer(10)).buffer(0)
T = max(getattr(T, 'geoms', [T]), key=lambda g: g.area)
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UV')
for t in shapely.constrained_delaunay_triangles(T).geoms:
    if not T.buffer(1e-6).contains(t.representative_point()): continue
    vs = [bm.verts.new((x, -z, 0.22)) for x, z in list(t.exterior.coords)[:3]]   # (au-dessus des trottoirs des tuiles, 0,20)
    try: f = bm.faces.new(vs)
    except ValueError: continue
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    for l in f.loops: l[uv].uv = (l.vert.co.x / 2.4, l.vert.co.y / 2.4)
me = bpy.data.meshes.new('sol_elhank'); bm.to_mesh(me); bm.free()
m = bpy.data.materials.new('sol_elhank'); me.materials.append(m)
bpy.context.collection.objects.link(bpy.data.objects.new('sol_elhank', me))
bpy.ops.export_scene.gltf(filepath=str(OUT / 'terrain.glb'), export_format='GLB')
print('TERRAIN %.0f m2, %d triangles' % (T.area, len(me.polygons)))
