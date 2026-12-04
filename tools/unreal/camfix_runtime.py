# Correctif camera content-only pour Casa lance avec UnrealEditor.exe -game.
#
# ETAT ACTUEL : SONDE SAFE. Aucun appel aux API de monde de l'editeur (elles
# font crasher le jeu en -game), aucun deplacement de composant. Ce fichier
# sert uniquement a verifier quelles API Python permettent d'atteindre la
# voiture dans le monde de jeu, avant d'activer le correctif d'ancrage.
import time
import unreal

if getattr(unreal, '_casafix_deja_lance', False):
    unreal.log('[casafix] deja actif, ignore')
else:
    unreal._casafix_deja_lance = True
    _DERNIER = [0.0]
    _FAIT = [False]

    def _log(*parts):
        unreal.log('[casafix] ' + ' '.join(str(p) for p in parts))

    def _cmdline():
        try:
            return unreal.SystemLibrary.get_command_line().lower()
        except Exception:
            return ''

    def _tick(delta_time):
        if _FAIT[0]:
            return
        maintenant = time.time()
        if maintenant - _DERNIER[0] < 10.0:
            return
        _DERNIER[0] = maintenant
        _FAIT[0] = True
        _log('sonde safe, -game =', '-game' in _cmdline())
        for cls in ('UnrealEditorSubsystem', 'EditorLevelLibrary', 'EditorActorSubsystem',
                    'GameplayStatics', 'SystemLibrary', 'KismetSystemLibrary'):
            obj = getattr(unreal, cls, None)
            if obj is None:
                _log(cls, 'ABSENT')
                continue
            noms = [m for m in dir(obj) if not m.startswith('_') and any(
                k in m.lower() for k in ('world', 'viewport', 'player', 'pawn', 'actor', 'context'))]
            _log(cls, '->', ', '.join(noms[:24]))
        _log('has get_engine_subsystem =', hasattr(unreal, 'get_engine_subsystem'))
        _log('has find_object =', hasattr(unreal, 'find_object'))

    if '-game' in _cmdline():
        try:
            unreal.register_slate_post_tick_callback(_tick)
            _log('sonde enregistree (-game)')
        except Exception as e:
            unreal.log_error('[casafix] echec callback: %s' % e)
    else:
        _log('inactif (pas -game)')
