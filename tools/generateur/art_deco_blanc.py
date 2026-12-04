# Générateur (2026-11-13, point 8) : pièces Art déco « Chicago » de City Sample (kit CH/A copié dans Casa) en blanc
# casablancais. Toutes les pierres du kit héritent de /Game/Building/CH/A/Material/MI_Bldg_Block_Limestone_Beige :
# on blanchit sa copie dans Casa (City Sample n'est pas touché). Commandlet dans Casa.
import unreal
mel = unreal.MaterialEditingLibrary
mi = unreal.load_asset('/Game/Building/CH/A/Material/MI_Bldg_Block_Limestone_Beige')
avant = {str(v.parameter_info.name): v.parameter_value for v in mi.get_editor_property('vector_parameter_values')}
mel.set_material_instance_vector_parameter_value(mi, 'Color Tint M1', unreal.LinearColor(2.4, 2.36, 2.25, 1.0))
mel.set_material_instance_vector_parameter_value(mi, 'Mat Color Tint', unreal.LinearColor(1.0, 1.0, 0.98, 1.0))
mel.set_material_instance_scalar_parameter_value(mi, 'Color Desat M1', 1.0)
mel.update_material_instance(mi)
unreal.EditorAssetLibrary.save_loaded_asset(mi)
open(r'C:\dev\game\export_unreal\art_deco_blanc.txt', 'w', encoding='utf8').write('avant %s' % avant)
