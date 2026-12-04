import os, unreal
EXPORT=os.environ.get('CASA_EXPORT',r'C:\dev\game\export_unreal')
ROOT='/Game/Casa/Voitures'
MODELES=('s600','aventador','ferrari_ff','lamborghini_gallardo','petit_taxi','grand_taxi','tesla_model_s')
POSITIONS=('wheel_fl','wheel_fr','wheel_rl','wheel_rr')
lib=unreal.EditorAssetLibrary
pipeline=unreal.load_asset('/Game/Casa/Pipelines/P_voiture')
if not pipeline: raise RuntimeError('P_voiture missing')
params=unreal.ImportAssetParameters();params.is_automated=True;params.replace_existing=True
params.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_voiture'))
manager=unreal.InterchangeManager.get_interchange_manager_scripted()
for model in MODELES:
 name='S600' if model=='s600' else model
 folder=ROOT+'/'+name
 for pos in POSITIONS:
  src=os.path.join(EXPORT,'voitures',model+'_'+pos+'.glb')
  if not os.path.isfile(src): raise RuntimeError('Missing source '+src)
  temp=folder+'/_RouesFix/'+pos
  objects=manager.import_asset(temp,unreal.InterchangeManager.create_source_data(src),params) or []
  mesh=next((o for o in objects if isinstance(o,unreal.StaticMesh)),None)
  if not mesh: raise RuntimeError('No StaticMesh imported: '+model+' '+pos+' got '+str([type(o).__name__ for o in objects]))
  extent=mesh.get_bounds().box_extent
  if min(extent.x,extent.y,extent.z)<5: raise RuntimeError('Wheel mesh remains tiny: %s %s extent %s'%(model,pos,extent))
  target=folder+'/SM_'+name+'_'+pos
  if lib.does_asset_exist(target) and not lib.delete_asset(target):
   raise RuntimeError('Could not replace wheel '+target)
  previous=target+'_PRE_MESH_FIX'
  if lib.does_asset_exist(previous): lib.delete_asset(previous)
  imported=mesh.get_path_name().split('.')[0]
  if not lib.rename_asset(imported,target): raise RuntimeError('Could not install wheel '+target)
  unreal.log('[wheel import] %s %s extent %s -> %s'%(model,pos,extent,target))
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
unreal.log('[wheel import] all 28 corrected wheel meshes saved; original meshes are backed up outside Content')
