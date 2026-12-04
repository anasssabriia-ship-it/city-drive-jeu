import unreal

tex = unreal.load_asset('/Game/Casa/PostProcess/T_LUT_GTA6')
print('[lut] srgb', tex.get_editor_property('srgb'))
try:
    print('[lut] lod_group', tex.get_editor_property('lod_group'))
except Exception as e:
    print('[lut] lod_group err', e)
try:
    print('[lut] compression', tex.get_editor_property('compression_settings'))
except Exception as e:
    print('[lut] compression err', e)

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level('/Game/Maps/Casa')
for a in acteurs.get_all_level_actors():
    if a.get_actor_label() == 'PostProcess_GTA6':
        s = a.get_editor_property('settings')
        try:
            lut = s.get_editor_property('color_grading_lut')
            print('[lut] pp lut', lut.get_name() if lut else None)
        except Exception as e:
            print('[lut] pp lut err', e)
        break
unreal.SystemLibrary.quit_editor()
