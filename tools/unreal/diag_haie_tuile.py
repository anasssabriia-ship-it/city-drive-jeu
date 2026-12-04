import unreal
for k in (0, 1):
    sm = unreal.load_asset('/Game/Casa/Reperes/SM_corniche_escaliers_escalier_%d' % k); b = sm.get_bounding_box()
    unreal.log('[diag] escalier %d bornes z %.1f .. %.1f  x %.0f' % (k, b.min.z, b.max.z, b.min.x))
sm = unreal.load_asset('/Game/Casa/Reperes/SM_mur_vegetalise_mur'); b = sm.get_bounding_box(); unreal.log('[diag] mur_veg z %.1f .. %.1f' % (b.min.z, b.max.z))
sm = unreal.load_asset('/Game/Casa/Reperes/SM_mur_foret_mur_blanc'); b = sm.get_bounding_box(); unreal.log('[diag] mur_blanc z %.1f .. %.1f' % (b.min.z, b.max.z))
