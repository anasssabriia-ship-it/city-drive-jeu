import unreal
from pathlib import Path
mi = unreal.load_asset('/Game/Casa/Materiaux/M_8i8j9i'); par = unreal.load_asset('/Game/Casa/Materiaux/M_Casa_Maitre')
mi.set_editor_property('parent', par); unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
Path(r'C:\dev\game\tools\route_avenue\retour_trottoir.txt').write_text('M_8i8j9i -> ' + mi.get_editor_property('parent').get_path_name(), encoding='utf8')
