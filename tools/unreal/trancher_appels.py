"""Tranche la question : les appels de fonction des materiaux de vehicules sont-ils reellement
nuls, ou est-ce mon accesseur Python qui est mauvais ?

Deux preuves independantes :
  1. le graphe de dependances de l'AssetRegistry (construit a partir des vraies references
     d'objets, pas de mes suppositions sur les noms de proprietes) ;
  2. l'inventaire complet des proprietes exposees d'un noeud MaterialFunctionCall, et la lecture
     de toute propriete ressemblant a une fonction.

Rapport : tools/unreal/tranche_appels.txt
"""
import unreal

CIBLES = ['/Game/Vehicle/Material/M_Veh_CarPaint',
          '/Game/Vehicle/Material/M_Veh_Opaque',
          '/Game/Vehicle/Material/M_Veh_FullTexture',
          '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection',
          '/Game/Vehicle/Material/MaterialFunction/VehicleEmissive',
          '/Game/Vehicle/Material/MaterialFunction/DynamicVehicleDamage']
LIGNES = []
mel = unreal.MaterialEditingLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def dit(x):
    LIGNES.append(str(x))
    print('[tranche] ' + str(x))


dit('=== 1. dependances declarees par la registry ===')
for c in CIBLES:
    opt = None
    try:
        opt = unreal.AssetRegistryDependencyOptions(
            include_soft_object_references=True,
            include_hard_secondary_dependencies=True)
    except Exception as e:
        dit('   (options indisponibles: %s)' % e)
    deps = None
    for meth in ('get_dependencies',):
        try:
            deps = getattr(reg, meth)(unreal.TopLevelAssetPath(c), opt) if opt else None
        except Exception as e:
            dit('   %s : echec %s' % (c.split('/')[-1], e))
    if deps is None:
        try:
            deps = unreal.EditorAssetLibrary.list_dependencies(c)
        except Exception as e:
            dit('   %s : list_dependencies en echec (%s)' % (c.split('/')[-1], e))
            deps = []
    cites = [str(d) for d in (deps or []) if 'MaterialFunction' in str(d) or 'Function' in str(d)]
    dit('-- %s : %d dependances, %d citent une fonction' % (c.split('/')[-1],
                                                            len(deps or []), len(cites)))
    for x in sorted(set(cites))[:12]:
        dit('     %s' % x)

dit('')
dit('=== 2. proprietes reelles d un noeud MaterialFunctionCall ===')
FICHE = '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection'
a = unreal.load_asset(FICHE)
exprs = mel.get_material_function_expressions(a)
un_appele = None
for e in exprs:
    if e.get_class().get_name() == 'MaterialExpressionMaterialFunctionCall':
        un_appele = e
        break
if un_appele is None:
    dit('aucun noeud d appel trouve')
else:
    props = [m for m in dir(un_appele) if not m.startswith('_')
             and ('function' in m.lower() or 'asset' in m.lower() or 'info' in m.lower())]
    dit('attributs candidats : %s' % ', '.join(props))
    editor_props = [m for m in dir(unreal.MaterialExpressionMaterialFunctionCall)
                    if not m.startswith('_')]
    dit('accesseurs de la classe : %s' % ', '.join(editor_props[:40]))
    for p in ('function', 'called_function', 'function_asset', 'function_info',
              'function_input', 'function_outputs'):
        try:
            v = un_appele.get_editor_property(p)
            dit('   propriete %-18s -> %s' % (p, v))
        except Exception as ex:
            dit('   propriete %-18s -> indisponible' % p)

open(r'C:\dev\game\tools\unreal\tranche_appels.txt', 'w', encoding='utf8').write(
    '\n'.join(LIGNES) + '\n')
print('[tranche] TRANCHE_APPELS_FINI')
unreal.SystemLibrary.quit_editor()
