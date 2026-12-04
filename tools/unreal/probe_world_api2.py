import unreal

def log(*p):
    unreal.log('[probe2] ' + ' '.join(str(x) for x in p))

for mot in ('engine', 'world', 'viewport', 'game', 'context', 'subsystem'):
    noms = [n for n in dir(unreal) if mot in n.lower()]
    log('unreal.*%s* -> %s' % (mot, noms[:40]))

for cls in ('SystemLibrary', 'KismetSystemLibrary', 'GameplayStatics', 'Engine', 'UnrealEditorSubsystem'):
    obj = getattr(unreal, cls, None)
    if obj is None:
        log('%s ABSENT' % cls)
        continue
    noms = [m for m in dir(obj) if not m.startswith('_') and any(
        k in m.lower() for k in ('world', 'viewport', 'context', 'player', 'pawn', 'actor'))]
    log('%s -> %s' % (cls, noms))

for fn in ('get_engine_subsystem', 'get_editor_subsystem', 'find_object', 'load_object', 'new_object'):
    log('has %s = %s' % (fn, hasattr(unreal, fn)))
