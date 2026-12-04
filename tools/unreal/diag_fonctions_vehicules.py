"""Diagnostic editeur des Material Function vehicules qui font echouer la cuisson.

Deux symptomes au cook :
  A. « Missing Material Function » (VehicleImperfection, VehicleEmissive, DynamicVehicleDamage)
  B. « (Function DynamicVehicleDamage|SafeNormalize) (Node If) If input A must be a primitive type »

On verifie donc, dans l'ordre :
  1. est-ce que chaque fonction referencee (projet ET moteur) se charge reellement ;
  2. quels noeuds d'appel de fonction pointent vers une fonction nulle ;
  3. pour chaque MaterialExpressionIf rencontre, ce qui alimente ses entrees A/B/C/D
     (une entree non primitive — vecteur, texture — explique l'erreur B).
Rapport : tools/unreal/diag_if.txt
"""
import unreal

FONCTIONS = [
    '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection',
    '/Game/Vehicle/Material/MaterialFunction/VehicleEmissive',
    '/Game/Vehicle/Material/MaterialFunction/DynamicVehicleDamage',
    '/Game/Vehicle/Material/MaterialFunction/HSV_Modulate',
    '/Game/Vehicle/Material/MaterialFunction/LocalPositionMasks',
    '/Game/Material/MaterialFunction/ColorCorrectHSV',
    '/Game/Material/MaterialFunction/MF_MaskEdge',
    '/Game/Material/MaterialFunction/MF_NormalStrength',
    '/Game/Crowd/Character/Shared/MaterialFunctions/MF_NormalStrength',
    '/Game/Effect/Vehicle/Material/Game_BrokenWindshieldFunction',
    '/Engine/Functions/Engine_MaterialFunctions02/SafeNormalize',
    '/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals',
    '/Engine/Functions/Engine_MaterialFunctions02/Texturing/HeightLerp',
    '/Engine/Functions/Engine_MaterialFunctions02/Texturing/HeightLerpWithTwoHeightMaps',
    '/Engine/Functions/Engine_MaterialFunctions02/Texturing/RaiseBlackLevelsByPercentage',
    '/Engine/Functions/Engine_MaterialFunctions03/Procedurals/HeightToNormalSmooth',
    '/Engine/Functions/Engine_MaterialFunctions02/Utility/AppendMany',
    '/Engine/Functions/Engine_MaterialFunctions03/Math/RemapValueRange',
    '/Engine/Functions/Engine_MaterialFunctions02/UVs/BoundingBoxBased_0-1_UVW',
    '/Engine/Functions/Engine_MaterialFunctions01/Gradient/LinearGradient',
]
CIBLES_AVEC_GRAPHE = FONCTIONS[:3]
RAPPORT = r'C:\dev\game\tools\unreal\diag_if.txt'
LIGNES = []


def dit(x):
    LIGNES.append(str(x))
    print('[veh] ' + str(x))


def input_source(noed, prop):
    """Classe du noeud qui alimente une entree, ou 'rien'/'non relie'."""
    try:
        entree = noed.get_editor_property(prop)
    except Exception:
        return prop + ':?'
    if entree is None:
        return prop + ':nul'
    try:
        src = entree.get_editor_property('output')
    except Exception:
        return prop + ':?'
    if src is None:
        return prop + ':non relie'
    try:
        return prop + ':' + src.get_class().get_name().replace('MaterialExpression', '')
    except Exception:
        return prop + ':?'


for c in FONCTIONS:
    a = unreal.load_asset(c)
    dit('charge %s -> %s' % (c, 'OK' if a else 'ECHEC (asset introuvable ou non chargeable)'))

for c in CIBLES_AVEC_GRAPHE:
    f = unreal.load_asset(c)
    if f is None:
        continue
    graphe = None
    for prop in ('ed_graph',):
        try:
            graphe = f.get_editor_property(prop)
        except Exception as e:
            dit('  graphe %s indisponible : %s' % (c, e))
    if graphe is None:
        continue
    noeuds = graphe.get_editor_property('nodes') or []
    ifs = [n for n in noeuds if n.get_class().get_name() == 'MaterialExpressionIf']
    appels = [n for n in noeuds if n.get_class().get_name() == 'MaterialExpressionCallFunction']
    dit('== %s : %d noeuds, %d If, %d appels de fonction' % (c.split('/')[-1], len(noeuds),
                                                              len(ifs), len(appels)))
    for n in appels:
        try:
            fn = n.get_editor_property('function')
        except Exception:
            fn = None
        if fn is None:
            dit('   APPEL NUL : noeud %s -> fonction absente (Missing Material Function)' % n.get_name())
        else:
            dit('   appel ok : %s' % fn.get_path_name())
    for n in ifs:
        entrees = ' '.join(input_source(n, p) for p in ('a', 'b', 'c', 'd'))
        try:
            type_if = n.get_editor_property('if_type')
        except Exception:
            type_if = '?'
        dit('   If %-22s type=%s | %s' % (n.get_name(), type_if, entrees))

open(RAPPORT, 'w', encoding='utf8').write('\n'.join(LIGNES) + '\n')
unreal.SystemLibrary.quit_editor()
