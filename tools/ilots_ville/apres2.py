# Îlots 2e passe + MetaRoad (2026-11-24) : après l'import des trous_* et des marquages nettoyés :
# matériau des bouche-trous (M_MR_Plaque), marquages lissés + arrondis (matériau, anciens masqués), sans collision.
import runpy, os, traceback
from pathlib import Path
out = []
for f, env in (('C:/dev/game/tools/ilots_ville/unreal_materiaux_asphalte.py', None), ('C:/dev/game/tools/unreal/marquages_lisses.py', 'assets/marquages_lisses'),
               ('C:/dev/game/tools/unreal/marquages_lisses.py', 'assets/marquages_arrondis'), ('C:/dev/game/tools/trottoirs/sans_collision.py', None)):
    if env: os.environ['CASA_MARQ'] = env
    try: runpy.run_path(f, run_name='__main__'); out.append('ok %s %s' % (f, env or ''))
    except Exception: out.append(f + '\n' + traceback.format_exc())
Path(r'C:\dev\game\tools\ilots_ville\apres2.txt').write_text('\n'.join(out), encoding='utf8')
