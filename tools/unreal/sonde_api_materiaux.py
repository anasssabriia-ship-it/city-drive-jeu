"""Exploration ciblee de l'API Python utile a reparer les materiaux de vehicules.

Question posee : peut-on, sans editer a la main, atteindre le graphe d'une MaterialFunction
(et en particulier le noeud If qui recoit une entree non primitive dans SafeNormalize) ?
On teste systematiquement les accesseurs connus et on releve les fonctions imbriquees
(SafeNormalize est declare comme « DynamicVehicleDamage|SafeNormalize », donc fonction imbriquee
du paquet, pas un asset separe).

Rapport : tools/unreal/sonde_api_materiaux.txt
"""
import unreal

LIGNES = []


def dit(x):
    LIGNES.append(str(x))
    print('[sonde] ' + str(x))


def tester(obj, props):
    ok = {}
    for p in props:
        try:
            v = obj.get_editor_property(p)
            ok[p] = type(v).__name__ + ('[%d]' % len(v) if hasattr(v, '__len__') else '')
        except Exception:
            pass
    return ok


dit('--- MaterialEditingLibrary : fonctions disponibles ---')
mel = [m for m in dir(unreal.MaterialEditingLibrary) if not m.startswith('_')]
dit(', '.join(mel))

FICHE = '/Game/Vehicle/Material/MaterialFunction/DynamicVehicleDamage'
IMPERF = '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection'
BASE = '/Game/Vehicle/Material/M_Veh_CarPaint'
MI = '/Game/Vehicle/vehCar_vehicle12/Material/MI/MI_vehCar_vehicle12_2'

for label, chemin in (('MaterialFunction', FICHE), ('MaterialFunction', IMPERF),
                      ('Material', BASE), ('MI', MI)):
    a = unreal.load_asset(chemin)
    if a is None:
        dit('%s : %s non charge' % (label, chemin))
        continue
    dit('== %s (%s)' % (label, chemin.split('/')[-1]))
    candidats = ['ed_graph', 'editor_property', 'editor_only', 'functions', 'nested_functions',
                 'function_group_name', 'description', 'expression_collection', 'expressions',
                 'parent', 'scalar_parameter_sets', 'vector_parameter_sets',
                 'texture_parameter_sets', 'static_switch_parameter_sets',
                 'game_instance_texture_parameter_sets', 'editor_parameter_groups',
                 'first_class_dependencies', 'source_functions']
    dit('   accessible : ' + repr(tester(a, candidats)))
    noms = [m for m in dir(a) if 'graph' in m.lower() or 'function' in m.lower()
            or 'expression' in m.lower()]
    dit('   attributs lies au graphe/fonctions : ' + ', '.join(noms))

# les paquets imbriques d'un MaterialFunction (objet interne) sont visibles par la registry
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for chemin in (FICHE, IMPERF):
    dit('--- recherche de fonctions imbriquees pour %s ---' % chemin.split('/')[-1])
    try:
        sous = reg.get_assets_by_package_name(chemin.rsplit('.', 1)[0], True) or []
        for s in sous:
            dit('   %s (%s)' % (s.get_object_path(), s.asset_class_path.asset_name))
    except Exception as e:
        dit('   get_assets_by_package_name indisponible : %s' % e)
try:
    mf = unreal.MaterialFunction
    dit('--- MaterialFunction : tous les accesseurs publics ---')
    dit(', '.join(m for m in dir(mf) if not m.startswith('_')
                  and (m.islower() or 'editor' in m or 'graph' in m or 'function' in m)))
except Exception as e:
    dit('MaterialFunction dir : %s' % e)

open(r'C:\dev\game\tools\unreal\sonde_api_materiaux.txt', 'w', encoding='utf8').write(
    '\n'.join(LIGNES) + '\n')
print('[sonde] SONDE_API_FINI')
unreal.SystemLibrary.quit_editor()
