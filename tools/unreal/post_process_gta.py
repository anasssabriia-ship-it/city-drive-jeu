# Post Process Volume inspiré du concept GTA 6 (teal-orange, bloom, vignette, grain).
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level('/Game/Maps/Casa')

for a in acteurs.get_all_level_actors():
    if a.get_actor_label() == 'PostProcess_GTA6':
        acteurs.destroy_actor(a)

pp = acteurs.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(-250000.0, 30000.0, 0.0), unreal.Rotator(0, 0, 0))
pp.set_actor_label('PostProcess_GTA6')
pp.set_editor_property('unbound', True)
pp.set_editor_property('blend_weight', 1.0)
s = pp.get_editor_property('settings')

def regle(nom, valeur):
    try:
        s.set_editor_property('override_' + nom, True)
        s.set_editor_property(nom, valeur)
        print('[pp] ok', nom)
    except Exception as e:
        print('[pp] echec', nom, e)

regle('color_saturation', unreal.Vector4(1.05, 1.05, 1.05, 1.0))
regle('color_contrast', unreal.Vector4(1.10, 1.10, 1.10, 1.0))
regle('color_gamma', unreal.Vector4(0.95, 0.95, 0.95, 1.0))
regle('color_gain', unreal.Vector4(1.05, 1.00, 0.95, 1.0))
regle('color_offset', unreal.Vector4(0.0, 0.0, 0.02, 0.0))
regle('bloom_intensity', 0.8)
regle('vignette_intensity', 0.4)
regle('scene_fringe_intensity', 0.2)
regle('film_grain_intensity', 0.1)
regle('auto_exposure_min_brightness', 0.5)
regle('auto_exposure_max_brightness', 2.0)
regle('ambient_occlusion_intensity', 0.6)
regle('motion_blur_amount', 0.5)

pp.set_editor_property('settings', s)
les.save_current_level()
print('[pp] niveau sauvé')
unreal.SystemLibrary.quit_editor()
