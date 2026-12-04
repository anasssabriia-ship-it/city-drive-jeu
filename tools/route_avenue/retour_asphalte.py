import unreal
from pathlib import Path
mi = unreal.load_asset('/Game/Casa/Materiaux/M_102865n'); par = unreal.load_asset('/Game/Casa/Materiaux/M_Casa_Asphalte')
mi.set_editor_property('parent', par); unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
Path(r'C:\dev\game\tools\route_avenue\retour_asphalte.txt').write_text('M_102865n -> ' + mi.get_editor_property('parent').get_path_name(), encoding='utf8')
