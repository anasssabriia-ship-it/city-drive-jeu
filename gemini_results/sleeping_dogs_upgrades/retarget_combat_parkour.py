import unreal, traceback

biblio = unreal.EditorAssetLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()
DEST = '/Game/Casa/Personnage/AnimsCombat'
MOROCCO_PATH = '/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/morocco'

def log(msg):
    unreal.log('[retarget-combat] ' + str(msg))

try:
    morocco = unreal.load_asset(MOROCCO_PATH)
    if not morocco:
        raise RuntimeError('Impossible de charger morocco')

    # 1. Animations combat / esquive / hit-react depuis UE5 Mannequin -> morocco via RTG_Manny_Morocco
    rtg_manny = unreal.load_asset('/Game/Casa/Personnage/RTG_Manny_Morocco')
    if not rtg_manny:
        raise RuntimeError('RTG_Manny_Morocco introuvable')
    ctrl_m = unreal.IKRetargeterController.get_controller(rtg_manny)
    src_rig_m = ctrl_m.get_ik_rig(unreal.RetargetSourceOrTarget.SOURCE)
    src_mesh_m = unreal.IKRigController.get_controller(src_rig_m).get_skeletal_mesh() if src_rig_m else None
    if not src_mesh_m:
        src_mesh_m = unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple')
    log(f'Manny source mesh: {src_mesh_m.get_path_name() if src_mesh_m else None}')

    manny_anims = [
        ('/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01', 'MM_Attack_01'),
        ('/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_02', 'MM_Attack_02'),
        ('/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_03', 'MM_Attack_03'),
        ('/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_ChargedAttack', 'MM_ChargedAttack'),
        ('/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Dash', 'MM_Dash'),
        ('/Game/Characters/Mannequins/Anims/Rifle/HitReact/MM_HitReact_Front_Lgt_01', 'MM_HitReact_Front_Lgt_01'),
        ('/Game/Characters/Mannequins/Anims/Rifle/HitReact/MM_HitReact_Front_Hvy_01', 'MM_HitReact_Front_Hvy_01'),
    ]

    if biblio.does_directory_exist(DEST):
        biblio.delete_directory(DEST)

    datas_m = []
    for path, name in manny_anims:
        ad = reg.get_asset_by_object_path(f'{path}.{name}')
        if ad.is_valid():
            datas_m.append(ad)
        else:
            log(f'MANQUE manny: {path}')

    res_m = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        datas_m, src_mesh_m, morocco, rtg_manny, '', '', '', '_Morocco', DEST, False, False, False
    )
    log(f'Manny retargetees: {len(res_m)}')

    # 2. Animations parkour Vault / Hurdle / Roll depuis UEFN Mannequin -> morocco via RTG_UEFN_Morocco
    rtg_uefn = unreal.load_asset('/Game/Casa/Personnage/RTG_UEFN_Morocco')
    if not rtg_uefn:
        raise RuntimeError('RTG_UEFN_Morocco introuvable')
    ctrl_u = unreal.IKRetargeterController.get_controller(rtg_uefn)
    src_rig_u = ctrl_u.get_ik_rig(unreal.RetargetSourceOrTarget.SOURCE)
    src_mesh_u = unreal.IKRigController.get_controller(src_rig_u).get_skeletal_mesh() if src_rig_u else None
    if not src_mesh_u:
        src_mesh_u = unreal.load_asset('/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin')
    log(f'UEFN source mesh: {src_mesh_u.get_path_name() if src_mesh_u else None}')

    uefn_anims = [
        ('/Game/Characters/UEFN_Mannequin/Animations/Traversal/Vault/M_Neutral_Traversal_Vault_1_0_run_F_Lfoot', 'M_Neutral_Traversal_Vault_1_0_run_F_Lfoot'),
        ('/Game/Characters/UEFN_Mannequin/Animations/Traversal/Hurdle/M_Neutral_Traversal_Hurdle_1_0_run_F_Lfoot', 'M_Neutral_Traversal_Hurdle_1_0_run_F_Lfoot'),
        ('/Game/Characters/UEFN_Mannequin/Animations/Jump/M_Neutral_Jump_F_Land_Roll_Lfoot', 'M_Neutral_Jump_F_Land_Roll_Lfoot'),
    ]

    datas_u = []
    for path, name in uefn_anims:
        ad = reg.get_asset_by_object_path(f'{path}.{name}')
        if ad.is_valid():
            datas_u.append(ad)
        else:
            log(f'MANQUE uefn: {path}')

    res_u = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        datas_u, src_mesh_u, morocco, rtg_uefn, '', '', '', '_Morocco', DEST, False, False, False
    )
    log(f'UEFN retargetees: {len(res_u)}')

    # 3. Verifier root motion / force_root_lock et sauvegarder toutes les animations dans DEST
    all_assets = biblio.list_assets(DEST, recursive=True, include_folder=False)
    for asset_path in all_assets:
        a = unreal.load_asset(asset_path.split('.')[0])
        if isinstance(a, unreal.AnimSequence):
            a.set_editor_property('enable_root_motion', False)
            try:
                a.set_editor_property('force_root_lock', True)
            except Exception:
                pass
            biblio.save_loaded_asset(a)
            h0 = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'Hips', 0.0, False).translation
            h1 = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'Hips', a.get_play_length() * 0.5, False).translation
            log(f'OK {a.get_name()} len={a.get_play_length():.2f}s hips0=({h0.x:.1f},{h0.y:.1f},{h0.z:.1f}) hipsMid=({h1.x:.1f},{h1.y:.1f},{h1.z:.1f})')

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log('RETARGET_COMBAT_OK')
except Exception:
    unreal.log_error(traceback.format_exc())
