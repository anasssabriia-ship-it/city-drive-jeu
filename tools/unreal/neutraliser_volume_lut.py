# Rend le volume PostProcess_GTA6 coherent avec le chemin reel du jeu :
# - il ne touche plus a la LUT ni a l'occlusion (l'etalonnage vit dans T_Casa_Lut/M_Casa_Rendu,
#   l'occlusion se regle par lumiere.ini) ;
# - il garde bloom, vignette, grain, motion blur et profondeur de champ.
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level('/Game/Maps/Casa')

for a in acteurs.get_all_level_actors():
    if a.get_actor_label() != 'PostProcess_GTA6':
        continue
    s = a.get_editor_property('settings')
    for prop in ('override_color_grading_lut', 'override_ambient_occlusion',
                 'override_ambient_occlusion_intensity', 'override_ambient_occlusion_distance_scale',
                 'override_color_saturation', 'override_color_contrast', 'override_color_gamma',
                 'override_scene_color_tint', 'override_white_balance'):
        try:
            s.set_editor_property(prop, False)
            print('[vol] desactive', prop)
        except Exception as e:
            print('[vol] ', prop, e)
    try:
        s.set_editor_property('color_grading_lut', None)
        print('[vol] LUT remise a zero')
    except Exception as e:
        print('[vol] lut', e)
    a.set_editor_property('settings', s)
    break

les.save_current_level()
unreal.SystemLibrary.quit_editor()
