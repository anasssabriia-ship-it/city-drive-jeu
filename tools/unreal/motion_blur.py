# Ajoute le motion blur au PostProcess_GTA6 sans écraser la LUT.
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level('/Game/Maps/Casa')
trouve = False
for a in acteurs.get_all_level_actors():
    if a.get_actor_label() == 'PostProcess_GTA6':
        s = a.get_editor_property('settings')
        for prop, val in (('override_motion_blur_amount', True), ('motion_blur_amount', 0.5)):
            try:
                s.set_editor_property(prop, val)
                print('[mb]', prop, 'ok')
            except Exception as e:
                print('[mb]', prop, 'echec', e)
        a.set_editor_property('settings', s)
        trouve = True
        break
print('[mb] trouve', trouve)
les.save_current_level()
unreal.SystemLibrary.quit_editor()
