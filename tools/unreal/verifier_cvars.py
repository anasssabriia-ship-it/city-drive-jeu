"""Lecture des cvars appliques au demarrage (sans lancer le jeu).

Usage :
  UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript \
    -script=C:/dev/game/tools/unreal/verifier_cvars.py -unattended -nop4 -nosplash
"""
import unreal

NOMS = [
    'r.Shadow.Virtual.Enable',
    'r.DistanceFieldShadowing',
    'r.CustomDepth',
    'r.Lumen.HardwareRayTracing',
    'r.Lumen.Reflections.MaxRoughnessToTraceForFoliage',
    'r.Lumen.ScreenProbeGather.StochasticInterpolation',
    'r.Lumen.ScreenProbeGather.SpatialFilterNumPasses',
    'r.Lumen.TraceMeshSDFs',
    'r.Shadow.CSM.MaxCascades',
    'r.Shadow.MaxCSMResolution',
    'sg.GlobalIlluminationQuality',
    'sg.ReflectionQuality',
    'sg.ShadowQuality',
]

lignes = []
for nom in NOMS:
    try:
        valeur = unreal.SystemLibrary.get_console_variable_int_value(nom)
    except Exception as exc:
        valeur = 'ERREUR %s' % exc
    lignes.append('%s = %s' % (nom, valeur))
    unreal.log('[cvars] %s = %s' % (nom, valeur))

sortie = r'C:\dev\game\export_unreal\verification_cvars.txt'
with open(sortie, 'w', encoding='utf8') as f:
    f.write('\n'.join(lignes) + '\n')
unreal.log('[cvars] rapport ecrit : ' + sortie)
