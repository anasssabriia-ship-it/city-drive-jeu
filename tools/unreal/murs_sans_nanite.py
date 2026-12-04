# (2026-11-16) Les longs murs / clôtures (jusqu'à 1,5 km, peu de triangles) s'affichaient en jeu dans une version Nanite
# grossière : plantes absentes, portail en triangles. On leur retire Nanite (rendu complet, LOD0) ; collision exacte.
import unreal
reg = unreal.AssetRegistryHelpers.get_asset_registry(); n = []
CLES = ('SM_mur_vegetalise_', 'SM_hotel_cloture_', 'SM_grillage_foret_', 'SM_go_slow_mur', 'SM_mur_foret_', 'SM_corniche_escaliers_', 'SM_marquages_lisses_')
for a in reg.get_assets_by_path('/Game/Casa/Reperes', True):
    nom = str(a.asset_name)
    if str(a.asset_class_path.asset_name) != 'StaticMesh' or not nom.startswith(CLES): continue
    sm = a.get_asset(); ns = sm.get_editor_property('nanite_settings')
    if not ns.enabled: continue
    ns.enabled = False; sm.set_editor_property('nanite_settings', ns)
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False); n.append(nom)
open(r'C:\dev\game\export_unreal\murs_sans_nanite.txt', 'w').write('\n'.join(n))
