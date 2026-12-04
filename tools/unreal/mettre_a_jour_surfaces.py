import json
import unreal
path=r'C:\dev\game\export_unreal\manifeste.json'
materials=json.load(open(path,encoding='utf-8'))['materiaux']
lib=unreal.EditorAssetLibrary
mel=unreal.MaterialEditingLibrary
names=('M_102865n','M_8i8j9i','M_ihuu3v')
for name in names:
 asset=lib.load_asset('/Game/Casa/Materiaux/'+name)
 if not asset: raise RuntimeError('Material asset not found: '+name)
 data=materials[name]
 color=data['couleur']
 mel.set_material_instance_vector_parameter_value(asset,'Tint',unreal.LinearColor(color[0],color[1],color[2],1.0))
 mel.set_material_instance_scalar_parameter_value(asset,'Roughness',float(data['roughness']))
 mel.set_material_instance_scalar_parameter_value(asset,'Metalness',float(data['metalness']))
 lib.save_loaded_asset(asset,False)
 unreal.log('[Casa surfaces] '+name+' updated')
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
