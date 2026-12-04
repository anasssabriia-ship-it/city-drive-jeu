# Inventorie les volumes de post-traitement de la carte et verifie comment la LUT est referencee.
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level('/Game/Maps/Casa')

tex = unreal.load_asset('/Game/Casa/PostProcess/T_LUT_GTA6')
if tex:
    print('[lut] taille', tex.get_editor_property('export_size_x'), 'x',
          tex.get_editor_property('export_size_y'), '| srgb',
          tex.get_editor_property('srgb'), '| compression',
          tex.get_editor_property('compression_settings'), '| groupe',
          tex.get_editor_property('lod_group'))
else:
    print('[lut] ASSET INTROUVABLE')


def get(obj, *props):
    out = []
    for p in props:
        try:
            out.append(str(obj.get_editor_property(p)))
        except Exception as e:
            out.append('?')
    return out


for a in acteurs.get_all_level_actors():
    v = a.get_component_by_class(unreal.PostProcessVolume)
    if v is None:
        continue
    s = v.get_editor_property('settings')
    prio, unb, blend = get(v, 'priority', 'unbound', 'blend_radius')
    print('[ppv]', a.get_actor_label(), '| prio', prio, '| unbound', unb, '| blend', blend)
    print('      lut:', get(s, 'override_color_grading_lut', 'color_grading_lut',
                           'color_grading_lut_bias', 'color_grading_lut_saturation'))
    print('      rendu:', get(s, 'depth_of_field_enabled', 'depth_of_field_fstop',
                              'depth_of_field_focal_distance', 'motion_blur_amount',
                              'bloom_intensity', 'vignette', 'override_bloom_intensity'))

unreal.SystemLibrary.quit_editor()
