import unreal
for expr in ('unreal.StaticMeshEditorSubsystem', 'unreal.EditorStaticMeshLibrary',
             'unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)',
             'unreal.get_engine_subsystem(unreal.StaticMeshEditorSubsystem)'):
    try:
        v = eval(expr)
        unreal.log('[probe] %s -> %r' % (expr, v))
        if v and hasattr(v, 'set_lods'):
            unreal.log('[probe]   set_lods = %r' % v.set_lods)
    except Exception as e:
        unreal.log('[probe] %s ERREUR %s' % (expr, e))
