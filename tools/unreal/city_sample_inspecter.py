# Inspection des animations de voiture / banc de City Sample copiées dans Casa (2026-11-13).
# -> export_unreal/city_sample_inspection.txt
import unreal
out = []
def L(*a): out.append(' '.join(str(x) for x in a))
I = '/Game/Crowd/Character/Anims/Interacts/'
for n in ('Vehicle_HeroCar_Enter_C', 'Vehicle_HeroCar_Exit', 'Vehicle_HeroCar_Loop', 'Vehicle_HeroCar_Enter_C_Passenger',
          'Bench_Enter_C', 'Bench_Enter_L', 'Bench_Enter_R', 'Bench_Loop', 'Bench_Exit'):
    a = unreal.load_asset(I + n)
    if not a: L('!!', n); continue
    sk = a.get_editor_property('skeleton')
    L('==', n, 'durée %.2f' % a.get_play_length(), 'squelette', sk.get_path_name() if sk else None,
      'root motion', a.get_editor_property('enable_root_motion'))
    try:
        for c in unreal.AnimationLibrary.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT): L('   courbe', c)
    except Exception as e: L('   courbes', e)
    try:
        for ev in unreal.AnimationLibrary.get_animation_notify_events(a):
            L('   notify %.2f' % ev.get_editor_property('trigger_time_offset') if False else '   notify', ev.get_editor_property('notify').get_class().get_name() if ev.get_editor_property('notify') else ev.get_editor_property('notify_name'),
              '%.2f s' % ev.get_time() if hasattr(ev, 'get_time') else '')
    except Exception as e: L('   notifies', e)
    # trajectoire de la racine et du bassin (repère de l'animation, cm)
    try:
        nb = a.get_editor_property('number_of_sampled_keys') if hasattr(a, 'number_of_sampled_keys') else 0
        d = a.get_play_length()
        for t in [0, d * .25, d * .5, d * .75, d]:
            r = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'root', t, False)
            p = unreal.AnimationLibrary.get_bone_pose_for_time(a, 'pelvis', t, False)
            L('   t=%.2f racine %s yaw %.0f | bassin %s' % (t, r.translation, r.rotation.rotator().yaw, p.translation))
    except Exception as e: L('   poses', e)
# scène contextuelle (positions des rôles autour de la voiture)
for n in ('CAS_HeroCar', 'CAS_Roles'):
    a = unreal.load_asset(I + n)
    L('==', n, a.get_class().get_name() if a else None)
    if a:
        for k in ('roles_asset', 'sections', 'override_preview_data', 'mesh_to_component'):
            try: L('  ', k, a.get_editor_property(k))
            except Exception as e: pass
# voiture héros : maillage, os de portière
for p in unreal.EditorAssetLibrary.list_assets('/Game/Vehicle/vehCar_hero', recursive=True):
    o = unreal.EditorAssetLibrary.find_asset_data(p)
    L('hero', p.split('.')[0], o.asset_class_path.asset_name)
open(r'C:\dev\game\export_unreal\city_sample_inspection.txt', 'w', encoding='utf8').write('\n'.join(out))
