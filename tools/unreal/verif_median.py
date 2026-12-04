import unreal
sm = unreal.load_asset('/Game/Casa/ReperesTraites/SM_sys_median_corps')
bs = sm.get_editor_property('body_setup')
unreal.log('[casa] median flag %s' % (bs.get_editor_property('collision_trace_flag') if bs else None))
acteurs = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if 'median' in a.get_actor_label().lower()] if False else []
