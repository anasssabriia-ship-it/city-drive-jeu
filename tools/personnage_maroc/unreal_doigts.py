# RTG_Morocco_Joueur2 : morocco n'a pas de doigts -> chaînes des doigts du joueur sans source (l'association floue les
# branchait sur jambes / bras), puis moroccoIdle/Walk/Run/Jump refaites. Commandlet.
import unreal
P = '/Game/Casa/Personnage'; out = []; biblio = unreal.EditorAssetLibrary; reg = unreal.AssetRegistryHelpers.get_asset_registry()
rt = unreal.load_asset(P + '/RTG_Morocco_Joueur2'); c = unreal.IKRetargeterController.get_controller(rt)
for cote in ('Left', 'Right'):
    for d in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'):
        c.set_source_chain(unreal.Name('None'), cote + d); out.append('%s%s <- %s' % (cote, d, c.get_source_chain(cote + d)))
biblio.save_loaded_asset(rt)
sk = unreal.load_asset(P + '/Joueur2/joueur/SkeletalMeshes/joueur'); mor = unreal.load_asset(P + '/Morocco/morocco/SkeletalMeshes/morocco')
M = P + '/Morocco/morocco/SkeletalMeshes/'
for n in ('Idle', 'Walk', 'Run', 'Jump'):
    if biblio.does_asset_exist(P + '/Joueur2/morocco%s_Joueur2' % n): biblio.delete_asset(P + '/Joueur2/morocco%s_Joueur2' % n)
res = unreal.IKRetargetBatchOperation.duplicate_and_retarget([reg.get_asset_by_object_path(M + 'morocco' + n + '.morocco' + n) for n in ('Idle', 'Walk', 'Run', 'Jump')], mor, sk, rt, '', '', '', '_Joueur2', P + '/Joueur2', False, False, False)
out.append('refaites %d' % len(res)); unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
open(r'C:\dev\game\tools\personnage_maroc\unreal_doigts.txt', 'w', encoding='utf8').write('\n'.join(out))
