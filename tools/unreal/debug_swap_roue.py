import unreal
lib=unreal.EditorAssetLibrary
registry=unreal.AssetRegistryHelpers.get_asset_registry()
target='/Game/Casa/Voitures/S600/SM_S600_wheel_fl'
for x in registry.get_assets_by_path('/Game/Casa/Voitures/S600/_RouesFix/wheel_fl',True):
 unreal.log('[wheel debug] temp '+str(x.asset_name)+' '+str(x.asset_class_path.asset_name))
d=lib.find_asset_data(target)
unreal.log('[wheel debug] target class=%s exists=%s'%(str(d.asset_class_path.asset_name),lib.does_asset_exist(target)))
ok=lib.delete_asset(target)
unreal.log('[wheel debug] deleted=%s exists_after=%s'%(ok,lib.does_asset_exist(target)))
for x in registry.get_assets_by_path('/Game/Casa/Voitures/S600/_RouesFix/wheel_fl',True):
 if str(x.asset_class_path.asset_name)=='StaticMesh':
  mesh=x.get_asset();e=mesh.get_bounds().box_extent
  unreal.log('[wheel debug] candidate '+mesh.get_path_name()+' '+str(e))
  result=lib.rename_asset(mesh.get_path_name().split('.')[0],target)
  unreal.log('[wheel debug] rename=%s now=%s'%(result,lib.does_asset_exist(target)))
  break
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
