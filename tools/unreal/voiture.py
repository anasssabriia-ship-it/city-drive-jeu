# Import de la S600 du jeu pour Chaos Vehicles (2026-11-12) : caisse à squelette SK_S600 (+ physique PA_S600,
# corps sur l'os racine seulement, roues sans collision), roues en Static Mesh SM_S600_wheel_*.
# Fichiers faits par tools/unreal/voiture_squelette.py dans export_unreal/voitures/. La voiture elle-même est la
# classe C++ ACasaVoiture (projet Casa, Source/Casa), qui charge ces assets par leur chemin.
import os, time
import unreal

EXPORT = os.environ.get('CASA_EXPORT', r'C:\dev\game\export_unreal')
# (2026-11-13, base modulaire) CASA_VOITURE=<nom> (fichiers export_unreal/voitures/<nom>*.glb) : s600 par défaut
VOITURE = os.environ.get('CASA_VOITURE', 's600')
NOM = 'S600' if VOITURE == 's600' else VOITURE
DOSSIER = '/Game/Casa/Voitures/' + NOM
biblio = unreal.EditorAssetLibrary
t0 = time.time()
def log(*a): unreal.log('[casa] %5.0f s  %s' % (time.time() - t0, ' '.join(str(x) for x in a)))

def importer(fichier, sous, physique=False):
    params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
    p = unreal.load_asset('/Game/Casa/Pipelines/P_voiture') or unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(
        'P_voiture', '/Game/Casa/Pipelines', unreal.load_asset('/Interchange/Pipelines/DefaultAssetsPipeline'))
    mp = p.get_editor_property('mesh_pipeline')
    mp.set_editor_property('create_physics_asset', True)
    mp.set_editor_property('build_nanite', False)
    biblio.save_loaded_asset(p)
    params.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_voiture'))
    g = unreal.InterchangeManager.get_interchange_manager_scripted()
    return g.import_asset(DOSSIER + '/' + sous, unreal.InterchangeManager.create_source_data(fichier), params) or []

def renommer(objs, classe, nom):
    for o in objs:
        if isinstance(o, classe):
            cible = DOSSIER + '/' + nom
            if biblio.does_asset_exist(cible): biblio.delete_asset(cible)
            biblio.rename_asset(o.get_path_name().split('.')[0], cible)
            return unreal.load_asset(cible)
    log('  !', classe.__name__, 'absent pour', nom)

objs = importer(os.path.join(EXPORT, 'voitures', VOITURE + '.glb'), '_caisse', physique=True)
sk = renommer(objs, unreal.SkeletalMesh, 'SK_' + NOM)
pa = renommer(objs, unreal.PhysicsAsset, 'PA_' + NOM)
if sk and pa:
    sk.set_editor_property('physics_asset', pa)
    # roues : pas de corps (Chaos fait ses propres roues par lancer de rayons) ; la caisse : une boîte
    # (les corps du Physics Asset ne sont pas exposés à Python en 5.8 : la collision des roues est coupée en C++
    #  dans ACasaVoiture::BeginPlay ; les os de roues n'ont pas de sommets, l'import ne leur fait souvent pas de corps)
    try:
        for b in list(pa.get_editor_property('skeletal_body_setups')):
            nom = str(b.get_editor_property('bone_name'))
            if nom.startswith('wheel'):
                b.set_editor_property('physics_type', unreal.PhysicsType.PHYS_TYPE_KINEMATIC)
                b.set_editor_property('collision_response', unreal.BodyCollisionResponse.BODY_COLLISION_DISABLED)
            log('  corps', nom)
    except Exception as e: log('  (corps du Physics Asset non réglables en Python :', e, ')')
    biblio.save_loaded_asset(pa); biblio.save_loaded_asset(sk)
for r in ('wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr'):
    renommer(importer(os.path.join(EXPORT, 'voitures', VOITURE + '_%s.glb' % r), '_' + r), unreal.StaticMesh, 'SM_' + NOM + '_' + r)
# portière conducteur (voiture_squelette.py --porte), origine sur la charnière
if os.path.exists(os.path.join(EXPORT, 'voitures', VOITURE + '_porte.glb')):
    renommer(importer(os.path.join(EXPORT, 'voitures', VOITURE + '_porte.glb'), '_porte'), unreal.StaticMesh, 'SM_' + NOM + '_porte')
# le renommage peut laisser SK_S600 sans Physics Asset (lien vers l'ancien nom) : on le repose à la fin
sk = unreal.load_asset(DOSSIER + '/SK_' + NOM); pa = unreal.load_asset(DOSSIER + '/PA_' + NOM)
if sk and pa and sk.get_editor_property('physics_asset') != pa:
    sk.set_editor_property('physics_asset', pa); biblio.save_loaded_asset(sk, False)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log('voiture importée :', sk, pa)
if os.environ.get('CASA_QUITTER') == '1': unreal.SystemLibrary.quit_editor()
