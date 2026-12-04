import unreal

unreal.log('[probe] debut')
for nom in dir(unreal):
    n = nom.lower()
    if ('world' in n or 'editor_subsystem' in n) and ('get' in n or 'subsystem' in n):
        unreal.log('[probe] unreal.' + nom)
for cls in ('UnrealEditorSubsystem', 'EditorActorSubsystem', 'EditorLevelLibrary', 'GameplayStatics'):
    obj = getattr(unreal, cls, None)
    if obj is None:
        unreal.log('[probe] %s ABSENT' % cls)
        continue
    methods = [m for m in dir(obj) if not m.startswith('_') and ('world' in m.lower() or 'actor' in m.lower() or 'pawn' in m.lower() or 'controller' in m.lower())]
    unreal.log('[probe] %s -> %s' % (cls, methods))
unreal.log('[probe] fin')
