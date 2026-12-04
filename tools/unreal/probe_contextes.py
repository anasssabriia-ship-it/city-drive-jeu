"""Sonde SAFE des contextes Python utilisables pour obtenir le monde de jeu.

Chaque appel est logge AVANT d'etre execute : si le processus crashe, le dernier
log identifie l'appel coupable. Aucun de ces appels ne modifie le jeu.

Usage :
  UnrealEditor-Cmd.exe Casa.uproject -run=pythonscript -script=.../probe_contextes.py
  (ou) -ExecCmds="py .../probe_contextes.py" dans le jeu -game.
"""
import unreal


def log(*p):
    unreal.log('[ctx] ' + ' '.join(str(x) for x in p))


def essai(nom, fn):
    log('AVANT', nom)
    try:
        r = fn()
        log('APRES', nom, '->', repr(r)[:200])
        return r
    except Exception as e:
        log('ERREUR', nom, '->', str(e)[:200])
        return None


log('=== debut sonde contextes ===')
log('commandline =', unreal.SystemLibrary.get_command_line()[:200])

# 1. SystemLibrary.get_world : le plus prometteur, aucun argument.
w = essai('SystemLibrary.get_world()', lambda: unreal.SystemLibrary.get_world())
if w is not None:
    essai('GameplayStatics.get_all_actors_of_class(world, CasaVoiture)',
          lambda: list(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CasaVoiture))[:5])

# 2. GameViewportSubsystem (engine subsystem, disponible en -game).
def _vp():
    s = unreal.get_engine_subsystem(unreal.GameViewportSubsystem)
    return s
vp = essai('get_engine_subsystem(GameViewportSubsystem)', _vp)
if vp is not None:
    for m in ('get_game_viewport', 'get_world', 'get_viewport_world'):
        if hasattr(vp, m):
            essai('GameViewportSubsystem.' + m + '()', lambda m=m: getattr(vp, m)())

# 3. GameplayStatics.get_world avec le pawn/controller courant comme contexte.
def _pc():
    return unreal.GameplayStatics.get_player_controller(None, 0)
pc = essai('GameplayStatics.get_player_controller(None,0)', _pc)
if pc is not None:
    essai('GameplayStatics.get_world(player_controller)', lambda: unreal.GameplayStatics.get_world(pc))
    essai('get_all_actors_of_class(player_controller, CasaVoiture)',
          lambda: list(unreal.GameplayStatics.get_all_actors_of_class(pc, unreal.CasaVoiture))[:5])
    pawn = essai('player_controller.get_pawn()', lambda: pc.get_pawn())
    if pawn is not None:
        essai('GameplayStatics.get_world(pawn)', lambda: unreal.GameplayStatics.get_world(pawn))
        essai('get_all_actors_of_class(pawn, CasaVoiture)',
              lambda: list(unreal.GameplayStatics.get_all_actors_of_class(pawn, unreal.CasaVoiture))[:5])

# 4. find_object : le monde porte un nom stable en PIE (-game).
for chemin in ('/Engine/Transient.GameEngine:GameInstance_0.World',
               '/Engine/Transient.GameEngine:GameInstance_0.CasaMap',
               '/Game/Maps/CasaMap.CasaMap'):
    essai('find_object(%s)' % chemin, lambda p=chemin: unreal.find_object(None, p))

log('=== fin sonde contextes ===')
