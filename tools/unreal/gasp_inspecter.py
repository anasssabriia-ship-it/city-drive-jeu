# Inspection du personnage GASP copié dans Casa (2026-11-13) : classes, composants, maillages, AnimBP, variables.
# Commandlet : UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=gasp_inspecter.py -> export_unreal/gasp_inspection.txt
import unreal
out = []
def L(*a): out.append(' '.join(str(x) for x in a))
def bp(chemin):
    b = unreal.load_asset(chemin)
    if not b: L('!! introuvable', chemin); return None, None
    c = unreal.load_object(None, chemin + '.' + chemin.split('/')[-1] + '_C')
    return b, c
for chemin in ('/Game/Blueprints/SandboxCharacter_CMC', '/Game/Blueprints/RetargetedCharacters/BP_Manny',
               '/Game/Blueprints/RetargetedCharacters/BP_Echo', '/Game/Blueprints/PC_Sandbox', '/Game/Blueprints/GM_Sandbox',
               '/Game/Blueprints/AC_VisualOverrideManager', '/Game/Blueprints/AC_TraversalLogic'):
    b, c = bp(chemin)
    if not c: continue
    cdo = unreal.get_default_object(c)
    L('==', chemin, 'natif', type(cdo).__name__)
    try:
        for comp in unreal.SubobjectDataSubsystem and []: pass
    except Exception: pass
    # composants (SCS)
    try:
        sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        hs = sub.k2_gather_subobject_data_for_blueprint(b)
        for h in hs:
            d = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
            o = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(d)
            if not o: continue
            ligne = '   comp %s (%s)' % (o.get_name(), o.get_class().get_name())
            if isinstance(o, unreal.SkeletalMeshComponent):
                m = o.get_editor_property('skeletal_mesh_asset') if hasattr(o, 'skeletal_mesh_asset') else o.get_editor_property('skeletal_mesh')
                ligne += ' mesh=%s anim=%s mode=%s vis=%s' % (m.get_path_name() if m else None, o.get_editor_property('anim_class'), o.get_editor_property('animation_mode'), o.get_editor_property('visible'))
            L(ligne)
    except Exception as e: L('  comps err', e)
    # variables
    try:
        for p in ('default_pawn_class', 'player_controller_class'):
            try: L('  ', p, cdo.get_editor_property(p))
            except Exception: pass
    except Exception: pass
# AnimBP
for chemin in ('/Game/Blueprints/SandboxCharacter_CMC_ABP', '/Game/Blueprints/RetargetedCharacters/ABP_GenericRetarget'):
    a = unreal.load_asset(chemin)
    if a: L('==', chemin, a.get_class().get_name(), 'squelette', a.get_editor_property('target_skeleton').get_path_name() if a.get_editor_property('target_skeleton') else None)
# maillages et squelettes des personnages
for d in ('/Game/Characters/UEFN_Mannequin/Meshes', '/Game/Characters/UE5_Mannequins/Meshes'):
    for p in unreal.EditorAssetLibrary.list_assets(d, recursive=False):
        a = unreal.load_asset(p.split('.')[0])
        if isinstance(a, unreal.SkeletalMesh): L('mesh', a.get_path_name(), 'squelette', a.skeleton.get_path_name())
# retargeters / rigs IK existants
for p in unreal.EditorAssetLibrary.list_assets('/Game', recursive=True):
    n = p.split('/')[-1]
    if n.startswith(('RTG_', 'IK_')) and '/Casa/' not in p: L('ik', p)
# bases de motion matching
n = 0
for p in unreal.EditorAssetLibrary.list_assets('/Game/Blueprints', recursive=True) + unreal.EditorAssetLibrary.list_assets('/Game/Characters/UEFN_Mannequin/Animations', recursive=False):
    if 'PSD_' in p or 'CHT_' in p: n += 1; L('db', p) if n < 40 else None
open(r'C:\dev\game\export_unreal\gasp_inspection.txt', 'w', encoding='utf8').write('\n'.join(out))
