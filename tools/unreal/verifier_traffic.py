"""Vérification headless du plugin content-only Traffic et des matériaux véhicule.

Usage :
  UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript \
    -script=C:/dev/game/tools/unreal/verifier_traffic.py -unattended -nop4 -nosplash

Contrôle :
  1. l'asset /Traffic/MaterialFunctions/MF_UnpackTrafficVehicleInstanceCustomData se charge ;
  2. les trois fonctions matériau et les trois bases se recompilent en éditeur ;
  3. le rapport écrit permet de vérifier dans le log qu'il n'y a plus
     « Missing Material Function » ni « If input A must be a primitive type ».
"""
import unreal

SORTIE = r'C:\dev\game\resultats_opencode\verif_traffic_20261120.txt'
FONCTION = '/Traffic/MaterialFunctions/MF_UnpackTrafficVehicleInstanceCustomData'
CIBLES = [
    '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection',
    '/Game/Vehicle/Material/MaterialFunction/VehicleEmissive',
    '/Game/Vehicle/Material/MaterialFunction/DynamicVehicleDamage',
    '/Game/Vehicle/Material/M_Veh_CarPaint',
    '/Game/Vehicle/Material/M_Veh_Opaque',
    '/Game/Vehicle/Material/M_Veh_FullTexture',
]

lignes = []
mf = unreal.load_asset(FONCTION)
lignes.append('FONCTION /Traffic : %s' % (mf.get_path_name() if mf else 'INTROUVABLE'))
unreal.log('[traffic] fonction = %s' % (mf.get_path_name() if mf else 'INTROUVABLE'))

if mf:
    mel = unreal.MaterialEditingLibrary
    try:
        exprs = list(mel.get_material_function_expressions(mf))
        lignes.append('expressions : %d' % len(exprs))
        entrees = [e for e in exprs if e.get_class().get_name() == 'MaterialExpressionFunctionInput']
        sorties = [e for e in exprs if e.get_class().get_name() == 'MaterialExpressionFunctionOutput']
        lignes.append('entrees : %s' % ', '.join(sorted(str(e.get_editor_property('input_name')) for e in entrees)))
        lignes.append('sorties : %s' % ', '.join(sorted(str(e.get_editor_property('output_name')) for e in sorties)))
    except Exception as exc:
        lignes.append('expressions indisponibles : %s' % exc)

for chemin in CIBLES:
    asset = unreal.load_asset(chemin)
    if not asset:
        lignes.append('%s : INTROUVABLE' % chemin.split('/')[-1])
        continue
    try:
        unreal.MaterialEditingLibrary.recompile_material(asset)
        lignes.append('%s : recompile OK' % chemin.split('/')[-1])
        unreal.log('[traffic] recompile %s OK' % chemin.split('/')[-1])
    except Exception as exc:
        lignes.append('%s : recompile ERREUR %s' % (chemin.split('/')[-1], exc))
        unreal.log_error('[traffic] recompile %s ERREUR %s' % (chemin.split('/')[-1], exc))

with open(SORTIE, 'w', encoding='utf8') as f:
    f.write('\n'.join(lignes) + '\n')
unreal.log('[traffic] rapport ecrit : ' + SORTIE)
