# Sonde les API Python utiles pour le correctif camera en PIE.
import unreal

unreal.log('[pie_probe] debut')
for obj_name in ('EditorLevelLibrary', 'LevelEditorSubsystem', 'EditorActorSubsystem'):
    obj = getattr(unreal, obj_name, None)
    if obj is None:
        unreal.log('[pie_probe] %s ABSENT' % obj_name)
        continue
    methods = [m for m in dir(obj) if not m.startswith('_') and ('play' in m.lower() or 'pie' in m.lower() or 'world' in m.lower())]
    unreal.log('[pie_probe] %s -> %s' % (obj_name, methods))

unreal.log('[pie_probe] CasaVoiture class = %s' % getattr(unreal, 'CasaVoiture', 'ABSENT'))
unreal.log('[pie_probe] register_slate_post_tick_callback = %s' % hasattr(unreal, 'register_slate_post_tick_callback'))
