import unreal
models=('S600','aventador','ferrari_ff','lamborghini_gallardo','petit_taxi','grand_taxi','tesla_model_s')
for model in models:
 folder='/Game/Casa/Voitures/'+model
 unreal.log('[wheel audit] '+model)
 for pos in ('fl','fr','rl','rr'):
  a=unreal.EditorAssetLibrary.load_asset(folder+'/SM_'+model+'_wheel_'+pos)
  if not a:
   unreal.log('[wheel audit] missing '+model+' '+pos); continue
  b=a.get_bounds()
  mats=a.get_editor_property('static_materials')
  unreal.log('[wheel audit] %s %s origin=%s extent=%s slots=%d' % (model,pos,b.origin,b.box_extent,len(mats)))
