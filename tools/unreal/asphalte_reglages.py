# Réglages de l'asphalte des rues (instance M_102865n de M_Casa_Asphalte, 2026-11-15) : relief de détail faible (les UV
# des tuiles changent d'orientation d'un triangle à l'autre : à 0,8 la normale de détail faisait des losanges clairs /
# sombres), teinte grise froide comme le jeu three.js (render-backups/asphalt_20261029/after_road1_dry.png).
import unreal
mel = unreal.MaterialEditingLibrary
mi = unreal.load_asset('/Game/Casa/Materiaux/M_102865n')
mel.set_material_instance_scalar_parameter_value(mi, 'NormalScale', .55)
mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', .85)
mel.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(.40, .42, .45, 1))
mel.update_material_instance(mi); unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
unreal.log('[asphalte] réglages : NormalScale 0,55, Roughness 0,85, teinte (0,40 0,42 0,45) (2026-11-16 : UV et normale en espace monde)')
