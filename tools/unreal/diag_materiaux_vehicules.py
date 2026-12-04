# Diagnose les materiaux de vehicules casses au cook : dependances annoncees mais absentes,
# et appels de MaterialFunction qui ne pointent sur rien. Rapport : tools/unreal/diag_mat_veh.txt
import unreal

RAPPORT = r'C:\dev\game\tools\unreal\diag_mat_veh.txt'
LIGNES = []


def dit(txt):
    LIGNES.append(str(txt))
    print('[diag] ' + str(txt))


def prop(o, *noms):
    for n in noms:
        try:
            return o.get_editor_property(n)
        except Exception:
            continue
    return None


def deps_manquantes(chemin):
    cible = chemin if '.' in chemin else chemin + '.' + chemin.split('/')[-1]
    deps = []
    try:
        deps = unreal.EditorAssetLibrary.list_dependencies(cible) or []
    except Exception as e:
        dit('   (list_dependencies a echoue pour %s : %s)' % (chemin, e))
    manque, hors = [], []
    for d in deps:
        p = str(d)
        if p.startswith('/Script/') or p.startswith('/Class/'):
            continue
        if not (p.startswith('/Game/') or p.startswith('/Engine/')):
            hors.append(p)
            continue
        pa = p if '.' in p else p + '.' + p.split('/')[-1]
        if not unreal.EditorAssetLibrary.does_asset_exist(pa):
            manque.append(pa)
    return deps, manque, hors


def explore_graph(obj, prefixe):
    graphe = prop(obj, 'ed_graph', 'editor_graph')
    if graphe is None:
        dit(prefixe + ' : pas de graphe editeur accessible')
        return
    noeuds = prop(graphe, 'nodes') or []
    dures = {}
    for n in noeuds:
        cn = n.get_class().get_name()
        dures[cn] = dures.get(cn, 0) + 1
        if cn == 'MaterialExpressionCallFunction':
            fn = prop(n, 'function')
            if fn is None:
                dit(prefixe + ' : APPEL DE FONCTION NUL !! noeud %s' % n.get_name())
            else:
                dit(prefixe + ' : appel -> ' + str(fn.get_path_name()))
    tri = sorted(dures.items(), key=lambda kv: -kv[1])
    dit(prefixe + ' : %d noeuds (%s)' % (len(noeuds),
        ', '.join('%s x%d' % (k, v) for k, v in tri[:12])))


CHEMINS_F = [
    '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection',
    '/Game/Vehicle/Material/MaterialFunction/VehicleEmissive',
    '/Game/Vehicle/Material/MaterialFunction/DynamicVehicleDamage',
]
CHEMINS_M = [
    '/Game/Vehicle/Material/M_Veh_CarPaint',
    '/Game/Vehicle/Material/M_Veh_Opaque',
    '/Game/Vehicle/Material/M_Veh_FullTexture',
]

dit('=== FONCTIONS ===')
for c in CHEMINS_F:
    a = unreal.load_asset(c)
    if a is None:
        dit('INTROUVABLE ' + c)
        continue
    dit('%s : inputs=%s outputs=%s' % (c.split('/')[-1],
                                        len(prop(a, 'inputs', 'function_inputs') or []),
                                        len(prop(a, 'outputs', 'function_outputs') or [])))
    deps, manque, hors = deps_manquantes(c)
    dit('   %d dependances, manquantes=%s, hors projet=%s' % (len(deps), manque, hors[:6]))
    explore_graph(a, '   graphe ' + c.split('/')[-1])

dit('')
dit('=== MATERIAUX DE BASE ===')
for c in CHEMINS_M:
    a = unreal.load_asset(c)
    if a is None:
        dit('INTROUVABLE ' + c)
        continue
    dit(c)
    deps, manque, hors = deps_manquantes(c)
    dit('   %d dependances | manquantes: %s' % (len(deps), manque or 'aucune'))
    for p in hors[:8]:
        dit('   hors projet: ' + p)
    explore_graph(a, '   graphe ' + c.split('/')[-1])

dit('')
dit('=== FONCTIONS MATERIAL PRESENTES DANS LE PROJET ===')
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for a in reg.get_assets_by_class(unreal.TopLevelAssetPath('/Script/Engine.MaterialFunction'), True) or []:
    dit('  ' + str(a.get_package_name()))

open(RAPPORT, 'w', encoding='utf8').write('\n'.join(LIGNES) + '\n')
unreal.SystemLibrary.quit_editor()
