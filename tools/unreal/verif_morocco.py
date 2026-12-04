# Diagnostic / réglage du maillage morocco : Nanite (skinning Nanite) désactivé si CASA_SANS_NANITE=1.
import os
import unreal
sk = unreal.load_asset('/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/morocco')
ns = sk.get_editor_property('nanite_settings')
unreal.log('[casa] morocco nanite=%s' % ns.get_editor_property('enabled'))
for p in ('lod_info',):
    try:
        for i, l in enumerate(sk.get_editor_property(p)):
            bs = l.get_editor_property('build_settings')
            unreal.log('[casa]  lod %d build %s' % (i, [(n, bs.get_editor_property(n)) for n in ('recompute_normals', 'recompute_tangents', 'use_full_precision_u_vs', 'use_high_precision_skin_weights', 'threshold_position', 'remove_degenerates')]))
    except Exception as e: unreal.log('[casa]  %s : %s' % (p, e))
if os.environ.get('CASA_SANS_NANITE') == '1' and ns.get_editor_property('enabled'):
    ns.set_editor_property('enabled', False); sk.set_editor_property('nanite_settings', ns)
    unreal.EditorAssetLibrary.save_loaded_asset(sk, False)
    unreal.log('[casa] nanite coupé')
