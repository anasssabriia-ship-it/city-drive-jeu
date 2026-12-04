"""Station Shell (2026-11-25, l'utilisateur : « 27 station de Shell que tu dois affiner », modèle
agentic_0003_pack_glb_model (3).glb + planche de référence 3d6733aa) : on garde la géométrie du modèle et on le rapproche
de la planche :
  - couleurs franches (jaune Shell, rouge Shell, blanc), downlights lumineux sous l'auvent ;
  - bandeau de l'auvent : bande jaune agrandie (5,30 -> 5,93 m), boudin rouge en vrai cylindre le long des 4 bords ;
  - grandes enseignes à coquille (caisson blanc 1,8 m) au-dessus de l'auvent, avant et angle ;
  - bandeau « Shell SELECT » de la boutique, intérieur de boutique visible derrière la vitrine ;
  - étiquettes V-Power sur les pompes ; piste en béton taché ; totem de prix (7 m) à l'angle avant.
Textures : tools/station_shell/textures.py. Façade (auvent, pompes) vers -Y, boutique vers +Y.
    blender -b --python tools/station_shell/affiner.py   -> assets/station_shell/station_shell.glb"""
import bpy, bmesh, math
from mathutils import Vector
R = 'C:/dev/game/'; T = R + 'assets/station_shell/textures/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R + 'assets/station_shell/source/station_agentic.glb')
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
lin = lambda c: tuple((v / 255) ** 2.2 for v in c)
COUL = {'Shell | sunflower': ((251, 206, 7), 0.35), 'Shell | signal red': ((221, 29, 33), 0.35), 'Porcelain | warm white': ((240, 240, 236), 0.3),
        'Satin aluminium': ((200, 202, 205), 0.3), 'Graphite | frames': ((55, 57, 60), 0.5), 'Concrete | island': ((170, 168, 160), 0.85)}
for m in bpy.data.materials:
    if m.name in COUL and m.use_nodes:
        b = m.node_tree.nodes.get('Principled BSDF')
        if b: b.inputs['Base Color'].default_value = (*lin(COUL[m.name][0]), 1); b.inputs['Roughness'].default_value = COUL[m.name][1]

def mat_img(nom, f, emission=0.0, rough=0.5):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(T + f); t.image.pack()
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if emission:
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emission
    return m
def mat_c(nom, c, rough=0.4, em=0.0):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(c), 1); b.inputs['Roughness'].default_value = rough
    if em: b.inputs['Emission Color'].default_value = (*lin(c), 1); b.inputs['Emission Strength'].default_value = em
    return m
M_JAUNE = bpy.data.materials.get('Shell | sunflower'); M_ROUGE = bpy.data.materials.get('Shell | signal red'); M_BLANC = bpy.data.materials.get('Porcelain | warm white')
M_LUM = mat_c('downlight', (255, 252, 240), 0.2, em=6.0)
for o in bpy.data.objects:
    if o.name.startswith('Downlight | diffuser'): o.data.materials.clear(); o.data.materials.append(M_LUM)

def objet(nom, verts, faces, m, uvs=None):
    me = bpy.data.meshes.new(nom); me.from_pydata(verts, [], faces); me.update(); me.materials.append(m)
    if uvs:
        uv = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for k, li in enumerate(p.loop_indices): uv.data[li].uv = uvs[p.index][k]
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); return o
def boite(nom, x0, x1, y0, y1, z0, z1, m):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 4, 5, 1), (2, 3, 7, 6), (0, 1, 3, 2), (4, 6, 7, 5), (1, 5, 7, 3), (0, 2, 6, 4)]
    return objet(nom, v, f, m)
def panneau(nom, x0, x1, y, z0, z1, m, vers=-1):
    """Rectangle vertical face vers -Y (vers=-1) ou +Y, UV 0..1."""
    v = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    f = [(0, 1, 2, 3)] if vers < 0 else [(1, 0, 3, 2)]
    uv = [[(0, 0), (1, 0), (1, 1), (0, 1)]] if vers < 0 else [[(1, 0), (0, 0), (0, 1), (1, 1)]]
    return objet(nom, v, f, m, uv)

# --- bandeau de l'auvent : jaune agrandi, boudin rouge cylindrique ---
for o in bpy.data.objects:
    if o.name.startswith('Ochre band'):
        for v in o.data.vertices:
            v.co.z = 5.12 if v.co.z < 5.6 else 5.93                  # (2026-11-25) bandeau jaune ~0,8 m comme la planche
    if o.name.startswith('Scarlet nosing'): o.hide_render = True; o.scale = (0, 0, 0)
X, Y, ZR, RR = 11.99, 6.69, 5.04, 0.14
for k, (a, b) in enumerate((((-X, -Y), (X, -Y)), ((X, -Y), (X, Y)), ((X, Y), (-X, Y)), ((-X, Y), (-X, -Y)))):
    a, b = Vector((*a, ZR)), Vector((*b, ZR)); L = (b - a).length
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=RR, depth=L + 2 * RR, location=(a + b) / 2)
    c = bpy.context.object; c.name = 'boudin_rouge_%d' % k; c.rotation_euler = (0, math.pi / 2, math.atan2((b - a).y, (b - a).x)); c.data.materials.append(M_ROUGE)
# --- enseignes à coquille au-dessus de l'auvent ---
M_PECTEN = mat_img('pecten', 'pecten.png', emission=0.6, rough=0.3)
for k, (cx, cy) in enumerate(((0.0, -Y), (X - 1.2, -Y))):
    boite('enseigne_caisson_%d' % k, cx - 0.95, cx + 0.95, cy - 0.05, cy + 0.40, 5.95, 7.85, M_BLANC)
    panneau('enseigne_coquille_%d' % k, cx - 0.85, cx + 0.85, cy - 0.06, 6.05, 7.75, M_PECTEN, -1)
    panneau('enseigne_coquille_ar_%d' % k, cx - 0.85, cx + 0.85, cy + 0.41, 6.05, 7.75, M_PECTEN, +1)
# --- boutique : bandeau SELECT, intérieur ---
M_SELECT = mat_img('shell_select', 'select.png', emission=0.4, rough=0.4)
panneau('bandeau_select', -11.0, 0.0, 9.37, 2.80, 3.38, M_SELECT, -1)
M_INT = mat_img('interieur_boutique', 'interieur.png', emission=0.8, rough=0.8)
panneau('interieur_boutique', -9.5, -0.5, 11.2, 0.3, 2.8, M_INT, -1)
for o in bpy.data.objects:                                                 # vitrine : verre plus clair, laisse voir l'intérieur
    if o.name.startswith('Shop window') or o.name.startswith('Entry door'):
        for m in o.data.materials:
            b = m.node_tree.nodes.get('Principled BSDF') if m and m.use_nodes else None
            if b: b.inputs['Alpha'].default_value = 0.45; m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None; b.inputs['Roughness'].default_value = 0.05
# --- pompes : étiquettes V-Power sur la face rouge ---
M_VP = mat_img('vpower', 'vpower.png', rough=0.4)
for o in [o for o in bpy.data.objects if o.name.startswith('Grade | lower face')]:
    p = [o.matrix_world @ Vector(c) for c in o.bound_box]; x0 = min(q.x for q in p); x1 = max(q.x for q in p); y0 = min(q.y for q in p)
    if x1 - x0 > 0.3: panneau('vpower_%s' % o.name, x0 + 0.05, x1 - 0.05, y0 - 0.006, 0.55, 0.92, M_VP, -1)
# --- piste en béton taché ---
M_PISTE = mat_img('piste_beton', 'piste.png', rough=0.85)
for o in bpy.data.objects:
    if o.name.startswith('Forecourt'):
        o.data.materials.clear(); o.data.materials.append(M_PISTE); me = o.data
        uv = me.uv_layers.active or me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (c.x / 4, c.y / 4)
# --- totem de prix (7 m) à l'angle avant droit ---
M_PRIX = mat_img('totem_prix', 'prix.png', emission=0.5, rough=0.4)
tx, ty = 12.2, -7.0
boite('totem_pied', tx - 0.25, tx + 0.25, ty - 0.25, ty + 0.25, 0.0, 1.0, bpy.data.materials.get('Graphite | frames'))
boite('totem_caisson', tx - 0.75, tx + 0.75, ty - 0.22, ty + 0.22, 1.0, 7.0, M_BLANC)
panneau('totem_face', tx - 0.7, tx + 0.7, ty - 0.23, 1.1, 6.9, M_PRIX, -1)
panneau('totem_dos', tx - 0.7, tx + 0.7, ty + 0.23, 1.1, 6.9, M_PRIX, +1)
boite('totem_bande', tx - 0.76, tx + 0.76, ty - 0.24, ty + 0.24, 6.9, 7.05, M_JAUNE)
# --- (2026-11-25) numéros des pompes (têtes rouges), dalles lumineuses sous l'auvent, coquille à l'angle de la boutique ---
heads = sorted([o for o in bpy.data.objects if o.name.startswith('Dispenser | header')], key=lambda o: (o.matrix_world @ Vector(o.bound_box[0])).x)
for o, num in zip(heads, ('8', '6', '4')):
    p = [o.matrix_world @ Vector(c) for c in o.bound_box]; x0 = min(q.x for q in p); x1 = max(q.x for q in p); y0 = min(q.y for q in p); y1 = max(q.y for q in p)
    xc = (x0 + x1) / 2; M_N = mat_img('pompe_' + num, 'pompe_%s.png' % num, emission=0.5, rough=0.4)
    panneau('numero_%s_av' % num, xc - 0.12, xc + 0.12, y0 - 0.005, 2.28, 2.52, M_N, -1)
    panneau('numero_%s_ar' % num, xc - 0.12, xc + 0.12, y1 + 0.005, 2.28, 2.52, M_N, +1)
for i in range(7):
    for j in range(3):
        xx = -10.0 + i * 3.33; yy = -4.4 + j * 4.4
        me = bpy.data.meshes.new('dalle'); v = [(xx - 0.35, yy - 0.35, 5.06), (xx + 0.35, yy - 0.35, 5.06), (xx + 0.35, yy + 0.35, 5.06), (xx - 0.35, yy + 0.35, 5.06)]
        objet('dalle_lumineuse_%d_%d' % (i, j), v, [(3, 2, 1, 0)], M_LUM)
boite('coquille_boutique_caisson', -11.25, -10.15, 9.25, 9.4, 3.75, 4.85, M_BLANC)
panneau('coquille_boutique', -11.2, -10.2, 9.24, 3.8, 4.8, M_PECTEN, -1)
bpy.ops.export_scene.gltf(filepath=R + 'assets/station_shell/station_shell.glb', export_format='GLB', use_selection=False)
print('STATION OK')
