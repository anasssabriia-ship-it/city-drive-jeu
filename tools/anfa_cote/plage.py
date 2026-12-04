"""Côte devant Anfa Place comme sur la photo de l'utilisateur (resultats_codex/43dd7a92-….png), 2026-11-22 :
plage élargie de 45 m vers la mer devant le mall (là où le sable n'était qu'un ruban), raccordée en biseau aux plages
voisines ; la mer (tools/unreal/mer_maillage.py) est retirée sous cette plage (plage.json « retirer_mer »).
Rivage actuel = courbe 0,5 de assets/map/shore.png (comme la mer). Sorties : plage.json (polygone de la plage ajoutée,
ligne d'eau nouvelle pour les rochers), assets/anfa_cote/plage.glb (sable assets/hank_point/sand.jpg, pente 0,3 m -> -0,45 m).
    python tools/anfa_cote/plage.py   (écrit plage.json)   puis   blender -b -P tools/anfa_cote/plage.py"""
from pathlib import Path
import json, sys
ICI = Path(r'C:\dev\game\tools\anfa_cote'); OUT = Path(r'C:\dev\game\assets\anfa_cote')
ZONE = (-3410, 165, -2267, 731); TRONCON = (-3200, -2660)        # x du tronçon élargi (devant le mall), biseaux de 120 m
LARG = 45.0
try:
    import bpy
    BLENDER = True
except ImportError:
    BLENDER = False
if not BLENDER:
    import numpy as np, shapely
    from PIL import Image
    from skimage import measure
    from shapely.geometry import Polygon, LineString, box, Point
    c = json.load(open(r'C:\dev\game\assets\map\map.json')); r = np.array(Image.open(r'C:\dev\game\assets\map\shore.png'))
    r = r[..., 0] if r.ndim == 3 else r; px = c['size'] / r.shape[0]
    # sous-image de la zone
    i0, i1 = int((ZONE[1] - 200 - c['minZ']) / px), int((ZONE[3] + 200 - c['minZ']) / px)
    j0, j1 = int((ZONE[0] - 200 - c['minX']) / px), int((ZONE[2] + 200 - c['minX']) / px)
    sub = r[i0:i1, j0:j1].astype(float)
    cs = measure.find_contours(sub, 0.5)
    lignes = [np.c_[c['minX'] + (j0 + cc[:, 1] + 0.5) * px, c['minZ'] + (i0 + cc[:, 0] + 0.5) * px] for cc in cs if len(cc) > 20]
    L = max((LineString(l) for l in lignes), key=lambda l: l.intersection(box(*ZONE)).length).intersection(box(ZONE[0] - 150, ZONE[1] - 150, ZONE[2] + 150, ZONE[3] + 150))
    if L.geom_type != 'LineString': L = max(L.geoms, key=lambda g: g.length)
    L = L.simplify(1.0)
    mer_pt = lambda p: r[int((p[1] - c['minZ']) / px), int((p[0] - c['minX']) / px)] > 0.5   # (comme le contour de la mer)
    # décalage vers la mer, pondéré : plein dans le tronçon, biseau de 120 m de part et d'autre
    pts = np.array([L.interpolate(s).coords[0] for s in np.arange(0, L.length, 2.0)])
    T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.c_[-T[:, 1], T[:, 0]]
    for k in range(len(pts)):
        if not mer_pt(pts[k] + N[k] * 15): N[k] = -N[k]
    x = pts[:, 0]; w = np.clip(np.minimum(x - TRONCON[0], TRONCON[1] - x) / 120.0 + 1.0, 0, 1)
    w = np.where((x > TRONCON[0]) & (x < TRONCON[1]), 1.0, np.clip(1 - np.minimum(abs(x - TRONCON[0]), abs(x - TRONCON[1])) / 120.0, 0, 1))
    eau = pts + N * (LARG * w)[:, None]
    from scipy.ndimage import uniform_filter1d
    eau = np.c_[uniform_filter1d(eau[:, 0], 9, mode='nearest'), uniform_filter1d(eau[:, 1], 9, mode='nearest')]
    sel = w > 0.01
    plage = Polygon(list(map(tuple, pts[sel])) + list(map(tuple, eau[sel][::-1]))).buffer(0)
    plage = max(getattr(plage, 'geoms', [plage]), key=lambda g: g.area)
    json.dump(dict(retirer_mer=[list(p) for p in plage.buffer(-0.5).exterior.coords], plage=[list(p) for p in plage.exterior.coords],
                   rive=[list(map(float, p)) for p in pts], eau=[list(map(float, p)) for p in eau],
                   poids=[float(v) for v in w]), open(ICI / 'plage.json', 'w'))
    print('rivage %.0f m ; plage ajoutée %.0f m2' % (L.length, plage.area))
else:
    import bmesh, numpy as np
    d = json.loads((ICI / 'plage.json').read_text()); OUT.mkdir(parents=True, exist_ok=True)
    rive, eau, w = np.array(d['rive']), np.array(d['eau']), np.array(d['poids'])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UV'); K = 6                       # 6 rangées de la rive à l'eau
    rangs = []
    for i in range(len(rive)):
        if w[i] <= 0.01: rangs.append(None); continue
        row = []
        for k in range(K + 1):
            f = k / K; p = rive[i] * (1 - f) + eau[i] * f; h = 0.30 * (1 - f) + (-0.45) * f   # pente vers l'eau
            row.append(bm.verts.new((p[0], -p[1], h)))
        rangs.append(row)
    for a, b in zip(rangs[:-1], rangs[1:]):
        if a is None or b is None: continue
        for k in range(K):
            try: f = bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
            except ValueError: continue
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
            for l in f.loops: l[uv].uv = (l.vert.co.x / 6.0, l.vert.co.y / 6.0)
    me = bpy.data.meshes.new('plage'); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new('plage_sable'); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(r'C:\dev\game\assets\hank_point\sand.jpg')
    m.node_tree.links.new(t.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.95
    me.materials.append(m); bpy.context.collection.objects.link(bpy.data.objects.new('plage', me))
    bpy.ops.export_scene.gltf(filepath=str(OUT / 'plage.glb'), export_format='GLB', export_image_format='JPEG')
    print('PLAGE', len(me.polygons), 'faces')
