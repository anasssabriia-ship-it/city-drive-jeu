# Importe la mer (mer_maillage.py) : /Game/Casa/Ambiance/SM_Casa_Mer, sans Nanite, matériau d'eau du plugin Water
# d'Unreal (Water_Material_CustomMesh, fait pour un maillage d'eau quelconque) en instance MI_Casa_Mer. Posée au
# démarrage par ACasaMer (C++), qui retire l'ancien plan de ambiance.py.
# Commandlet : UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=mer_import.py
import unreal
biblio = unreal.EditorAssetLibrary
DOSSIER = '/Game/Casa/Ambiance'
out = []
params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
params.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_sansmat_simple'))
g = unreal.InterchangeManager.get_interchange_manager_scripted()
objs = g.import_asset(DOSSIER, unreal.InterchangeManager.create_source_data(r'C:\dev\game\export_unreal\mer\SM_Casa_Mer.glb'), params) or []
out.append('importés %s' % [o.get_path_name() for o in objs])
sm = unreal.load_asset(DOSSIER + '/SM_Casa_Mer')
parent = unreal.load_asset('/Water/Materials/WaterSurface/Water_Material_CustomMesh')
out.append('matériau du plugin : %s' % parent)
mi_chemin = DOSSIER + '/MI_Casa_Mer'
if biblio.does_asset_exist(mi_chemin): biblio.delete_asset(mi_chemin)
mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset('MI_Casa_Mer', DOSSIER, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
mi.set_editor_property('parent', parent)
biblio.save_loaded_asset(mi)
if sm:
    ns = sm.get_editor_property('nanite_settings'); ns.enabled = False; sm.set_editor_property('nanite_settings', ns)
    sm.set_material(0, mi)
    biblio.save_loaded_asset(sm)
    out.append('bornes %s' % sm.get_bounding_box())
# paramètres du matériau (pour régler la couleur ensuite)
try:
    out.append('scalaires %s' % [str(p.parameter_info.name) for p in unreal.MaterialEditingLibrary.get_scalar_parameter_names(parent)] if False else '')
    out.append('scalaires %s' % unreal.MaterialEditingLibrary.get_scalar_parameter_names(parent))
    out.append('vecteurs %s' % unreal.MaterialEditingLibrary.get_vector_parameter_names(parent))
except Exception as e: out.append('params : %s' % e)
open(r'C:\dev\game\export_unreal\mer\import.txt', 'w', encoding='utf8').write('\n'.join(out))
