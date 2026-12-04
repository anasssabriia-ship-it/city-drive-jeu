"""Les espaces entre le coffee shop et les bâtiments voisins (rangée « Restaurant le ») comblés (2026-11-09,
l'utilisateur : « supprime les espaces entre les bâtiments à côté, si besoin ajoute des murs avec la même texture »).
Les bâtiments de la rangée sont en escalier par rapport à la rue : entre deux voisins, le creux = enveloppe convexe
des deux moins les bâtiments, moins ce qui doit rester libre (escaliers, rampes, affiche, porte du cube blanc et son
passage, terrasse et jardinières du café). Chaque creux devient un volume plein à la texture du voisin le plus bas
(brique ocre ou enduit blanc de la rangée), à la hauteur de ce voisin.
Les modèles proches sont lus tels quels (assets/godot/restaurant_le.glb à sa place edits.json, le café à place.json).
Sortie : plan_comblement.json + comparaisons/cafe_opera_20261109/comblement_plan.png (contrôle) ;
la construction : blender -b --python tools/cafe_corniche/comblement.py -- build
    python3 tools/cafe_corniche/comblement.py            (le plan)"""
import json, sys, os
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
os.chdir(ROOT)
BUILD = 'build' in sys.argv
if not BUILD:
    import cv2
    sys.path.insert(0, str(ROOT / 'tools')); import glb_reader
    from shapely.geometry import Polygon, MultiPoint, box as sbox
    from shapely.ops import unary_union
    X0, Z0, K, NX, NZ = -3462, 808, 4, 84 * 4, 64 * 4
    tall = np.zeros((NZ, NX), np.int32); H = np.zeros((NZ, NX)); libre = np.zeros((NZ, NX), np.uint8); porte = np.zeros((NZ, NX), np.uint8)
    e = json.load(open('assets/godot/edits.json'))
    LIBRE = ('rl_iron', 'rl_wood', 'rl_concrete', 'rl_poster', 'rl_woodstand', 'rl_beige', 'cafe_stair_pierre_beige', 'cafe_stair_nez_pierre',
             'cafe_concrete', 'cafe_soil', 'cafe_steel_noir', 'cafe_glass_terrasse', 'cafe_roof_metal')
    for path, m in (('assets/godot/restaurant_le.glb', [a for a in e['added'] if a.get('name') == 'restaurant_le2'][0]['matrix']),
                    ('assets/cafe_corniche/cafe.glb', json.load(open('assets/cafe_corniche/place.json'))['matrix'])):
        M = np.array(m).reshape(4, 4).T
        for n, parts in glb_reader.read_meshes(path).items():
            for _, pos, idx in parts:
                W = (M @ np.c_[pos, np.ones(len(pos))].T).T[:, :3]
                for tri in (W[idx.reshape(-1, 3)] if idx is not None else W.reshape(-1, 3, 3)):
                    p = ((tri[:, [0, 2]] - [X0, Z0]) * K).astype(np.int32); h = tri[:, 1].max()
                    mk = np.zeros((NZ, NX), np.uint8); cv2.fillConvexPoly(mk, p, 1)
                    if mk.sum() == 0: cv2.polylines(mk, [p], True, 1, 1)
                    if n in ('rl_bank_door', 'rl_bank_front'): porte |= mk
                    if h >= 2.0 and n != 'rl_poster': H = np.where(mk > 0, np.maximum(H, h), H)
                    elif n in ('rl_iron', 'rl_wood', 'rl_woodstand', 'rl_poster', 'cafe_stair_pierre_beige', 'cafe_stair_nez_pierre', 'cafe_concrete', 'cafe_soil'): libre |= mk   # (marches, rampes, affiche, jardinières du café)
    n_, lab = cv2.connectedComponents((H > 2.0).astype(np.uint8), connectivity=4)
    comps = sorted([i for i in range(1, n_) if (lab == i).sum() > 40], key=lambda i: np.nonzero(lab == i)[1].mean())
    def poly(mask):
        cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return unary_union([Polygon((c[:, 0] / K + [X0, Z0]).tolist()).buffer(0) for c in cs if len(c) >= 3])
    B = [poly(lab == i) for i in comps]
    hts = [float(np.percentile(H[lab == i], 50)) for i in comps]
    print('bâtiments (gauche -> droite) :', [(round(b.centroid.x, 1), round(b.centroid.y, 1), round(h, 1)) for b, h in zip(B, hts)])
    tout = unary_union(B).buffer(.05)
    garde = poly(cv2.dilate(libre, np.ones((3, 3), np.uint8))).buffer(.3).union(poly(porte).buffer(1.0))
    TEX = {0: ('ochre', 4.3), 1: ('white', 4.2), 2: ('white', 4.2)}                      # (texture du voisin le plus bas)
    blocs = []
    for k in range(len(B) - 1):
        a, b = B[k], B[k + 1]
        # (entre les deux faces qui se regardent : les 2 coins de chaque bâtiment les plus proches de l'autre)
        from shapely.geometry import Point
        def face_vers(x, y):
            R = list(x.minimum_rotated_rectangle.exterior.coords)[:-1]
            return min([(R[i], R[(i + 1) % 4]) for i in range(4)], key=lambda e: y.distance(Point((np.array(e[0]) + e[1]) / 2)))
        ea, eb = face_vers(a, b), face_vers(b, a)
        # (bande parallèle à la rue, entre l'avant et l'arrière de la face de a qui regarde b : ni sur le trottoir ni
        # dans la cour)
        Dr = np.array([.774, .632]); p0, p1 = np.array(ea[0]), np.array(ea[1])
        bande = Polygon([p0 - Dr * 60, p0 + Dr * 60, p1 + Dr * 60, p1 - Dr * 60]).buffer(0)
        creux = MultiPoint(list(ea) + list(eb)).convex_hull.intersection(bande).difference(tout).difference(garde)
        for g in getattr(creux, 'geoms', [creux]):
            if g.area < 1.5 or g.distance(a) > .6 or g.distance(b) > .6: continue        # (touche les deux voisins)
            g = Polygon(g.exterior).simplify(.15)                                    # (sans trou : le bout d'escalier égaré est recouvert)
            tex, h = TEX.get(k, ('white', 4.2))
            blocs.append({'paire': k, 'tex': tex, 'h': h, 'aire': round(g.area, 1), 'poly': [[round(x, 2), round(z, 2)] for x, z in list(g.exterior.coords)[:-1]]})
    json.dump({'_doc': __doc__.split('\n')[0], 'blocs': blocs}, open(HERE / 'plan_comblement.json', 'w'), indent=1)
    for bl in blocs: print('creux', bl['paire'], bl['tex'], bl['h'], 'm', bl['aire'], 'm²')
    img = np.clip(H / 9 * 255, 0, 255).astype(np.uint8); img = cv2.applyColorMap(img, cv2.COLORMAP_JET); img[H == 0] = (40, 40, 40)
    img[libre > 0] = (90, 90, 90); img[porte > 0] = (255, 255, 255)
    for bl in blocs:
        cv2.fillPoly(img, [((np.array(bl['poly']) - [X0, Z0]) * K).astype(np.int32)], (255, 0, 255) if bl['tex'] == 'ochre' else (230, 230, 230))
    img = cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
    cv2.imwrite('comparaisons/cafe_opera_20261109/comblement_plan.png', img)
else:
    import bpy, bmesh
    from mathutils import Vector
    PL = json.load(open(HERE / 'plan_comblement.json'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    G = lambda x, z, h: Vector((x, -z, h))
    mats = {}
    def mat(tex):
        if tex in mats: return mats[tex]
        m = bpy.data.materials.new('comblement_' + tex); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .9
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(Path.home() / f'mygame/models8/restaurant_le_{tex}.jpg'))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); mats[tex] = m; return m
    bms = {}
    for bl in PL['blocs']:
        bm, uvl = bms.setdefault(bl['tex'], (lambda b: (b, b.loops.layers.uv.verify()))(bmesh.new()))
        P = np.array(bl['poly']); h = bl['h']
        if 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0: P = P[::-1]   # (sens trigonométrique en x, z)
        c = P.mean(0)
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            f = bm.faces.new([bm.verts.new(G(*a, 0)), bm.verts.new(G(*b, 0)), bm.verts.new(G(*b, h)), bm.verts.new(G(*a, h))])
            f.normal_update()
            out = G(*(((a + b) / 2) - c), 0)
            if f.normal.dot(out) < 0: f.normal_flip()
            L = float(np.linalg.norm(b - a)); s0 = float(a @ np.array([.958, -.286]))
            for l, uv in zip(f.loops, [(0, 0), (L / 3, 0), (L / 3, h / 3), (0, h / 3)]): l[uvl].uv = uv
        f = bm.faces.new([bm.verts.new(G(*p, h)) for p in P]); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
        for l in f.loops: l[uvl].uv = (l.vert.co.x / 3, l.vert.co.y / 3)
    for tex, (bm, _) in bms.items():
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new('comblement_' + tex); bm.to_mesh(me); me.materials.append(mat(tex))
        bpy.context.collection.objects.link(bpy.data.objects.new('comblement_' + tex, me))
    for o in bpy.context.scene.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(ROOT / 'assets/cafe_corniche/comblement.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG')
    print('written comblement.glb', len(PL['blocs']), 'blocs')
