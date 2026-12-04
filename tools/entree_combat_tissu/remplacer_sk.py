# (2026-11-30) voiture.py n'arrivait pas à remplacer SK_bmw_m5_f90 (« An asset already exists » : l'ancienne caisse est
# référencée) : la nouvelle caisse importée (_caisse/<nom>) remplace l'ancienne par consolidation, puis prend son nom.
import unreal, os
biblio = unreal.EditorAssetLibrary
for nom in os.environ.get('CASA_SK', 'bmw_m5_f90').split(','):
    D = '/Game/Casa/Voitures/%s/' % nom
    neuf = unreal.load_asset(D + '_caisse/' + nom); vieux = unreal.load_asset(D + 'SK_' + nom)
    if not neuf: unreal.log('[remplacer] pas de nouvelle caisse ' + nom); continue
    if vieux:
        ok = biblio.consolidate_assets(neuf, [vieux]); unreal.log('[remplacer] consolidation %s %s' % (nom, ok))
    ok = biblio.rename_asset(neuf.get_path_name().split('.')[0], D + 'SK_' + nom); unreal.log('[remplacer] renommage %s %s' % (nom, ok))
    sk = unreal.load_asset(D + 'SK_' + nom); pa = unreal.load_asset(D + 'PA_' + nom)
    if sk and pa: sk.set_editor_property('physics_asset', pa); biblio.save_loaded_asset(sk)
    unreal.log('[remplacer] %s : %s' % (nom, sk.get_path_name() if sk else 'ABSENT'))
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
