# (2026-11-30) suite de remplacer_sk.py : la consolidation a laissé un redirecteur à SK_bmw_m5_f90 -> on le résout,
# on le supprime et la nouvelle caisse prend le nom SK_bmw_m5_f90.
import unreal
biblio = unreal.EditorAssetLibrary; outils = unreal.AssetToolsHelpers.get_asset_tools()
D = '/Game/Casa/Voitures/bmw_m5_f90/'
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for ad in reg.get_assets_by_path(D.rstrip('/'), recursive=True, include_only_on_disk_assets=False):
    if str(ad.asset_class_path.asset_name) == 'ObjectRedirector':
        o = ad.get_asset(); unreal.log('[remplacer2] redirecteur %s' % ad.package_name)
        try: outils.fixup_referencers([o])
        except Exception as e: unreal.log('[remplacer2] fixup %s' % e)
for ad in reg.get_assets_by_path(D.rstrip('/'), recursive=False):
    if str(ad.asset_name) == 'SK_bmw_m5_f90' and str(ad.asset_class_path.asset_name) == 'ObjectRedirector':
        unreal.log('[remplacer2] suppression %s' % biblio.delete_asset(D + 'SK_bmw_m5_f90'))
if biblio.does_asset_exist(D + 'SK_bmw_m5_f90') and not unreal.load_asset(D + 'SK_bmw_m5_f90').get_path_name().startswith(D + 'SK_'):
    unreal.log('[remplacer2] suppression forcée %s' % biblio.delete_asset(D + 'SK_bmw_m5_f90'))
ok = biblio.rename_asset(D + '_caisse/bmw_m5_f90', D + 'SK_bmw_m5_f90'); unreal.log('[remplacer2] renommage %s' % ok)
sk = unreal.load_asset(D + 'SK_bmw_m5_f90'); pa = unreal.load_asset(D + 'PA_bmw_m5_f90')
unreal.log('[remplacer2] SK %s' % (sk.get_path_name() if sk else None))
if sk and pa and sk.get_path_name().startswith(D + 'SK_'): sk.set_editor_property('physics_asset', pa); biblio.save_loaded_asset(sk)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
