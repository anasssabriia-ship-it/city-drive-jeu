import unreal
ses = unreal.EditorStaticMeshLibrary
for n in ('SM_I_p35p2y', 'SM_I_zl68tu', 'SM_I_j972vw', 'SM_I_1k49ofv', 'SM_I_19bz6yn'):
    sm = unreal.load_asset('/Game/Casa/Modeles/' + n)
    ns = sm.get_editor_property('nanite_settings')
    unreal.log('[lod] %s lods=%d nanite=%s bornes=%s' % (n, sm.get_num_lods(), ns.get_editor_property('enabled'), sm.get_bounding_box()))
