import unreal
sm = unreal.load_asset('/Game/Casa/Modeles/SM_I_19bz6yn')
set_lods = unreal.EditorStaticMeshLibrary.set_lods
for label, auto, pcts in (('auto', True, (1.0, 0.5, 0.25)),
                          ('manuel', False, (1.0, 0.5, 0.25)),
                          ('2lod', False, (1.0, 0.5))):
    opts = unreal.StaticMeshReductionOptions()
    opts.set_editor_property('auto_compute_lod_screen_size', auto)
    ss = []
    for i, p in enumerate(pcts):
        s = unreal.StaticMeshReductionSettings()
        s.set_editor_property('percent_triangles', p)
        s.set_editor_property('screen_size', 1.0 if i == 0 else 0.5 if i == 1 else 0.25)
        ss.append(s)
    opts.set_editor_property('reduction_settings', ss)
    try:
        r = set_lods(sm, opts)
        unreal.log('[test_lod] %s -> retour %r, lods=%d, tri0=%d' %
                   (label, r, sm.get_num_lods(), sm.get_num_triangles(0)))
    except Exception as e:
        unreal.log('[test_lod] %s ERREUR %s' % (label, e))
