# Importe la LUT GTA6, configure la texture et l'applique au PostProcessVolume.
import unreal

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
print('[lut] importee')

tex = unreal.load_asset(cible)
for prop, val in (('srgb', False),
                  ('lod_group', unreal.TextureGroup.TEXTUREGROUP_COLOR_LOOKUP_TABLE),
                  ('compression_settings', unreal.TextureCompressionSettings.TC_HDR)):
    try:
        tex.set_editor_property(prop, val)
        print('[lut] texture', prop, 'ok')
    except Exception as e:
        print('[lut] texture', prop, 'echec', e)
unreal.EditorAssetLibrary.save_loaded_asset(tex)

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level('/Game/Maps/Casa')
pp = None
for a in acteurs.get_all_level_actors():
    if a.get_actor_label() == 'PostProcess_GTA6':
        pp = a
        break

if pp is None:
    print('[lut] PostProcess_GTA6 introuvable')
else:
    s = pp.get_editor_property('settings')
    for prop, val in (('override_color_grading_lut', True), ('color_grading_lut', tex)):
        try:
            s.set_editor_property(prop, val)
            print('[lut] ok', prop)
        except Exception as e:
            print('[lut] echec', prop, e)
    pp.set_editor_property('settings', s)
    les.save_current_level()
    print('[lut] niveau sauve')
unreal.SystemLibrary.quit_editor()
