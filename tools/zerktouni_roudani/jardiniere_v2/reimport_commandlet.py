# Réimport d'un repère au même chemin SANS charger la ville (commandlet : peu de mémoire, Brave peut rester ouvert) :
# l'acteur déjà posé garde son maillage. Matériaux importés (dossier _import/<nom>), M_Casa_Gazon -> /Game/Casa/Materiaux,
# collision exacte, Nanite. (2026-12-04 : l'éditeur complet manquait de mémoire et plantait avant d'enregistrer les matériaux.)
#   UnrealEditor-Cmd C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/zerktouni_roudani/jardiniere_v2/reimport_commandlet.py -unattended -nosplash -nullrhi
#   (glb : variable CASA_REIMPORT_URL, défaut assets/zerktouni_roudani/jardins/terre_pleins_zerktouni.glb)
import os, unreal
biblio = unreal.EditorAssetLibrary
URL = os.environ.get('CASA_REIMPORT_URL') or 'assets/zerktouni_roudani/jardins/terre_pleins_zerktouni.glb'
NOM = 'SM_' + URL.replace('assets/', '').replace('.glb', '').replace('/', '_')
DOSSIER = '/Game/Casa/Reperes'; TMP = DOSSIER + '/_import/' + NOM
out = []
if biblio.does_directory_exist(TMP): biblio.delete_directory(TMP)
params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
params.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_mat_nanite'))
g = unreal.InterchangeManager.get_interchange_manager_scripted()
objs = g.import_asset(TMP, unreal.InterchangeManager.create_source_data(os.path.join(r'C:\dev\game', URL)), params) or []
sm = next((o for o in objs if isinstance(o, unreal.StaticMesh)), None)
out.append('importés : %d objets' % len(objs))
cible = DOSSIER + '/' + NOM
if sm:
    # le maillage déjà enregistré (référencé par l'acteur posé) est gardé ; ses emplacements reçoivent les matériaux neufs
    # (par nom d'emplacement) ; le maillage temporaire est supprimé, ses matériaux restent dans _import/<nom>
    neuf = {str(s.get_editor_property('material_slot_name')): s.get_editor_property('material_interface') for s in sm.get_editor_property('static_materials')}
    out.append('neufs : %s' % {k: (v.get_path_name() if v else None) for k, v in neuf.items()})
    tmp_sm = sm.get_path_name().split('.')[0]
    sm = unreal.load_asset(cible)
    sl = sm.get_editor_property('static_materials')
    for i in range(len(sl)):
        s = sl[i]; nom = str(s.get_editor_property('material_slot_name'))
        if nom in neuf and neuf[nom]: s.set_editor_property('material_interface', neuf[nom]); sl[i] = s
        if 'Gazon' in nom: s.set_editor_property('material_interface', unreal.load_asset('/Game/Casa/Materiaux/M_Casa_Gazon')); sl[i] = s
    sm.set_editor_property('static_materials', sl)
    ns = sm.get_editor_property('nanite_settings'); ns.enabled = True; ns.fallback_relative_error = 0.0; ns.fallback_percent_triangles = 1.0
    sm.set_editor_property('nanite_settings', ns)
    bs = sm.get_editor_property('body_setup')
    if bs: bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); sm.set_editor_property('body_setup', bs)
    biblio.save_loaded_asset(sm, False)
    for a in biblio.list_assets(TMP, recursive=True, include_folder=False):
        if a.split('.')[0] != tmp_sm: biblio.save_asset(a.split('.')[0], False)
    biblio.delete_asset(tmp_sm)
    out.append('bornes %s' % sm.get_bounding_box())
    out.append('emplacements %s' % [(str(s.get_editor_property('material_slot_name')), s.get_editor_property('material_interface').get_path_name() if s.get_editor_property('material_interface') else None) for s in sm.get_editor_property('static_materials')])
    out.append('fichiers _import : %s' % biblio.list_assets(TMP, recursive=True, include_folder=False))
else:
    out.append('RATÉ : aucun Static Mesh')
open(r'C:\dev\game\tools\zerktouni_roudani\jardiniere_v2\reimport.txt', 'w', encoding='utf8').write('\n'.join(out))
