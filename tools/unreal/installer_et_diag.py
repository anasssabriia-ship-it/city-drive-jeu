# Une seule session editeur : installe la LUT ajustee dans T_Casa_Lut, neutralise les
# overrides inutiles du volume, puis diagnostique les Material Function vehicules.
# Termine par une ligne sentinelle que la chaine externe attend (l'editeur -unattended ne
# rend jamais la main, d'ou la detection par journal plutot qu'un Start-Process -Wait).
import os
import runpy

import unreal

ENV = dict(os.environ)
os.environ['SANS_QUIT'] = '1'

for script in (r'C:\dev\game\tools\unreal\poser_lut_materiau.py',
               r'C:\dev\game\tools\unreal\neutraliser_volume_lut.py',
               r'C:\dev\game\tools\unreal\diag_fonctions_vehicules.py',
               r'C:\dev\game\tools\unreal\lire_entrees_if.py'):
    print('[chaine] execution de', os.path.basename(script), flush=True)
    try:
        src = open(script, encoding='utf8').read().replace(
            'unreal.SystemLibrary.quit_editor()', 'pass')
        exec(compile(src, script, 'exec'), {'__name__': '__main__', '__file__': script})
    except SystemExit:
        pass
    except Exception as e:
        print('[chaine] ECHEC', script, e, flush=True)

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print('[chaine] INSTALLER_ET_DIAG_FINI', flush=True)
unreal.SystemLibrary.quit_editor()
