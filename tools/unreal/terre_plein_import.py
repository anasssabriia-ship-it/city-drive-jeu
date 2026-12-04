# Remplace le corps des terre-pleins (SM_sys_median_corps) par la version à bouts arrondis de terre_plein_arrondi.py,
# au même chemin (l'acteur du niveau garde son maillage), Nanite, matériaux : gazon M_Casa_Gazon, bordure M_slpurm,
# asphalte M_102865n. Commandlet : UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=terre_plein_import.py
import unreal
biblio = unreal.EditorAssetLibrary
DOSSIER = '/Game/Casa/ReperesTraites'
FICHIER = r'C:\dev\game\export_unreal_systemes\reperes_traites\SM_sys_median_corps.glb'
out = []
params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
params.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_sansmat_nanite'))
g = unreal.InterchangeManager.get_interchange_manager_scripted()
objs = g.import_asset(DOSSIER, unreal.InterchangeManager.create_source_data(FICHIER), params) or []
out.append('importés : %s' % [o.get_path_name() for o in objs])
sm = unreal.load_asset(DOSSIER + '/SM_sys_median_corps')
mats = {'M_1uh6xkr': '/Game/Casa/Materiaux/M_Casa_Gazon', 'M_slpurm': '/Game/Casa/Materiaux/M_slpurm', 'M_102865n': '/Game/Casa/Materiaux/M_102865n'}
sl = sm.get_editor_property('static_materials')
for i in range(len(sl)):
    s = sl[i]; nom = str(s.get_editor_property('material_slot_name')).split('.')[0]
    if nom in mats: s.set_editor_property('material_interface', unreal.load_asset(mats[nom])); sl[i] = s
sm.set_editor_property('static_materials', sl)
ns = sm.get_editor_property('nanite_settings'); ns.enabled = True; sm.set_editor_property('nanite_settings', ns)
biblio.save_loaded_asset(sm, False)
sm = unreal.load_asset(DOSSIER + '/SM_sys_median_corps')
out.append('bornes %s' % sm.get_bounding_box())
out.append('emplacements %s' % [(str(s.get_editor_property('material_slot_name')), s.get_editor_property('material_interface').get_name() if s.get_editor_property('material_interface') else None) for s in sm.get_editor_property('static_materials')])
out.append('triangles lod0 %s' % sm.get_num_triangles(0) if hasattr(sm, 'get_num_triangles') else '')
open(r'C:\dev\game\export_unreal\terre_plein_import.txt', 'w', encoding='utf8').write('\n'.join(out))
