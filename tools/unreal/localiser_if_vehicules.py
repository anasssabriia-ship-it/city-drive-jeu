"""Localise l'erreur « If input A must be a primitive type » dans VehicleImperfection.

La recompile en editeur reproduit exactement les messages du cook (verifie), ce qui donne une
boucle de verification a ~5 min au lieu de ~25. On cherche donc precisement :
  - les expressions qui alimentent le noeud If (A et B) en designant la chaine complete
    (noeud -> expression amont, en traversant les Reroute), et sa classe ;
  - la position de ce If dans le graphe ;
  - quels autres noeuds recoivent une entree de type non-conforme (liste des entrees et leur
    source, pour tous les If des trois fonctions).
Ce script ne modifie rien : il prepare le geste de reparation le plus petit possible.

Rapport : tools/unreal/localiser_if_vehicules.txt
"""
import unreal

FICHES = {
    'VehicleImperfection': '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection',
    'VehicleEmissive': '/Game/Vehicle/Material/MaterialFunction/VehicleEmissive',
    'DynamicVehicleDamage': '/Game/Vehicle/Material/MaterialFunction/DynamicVehicleDamage',
}
mel = unreal.MaterialEditingLibrary
LIGNES = []


def dit(x):
    LIGNES.append(str(x))
    print('[if] ' + str(x))


def source(entree, profondeur=0):
    """Remonte l'arbre amont d'une entree en traversant les Reroute/NamedReroute."""
    chaine = []
    try:
        src = entree.get_editor_property('output')
        indice = entree.get_editor_property('output_index')
    except Exception:
        return ['<entree absente>']
    vus = set()
    guard = 0
    while src is not None and guard < 12:
        garde = src.get_name()
        if garde in vus:
            break
        vus.add(garde)
        cls = src.get_class().get_name().replace('MaterialExpression', '')
        nom = ''
        for p in ('parameter_name', 'name'):
            try:
                nom = str(src.get_editor_property(p) or '')
                if nom:
                    break
            except Exception:
                pass
        chaine.append('%s%s[%d]' % (cls, ('(%s)' % nom) if nom else '', indice))
        if cls not in ('Reroute', 'NamedRerouteUsage', 'NamedRerouteDeclaration'):
            break
        try:
            entree = src.get_editor_property('input')
            src = entree.get_editor_property('output')
            indice = entree.get_editor_property('output_index')
        except Exception:
            break
        guard += 1
    return chaine


for nom, chemin in FICHES.items():
    f = unreal.load_asset(chemin)
    if f is None:
        dit('%s : non charge' % nom)
        continue
    exprs = mel.get_material_function_expressions(f)
    ifs = [e for e in exprs if e.get_class().get_name() == 'MaterialExpressionIf']
    dit('== %s : %d If sur %d expressions' % (nom, len(ifs), len(exprs)))
    for e in ifs:
        noms_entrees = list(mel.get_material_expression_input_names(e))
        dit('   If %s : entrees %s' % (e.get_name(), noms_entrees))
        for pn in noms_entrees[:2]:                       # A et B seulement
            try:
                entree = e.get_editor_property(pn.lower())
            except Exception:
                dit('      %s : propriete %s illisible' % (pn, pn.lower()))
                continue
            if entree is None:
                dit('      %s : entree nulle (non reliee)' % pn)
                continue
            dit('      %s <- %s' % (pn, ' <- '.join(source(entree))))
        for prop in ('if_type', 'a_type'):
            try:
                dit('      %s = %s' % (prop, e.get_editor_property(prop)))
            except Exception:
                dit('      %s : non expose' % prop)
    # les sorties du If (A>B, A==B, A<B) : quel type de donneeelles vehiculent
    pour_ifs = [e for e in exprs if e.get_class().get_name() == 'MaterialExpressionIf']
    for e in pour_ifs:
        try:
            sorties = list(mel.get_material_expression_output_names(e))
            dit('   %s sorties : %s' % (e.get_name(), sorties))
        except Exception as ex:
            dit('   sorties indisponibles (%s)' % ex)

open(r'C:\dev\game\tools\unreal\localiser_if_vehicules.txt', 'w',
     encoding='utf8').write('\n'.join(LIGNES) + '\n')
print('[if] LOCALISATION_IF_FINI')
unreal.SystemLibrary.quit_editor()
