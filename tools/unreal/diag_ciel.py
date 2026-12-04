import unreal
mat = unreal.load_asset('/Game/Casa/Lumiere/M_Casa_Ciel')
print('[ciel] vector params', unreal.MaterialEditingLibrary.get_vector_parameter_names(mat))
print('[ciel] scalar params', unreal.MaterialEditingLibrary.get_scalar_parameter_names(mat))
print('[ciel] texture params', unreal.MaterialEditingLibrary.get_texture_parameter_names(mat))
unreal.SystemLibrary.quit_editor()
