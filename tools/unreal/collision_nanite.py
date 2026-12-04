# (2026-11-15) Murs invisibles le long du grillage : sur un mesh Nanite, la collision « complexe » est faite sur le
# maillage de repli (fallback), simplifié selon une erreur RELATIVE à la taille du mesh. Pour les longs repères (grillage
# de 600 m, murs, escaliers, pont) l'écart atteint plusieurs mètres : la voiture bute dans le vide. On garde le repli
# complet (erreur 0) pour les repères Nanite (tous), et la collision exacte.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/collision_nanite.py
import unreal
reg = unreal.AssetRegistryHelpers.get_asset_registry(); n = 0; noms = []
for a in [x for d in ('/Game/Casa/Reperes', '/Game/Casa/ReperesTraites') for x in reg.get_assets_by_path(d, True)]:
    if str(a.asset_class_path.asset_name) != 'StaticMesh': continue
    sm = a.get_asset(); ns = sm.get_editor_property('nanite_settings')
    if not ns.enabled: continue
    e = sm.get_bounding_box(); taille = max(e.max.x - e.min.x, e.max.y - e.min.y)
    if ns.fallback_relative_error == 0: continue          # (2026-11-15 : tous les repères, le café Aria fait 32 m)
    ns.fallback_relative_error = 0.0; ns.fallback_percent_triangles = 1.0
    sm.set_editor_property('nanite_settings', ns)
    bs = sm.get_editor_property('body_setup')
    if bs: bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); sm.set_editor_property('body_setup', bs)
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False); n += 1; noms.append('%s %.0f m' % (sm.get_name(), taille / 100))
open(r'C:\dev\game\export_unreal\collision_nanite.txt', 'w', encoding='utf8').write('\n'.join(noms))
unreal.log('[casa] collision nanite : %d repères à repli complet' % n)
