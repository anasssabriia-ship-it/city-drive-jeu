# Après l'import des repères du 23/11/2026 (tools/mur_foret/import_unreal.py) : asphalte des trous comblés (M_102865n, comme
# les chaussées des tuiles), puis les réglages habituels (matériau des bordures, sans collision pour les marquages et
# bordures, Nanite retiré des feuillages translucides). Commandlet :
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/retouches_20261123/unreal_retouches.py
import unreal, runpy, traceback
from pathlib import Path
lib = unreal.EditorAssetLibrary; out = []
try:
    asph = unreal.load_asset('/Game/Casa/Materiaux/M_102865n')
    sm = unreal.load_asset('/Game/Casa/Reperes/SM_retouches_20261123_chaussee')
    sl = sm.get_editor_property('static_materials')
    for i, s in enumerate(sl): s.set_editor_property('material_interface', asph); sl[i] = s
    sm.set_editor_property('static_materials', sl); lib.save_loaded_asset(sm, False); out.append('chaussée : %s' % asph)
except Exception: out.append(traceback.format_exc())
for f in ('C:/dev/game/tools/trottoirs/unreal_materiaux.py', 'C:/dev/game/tools/trottoirs/sans_collision.py', 'C:/dev/game/tools/unreal/nanite_transparents.py'):
    try: runpy.run_path(f, run_name='__main__'); out.append('ok ' + f)
    except Exception: out.append(f + '\n' + traceback.format_exc())
Path(r'C:\dev\game\tools\retouches_20261123\unreal_retouches.txt').write_text('\n'.join(out), encoding='utf8')
