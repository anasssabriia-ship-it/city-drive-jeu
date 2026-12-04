import unreal
models=('car_lite','aventador','petit_taxi','grand_taxi','s600','tesla_model_s','ferrari_ff','lamborghini_gallardo')
for n in models:
 a=unreal.EditorAssetLibrary.load_asset('/Game/Casa/Trafic/SM_'+n)
 if a:
  b=a.get_bounds();e=b.box_extent;o=b.origin
  unreal.log('[body bounds] '+n+' origin=%s extent=%s'%(o,e))
