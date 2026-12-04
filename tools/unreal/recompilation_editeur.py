"""Boucle serieuse pour les materiaux de vehicules : reproduire le defaut EN EDITEUR, puis
verifier qu'il disparait apres correctif — sans passer par une cuisson de 7 minutes.

Ce que cette passe etablit :
  1. les vrais noms d'attributs des noeuds If et MaterialFunctionCall (inventaire complet),
  2. si la registry connait encore le lien fonction -> materiaux (get_materials_referencing_function),
  3. si recompiler la base dans l'editeur reproduit les messages du cook
     (« Missing Material Function », « If input A must be a primitive type »).

Rapport : tools/unreal/recompilation_editeur.txt
"""
import unreal

FONCTIONS = {
    'VehicleImperfection': '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection',
    'VehicleEmissive': '/Game/Vehicle/Material/MaterialFunction/VehicleEmissive',
    'DynamicVehicleDamage': '/Game/Vehicle/Material/MaterialFunction/DynamicVehicleDamage',
}
BASES = {
    'M_Veh_CarPaint': '/Game/Vehicle/Material/M_Veh_CarPaint',
    'M_Veh_Opaque': '/Game/Vehicle/Material/M_Veh_Opaque',
    'M_Veh_FullTexture': '/Game/Vehicle/Material/M_Veh_FullTexture',
}
LIGNES = []
mel = unreal.MaterialEditingLibrary


def dit(x):
    LIGNES.append(str(x))
    print('[recoup] ' + str(x))


dit('=== 1. attributs reels des classes de noeuds concernes ===')
for cls in ('MaterialExpressionIf', 'MaterialExpressionMaterialFunctionCall'):
    attrs = [m for m in dir(getattr(unreal, cls))
             if not m.startswith('_') and m.islower()
             and m not in ('get_class', 'get_default_object', 'get_fname', 'get_full_name',
                           'get_name', 'get_outer', 'get_outermost', 'get_package',
                           'get_path_name', 'get_typed_outer', 'get_world', 'cast', 'call_method',
                           'modify', 'rename', 'get_editor_property', 'set_editor_property',
                           'get_editor_properties' if False else 'reset_editor_property',
                           'is_editor_property_overridden', 'is_package_external',
                           'acquire_editor_element_handle', 'set_editor_properties',
                           'material_expression_editor_x', 'material_expression_editor_y',
                           'static_class')]
    dit('%s : %s' % (cls, ', '.join(sorted(set(attrs)))))

dit('')
dit('=== 2. la registry connait-elle encore les liens ? ===')
for nom, chemin in FONCTIONS.items():
    f = unreal.load_asset(chemin)
    if f is None:
        dit('%s : non charge' % nom)
        continue
    try:
        refs = mel.get_materials_referencing_function(f) or []
    except Exception as e:
        dit('%s : get_materials_referencing_function en echec (%s)' % (nom, e))
        continue
    noms = sorted({str(r.get_path_name() if hasattr(r, 'get_path_name') else r)
                   for r in refs})
    dit('%s : %d materiaux relies' % (nom, len(noms)))
    for n in noms[:8]:
        dit('    %s' % n.split('/')[-1])

dit('')
dit('=== 3. recompile en editeur (les avertissements du cook doivent reaparaitre ici) ===')
for nom, chemin in list(BASES.items()):
    m = unreal.load_asset(chemin)
    if m is None:
        dit('%s : non charge' % nom)
        continue
    try:
        mel.recompile_material(m)
        dit('%s : recompile appellee' % nom)
    except Exception as e:
        dit('%s : recompile en echec (%s)' % (nom, e))
    try:
        stats = mel.get_statistics(m)
        dit('   stats : %s' % stats)
    except Exception as e:
        dit('   get_statistics indisponible (%s)' % e)
    try:
        shaders = mel.list_shaders(m, 0)
        dit('   shaders SM%d : %s' % (0, shaders))
    except Exception as e:
        dit('   list_shaders indisponible (%s)' % e)

open(r'C:\dev\game\tools\unreal\recompilation_editeur.txt', 'w',
     encoding='utf8').write('\n'.join(LIGNES) + '\n')
print('[recoup] RECOUPEMENT_FINI')
unreal.SystemLibrary.quit_editor()
