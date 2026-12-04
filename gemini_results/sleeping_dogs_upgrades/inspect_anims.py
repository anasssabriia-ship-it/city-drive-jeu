import unreal
for path in [
    '/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/moroccoIdle',
    '/Game/Casa/Personnage/AnimsCombat/MM_Attack_01_Morocco',
    '/Game/Casa/Personnage/AnimsCombat/MM_Attack_02_Morocco',
    '/Game/Casa/Personnage/AnimsCombat/MM_Attack_03_Morocco',
    '/Game/Casa/Personnage/AnimsCombat/MM_ChargedAttack_Morocco',
    '/Game/Casa/Personnage/AnimsCombat/MM_Dash_Morocco',
    '/Game/Casa/Personnage/AnimsCombat/M_Neutral_Traversal_Vault_1_0_run_F_Lfoot_Morocco',
]:
    a = unreal.load_asset(path)
    if not a: continue
    t = a.get_play_length() * 0.45
    hips = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'Hips', t, True)
    lfoot = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'LeftFoot', t, True)
    rhand = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'RightHand', t, True)
    head = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'Head', t, True)
    unreal.log(f'[check] {a.get_name()} t={t:.2f} HipsZ={hips.translation.z:.1f} FootZ={lfoot.translation.z:.1f} Hand=({rhand.translation.x:.1f},{rhand.translation.y:.1f},{rhand.translation.z:.1f}) HeadZ={head.translation.z:.1f}')
