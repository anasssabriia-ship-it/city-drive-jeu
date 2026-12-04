import unreal, json, os
reg=unreal.AssetRegistryHelpers.get_asset_registry()
out=r'C:\dev\game\reports\citymap_crowd_catalog.json'
rows=[]
for path in ['/Game/Crowd/Character','/Game/Crowd/VAT','/Game/MetaHumans','/Game/Characters','/Game/Character']:
 for a in reg.get_assets_by_path(unreal.Name(path), recursive=True):
  cls=str(a.asset_class_path.asset_name); name=str(a.asset_name); package=str(a.package_name)
  if cls in ('AnimSequence','AnimMontage','AnimComposite','AnimBlueprint','SkeletalMesh','Skeleton','PoseAsset','Blueprint','MaterialInstanceConstant') or any(t in name.lower() for t in ('anim','outfit','cloth','clothing','shirt','skirt','pants','jacket','abaya','dress','m_','f_')):
   row={'path':package,'class':cls,'name':name}
   rows.append(row)
open(out,'w',encoding='utf-8').write(json.dumps(rows,indent=2))
unreal.log('CITYMAP_CATALOG '+str(len(rows))+' '+out)
for x in rows:
 if x['class'] in ('AnimSequence','AnimMontage','AnimComposite','AnimBlueprint','SkeletalMesh','Skeleton','PoseAsset') or 'ABP' in x['name'] or 'VAT' in x['path']:
  unreal.log('CITYMAP_ASSET '+x['class']+' '+x['path'])


