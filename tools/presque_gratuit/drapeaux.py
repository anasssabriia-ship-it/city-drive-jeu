import unreal
for n in ('M_Piscine','M_Margelle'):
    m = unreal.load_asset('/Game/Casa/PresqueGratuit/' + n); m.set_editor_property('used_with_instanced_static_meshes', True); unreal.MaterialEditingLibrary.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m, False)
open(r'C:\dev\game\tools\presque_gratuit\drapeaux.txt','w').write('ok ' + str([unreal.EditorAssetLibrary.does_asset_exist('/Game/Casa/Modeles/' + n) for n in ('SM_Piscine_A','SM_Piscine_B')]))
