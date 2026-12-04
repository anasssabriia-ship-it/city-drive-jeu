import bpy, numpy as np
S = 33.687; Z0 = -0.3144
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\godot\angle_cafe_light.glb')
me = bpy.data.objects['rebuilt'].data
n = len(me.polygons)
nz = np.zeros(n*3); me.polygons.foreach_get('normal', nz); nz = nz.reshape(n, 3)
c = np.zeros(n*3); me.polygons.foreach_get('center', c); c = c.reshape(n, 3)
a = np.zeros(n); me.polygons.foreach_get('area', a)
h = (c[:, 2]-Z0)*S; x = c[:, 0]*S; y = c[:, 1]*S
m = (nz[:, 2] > 0.9) & (h > 0.1) & (h < 2.6) & (y < 1.5) & (y > -15)
hist, e = np.histogram(h[m], bins=50, range=(0, 2.5), weights=a[m]*S*S)
for i in range(50): print('H %.2f %.2f' % (e[i], hist[i]))
