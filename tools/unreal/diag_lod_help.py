import unreal
for f in ('set_lods', 'set_lods_with_notification', 'set_lod_reduction_settings',
          'set_lod_build_settings', 'set_lod_group', 'import_lod', 'get_lod_build_settings'):
    fn = getattr(unreal.StaticMeshEditorSubsystem, f, None)
    print('===', f, '===')
    print(fn.__doc__ if fn else 'introuvable')
unreal.SystemLibrary.quit_editor()
