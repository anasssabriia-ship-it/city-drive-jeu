"""Salle de sport (2026-11-24) : vide le maillage source (1 seul objet, ~2 M triangles) dans un .npz pour l'analyse hors
Blender (scipy) : triangles, sommets (monde), couleur de texture au centre UV de chaque face.
    blender -b --python tools/salle_sport/extraire.py   -> tools/salle_sport/source.npz"""
import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='C:/dev/game/assets/salle_sport/source/salle_sport.glb')
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]; me = o.data; me.calc_loop_triangles()
img = [i for i in bpy.data.images if i.size[0] == 8192][0]
mat = me.materials[0]; bc = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links)]
if bc: img = bc[0].image
W, H = img.size; px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)[:, :, :3]
nv = len(me.vertices); V = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
M = np.array(o.matrix_world); V = V @ M[:3, :3].T + M[:3, 3]
nt = len(me.loop_triangles); T = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
L = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', L); L = L.reshape(-1, 3)
uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
cu = uv[L].mean(1); C = px[np.clip((cu[:, 1] * H).astype(int), 0, H - 1), np.clip((cu[:, 0] * W).astype(int), 0, W - 1)]
np.savez_compressed('C:/dev/game/tools/salle_sport/source.npz', V=V, T=T, C=C)
print('EXTRAIT', nv, 'sommets', nt, 'triangles, texture', img.name, W)
