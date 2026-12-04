# Animations du personnage (2026-11-12) : les animations de Manny retargetées sur morocco déforment le maillot
# (bas étiré en pointe entre les jambes, hanches/cuisses tournées autrement). On met à leur place les animations
# propres de morocco.glb (Idle, Walk, Run, Jump : celles du jeu three.js) en consolidant les assets : toutes les
# références (AnimBP ABP_Unarmed_Morocco, blendspace) passent sur celles de morocco.
# Éditeur : UnrealEditor.exe Casa.uproject -ExecCmds="py C:/dev/game/tools/unreal/anims_morocco.py"  (CASA_QUITTER=1)
import os
import unreal
biblio = unreal.EditorAssetLibrary
A = '/Game/Casa/Personnage/Anims/'
M = '/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/morocco'
def log(*a): unreal.log('[casa] ' + ' '.join(str(x) for x in a))
groupes = {
    M + 'Idle': ['MM_Idle_Morocco'],
    M + 'Walk': [n for n in ('MF_Unarmed_Walk_%s_Morocco' % d for d in ('Fwd', 'Fwd_Left', 'Fwd_Right', 'Left', 'Right', 'Bwd', 'Bwd_Left', 'Bwd_Right'))],
    M + 'Run': [n for n in ('MF_Unarmed_Jog_%s_Morocco' % d for d in ('Fwd', 'Fwd_Left', 'Fwd_Right', 'Left', 'Right', 'Bwd', 'Bwd_Left', 'Bwd_Right'))],
    M + 'Jump': ['MM_Jump_Morocco'],
}
for cible, noms in groupes.items():
    c = unreal.load_asset(cible)
    if not c: log('! absent', cible); continue
    log(cible, 'squelette', c.get_editor_property('skeleton').get_name(), 'durée', c.get_editor_property('sequence_length') if hasattr(c, 'sequence_length') else '')
    vieux = [o for o in (unreal.load_asset(A + n) for n in noms) if o]
    if not vieux: log('  rien à remplacer'); continue
    ok = biblio.consolidate_assets(c, vieux)
    log('  ->', len(vieux), 'remplacées :', ok)
abp = unreal.load_asset(A + 'ABP_Unarmed_Morocco')
if abp: unreal.BlueprintEditorLibrary.compile_blueprint(abp); biblio.save_loaded_asset(abp)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log('anims morocco en place')
if os.environ.get('CASA_QUITTER') == '1': unreal.SystemLibrary.quit_editor()
