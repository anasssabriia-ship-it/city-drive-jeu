# Après l'import (tools/mur_foret/import_unreal.py, CASA_IMPORT_URLS=assets/ain_diab_lignes/marquages.glb,...plateaux.glb) :
#   - anciennes lignes de la corniche (emplacement M_r8jhh8 des repères traités 073..076_route_*) -> M_Casa_Invisible ;
#   - marquage sans collision (tools/trottoirs/sans_collision.py).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/ain_diab_lignes/unreal_apres.py
import unreal, runpy, traceback
lib = unreal.EditorAssetLibrary; out = []
try:
    inv = unreal.load_asset('/Game/Casa/Materiaux/M_Casa_Invisible')
    for n in ('SM_073_route_0', 'SM_074_route_1', 'SM_075_route_2', 'SM_076_route_3'):
        sm = unreal.load_asset('/Game/Casa/ReperesTraites/' + n)
        if not sm: out.append('manque ' + n); continue
        sl = sm.get_editor_property('static_materials'); k = 0
        for i, s in enumerate(sl):
            if str(s.get_editor_property('material_slot_name')).split('.')[0] == 'M_r8jhh8':
                s.set_editor_property('material_interface', inv); sl[i] = s; k += 1
        sm.set_editor_property('static_materials', sl); lib.save_loaded_asset(sm, False); out.append('%s : %d emplacement(s) masqué(s)' % (n, k))
    runpy.run_path(r'C:\dev\game\tools\trottoirs\sans_collision.py'); out.append('ok sans_collision')
except Exception: out.append(traceback.format_exc())
open(r'C:\dev\game\tools\ain_diab_lignes\unreal_apres.txt', 'w', encoding='utf8').write('\n'.join(out))
