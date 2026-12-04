# Îlots de la terrasse : bornes en mètres (repère du modèle x33.687, z depuis le sol de la terrasse), couleur moyenne.
import bpy, bmesh, json, os
import numpy as np
S = 33.687
out = r'C:\dev\game\tools\terrasse_aria'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\godot\angle_cafe_light.glb')
o = bpy.data.objects['rebuilt']; me = o.data
img = bpy.data.images['c_net']; W, H = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
uv = me.uv_layers.active.data
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
uvl = bm.loops.layers.uv.active
comp = [-1]*len(bm.verts); n = 0
for v in bm.verts:
    if comp[v.index] >= 0: continue
    pile = [v]; comp[v.index] = n
    while pile:
        a = pile.pop()
        for e in a.link_edges:
            b = e.other_vert(a)
            if comp[b.index] < 0: comp[b.index] = n; pile.append(b)
    n += 1
co = np.array([v.co[:] for v in bm.verts])
comp = np.array(comp)
Z0 = -0.3144
res = []
# couleurs par face
fcol = {}
for f in bm.faces:
    c = comp[f.verts[0].index]
    u = sum(l[uvl].uv.x for l in f.loops)/len(f.loops); w = sum(l[uvl].uv.y for l in f.loops)/len(f.loops)
    x = int(min(W-1, max(0, u*W))); y = int(min(H-1, max(0, w*H)))
    a = f.calc_area()
    s = fcol.setdefault(c, [0, 0, 0, 0, 0]); s[0] += px[y, x, 0]*a; s[1] += px[y, x, 1]*a; s[2] += px[y, x, 2]*a; s[3] += a; s[4] += 1
for c in range(n):
    m = comp == c
    p = co[m]; mn = p.min(0); mx = p.max(0)
    if mx[2] > -0.14 or mn[2] < Z0 - 0.003: continue      # au-dessus de l'auvent / sous le sol
    if mn[1] > 0.0: continue                               # derrière (intérieur arrière)
    s = fcol.get(c, [0, 0, 0, 1, 0])
    res.append({'id': int(c), 'nv': int(m.sum()), 'nf': s[4],
                'c': [round(float(v)*S, 3) for v in (p[:, 0].mean(), p[:, 1].mean())],
                'min': [round(float(v), 3) for v in ((mn[0])*S, mn[1]*S, (mn[2]-Z0)*S)],
                'max': [round(float(v), 3) for v in ((mx[0])*S, mx[1]*S, (mx[2]-Z0)*S)],
                'rgb': [round(s[i]/max(s[3], 1e-12), 3) for i in range(3)]})
json.dump({'S': S, 'Z0': Z0, 'iles': res}, open(os.path.join(out, 'iles_terrasse.json'), 'w'), indent=0)
np.save(os.path.join(out, 'composantes.npy'), comp)
print('TERRASSE', len(res), 'iles sur', n)
