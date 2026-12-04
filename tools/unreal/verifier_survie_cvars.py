"""Verifie que les cvars configures survivent aux commandes sg.* du jeu.

FCasaReglages::AppliquerQualite() (CasaReglages.cpp:72-112) envoie les commandes
sg.* APRES le demarrage. On les rejoue ici en headless et on releve les valeurs :
si r.DistanceFieldShadowing repasse a 1, la configuration [SystemSettings] est
ecrasee en jeu reel et il faut un override dans DefaultScalability.ini.

Usage : UnrealEditor-Cmd.exe Casa.uproject -run=pythonscript
        -script=C:/dev/game/tools/unreal/verifier_survie_cvars.py -unattended -nop4 -nosplash
"""
import unreal

CIBLES = [
    'r.Shadow.Virtual.Enable', 'r.DistanceFieldShadowing', 'r.CustomDepth',
    'r.Lumen.HardwareRayTracing', 'r.Lumen.Reflections.MaxRoughnessToTraceForFoliage',
    'r.Lumen.ScreenProbeGather.StochasticInterpolation',
    'r.Lumen.ScreenProbeGather.SpatialFilterNumPasses', 'r.Lumen.TraceMeshSDFs',
    'r.Shadow.CSM.MaxCascades', 'r.Shadow.MaxCSMResolution',
]

# Commandes exactes de CasaReglages.cpp :72-112 en profil qualite (bHaut=true).
COMMANDES = [
    'sg.ViewDistanceQuality 3', 'sg.FoliageQuality 3', 'sg.TextureQuality 3',
    'sg.EffectsQuality 3', 'sg.PostProcessQuality 3', 'sg.ReflectionQuality 2',
    'sg.GlobalIlluminationQuality 1', 'sg.ShadowQuality 2',
    'r.Shadow.CSM.MaxCascades 4', 'r.Shadow.MaxCSMResolution 2048',
    'r.Lumen.TraceMeshSDFs 1',
]


def lire():
    out = {}
    for nom in CIBLES:
        try:
            out[nom] = unreal.SystemLibrary.get_console_variable_int_value(nom)
        except Exception as exc:
            out[nom] = 'ERREUR %s' % exc
    return out


avant = lire()
for cmd in COMMANDES:
    try:
        unreal.SystemLibrary.execute_console_command(None, cmd)
    except Exception as exc:
        unreal.log('[survie] echec commande %s : %s' % (cmd, exc))
apres = lire()

lignes = ['%-58s %10s %10s' % ('cvar', 'avant', 'apres sg.*')]
for nom in CIBLES:
    lignes.append('%-58s %10s %10s' % (nom, avant[nom], apres[nom]))
    unreal.log('[survie] %s : %s -> %s' % (nom, avant[nom], apres[nom]))
sortie = r'C:\dev\game\export_unreal\survie_cvars.txt'
with open(sortie, 'w', encoding='utf8') as f:
    f.write('\n'.join(lignes) + '\n')
unreal.log('[survie] rapport ecrit : ' + sortie)
