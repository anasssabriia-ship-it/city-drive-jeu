# Diagnostic : collision des meshes importés (tuiles, repères).
import unreal
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for dossier in ('/Game/Casa/Tuiles', '/Game/Casa/Reperes'):
    l = reg.get_assets_by_path(dossier, True)
    unreal.log('[casa] %s : %d assets' % (dossier, len(l)))
    for a in l[:3]:
        sm = a.get_asset()
        if not isinstance(sm, unreal.StaticMesh): continue
        bs = sm.get_editor_property('body_setup')
        unreal.log('[casa]  %s body=%s flag=%s' % (a.asset_name, bs is not None, bs.get_editor_property('collision_trace_flag') if bs else None))
