# Nouveau joueur (2026-11-23) dans Unreal, mêmes mouvements que morocco :
#   - travail/joueur.glb -> /Game/Casa/Personnage/Joueur2 (Skeletal Mesh, squelette Mixamo 52 os) ;
#   - IK_Joueur2 (définition de retarget automatique) ;
#   - RTG_UEFN_Joueur2 : mannequin GASP -> joueur (marche, course, sauts, escalade : motion matching de GASP) ;
#   - RTG_CSBase_Joueur2 + animations City Sample (voiture, banc) -> /Game/Casa/Personnage/AnimsCS/*_Joueur2 (sans root motion) ;
#   - RTG_Morocco_Joueur2 + moroccoIdle / Walk / Run / Jump -> /Game/Casa/Personnage/Joueur2/*_Joueur2.
# Éditeur : UnrealEditor.exe Casa.uproject -ExecCmds="py C:/dev/game/tools/personnage_maroc/unreal_joueur2.py" (se ferme à la fin)
import unreal, traceback
biblio = unreal.EditorAssetLibrary; outils = unreal.AssetToolsHelpers.get_asset_tools(); reg = unreal.AssetRegistryHelpers.get_asset_registry()
P = '/Game/Casa/Personnage'; D = P + '/Joueur2'; GLB = r'C:\dev\game\resultats_codex\personnage_maroc_20261123\travail\joueur.glb'
out = []
def L(*a): out.append(' '.join(str(x) for x in a)); unreal.log('[joueur2] ' + out[-1])
def trouver(dossier, classe):
    for a in biblio.list_assets(dossier, recursive=True, include_folder=False):
        o = unreal.load_asset(a.split('.')[0])
        if isinstance(o, classe): return o
def rig(nom, sk):
    r = unreal.load_asset(P + '/' + nom) or outils.create_asset(nom, P, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(r); c.set_skeletal_mesh(sk); c.apply_auto_generated_retarget_definition()
    try: c.apply_auto_fbik()
    except Exception: pass
    biblio.save_loaded_asset(r); L('rig', nom, len(c.get_retarget_chains()), 'chaînes'); return r
def retargeteur(nom, src, dst):
    ch = P + '/' + nom
    if biblio.does_asset_exist(ch): biblio.delete_asset(ch)
    rt = outils.create_asset(nom, P, unreal.IKRetargeter, unreal.IKRetargetFactory()); c = unreal.IKRetargeterController.get_controller(rt)
    c.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src); c.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, dst)
    try:
        if c.get_num_retarget_ops() == 0: c.add_default_ops()
        c.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.SOURCE, src); c.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, dst)
    except Exception as e: L('ops', e)
    try: c.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    except Exception as e: L('map', e)
    try: c.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET)
    except Exception as e: L('align', e)
    for x in unreal.IKRigController.get_controller(dst).get_retarget_chains(): L('  ', nom, x.chain_name, '<-', c.get_source_chain(x.chain_name))
    biblio.save_loaded_asset(rt); return rt
try:
    if biblio.does_directory_exist(D): biblio.delete_directory(D)
    pr = unreal.ImportAssetParameters(); pr.is_automated = True; pr.replace_existing = True
    mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
    mgr.import_asset(D, unreal.InterchangeManager.create_source_data(GLB), pr)
    sk = trouver(D, unreal.SkeletalMesh); L('maillage', sk.get_path_name() if sk else 'RATÉ', sk.get_bounds().box_extent if sk else '')
    rig_j = rig('IK_Joueur2', sk)
    # GASP
    retargeteur('RTG_UEFN_Joueur2', unreal.load_asset('/Game/Characters/UEFN_Mannequin/Rigs/IK_UEFN_Mannequin'), rig_j)
    # City Sample
    rig_cs = unreal.load_asset(P + '/IK_CS_Base'); rt = retargeteur('RTG_CSBase_Joueur2', rig_cs, rig_j)
    src = unreal.IKRigController.get_controller(rig_cs).get_skeletal_mesh()
    I = '/Game/Crowd/Character/Anims/Interacts/'; DEST = P + '/AnimsCS'
    NOMS = ['Vehicle_HeroCar_Enter_C', 'Vehicle_HeroCar_Exit', 'Vehicle_HeroCar_Loop', 'Vehicle_HeroCar_Enter_C_Passenger', 'Bench_Enter_C', 'Bench_Enter_L', 'Bench_Enter_R', 'Bench_Loop', 'Bench_Exit']
    for n in NOMS:
        if biblio.does_asset_exist(DEST + '/' + n + '_Joueur2'): biblio.delete_asset(DEST + '/' + n + '_Joueur2')
    res = unreal.IKRetargetBatchOperation.duplicate_and_retarget([reg.get_asset_by_object_path(I + n + '.' + n) for n in NOMS], src, sk, rt, '', '', '', '_Joueur2', DEST, False, False, False)
    L('City Sample retargetées', len(res))
    for n in NOMS:
        a = unreal.load_asset(DEST + '/' + n + '_Joueur2')
        if a: a.set_editor_property('enable_root_motion', False); biblio.save_loaded_asset(a)
        else: L('!! manque', n)
    # animations propres de morocco
    mor = unreal.load_asset(P + '/Morocco/morocco/SkeletalMeshes/morocco')
    rt2 = retargeteur('RTG_Morocco_Joueur2', unreal.load_asset(P + '/IK_Morocco'), rig_j)
    M = P + '/Morocco/morocco/SkeletalMeshes/'
    res = unreal.IKRetargetBatchOperation.duplicate_and_retarget([reg.get_asset_by_object_path(M + 'morocco' + n + '.morocco' + n) for n in ('Idle', 'Walk', 'Run', 'Jump')], mor, sk, rt2, '', '', '', '_Joueur2', D, False, False, False)
    L('morocco retargetées', len(res), [str(r.package_name) for r in res])
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
except Exception: L(traceback.format_exc())
open(r'C:\dev\game\tools\personnage_maroc\unreal_joueur2.txt', 'w', encoding='utf8').write('\n'.join(out))
unreal.SystemLibrary.quit_editor()
