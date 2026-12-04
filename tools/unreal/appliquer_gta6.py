# Applique les reglages GTA 6 valides (sans la mer) : LUT desaturee, motion blur, DoF, asphalte.
import unreal

# --- 1. LUT ---
png = r'C:\dev\game\assets\postprocess\T_LUT_GTA6.png'
dest = '/Game/Casa/PostProcess'
nom = 'T_LUT_GTA6'
cible = dest + '/' + nom
if unreal.EditorAssetLibrary.does_asset_exist(cible):
    unreal.EditorAssetLibrary.delete_asset(cible)
task = unreal.AssetImportTask()
task.filename = png
task.destination_path = dest
task.destination_name = nom
task.replace_existing = True
task.automated = True
task.save = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
tex = unreal.load_asset(cible)
for prop, val in (('srgb', False),
                  ('lod_group', unreal.TextureGroup.TEXTUREGROUP_COLOR_LOOKUP_TABLE),
                  ('compression_settings', unreal.TextureCompressionSettings.TC_HDR)):
    try:
        tex.set_editor_property(prop, val)
    except Exception as e:
        print('[gta6] lut', prop, e)
unreal.EditorAssetLibrary.save_loaded_asset(tex)
print('[gta6] LUT importee')

# --- 2. PostProcess : LUT + motion blur + DoF ---
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level('/Game/Maps/Casa')
for a in acteurs.get_all_level_actors():
    if a.get_actor_label() == 'PostProcess_GTA6':
        s = a.get_editor_property('settings')
        s.set_editor_property('override_color_grading_lut', True)
        s.set_editor_property('color_grading_lut', tex)
        s.set_editor_property('override_motion_blur_amount', True)
        s.set_editor_property('motion_blur_amount', 1.0)
        for prop, val in (
            ('override_depth_of_field_enabled', True),
            ('depth_of_field_enabled', True),
            ('override_depth_of_field_fstop', True),
            ('depth_of_field_fstop', 5.6),
            ('override_depth_of_field_focal_distance', True),
            ('depth_of_field_focal_distance', 450.0),
            ('override_depth_of_field_near_transition_region', True),
            ('depth_of_field_near_transition_region', 0.45),
            ('override_depth_of_field_far_transition_region', True),
            ('depth_of_field_far_transition_region', 0.55),
            ('override_depth_of_field_focus_region', False),
        ):
            try:
                s.set_editor_property(prop, val)
                print('[gta6] ok', prop)
            except Exception as e:
                print('[gta6] echec', prop, e)
        a.set_editor_property('settings', s)
        break
les.save_current_level()
print('[gta6] postprocess sauve')

# --- 3. Asphalte : plus clair et plus brillant ---
mel = unreal.MaterialEditingLibrary
mi = unreal.load_asset('/Game/Casa/Materiaux/M_102865n')
mel.set_material_instance_scalar_parameter_value(mi, 'NormalScale', .55)
mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', .65)
mel.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(.52, .53, .55, 1))
mel.update_material_instance(mi)
unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
print('[gta6] asphalte: roughness 0.65, teinte (0.52 0.53 0.55)')

unreal.SystemLibrary.quit_editor()
