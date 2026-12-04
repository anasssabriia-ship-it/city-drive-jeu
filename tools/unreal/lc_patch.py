# Declenche une compilation Live Coding apres le demarrage de l'editeur.
# Le DLL charge est l'ancien (autorise par Smart App Control) ; le patch doit
# remplacer uniquement l'implementation de StabiliserCamera() (ancrage rigide).
import time
import unreal

_DEBUT = time.time()
_FAIT = [False]
_SOURCE = r'C:\dev\Casa\Source\Casa\CasaVoiture.cpp'


def _patch(delta_time):
    if _FAIT[0] or time.time() - _DEBUT < 25.0:
        return
    _FAIT[0] = True
    # Toucher le fichier apres le demarrage : Live Coding ne detecte que les
    # changements posterieurs a l'initialisation du console Live Coding.
    with open(_SOURCE, 'a', encoding='utf-8') as f:
        f.write('\n// declencheur de patch Live Coding\n')
    unreal.log('[lc_patch] source touche, lancement de LiveCoding.Compile')
    unreal.SystemLibrary.execute_console_command(None, 'LiveCoding.Compile')


unreal.register_slate_post_tick_callback(_patch)
unreal.log('[lc_patch] callback enregistree')
