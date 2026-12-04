# Pack MetaRoad (2026-11-24) : textures composées (composer.py, assets/metaroad/*.png) importées dans /Game/Casa/Textures/MetaRoad
# (textures ordinaires, pas virtuelles) puis posées sur nos matériaux :
#   M_102865n (asphalte des routes)  : T_MR_Asphalte_C / _N, teinte 1 (luminosité déjà dans la texture)
#   M_MR_Plaque (nouveau, copie)     : T_MR_Plaque_C / _N, pour les bouche-trous des îlots (SM_ilots_ville_*)
#   M_8i8j9i (trottoirs)             : T_MR_Trottoir_C / _N, teinte 1
# Valeurs d'avant gardées dans tools/metaroad/sauvegarde_materiaux.json (restaurer.py les remet).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/metaroad/appliquer.py
import unreal, json, os
from pathlib import Path
lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; out = []
DOS = '/Game/Casa/Textures/MetaRoad'; SRC = 'C:/dev/game/assets/metaroad/'
taches = []
for n in ('T_MR_Asphalte_C', 'T_MR_Asphalte_N', 'T_MR_Plaque_C', 'T_MR_Plaque_N', 'T_MR_Trottoir_C', 'T_MR_Trottoir_N'):
    t = unreal.AssetImportTask(); t.filename = SRC + n + '.png'; t.destination_path = DOS; t.destination_name = n
    t.automated = True; t.replace_existing = True; t.save = False; taches.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(taches)
tex = {}
for n in ('T_MR_Asphalte_C', 'T_MR_Asphalte_N', 'T_MR_Plaque_C', 'T_MR_Plaque_N', 'T_MR_Trottoir_C', 'T_MR_Trottoir_N'):
    t = unreal.load_asset(DOS + '/' + n)
    t.set_editor_property('virtual_texture_streaming', False); t.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
    if n.endswith('_N'):
        t.set_editor_property('srgb', False); t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        t.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    lib.save_loaded_asset(t, False); tex[n] = t; out.append('texture ' + n)
sv = Path(r'C:\dev\game\tools\metaroad\sauvegarde_materiaux.json')
def etat(mi):
    return dict(tex={v.parameter_info.name.__str__(): v.parameter_value.get_path_name() if v.parameter_value else None for v in mi.get_editor_property('texture_parameter_values')},
                vec={v.parameter_info.name.__str__(): [v.parameter_value.r, v.parameter_value.g, v.parameter_value.b, v.parameter_value.a] for v in mi.get_editor_property('vector_parameter_values')})
asph = unreal.load_asset('/Game/Casa/Materiaux/M_102865n'); trot = unreal.load_asset('/Game/Casa/Materiaux/M_8i8j9i')
if not sv.exists(): sv.write_text(json.dumps({'M_102865n': etat(asph), 'M_8i8j9i': etat(trot)}, indent=1))
if not unreal.load_asset('/Game/Casa/Materiaux/M_MR_Plaque'):
    lib.duplicate_asset('/Game/Casa/Materiaux/M_102865n', '/Game/Casa/Materiaux/M_MR_Plaque')
plaq = unreal.load_asset('/Game/Casa/Materiaux/M_MR_Plaque')
for mi, c, n in ((asph, 'T_MR_Asphalte_C', 'T_MR_Asphalte_N'), (plaq, 'T_MR_Plaque_C', 'T_MR_Plaque_N'), (trot, 'T_MR_Trottoir_C', 'T_MR_Trottoir_N')):
    mel.set_material_instance_texture_parameter_value(mi, 'BaseColorTex', tex[c])
    mel.set_material_instance_texture_parameter_value(mi, 'NormalTex', tex[n])
    mel.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(1, 1, 1, 1))
    mel.set_material_instance_scalar_parameter_value(mi, 'NormalScale', 0.8)
    mel.update_material_instance(mi); lib.save_loaded_asset(mi, False); out.append('materiau ' + mi.get_name())
Path(r'C:\dev\game\tools\metaroad\appliquer.txt').write_text('\n'.join(out), encoding='utf8')
