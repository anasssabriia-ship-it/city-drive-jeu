import unreal
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for a in reg.get_assets_by_path('/Game/Casa/Modeles', True):
    if str(a.asset_name) == 'SM_I_1x84bq4':
        for k in ('get_full_name', 'get_path_name', 'asset_name', 'package_name', 'object_path'):
            try:
                v = getattr(a, k)() if k.startswith('get') else getattr(a, k)
                unreal.log('[dbg] %s = %r' % (k, v))
            except Exception as e:
                unreal.log('[dbg] %s ERREUR %s' % (k, e))
        break
