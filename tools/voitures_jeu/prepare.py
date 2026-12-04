"""Cinq voitures de l'utilisateur pour la circulation (2026-11-09) : Tesla Model S, Ferrari FF, Lamborghini Gallardo
(amogusstrikesback2, Sketchfab, « CC BY 4.0 », mais extraites du jeu Asphalt 8 de Gameloft : intégrées à la demande de
l'utilisateur, projet privé), Honda Civic Si et Ford Fusion (ActsOfDoge, Sketchfab, licence « Standard »). Sans marques :
  - les petits îlots de géométrie entièrement dans une boîte de logo sont retirés (logos en relief) ;
  - les texels dont la position 3D tombe dans une boîte de logo sont repeints de la couleur qui les entoure (logos peints) ;
  - les plaques (« ASPHALT 8 AIRBORNE ») : la plaque marocaine inventée de tools/taxi_blanc (projection plane).
Boîtes mesurées sur des rendus de face, en mètres dans le repère du fichier : (bout, x0, x1, z0, z1), bout = 'min'
(côté y minimal dans Blender) ou 'max'.
    blender -b --python tools/voitures_jeu/prepare.py [-- nom]   -> assets/cars/<nom>.glb"""
import bpy, bmesh, sys, os
import numpy as np
from pathlib import Path
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[2]; DL = Path('/home/videtics/Téléchargements')
PLAQUE = ROOT / 'assets/taxi_blanc/tex/plaque.png'
CARS = {
 'tesla_model_s': ('tesla_model_s.glb', [('min', -.10, .10, .52, .70), ('max', -.28, .28, .82, 1.04)]),
 'ferrari_ff': ('ferrari_ff.glb', [('min', -.06, .06, .55, .67), ('min', -.09, .09, .37, .53), ('max', -.08, .08, .70, .93)]),
 'lamborghini_gallardo': ('2013_lamborghini_gallardo_lp4-560.glb', [('min', -.07, .07, .47, .61), ('max', -.20, .20, .74, .84)]),
 'honda_civic': ('2012_honda_civic_si.glb', [('min', -.08, .08, .90, 1.01), ('min', -.50, -.24, .83, .91), ('max', -.09, .09, .58, .70)]),
 'ford_fusion': ('2011_ford_fusion.glb', [('min', -.11, .11, 1.03, 1.13), ('max', -.12, .12, .61, .72)]),
}
# écussons sur les côtés (y0, y1, z0, z1 ; des deux côtés, |x| > 0,7 m)
SIDES = {'ferrari_ff': [(-.78, -.48, .62, .82)]}
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for name, (src, boxes) in CARS.items():
    if only and name not in only: continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(DL / src))
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    allv = [o.matrix_world @ v.co for o in ms if 'glow' not in o.name.lower() for v in o.data.vertices]   # (sans les plans de halos, qui dépassent loin)
    Y = {'min': min(v.y for v in allv), 'max': max(v.y for v in allv)}
    # les centres de roues nommées (logos des cache-moyeux) : un disque de 7,5 cm sur la face extérieure
    hubs = []
    for o in ms:
        if 'wheel' in o.name.lower() and 'bone' not in o.name.lower() and len(o.data.vertices) > 50:
            vs = [o.matrix_world @ v.co for v in o.data.vertices]
            c = sum(vs, Vector()) / len(vs); hubs.append((c.x, (min(v.y for v in vs) + max(v.y for v in vs)) / 2, (min(v.z for v in vs) + max(v.z for v in vs)) / 2))
    def pred(X, Yv, Zv, m=0.0):
        r = np.zeros(np.shape(X), bool)
        for end, x0, x1, z0, z1 in boxes:
            r |= (X > x0 - m) & (X < x1 + m) & (Zv > z0 - m) & (Zv < z1 + m) & (np.abs(Yv - Y[end]) < .5)
        for y0, y1, z0, z1 in SIDES.get(name, []):
            r |= (np.abs(X) > .7) & (Yv > y0 - m) & (Yv < y1 + m) & (Zv > z0 - m) & (Zv < z1 + m)
        for hx, hy, hz in hubs:
            r |= (np.hypot(Yv - hy, Zv - hz) < .075 + m) & (np.abs(X) > abs(hx) - .02) & (np.sign(X) == np.sign(hx))
        return r
    def in_box(p, b=None, m=0.0): return bool(pred(np.array(p.x), np.array(p.y), np.array(p.z), m))
    # 1. les logos en relief : îlots entièrement dans une boîte
    isl_faces = 0
    for o in ms:
        if 'licenseplate' in o.name: continue
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); M = o.matrix_world
        seen, kill = set(), []
        for f in bm.faces:
            if f.index in seen: continue
            isl, st = [], [f]; seen.add(f.index)
            while st:
                g = st.pop(); isl.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in seen: seen.add(h.index); st.append(h)
            if len(isl) > 3000: continue
            ps = [M @ v.co for g in isl for v in g.verts]
            if all(in_box(p, None, .01) for p in ps): kill += isl
        if kill: bmesh.ops.delete(bm, geom=list(set(kill)), context='FACES'); bm.to_mesh(o.data); isl_faces += len(set(kill))
        bm.free()
    # 2. les logos peints : texels dans une boîte, repeints de la couleur voisine
    painted = 0; touched = {}
    for o in ms:
        if 'licenseplate' in o.name or not o.data.uv_layers: continue
        M = o.matrix_world; uvl = o.data.uv_layers.active.data
        for p in o.data.polygons:
            c = M @ p.center
            if not in_box(c, None, .15): continue
            mat = o.material_slots[p.material_index].material if o.material_slots else None
            tex = next((n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links)), None) if mat and mat.use_nodes else None
            if not tex: continue
            img = tex.image
            if img.name not in touched:
                W, H = img.size; px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)
                touched[img.name] = (img, px, np.zeros((H, W), bool))
            _, px, mask = touched[img.name]; H, W = mask.shape
            li = list(p.loop_indices)
            for t in range(1, len(li) - 1):
                tri = [li[0], li[t], li[t + 1]]
                uv = np.array([[uvl[k].uv.x * W, uvl[k].uv.y * H] for k in tri])
                P3 = [M @ o.data.vertices[o.data.loops[k].vertex_index].co for k in tri]
                x0_, y0_ = np.floor(uv.min(0)).astype(int); x1_, y1_ = np.ceil(uv.max(0)).astype(int)
                if (x1_ - x0_) * (y1_ - y0_) > 4e6: continue
                xs, ys = np.meshgrid(np.arange(x0_, x1_ + 1) + .5, np.arange(y0_, y1_ + 1) + .5)
                a, b_, c_ = uv; v0, v1 = b_ - a, c_ - a; den = v0[0] * v1[1] - v1[0] * v0[1]
                if abs(den) < 1e-9: continue
                wx, wy = xs - a[0], ys - a[1]
                l1 = (wx * v1[1] - v1[0] * wy) / den; l2 = (v0[0] * wy - wx * v0[1]) / den; l0 = 1 - l1 - l2
                ins = (l0 >= -.01) & (l1 >= -.01) & (l2 >= -.01)
                Pw = [l0[..., None] * np.array(P3[0]) + l1[..., None] * np.array(P3[1]) + l2[..., None] * np.array(P3[2])]
                Pw = Pw[0]
                sel = ins & pred(Pw[..., 0], Pw[..., 1], Pw[..., 2])
                yy, xx = (ys[sel] - .5).astype(int) % H, (xs[sel] - .5).astype(int) % W
                mask[yy, xx] = True
    for img, px, mask in touched.values():
        if not mask.any(): continue
        # la couleur voisine : moyenne d'un anneau de 4 px autour de chaque tache (par composante connexe approchée : globale par tache dilatée)
        m = mask.copy(); ring = np.zeros_like(m)
        d = m.copy()
        for _ in range(4): d = d | np.roll(d, 1, 0) | np.roll(d, -1, 0) | np.roll(d, 1, 1) | np.roll(d, -1, 1)
        ring = d & ~m
        # remplissage progressif depuis le bord (les texels masqués prennent la moyenne de leurs voisins connus)
        known = ~m; out = px.copy()
        for _ in range(200):
            if known.all(): break
            acc = np.zeros_like(out[..., :3]); cnt = np.zeros(m.shape, np.float32)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                k_ = np.roll(known, (dy, dx), (0, 1)); acc += np.where(k_[..., None], np.roll(out[..., :3], (dy, dx), (0, 1)), 0); cnt += k_
            new = (~known) & (cnt > 0)
            out[new, :3] = acc[new] / cnt[new, None]; known |= new
        img.pixels.foreach_set(out.ravel()); img.pack(); painted += int(m.sum())
    # 3. les plaques
    plates = 0
    for o in ms:
        if 'licenseplate' not in o.name: continue
        mat = bpy.data.materials.new('plaque_maroc'); mat.use_nodes = True; bs = mat.node_tree.nodes['Principled BSDF']
        t = mat.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(PLAQUE)); mat.node_tree.links.new(t.outputs['Color'], bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value = .5
        o.data.materials.clear(); o.data.materials.append(mat)
        M = o.matrix_world; vs = [M @ v.co for v in o.data.vertices]
        x0, x1 = min(v.x for v in vs), max(v.x for v in vs); z0, z1 = min(v.z for v in vs), max(v.z for v in vs)
        rear = (sum(v.y for v in vs) / len(vs)) > 0
        uvl = o.data.uv_layers.active.data if o.data.uv_layers else o.data.uv_layers.new().data
        for l in o.data.loops:
            v = M @ o.data.vertices[l.vertex_index].co; u = (v.x - x0) / max(1e-6, x1 - x0)
            uvl[l.index].uv = ((1 - u) if rear else u, (v.z - z0) / max(1e-6, z1 - z0))
        plates += 1
    for o in ms:
        for a_ in list(o.data.color_attributes): o.data.color_attributes.remove(a_)
    for o in bpy.context.scene.objects: o.select_set(True)
    out = ROOT / 'assets/cars' / (name + '.glb')
    bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_image_format='AUTO')
    print('VOITURE', name, ': îlots', isl_faces, 'faces, texels repeints', painted, ', plaques', plates, ',', out.stat().st_size // 1024, 'ko')
