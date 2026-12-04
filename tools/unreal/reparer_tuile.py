# Remet les matériaux d'une tuile réimportée (les emplacements M_xxx -> /Game/Casa/Materiaux/M_xxx) : après le réimport de
# tile_-5_-2 (bâtiments de l'îlot du mur végétalisé retirés, 2026-11-14) ils étaient restés sur WorldGridMaterial.
import unreal
import json, os
LISTE = os.environ.get('CASA_TUILES', 'SM_tile__5__2').split(',')   # (2026-11-14 : plusieurs tuiles possibles)
for nom in LISTE:
    sm = unreal.load_asset('/Game/Casa/Tuiles/' + nom); mats = sm.get_editor_property('static_materials'); n = 0
    for i in range(len(mats)):
        s = mats[i]; base = str(s.get_editor_property('material_slot_name')).split('.')[0]
        mi = unreal.load_asset('/Game/Casa/Materiaux/' + base)
        if mi: s.set_editor_property('material_interface', mi); mats[i] = s; n += 1
        else: unreal.log_warning('[tuile] matériau absent ' + base)
    sm.set_editor_property('static_materials', mats)
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
    unreal.log('[tuile] %s : %d / %d matériaux remis' % (nom, n, len(mats)))
