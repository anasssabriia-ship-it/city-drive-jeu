# Personnage GASP pour Casa (2026-11-13) : retargeter du mannequin UEFN de GASP vers morocco (RTG_UEFN_Morocco) et
# BP_Casa_JoueurGASP, enfant de SandboxCharacter_CMC (motion matching, enjambement / escalade, caméra de GASP).
# Le maillage visible (morocco) est ajouté par le contrôleur C++ : composant attaché au mannequin, animé par
# UCasaAnimPersonnage en mode « copie du mannequin par le retargeter » ; le mannequin reste animé mais caché.
# Commandlet : UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=gasp_morocco.py -> export_unreal/gasp_morocco.txt
import unreal
biblio = unreal.EditorAssetLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()
DOSSIER = '/Game/Casa/Personnage'
out = []
def L(*a): out.append(' '.join(str(x) for x in a))

src = unreal.load_asset('/Game/Characters/UEFN_Mannequin/Rigs/IK_UEFN_Mannequin')
dst = unreal.load_asset(DOSSIER + '/IK_Morocco')
L('rigs', src, dst)
chemin = DOSSIER + '/RTG_UEFN_Morocco'
if biblio.does_asset_exist(chemin): biblio.delete_asset(chemin)
rt = outils.create_asset('RTG_UEFN_Morocco', DOSSIER, unreal.IKRetargeter, unreal.IKRetargetFactory())
c = unreal.IKRetargeterController.get_controller(rt)
c.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src)
c.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, dst)
try:
    if c.get_num_retarget_ops() == 0: c.add_default_ops()
    c.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.SOURCE, src)
    c.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, dst)
except Exception as e: L('ops', e)
try: c.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
except Exception as e: L('auto_map_chains', e)
try: c.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET)
except Exception as e: L('auto_align', e)
try:
    for ch in unreal.IKRigController.get_controller(dst).get_retarget_chains():
        L('  chaîne cible', ch.chain_name, '<-', c.get_source_chain(ch.chain_name))
except Exception as e: L('chaînes', e)
biblio.save_loaded_asset(rt)
L('retargeter', rt.get_path_name())

# personnage jouable GASP
chemin = DOSSIER + '/BP_Casa_JoueurGASP'
bp = unreal.load_asset(chemin)
if bp is None:
    parent = unreal.load_asset('/Game/Blueprints/SandboxCharacter_CMC')
    f = unreal.BlueprintFactory(); f.set_editor_property('parent_class', parent.generated_class())
    bp = outils.create_asset('BP_Casa_JoueurGASP', DOSSIER, unreal.Blueprint, f)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
biblio.save_loaded_asset(bp)
L('personnage', bp.get_path_name())
open(r'C:\dev\game\export_unreal\gasp_morocco.txt', 'w', encoding='utf8').write('\n'.join(out))
