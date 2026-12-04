# Réimporte T_MR_Trottoir_C (béton du modèle, taches gardées, 2,57 x plus clair que l'asphalte comme dans le modèle).
import unreal
from pathlib import Path
lib = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
t = unreal.AssetImportTask(); t.filename = 'C:/dev/game/assets/trottoir_jaune/T_MR_Trottoir_C.png'; t.destination_path = '/Game/Casa/Textures/MetaRoad'
t.destination_name = 'T_MR_Trottoir_C'; t.automated = True; t.replace_existing = True; at.import_asset_tasks([t])
x = unreal.load_asset('/Game/Casa/Textures/MetaRoad/T_MR_Trottoir_C'); x.set_editor_property('virtual_texture_streaming', False)
x.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD); lib.save_loaded_asset(x, False)
Path(r'C:\dev\game\tools\trottoir_jaune\reimport_trottoir.txt').write_text('ok %s' % x.blueprint_get_size_x(), encoding='utf8')
# (2026-11-27, « toujours lisse ») relief du béton plus marqué
mel = unreal.MaterialEditingLibrary; t = unreal.load_asset('/Game/Casa/Materiaux/M_8i8j9i')
mel.set_material_instance_scalar_parameter_value(t, 'NormalScale', 1.6); mel.update_material_instance(t); lib.save_loaded_asset(t, False)
