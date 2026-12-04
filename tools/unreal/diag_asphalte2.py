import unreal
L=[]
reg=unreal.AssetRegistryHelpers.get_asset_registry()
for a in reg.get_assets_by_path('/Game/Casa/Reperes',True):
    n=str(a.asset_name)
    if str(a.asset_class_path.asset_name)!='StaticMesh' or not any(k in n for k in ('route','corniche_elargie','rond_point','megarama')): continue
    sm=a.get_asset()
    L.append(n+' '+str([(str(s.get_editor_property('material_slot_name')), s.get_editor_property('material_interface').get_name() if s.get_editor_property('material_interface') else None) for s in sm.get_editor_property('static_materials')][:8]))
open(r'C:\dev\game\export_unreal\diag_asphalte2.txt','w').write('\n'.join(L))
