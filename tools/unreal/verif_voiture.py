# Diagnostic / réparation : Physics Asset de la S600 (SK_S600 -> PA_S600).
import unreal
biblio = unreal.EditorAssetLibrary
sk = unreal.load_asset('/Game/Casa/Voitures/S600/SK_S600'); pa = unreal.load_asset('/Game/Casa/Voitures/S600/PA_S600')
unreal.log('[casa] avant : sk.physics_asset=%s pa=%s' % (sk.get_editor_property('physics_asset'), pa))
for prop in ('physics_asset', 'shadow_physics_asset'):
    try: unreal.log('[casa]  %s = %s' % (prop, sk.get_editor_property(prop)))
    except Exception as e: unreal.log('[casa]  %s : %s' % (prop, e))
unreal.log('[casa]  refs sk: %s' % (biblio.find_package_referencers_for_asset('/Game/Casa/Voitures/S600/PA_S600'),))
sk.set_editor_property('physics_asset', pa)
try: pa.set_editor_property('preview_skeletal_mesh', sk)
except Exception as e: unreal.log('[casa]  preview : %s' % e)
biblio.save_loaded_asset(pa, False); biblio.save_loaded_asset(sk, False)
unreal.log('[casa] après : %s' % sk.get_editor_property('physics_asset'))
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for a in reg.get_assets_by_path('/Game/Casa/Voitures/S600', True): unreal.log('[casa]  asset %s %s' % (a.package_name, a.asset_class_path.asset_name))
