"""Analyse d'un module du quartier populaire (affinage 2026-12-02).
    blender -b --python tools/zone24_affine/analyser.py -- <sortie.json> <glb> [<glb> ...]
Pour chaque glb : boîte englobante, pour chaque image utilisée sur des faces de façade AVANT (normale -y Blender) la
correspondance linéaire (x, z) -> (u, v) ajustée aux moindres carrés (+ résidu), les groupes de menuiseries (composantes
connexes par matériau réunies quand leurs boîtes se touchent) avec boîte (x, z, y) et matériaux, et le toit (z du plus
haut plan horizontal large)."""
import bpy, bmesh, sys, os, json
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; res = {}
for f in a[1:]:
    nom = os.path.basename(f)[:-4]
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.abspath(f))
    sc = bpy.context.scene; objs = [o for o in sc.objects if o.type == 'MESH']
    pts = np.array([list(o.matrix_world @ Vector(c)) for o in objs for c in o.bound_box])
    R = dict(bbox=[pts.min(0).tolist(), pts.max(0).tolist()], objets={}, images={}, groupes=[])
    fits = {}
    for o in objs:
        me = o.data; M = o.matrix_world; uvl = me.uv_layers.active
        R['objets'][o.name] = dict(mesh=me.name, mats=[s.material.name if s.material else None for s in o.material_slots], tris=sum(len(p.vertices) - 2 for p in me.polygons))
        for p in me.polygons:
            mat = o.material_slots[p.material_index].material if o.material_slots else None
            if not mat or not mat.use_nodes or uvl is None: continue
            img = next((n.image.name for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None)
            if not img: continue
            nrm = (M.to_3x3() @ p.normal).normalized()
            cle = (img, 'av' if nrm.y < -0.9 else ('g' if nrm.x < -0.9 else ('d' if nrm.x > 0.9 else ('ar' if nrm.y > 0.9 else ('haut' if nrm.z > 0.9 else 'autre')))))
            L = fits.setdefault(cle, [])
            for li in p.loop_indices:
                co = M @ me.vertices[me.loops[li].vertex_index].co; uv = uvl.data[li].uv
                L.append((co.x, co.y, co.z, uv.x, uv.y, o.name, mat.name))
    for (img, side), L in fits.items():
        A = np.array([l[:5] for l in L]); ax = {'av': (0, 2), 'ar': (0, 2), 'g': (1, 2), 'd': (1, 2), 'haut': (0, 1), 'autre': (0, 2)}[side]
        X = np.c_[A[:, ax[0]], A[:, ax[1]], np.ones(len(A))]
        cu, ru, *_ = np.linalg.lstsq(X, A[:, 3], rcond=None); cv, rv, *_ = np.linalg.lstsq(X, A[:, 4], rcond=None)
        err = float(np.abs(X @ cu - A[:, 3]).max() + np.abs(X @ cv - A[:, 4]).max())
        R['images'].setdefault(img, {})[side] = dict(cu=cu.tolist(), cv=cv.tolist(), err=err, n=len(L), y=[float(A[:, 1].min()), float(A[:, 1].max())],
            x=[float(A[:, 0].min()), float(A[:, 0].max())], z=[float(A[:, 2].min()), float(A[:, 2].max())], u=[float(A[:, 3].min()), float(A[:, 3].max())], v=[float(A[:, 4].min()), float(A[:, 4].max())],
            objets=sorted(set(l[5] for l in L)), mats=sorted(set(l[6] for l in L)))
    # menuiseries / éléments non texturés : composantes connexes
    comps = []
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.faces.ensure_lookup_table()
        seen = set()
        for f0 in bm.faces:
            if f0.index in seen: continue
            st = [f0]; seen.add(f0.index); fs = []
            while st:
                fa = st.pop(); fs.append(fa)
                for e in fa.edges:
                    for fb in e.link_faces:
                        if fb.index not in seen: seen.add(fb.index); st.append(fb)
            vs = np.array([list(v.co) for fa in fs for v in fa.verts])
            mats = sorted(set(o.material_slots[fa.material_index].material.name for fa in fs if o.material_slots and o.material_slots[fa.material_index].material))
            comps.append(dict(obj=o.name, mn=vs.min(0).tolist(), mx=vs.max(0).tolist(), mats=mats, nf=len(fs)))
        bm.free()
    R['composantes'] = comps
    res[nom] = R; print('ANALYSE', nom, len(comps))
json.dump(res, open(OUT, 'w'), indent=0)
