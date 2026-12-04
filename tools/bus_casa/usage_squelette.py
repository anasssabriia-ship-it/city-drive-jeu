# Matériaux des caisses (SK) de la 190E et du bus : drapeau « utilisé avec un maillage à squelette » (sinon accroc au
# premier affichage en jeu : « Had to pass SMU back to game thread »), 2026-11-22.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/bus_casa/usage_squelette.py
import unreal
lib = unreal.EditorAssetLibrary; out = []
for nom in ('mercedes_190e_evo2', 'casabus', 'bmw_m5_f90'):
    sk = unreal.load_asset('/Game/Casa/Voitures/%s/SK_%s' % (nom, nom))
    if not sk: out.append('ABSENT ' + nom); continue
    for m in sk.get_editor_property('materials'):
        mi = m.get_editor_property('material_interface'); base = mi.get_base_material() if mi else None
        if base and not base.get_editor_property('used_with_skeletal_mesh'):
            base.set_editor_property('used_with_skeletal_mesh', True)
            unreal.MaterialEditingLibrary.recompile_material(base); lib.save_loaded_asset(base, False); out.append('corrigé ' + base.get_path_name())
        else: out.append('ok ' + (base.get_path_name() if base else 'None'))
    out.append('%s physique %s' % (nom, sk.get_editor_property('physics_asset')))
open(r'C:\dev\game\tools\bus_casa\usage_squelette.txt', 'w', encoding='utf8').write('\n'.join(out))
