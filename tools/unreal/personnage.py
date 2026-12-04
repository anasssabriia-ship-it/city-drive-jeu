# Personnage du jeu (morocco.glb) dans Unreal (2026-11-12) : importé en Skeletal Mesh, rigs IK générés automatiquement
# (Manny du modèle Third Person et morocco), retargeter Manny -> morocco, Animation Blueprint du modèle retargeté sur
# morocco, puis un personnage jouable BP_Casa_Joueur (enfant de BP_ThirdPersonCharacter) avec morocco et cet AnimBP ;
# le mode de jeu du projet le prend.
# À lancer dans l'éditeur (UnrealEditor.exe Casa.uproject -ExecutePythonScript=...) ; CASA_QUITTER=1 ferme à la fin.
import os, time
import unreal

JEU = os.environ.get('CASA_JEU', r'C:\dev\game')
GLB = os.path.join(JEU, 'assets', 'characters', 'morocco', 'morocco.glb')
DOSSIER = '/Game/Casa/Personnage'
MANNY = '/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple'
ABP = '/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed'
BP_TP = '/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter'
biblio = unreal.EditorAssetLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()
t0 = time.time()

def log(*a):
    unreal.log('[casa] %5.0f s  %s' % (time.time() - t0, ' '.join(str(x) for x in a)))

def charger(chemin):
    o = unreal.load_asset(chemin)
    if o is None: log('  ! introuvable', chemin)
    return o

def trouver(dossier, classe):
    for a in biblio.list_assets(dossier, recursive=True, include_folder=False):
        o = unreal.load_asset(a.split('.')[0])
        if isinstance(o, classe): return o
    return None

# 1. import de morocco.glb (Skeletal Mesh, squelette, animations du jeu, matériaux)
def importer():
    sk = trouver(DOSSIER + '/Morocco', unreal.SkeletalMesh)
    if sk: return sk
    params = unreal.ImportAssetParameters()
    params.is_automated = True
    params.replace_existing = True
    gestion = unreal.InterchangeManager.get_interchange_manager_scripted()
    gestion.import_asset(DOSSIER + '/Morocco', unreal.InterchangeManager.create_source_data(GLB), params)
    sk = trouver(DOSSIER + '/Morocco', unreal.SkeletalMesh)
    log('morocco importé :', sk.get_path_name() if sk else 'ÉCHEC')
    return sk

# 2. rigs IK (définition de retarget générée automatiquement)
def rig(nom, sk):
    chemin = DOSSIER + '/' + nom
    r = unreal.load_asset(chemin)
    if r is None:
        r = outils.create_asset(nom, DOSSIER, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(r)
    c.set_skeletal_mesh(sk)
    c.apply_auto_generated_retarget_definition()
    try: c.apply_auto_fbik()
    except Exception as e: log('  (fbik auto :', e, ')')
    biblio.save_loaded_asset(r)
    log('rig', nom, ':', len(c.get_retarget_chains()), 'chaînes')
    return r

# 3. retargeter Manny -> morocco
def retargeter(rig_manny, rig_morocco):
    chemin = DOSSIER + '/RTG_Manny_Morocco'
    rt = unreal.load_asset(chemin)
    if rt is None:
        rt = outils.create_asset('RTG_Manny_Morocco', DOSSIER, unreal.IKRetargeter, unreal.IKRetargetFactory())
    c = unreal.IKRetargeterController.get_controller(rt)
    c.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, rig_manny)
    c.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, rig_morocco)
    # (5.8 : retarget en pile d'opérations ; celles par défaut, rig cible donné à toutes)
    try:
        if c.get_num_retarget_ops() == 0: c.add_default_ops()
        c.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, rig_morocco)
    except Exception as e: log('  (ops :', e, ')')
    try: c.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    except Exception as e: log('  (auto_map_chains :', e, ')')
    try: c.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET)
    except Exception as e: log('  (auto_align :', e, ')')
    biblio.save_loaded_asset(rt)
    return rt

# 4. AnimBP du modèle (et ses animations) dupliqués et retargetés sur morocco
def retarget_abp(rt, manny, morocco):
    if os.environ.get('CASA_REFAIRE') == '1' and biblio.does_directory_exist(DOSSIER + '/Anims'):
        biblio.delete_directory(DOSSIER + '/Anims')
    deja = unreal.load_asset(DOSSIER + '/Anims/ABP_Unarmed_Morocco')
    if deja: return deja
    abp = charger(ABP)
    ctx = [unreal.AssetData(abp.get_path_name()) if hasattr(unreal, 'AssetData') else abp]
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    donnees = reg.get_asset_by_object_path(abp.get_path_name())
    res = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        [donnees], manny, morocco, rt, '', '', '', '_Morocco', DOSSIER + '/Anims', False, True, True)
    log('retarget :', len(res), 'assets')
    for d in res:
        o = unreal.load_asset(str(d.package_name))
        if isinstance(o, unreal.AnimBlueprint): return o
    return trouver(DOSSIER + '/Anims', unreal.AnimBlueprint)

# 5. personnage jouable : enfant de BP_ThirdPersonCharacter, maillage morocco + son AnimBP
def personnage(morocco, abp):
    chemin = DOSSIER + '/BP_Casa_Joueur'
    bp = unreal.load_asset(chemin)
    if bp is None:
        parent = charger(BP_TP)
        f = unreal.BlueprintFactory(); f.set_editor_property('parent_class', parent.generated_class())
        bp = outils.create_asset('BP_Casa_Joueur', DOSSIER, unreal.Blueprint, f)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        o = lib.get_object(lib.get_data(h))
        if isinstance(o, unreal.SkeletalMeshComponent):
            o.set_editor_property('skeletal_mesh_asset', morocco)
            o.set_editor_property('anim_class', abp.generated_class())
            log('maillage du joueur :', o.get_name())
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    biblio.save_loaded_asset(bp)
    # mode de jeu : ce personnage
    gm = charger('/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode')
    if gm:
        cdo = unreal.get_default_object(gm.generated_class())
        cdo.set_editor_property('default_pawn_class', bp.generated_class())
        biblio.save_loaded_asset(gm)
    return bp

sk = importer()
manny = charger(MANNY)
if sk and manny:
    rt = retargeter(rig('IK_Manny', manny), rig('IK_Morocco', sk))
    abp = retarget_abp(rt, manny, sk)
    if abp: personnage(sk, abp)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log('personnage fini')
if os.environ.get('CASA_QUITTER') == '1':
    unreal.SystemLibrary.quit_editor()
