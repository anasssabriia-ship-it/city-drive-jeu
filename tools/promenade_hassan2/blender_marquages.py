"""Marquage du boulevard et plateaux rouges (geometrie.json de marquages.py) -> assets/promenade_hassan2/marquages.glb et
plateaux.glb (coordonnées du monde ; repères posés à l'identité). Texture des plateaux : briques rouge sombre et
quadrillage blanc (photo de l'utilisateur), 2 m par répétition.
    blender -b --python tools/promenade_hassan2/blender_marquages.py"""
import bpy, bmesh, json
import numpy as np
from pathlib import Path
import os   # (2026-11-21 : aussi pour El Hank : CASA_MARQ_SRC / CASA_MARQ_OUT)
ICI = Path(os.environ.get('CASA_MARQ_SRC', 'C:/dev/game/tools/promenade_hassan2')); OUT = Path(os.environ.get('CASA_MARQ_OUT', 'C:/dev/game/assets/promenade_hassan2')); OUT.mkdir(parents=True, exist_ok=True)
D = json.loads((ICI / 'geometrie.json').read_text())['geometrie']

def texture_plateau(n=1024):
    rng = np.random.default_rng(5); px = n / 2.0                     # 1024 px pour 2 m
    y, x = np.mgrid[0:n, 0:n] / px                                   # mètres
    bw, bh = 0.20, 0.10                                              # briques 20 x 10 cm, rangs décalés
    row = np.floor(y / bh).astype(int); xs = x + (row % 2) * bw / 2; col = np.floor(xs / bw).astype(int)
    ton = rng.uniform(0.82, 1.12, (row.max() + 2, col.max() + 2))[row, col]
    base = np.stack([0.42 * ton, 0.10 * ton, 0.09 * ton], -1)
    joint = (np.minimum(xs % bw, bw - xs % bw) < 0.008) | (np.minimum(y % bh, bh - y % bh) < 0.008)
    base[joint] = (0.25, 0.08, 0.07)
    base *= rng.uniform(0.93, 1.07, (n, n, 1))
    blanc = (np.minimum(x % 2.0, 2.0 - x % 2.0) < 0.06) | (np.minimum(y % 2.0, 2.0 - y % 2.0) < 0.06)
    base[blanc] = (0.86, 0.85, 0.82)
    img = bpy.data.images.new('plateau_briques', n, n); a = np.ones((n, n, 4), np.float32); a[..., :3] = np.clip(base, 0, 1)
    img.pixels.foreach_set(a.ravel()); img.pack(); return img

def mat(nom, couleur=None, image=None, rugo=.7):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rugo
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = image; m.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = (*couleur, 1)
    return m

def objet(nom, tris, m, sortie):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if callable(m): m = m()
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UV')
    for t in tris:
        vs = [bm.verts.new((v[0], -v[1], v[2])) for v in t]
        try: f = bm.faces.new(vs)
        except ValueError: continue
        for l, v in zip(f.loops, t): l[uv].uv = (v[3], v[4])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    for f in bm.faces:
        f.normal_update()
        if f.normal.z < -0.2: f.normal_flip()
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free(); me.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new(nom, me))
    bpy.ops.export_scene.gltf(filepath=str(sortie), export_format='GLB', export_image_format='JPEG', export_jpeg_quality=90)
    print('ECRIT', sortie, len(me.polygons))

objet('prom_marquage', D['blanc'], lambda: mat('prom_peinture_blanche', (.86, .86, .82), rugo=.6), OUT / 'marquages.glb')
def bitume():
    # texture de la route assombrie comme le matériau des tuiles (M_102865n : teinte 0,40 / 0,42 / 0,45)
    im = bpy.data.images.load('C:/dev/game/assets/textures/road/asphalt.jpg'); px = np.array(im.pixels[:]).reshape(-1, 4)
    px[:, :3] *= (0.72, 0.75, 0.80); im.pixels.foreach_set(px.astype(np.float32).ravel()); im.pack()   # (0,40/0,42/0,45 : trop sombre en jeu)
    return mat('prom_bitume', image=im, rugo=.9)
if D.get('bitume'): objet('prom_terre_plein', D['bitume'], bitume, OUT / 'terre_plein.glb')
objet('prom_plateaux', D['plateau'], lambda: mat('prom_plateau_briques', image=texture_plateau(), rugo=.8), OUT / 'plateaux.glb')
