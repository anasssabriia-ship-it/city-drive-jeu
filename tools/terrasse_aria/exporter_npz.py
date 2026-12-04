# Exporte le maillage du café en mètres (x, y, h au-dessus du sol de terrasse) + UV + composantes, pour l'analyse numpy.
import bpy, numpy as np
S = 33.687; Z0 = -0.3144
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\godot\angle_cafe_light.glb')
me = bpy.data.objects['rebuilt'].data
me.calc_loop_triangles()
nv = len(me.vertices); v = np.zeros(nv*3); me.vertices.foreach_get('co', v); v = v.reshape(nv, 3)
nt = len(me.loop_triangles); t = np.zeros(nt*3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(nt, 3)
tl = np.zeros(nt*3, dtype=np.int64); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(nt, 3)
uv = np.zeros(len(me.loops)*2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
tp = np.zeros(nt, dtype=np.int64); me.loop_triangles.foreach_get('polygon_index', tp)
m = np.c_[v[:, 0]*S, v[:, 1]*S, (v[:, 2]-Z0)*S]
img = bpy.data.images['c_net']; W, H = img.size
px = (np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)[:, :, :3]*255).astype(np.uint8)
np.savez_compressed(r'C:\dev\game\tools\terrasse_aria\cafe_m.npz', v=m, t=t, uvt=uv[tl], poly=tp, tex=px, comp=np.load(r'C:\dev\game\tools\terrasse_aria\composantes.npy'))
print('OK', nv, nt)
