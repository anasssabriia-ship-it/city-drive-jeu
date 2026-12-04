# Ouvre les MaterialFunction de vehicupes pour trouver LE noeud If fautif signale au cook :
#   (Function DynamicVehicleDamage|SafeNormalize) (Node If) If input A must be a primitive type
#   (Function VehicleImperfection) (Node If) If input A must be a primitive type
# et reporte pour chacun le type choisi (IfType) et la nature de l'entree A.
import unreal

CHEMINS = [
    '/Game/Vehicle/Material/MaterialFunction/DynamicVehicleDamage',
    '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection',
    '/Game/Vehicle/Material/MaterialFunction/VehicleEmissive',
]
RAPPORT = r'C:\dev\game\tools\unreal\diag_if.txt'
LIGNES = []


def dit(x):
    LIGNES.append(str(x))
    print('[if] ' + str(x))


for c in CHEMINS:
    f = unreal.load_asset(c)
    if f is None:
        dit('INTROUVABLE ' + c)
        continue
    graphe = None
    for prop in ('ed_graph', 'editor_property', 'function_graph'):
        try:
            graphe = f.get_editor_property(prop)
            if graphe:
                break
        except Exception:
            continue
    dit('== %s (graphe: %s)' % (c, graphe))
    if graphe is None:
        continue
    noeuds = graphe.get_editor_property('nodes') or []
    dits = 0
    for n in noeuds:
        cn = n.get_class().get_name()
        if cn != 'MaterialExpressionIf':
            continue
        dits += 1
        infos = []
        for p in ('if_type', 'a', 'b', 'c', 'd'):
            try:
                v = n.get_editor_property(p)
            except Exception:
                v = '?'
            if hasattr(v, 'get_editor_property'):
                try:
                    src = v.get_editor_property('output')
                    infos.append('%s<-%s' % (p, src.get_class().get_name() if src else 'rien'))
                except Exception:
                    infos.append('%s=?' % p)
            else:
                infos.append('%s=%s' % (p, v))
        dit('   If %s : %s' % (n.get_name(), ' '.join(infos)))
    dit('   %d noeuds, %d If' % (len(noeuds), dits))

open(RAPPORT, 'w', encoding='utf8').write('\n'.join(LIGNES) + '\n')
unreal.SystemLibrary.quit_editor()
