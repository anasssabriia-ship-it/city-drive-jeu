# Nanite refuse les matériaux transparents (verre, feuillage en cartes, drapeaux) : ils s'affichent avec le matériau
# par défaut (cartes grises). On retire Nanite des meshes de repères qui en ont un (2026-11-12). Commandlet :
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/nanite_transparents.py
import unreal
reg = unreal.AssetRegistryHelpers.get_asset_registry()
biblio = unreal.EditorAssetLibrary
TRANSP = (unreal.BlendMode.BLEND_TRANSLUCENT, unreal.BlendMode.BLEND_ADDITIVE, unreal.BlendMode.BLEND_MODULATE)
def mode(m):
    if m is None: return None
    if isinstance(m, unreal.MaterialInstance):
        o = m.get_editor_property('base_property_overrides')
        if o.get_editor_property('override_blend_mode'): return o.get_editor_property('blend_mode')
        return mode(m.get_editor_property('parent'))
    return m.get_editor_property('blend_mode')
n = 0
for dossier in ('/Game/Casa/Reperes', '/Game/Casa/ReperesTraites', '/Game/Casa/Modeles'):
    for a in reg.get_assets_by_path(dossier, True):
        if str(a.asset_class_path.asset_name) != 'StaticMesh': continue
        sm = a.get_asset()
        ns = sm.get_editor_property('nanite_settings')
        if not ns.get_editor_property('enabled'): continue
        transp = [str(s.get_editor_property('material_slot_name')) for s in sm.get_editor_property('static_materials')
                  if mode(s.get_editor_property('material_interface')) in TRANSP]
        if not transp: continue
        ns.set_editor_property('enabled', False); sm.set_editor_property('nanite_settings', ns)
        biblio.save_loaded_asset(sm, False); n += 1
        unreal.log('[casa] sans Nanite : %s (%s)' % (a.asset_name, ', '.join(transp[:4])))
unreal.log('[casa] fini : %d meshes sans Nanite' % n)
