"""La rue latérale au pied de l'Opéra transformée en trottoir (2026-11-09, l'utilisateur, en marron : « à côté de
l'Opéra supprime cette rue et transforme-la en trottoir ») : le tronçon entre les deux murs blancs, de la corniche au
bout des murs (~30 m) ; le reste de la rue vers le sud-ouest devient une impasse.
- la chaussée de la tuile (tile_-4_-1, maillages *roads*) dans le tronçon : l'union de ses triangles ;
- par-dessus, une dalle de trottoir de 15 cm (maillage nommé « sidewalks » : le jeu lui donne la texture des trottoirs
  de la ville, retexture CITY.textures dans src/main.js) et sa bordure ;
- zone.json : closedRoads (plus de circulation), clearProps (rien de la carte posé sur l'ancienne chaussée).
    python3 tools/opera_rue_trottoir.py            (le plan : assets/opera_rue_trottoir/plan.json, zone.json)
    blender -b --python tools/opera_rue_trottoir.py -- build"""
import json, sys, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / 'assets/opera_rue_trottoir'; OUT.mkdir(exist_ok=True)
if 'build' not in sys.argv:
    import numpy as np
    sys.path.insert(0, str(ROOT / 'tools')); import glb_reader
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    Q = Polygon([(-3449.6, 876.5), (-3430.9, 879.6), (-3469.0, 916.1), (-3478.3, 912.2)])   # (le tronçon, lu sur la vue de haut)
    tris = []
    for n, parts in glb_reader.read_meshes(str(ROOT / 'assets/casablanca_tiles/tile_-4_-1.glb')).items():
        if 'roads' not in n: continue
        for _, pos, idx in parts:
            for t in (pos[idx.reshape(-1, 3)] if idx is not None else pos.reshape(-1, 3, 3)):
                p = Polygon(t[:, [0, 2]])
                if p.area > .01 and p.intersects(Q): tris.append(p.buffer(.02))
    U = unary_union(tris).intersection(Q.buffer(3)).buffer(.25).simplify(.1)
    U = max(getattr(U, 'geoms', [U]), key=lambda g: g.area)
    r2 = lambda P: [[round(float(x), 2), round(float(z), 2)] for x, z in P]
    poly = r2(list(U.exterior.coords)[:-1])
    json.dump({'_doc': __doc__.split('\n')[0], 'dalle': poly}, open(OUT / 'plan.json', 'w'), indent=1)
    zone = r2(list(U.buffer(.5).convex_hull.exterior.coords)[:-1])
    json.dump({'_doc': 'tools/opera_rue_trottoir.py : la rue au pied de l\'Opéra devenue trottoir', 'replace': [],
               'closedRoads': [zone], 'clearProps': [r2(list(U.exterior.coords)[:-1])]}, open(OUT / 'zone.json', 'w'))
    print('dalle', len(poly), 'sommets,', round(U.area, 1), 'm²')
else:
    import bpy, bmesh
    from mathutils import Vector
    P = json.load(open(OUT / 'plan.json'))['dalle']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    G = lambda x, z, h: Vector((x, -z, h)); H = .15
    bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
    import numpy as np
    A = np.array(P); area = 0.5 * np.sum(A[:, 0] * np.roll(A[:, 1], -1) - np.roll(A[:, 0], -1) * A[:, 1])
    if area < 0: P = P[::-1]
    top = bm.faces.new([bm.verts.new(G(x, z, H)) for x, z in P]); top.normal_update()
    if top.normal.z < 0: top.normal_flip()
    for l in top.loops: l[uv].uv = (l.vert.co.x / 2, l.vert.co.y / 2)
    c = A.mean(0)
    for i in range(len(P)):
        a, b = P[i - 1], P[i]
        f = bm.faces.new([bm.verts.new(G(*a, -.05)), bm.verts.new(G(*b, -.05)), bm.verts.new(G(*b, H)), bm.verts.new(G(*a, H))])
        f.normal_update()
        if f.normal.dot(G(*(((np.array(a) + b) / 2) - c), 0)) < 0: f.normal_flip()
        L = float(np.linalg.norm(np.subtract(b, a)))
        for l, t in zip(f.loops, [(0, 0), (L / 2, 0), (L / 2, .1), (0, .1)]): l[uv].uv = t
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new('sidewalks'); bm.to_mesh(me)
    m = bpy.data.materials.new('sidewalks'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.55, .54, .52, 1)
    me.materials.append(m); o = bpy.data.objects.new('sidewalks', me); bpy.context.collection.objects.link(o)
    o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / 'trottoir.glb'), export_format='GLB', use_selection=True)
    print('written trottoir.glb')
