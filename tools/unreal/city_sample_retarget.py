# City Sample -> morocco (2026-11-13) : retarget des animations de voiture et de banc (squelette SK_Base de City Sample)
# sur morocco (/Game/Casa/Personnage/AnimsCS/*_Morocco, root motion coupé : la translation reste dans les hanches),
# + tables pour le C++ (tools/unreal/cpp/Source/Casa/CasaAnimsCS.h) : par animation, toutes les 1/30 s, racine
# (x, y, z, lacet, repère de la voiture héros) et ouverture de la portière (os de la voiture, animation *_Car).
# Commandlet dans Casa : UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=city_sample_retarget.py
import unreal, os
biblio = unreal.EditorAssetLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()
reg = unreal.AssetRegistryHelpers.get_asset_registry()
out = []
def L(*a): out.append(' '.join(str(x) for x in a))
I = '/Game/Crowd/Character/Anims/Interacts/'
DEST = '/Game/Casa/Personnage/AnimsCS'
NOMS = ['Vehicle_HeroCar_Enter_C', 'Vehicle_HeroCar_Exit', 'Vehicle_HeroCar_Loop', 'Vehicle_HeroCar_Enter_C_Passenger',
        'Bench_Enter_C', 'Bench_Enter_L', 'Bench_Enter_R', 'Bench_Loop', 'Bench_Exit']

# maillage source au squelette SK_Base (un corps de la foule)
src = unreal.load_asset('/Game/Character/Player/Female/Meshes/SKM_PlayerFemale_Base')   # squelette SK_Base
if src and src.skeleton.get_name() != 'SK_Base': src = None
for d in reg.get_assets_by_path('/Game/Crowd/Character', recursive=True):
    if str(d.asset_class_path.asset_name) != 'SkeletalMesh': continue
    m = unreal.load_asset(str(d.package_name))
    if m and m.skeleton and m.skeleton.get_name() == 'SK_Base' and 'body' in m.get_name().lower(): src = m; break
if src is None:
    for d in reg.get_assets_by_path('/Game/Crowd/Character', recursive=True):
        if str(d.asset_class_path.asset_name) != 'SkeletalMesh': continue
        m = unreal.load_asset(str(d.package_name))
        if m and m.skeleton and m.skeleton.get_name() == 'SK_Base': src = m; break
L('maillage source', src.get_path_name() if src else None)
morocco = unreal.load_asset('/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/morocco')
rig_m = unreal.load_asset('/Game/Casa/Personnage/IK_Morocco')

# rig IK de la source + retargeter
def rig(nom, sk):
    chemin = '/Game/Casa/Personnage/' + nom
    r = unreal.load_asset(chemin) or outils.create_asset(nom, '/Game/Casa/Personnage', unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(r); c.set_skeletal_mesh(sk); c.apply_auto_generated_retarget_definition()
    try: c.apply_auto_fbik()
    except Exception: pass
    biblio.save_loaded_asset(r); return r
rig_s = rig('IK_CS_Base', src)
chemin = '/Game/Casa/Personnage/RTG_CSBase_Morocco'
rt = unreal.load_asset(chemin) or outils.create_asset('RTG_CSBase_Morocco', '/Game/Casa/Personnage', unreal.IKRetargeter, unreal.IKRetargetFactory())
c = unreal.IKRetargeterController.get_controller(rt)
c.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, rig_s); c.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, rig_m)
try:
    if c.get_num_retarget_ops() == 0: c.add_default_ops()
    c.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.SOURCE, rig_s); c.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, rig_m)
except Exception as e: L('ops', e)
c.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
try: c.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET)
except Exception as e: L('align', e)
for ch in unreal.IKRigController.get_controller(rig_m).get_retarget_chains(): L('  chaîne', ch.chain_name, '<-', c.get_source_chain(ch.chain_name))
biblio.save_loaded_asset(rt)

# retarget des animations
if biblio.does_directory_exist(DEST): biblio.delete_directory(DEST)
donnees = [reg.get_asset_by_object_path(I + n + '.' + n) for n in NOMS]
res = unreal.IKRetargetBatchOperation.duplicate_and_retarget(donnees, src, morocco, rt, '', '', '', '_Morocco', DEST, False, False, False)
L('retargetées', len(res))
for n in NOMS:
    a = unreal.load_asset(DEST + '/' + n + '_Morocco')
    if not a: L('!! manque', n); continue
    a.set_editor_property('enable_root_motion', False)
    biblio.save_loaded_asset(a)
    h0 = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'Hips', 0.0, False).translation
    h1 = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'Hips', a.get_play_length(), False).translation
    L('  %s %.2f s hanches %s -> %s' % (n, a.get_play_length(), h0, h1))

# tables : racine (source) + portière (animation de la voiture héros)
os_porte = None
car = unreal.load_asset('/Game/Vehicle/vehCar_hero/Animation/Interactions/Vehicle_HeroCar_Enter_C_Car')
if car:
    sk = car.get_editor_property('skeleton')
    noms_os = [str(n) for n in unreal.AnimationLibrary.get_animation_track_names(car)] if hasattr(unreal.AnimationLibrary, 'get_animation_track_names') else []
    L('os voiture', noms_os[:60])
    os_porte = 'door_front_open_l' if 'door_front_open_l' in noms_os else None
L('os de portière', os_porte)
def porte(anim_car, t, os_p):
    if not anim_car or not os_porte: return 0.0
    q0 = unreal.AnimationLibrary.get_bone_pose_for_time(anim_car, os_p, 0.0, False).rotation
    q = unreal.AnimationLibrary.get_bone_pose_for_time(anim_car, os_p, t, False).rotation
    import math
    dot = abs(q0.x * q.x + q0.y * q.y + q0.z * q.z + q0.w * q.w)
    return 2 * math.acos(min(1.0, dot)) * 57.2958
cars = {'Vehicle_HeroCar_Enter_C': 'Vehicle_HeroCar_Enter_C_Car', 'Vehicle_HeroCar_Exit': 'Vehicle_HeroCar_Exit_Car',
        'Vehicle_HeroCar_Enter_C_Passenger': 'Vehicle_HeroCar_Enter_C_Passenger_Car'}
h = ['// Généré par tools/unreal/city_sample_retarget.py (City Sample, 2026-11-13) : ne pas modifier à la main.',
     '// Par animation, toutes les 1/30 s : racine x, y, z (cm, repère de la voiture héros : x avant, y droite),',
     '// lacet de la racine (degrés), ouverture de la portière (degrés).', '#pragma once', '']
for n in NOMS:
    a = unreal.load_asset(I + n)
    ac = unreal.load_asset('/Game/Vehicle/vehCar_hero/Animation/Interactions/' + cars[n]) if n in cars else None
    d = a.get_play_length(); k = int(d * 30) + 1
    vals = []
    for i in range(k):
        t = min(d, i / 30.0)
        r = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'root', t, False)
        vals.append('{%.1ff,%.1ff,%.1ff,%.1ff,%.1ff}' % (r.translation.x, r.translation.y, r.translation.z, r.rotation.rotator().yaw, porte(ac, t, 'door_front_open_r' if 'Passenger' in n else 'door_front_open_l')))
    h.append('static const float CS_%s[][5] = {%s};' % (n, ','.join(vals)))
    h.append('static constexpr int32 CS_%s_N = %d;' % (n, k))
    if ac: L('  porte %s max %.0f°' % (n, max(float(v.split(',')[4].rstrip('f}')) for v in vals)))
open(r'C:\dev\game\tools\unreal\cpp\Source\Casa\CasaAnimsCS.h', 'w', encoding='utf8').write('\n'.join(h) + '\n')
open(r'C:\dev\game\export_unreal\city_sample_retarget.txt', 'w', encoding='utf8').write('\n'.join(out))
