import unreal
lib=unreal.EditorAssetLibrary
for model in ('s600','petit_taxi','grand_taxi','aventador','ferrari_ff','tesla_model_s'):
 asset=lib.load_asset('/Game/Casa/Trafic/SM_'+model)
 if not asset: continue
 for slot in asset.get_editor_property('static_materials'):
  name=str(slot.get_editor_property('material_slot_name'))
  mat=slot.get_editor_property('material_interface')
  unreal.log('[car material] %s slot=%s mat=%s'%(model,name,mat.get_name() if mat else 'None'))
for model in ('S600','aventador','petit_taxi'):
 for pos in ('wheel_fl','wheel_fr','wheel_rl','wheel_rr'):
  asset=lib.load_asset('/Game/Casa/Voitures/'+model+'/SM_'+model+'_'+pos)
  if asset:
   e=asset.get_bounds().box_extent
   unreal.log('[new wheel bounds] %s %s %.2f %.2f %.2f'%(model,pos,e.x,e.y,e.z))
