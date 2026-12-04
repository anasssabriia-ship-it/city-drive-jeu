"""Deuxieme passe d'inspection, ciblee sur ce qui decide du correctif :
  1. chaque MaterialFunctionCall des fonctions et bases de vehicupes, avec la fonction appelee
     ou NULL — un appel a fonction nulle est exactement « Missing Material Function » ;
  2. le noeud If de chacune : noms reels des entrees, types d'entrees, et ce qui alimente
     chacune (via les accesseurs prevus par l'API, pas des noms devines).

Rapport : tools/unreal/inspection_appels_if.txt
"""
import unreal

FICHES = {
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
    print('[appel] ' + str(x))


def propriete(obj, nom):
    try:
        return obj.get_editor_property(nom)
    except Exception:
        return None


for titre, chemins in (('FONCTIONS', FICHES), ('BASES', BASES)):
    dit('==== %s ====' % titre)
    for nom, chemin in chemins.items():
        a = unreal.load_asset(chemin)
        if a is None:
            dit('%s : non charge' % nom)
            continue
        try:
            exprs = (mel.get_material_function_expressions(a) if titre == 'FONCTIONS'
                     else mel.get_material_expressions(a))
        except Exception as e:
            dit('%s : %s' % (nom, e))
            continue
        appels = [e for e in exprs if e.get_class().get_name() == 'MaterialExpressionMaterialFunctionCall']
        ifs = [e for e in exprs if e.get_class().get_name() == 'MaterialExpressionIf']
        dit('-- %s : %d appels de fonction, %d If' % (nom, len(appels), len(ifs)))
        nuls = 0
        for e in appels:
            f = propriete(e, 'function')
            if f is None:
                nuls += 1
                dit('   APPEL NUL sur %s' % e.get_name())
            else:
                try:
                    entrees = mel.get_material_expression_input_names(e)
                except Exception:
                    entrees = []
                dit('   %-14s -> %-58s (%d entrees declarees)'
                    % (e.get_name(), f.get_path_name().split('.')[-1][:58], len(entrees)))
        dit('   => %d appels a fonction NULLE' % nuls)
        for e in ifs:
            try:
                noms_entrees = list(mel.get_material_expression_input_names(e))
            except Exception as ex:
                noms_entrees = ['(echec: %s)' % ex]
            try:
                types_entrees = list(mel.get_material_expression_input_types(e))
            except Exception:
                types_entrees = []
            dit('   If %s noms_entrees=%s types=%s' % (e.get_name(), noms_entrees, types_entrees))
            for attribut in dir(e):
                if attribut.startswith('_'):
                    continue
                bas = attribut.lower()
                if bas in ('a', 'b', 'c', 'd', 'if_type', 'atype', 'a_type', 'iftype'):
                    dit('      attribut %s' % attribut)
            try:
                entrees = mel.get_inputs_for_material_expression(e)
                for ent in entrees or []:
                    nom = getattr(ent, 'name', None) or getattr(ent, 'input_name', '?')
                    src = getattr(ent, 'output', None)
                    dit('      entree %s <- %s' % (nom, src.get_class().get_name() if src else 'rien'))
            except Exception as ex:
                dit('      get_inputs_for_material_expression indisponible : %s' % ex)

open(r'C:\dev\game\tools\unreal\inspection_appels_if.txt', 'w',
     encoding='utf8').write('\n'.join(LIGNES) + '\n')
print('[appel] INSPECTION_APPELS_FINI')
unreal.SystemLibrary.quit_editor()
