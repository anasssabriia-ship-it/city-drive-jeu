"""Modèle de base de l'utilisateur (2026-11-25 : « ce modèle c'est la base, il lui manque que la texture »,
agentic_0003_pack_glb_model (2).glb -> assets/immeubles_residence_v6/source/base_agentic.glb) : textures posées sur sa
géométrie (fenêtres, volets, corniches, auvent déjà modélisés), UV en mètres (1 tuile = 4 m : jamais d'étirement).
Enduits tirés des planches de l'utilisateur (assets/zone24/base_agentic/enduit_*.jpg, tuile sans couture). 3 variantes :
  beige : murs enduit beige, rez-de-chaussée enduit ocre, volets bruns ;
  blanc : murs blanc cassé, rez-de-chaussée gris, volets vert-de-gris ;
  ocre  : murs ocre, rez-de-chaussée beige, volets rouge brun foncé.
    blender -b --python tools/zone24/base_agentic.py   -> assets/zone24/base_agentic/base_{beige,blanc,ocre}.glb"""
import bpy, bmesh
R = 'C:/dev/game/'; T = R + 'assets/zone24/base_agentic/'
VAR = {'beige': ('enduit_beige', 'enduit_ocre', (0.40, 0.24, 0.14)),
       'blanc': ('enduit_blanc', 'enduit_gris', (0.36, 0.43, 0.40)),
       'ocre': ('enduit_ocre', 'enduit_beige', (0.42, 0.17, 0.12))}
lin = lambda c: tuple(v ** 2.2 for v in c)
for var, (mur, rdc, volet) in VAR.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=R + 'assets/immeubles_residence_v6/source/base_agentic.glb')
    def m_tex(nom, img, rough=0.9):
        m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(T + img + '.jpg'); t.image.pack()
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; return m
    def m_col(nom, c, rough=0.6):
        m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*lin(c), 1); b.inputs['Roughness'].default_value = rough; return m
    REMPL = {'Chalk limewash': m_tex('mur_' + var, mur), 'Exposed render': m_tex('enduit_use_' + var, 'enduit_gris'),
             'Faded oxblood paint': m_tex('rdc_' + var, rdc), 'Terrace screed': m_tex('terrasse_' + var, 'beton_soubassement'),
             'Sun-bleached oxide shutters': m_col('volets_' + var, volet, 0.55)}
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        me = o.data; touche = False
        for i, m in enumerate(me.materials):
            if m and m.name in REMPL: me.materials[i] = REMPL[m.name]; touche = True
        if not touche: continue
        mw = o.matrix_world; R3 = mw.to_3x3()
        bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
        for f in bm.faces:
            mm = me.materials[f.material_index]
            if not mm or mm.name.split('_')[0] not in ('mur', 'enduit', 'rdc', 'terrasse'): continue
            n = (R3 @ f.normal).normalized(); ax = max(range(3), key=lambda k: abs(n[k]))
            for l in f.loops:
                p = mw @ l.vert.co
                l[uvl].uv = ((p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y))
                l[uvl].uv = (l[uvl].uv[0] / 4, l[uvl].uv[1] / 4)
        bm.to_mesh(me); bm.free()
    bpy.ops.export_scene.gltf(filepath=T + 'base_%s.glb' % var, export_format='GLB', use_selection=False)
    print('BASE', var)
print('BASE OK')
