# Import dans Casa d'une zone produite par generateur_casa.py (2026-11-13) :
#   - genere.glb -> /Game/Casa/Genere/SM_Genere_<zone> (avec ses matériaux / textures du kit marocain) ;
#   - genere.json -> C:\dev\Casa\Donnees\genere_<zone>.json (modules Art déco posés par ACasaGenere au lancement).
# CASA_GENERE_ANNULER=1 : retire genere_<zone>.json (plus rien n'est posé ; les tuiles ne sont jamais modifiées).
# Commandlet dans Casa : CASA_ZONE_GEN=mohammed_v UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=genere_import.py
import json, os, shutil
import unreal
biblio = unreal.EditorAssetLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()
ZONE = os.environ.get('CASA_ZONE_GEN', 'mohammed_v')
ANNULER = os.environ.get('CASA_GENERE_ANNULER') == '1'
EXPORT = r'C:\dev\game\export_unreal'
SRC = os.path.join(EXPORT, 'genere', ZONE)
man = json.load(open(os.path.join(EXPORT, 'manifeste.json'), encoding='utf8'))
out = []
def L(*a): out.append(' '.join(str(x) for x in a))

def importer(fichier, dossier, pipeline):
    params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
    params.override_pipelines.append(unreal.SoftObjectPath(pipeline))
    g = unreal.InterchangeManager.get_interchange_manager_scripted()
    objs = g.import_asset(dossier, unreal.InterchangeManager.create_source_data(fichier), params) or []
    for o in objs:
        if isinstance(o, unreal.StaticMesh): return o
    for a in biblio.list_assets(dossier, recursive=True, include_folder=False):
        o = unreal.load_asset(a.split('.')[0])
        if isinstance(o, unreal.StaticMesh): return o
    return None

def remplacer(nouveau, cible):
    """les références à cible passent sur nouveau, puis nouveau prend le chemin de cible"""
    vieux = unreal.load_asset(cible)
    if vieux:
        biblio.consolidate_assets(nouveau, [vieux])
        if biblio.does_asset_exist(cible): biblio.delete_asset(cible)
    biblio.rename_asset(nouveau.get_path_name().split('.')[0], cible)
    return unreal.load_asset(cible)

def table_materiaux(sm):
    mats = sm.get_editor_property('static_materials'); change = False
    for i in range(len(mats)):
        s = mats[i]; base = str(s.get_editor_property('material_slot_name')).split('.')[0]
        if base in man['materiaux']:
            mi = unreal.load_asset('/Game/Casa/Materiaux/' + base)
            if mi: s.set_editor_property('material_interface', mi); mats[i] = s; change = True
    if change: sm.set_editor_property('static_materials', mats)

# 2. bâtiments générés
cible = '/Game/Casa/Genere/SM_Genere_' + ZONE
donnees = r'C:\dev\Casa\Donnees\genere_%s.json' % ZONE
if ANNULER:
    if os.path.exists(donnees): os.remove(donnees)
else:
    tmp = '/Game/Casa/Genere/_import/' + ZONE
    if biblio.does_directory_exist(tmp): biblio.delete_directory(tmp)
    sm = importer(os.path.join(SRC, 'genere.glb'), tmp, '/Game/Casa/Pipelines/P_mat_nanite')
    if sm:
        if biblio.does_asset_exist(cible):
            sm = remplacer(sm, cible)
        else:
            biblio.rename_asset(sm.get_path_name().split('.')[0], cible); sm = unreal.load_asset(cible)
        # collision au polygone près (on marche le long des boutiques)
        try:
            bs = sm.get_editor_property('body_setup'); bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        except Exception as e: L('collision', e)
        biblio.save_loaded_asset(sm)
        L('généré', sm.get_path_name(), [s.get_editor_property('material_slot_name') for s in sm.get_editor_property('static_materials')])
    shutil.copy(os.path.join(SRC, 'genere.json'), donnees)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
open(os.path.join(SRC, 'import.txt'), 'w', encoding='utf8').write('\n'.join(out))
