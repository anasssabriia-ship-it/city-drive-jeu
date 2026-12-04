# Après l'import du grand chantier (tools/mur_foret/import_unreal.py, mot-clé grand_chantier/) : les emplacements de
# matériau des SM_grand_chantier_* reçoivent /Game/Casa/Materiaux/<nom de l'emplacement> (asphalte M_102865n, trottoir
# M_8i8j9i, bordure M_ihuu3v), puis matériaux des tuiles réimportées (reparer_tuile), marquages lissés (anciens marquages
# des tuiles masqués), réglages habituels (bordures, sans collision des marquages, Nanite des feuillages).
#   CASA_TUILES=SM_tile__4__1,SM_tile__3__1 UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py
import unreal, runpy, traceback, os
from pathlib import Path
lib = unreal.EditorAssetLibrary; out = []
try:
    for a in lib.list_assets('/Game/Casa/Reperes', recursive=False, include_folder=False):
        if not a.split('/')[-1].startswith(('SM_grand_chantier_', 'SM_ilots_ville_')): continue
        sm = unreal.load_asset(a.split('.')[0]); sl = sm.get_editor_property('static_materials')
        for i, s in enumerate(sl):
            base = str(s.get_editor_property('material_slot_name')).split('.')[0]; mi = unreal.load_asset('/Game/Casa/Materiaux/' + base)
            if mi: s.set_editor_property('material_interface', mi); sl[i] = s
            else: out.append('matériau absent ' + base)
        sm.set_editor_property('static_materials', sl); lib.save_loaded_asset(sm, False); out.append('%s : %d emplacements' % (sm.get_name(), len(sl)))
except Exception: out.append(traceback.format_exc())
for f in ('C:/dev/game/tools/unreal/reparer_tuile.py', 'C:/dev/game/tools/unreal/marquages_lisses.py', 'C:/dev/game/tools/trottoirs/unreal_materiaux.py',
          'C:/dev/game/tools/trottoirs/sans_collision.py', 'C:/dev/game/tools/unreal/nanite_transparents.py'):
    try: runpy.run_path(f, run_name='__main__'); out.append('ok ' + f)
    except Exception: out.append(f + '\n' + traceback.format_exc())
    if f.endswith('marquages_lisses.py'):        # (puis les marquages arrondis, même script)
        os.environ['CASA_MARQ'] = 'assets/marquages_arrondis'
        try: runpy.run_path(f, run_name='__main__'); out.append('ok arrondis')
        except Exception: out.append('arrondis\n' + traceback.format_exc())
Path(r'C:\dev\game\tools\grand_chantier\unreal_apres.txt').write_text('\n'.join(out), encoding='utf8')
