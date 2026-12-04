"""Lecture exacte de ce qui alimente le noeud If des Material Function de vehicules.

Pourquoi ce script : la localisation precedente a echoue sur un detail de signature. En 5.8,
get_inputs_for_material_expression attend DEUX arguments (le materiau ou la fonction parente
d'abord, l'expression ensuite) — appelee avec un seul argument, elle leve et on perd l'information.
Et les entrees d'un If ne sont pas des proprietes Python lisibles ('a'/'b' -> exception) : il faut
passer par cette fonction d'edition.

Ce script ne MODIFIE RIEN. Il etablit :
  - quelles expressions alimentent A et B du If (en traversant les Reroute) ;
  - le type d'entree attendu pour chacune (get_material_expression_input_types) ;
  - les noms reels des proprietes exposees par la classe, pour le correctif a venir.

Rapport : tools/unreal/entrees_if.txt
"""
import unreal

MEL = unreal.MaterialEditingLibrary
LIGNES = []

FICHES = {
    'VehicleImperfection': '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection',
    'DynamicVehicleDamage': '/Game/Vehicle/Material/MaterialFunction/DynamicVehicleDamage',
}


def dit(x):
    LIGNES.append(str(x))
    print('[if2] ' + str(x), flush=True)


def decrire_expression(e, indice=0):
    """Classe, nom de parametre et position d'une expression, sur une ligne."""
    if e is None:
        return 'RENDU NUL'
    cls = e.get_class().get_name().replace('MaterialExpression', '')
    nom = ''
    for p in ('parameter_name', 'name', 'description'):
        try:
            v = e.get_editor_property(p)
            if v:
                nom = str(v)
                break
        except Exception:
            pass
    return '%s%s' % (cls, ('(%s)' % nom) if nom else '')


dit('=== proprietes exposees par MaterialExpressionIf ===')
attributs = sorted(m for m in dir(unreal.MaterialExpressionIf)
                   if not m.startswith('_') and m.islower())
dit(', '.join(attributs))

for nom, chemin in FICHES.items():
    f = unreal.load_asset(chemin)
    if f is None:
        dit('%s : non charge' % nom)
        continue
    exprs = list(MEL.get_material_function_expressions(f))
    ifs = [e for e in exprs if e.get_class().get_name() == 'MaterialExpressionIf']
    dit('')
    dit('== %s : %d If sur %d expressions' % (nom, len(ifs), len(exprs)))
    for e in ifs:
        try:
            noms_entrees = list(MEL.get_material_expression_input_names(e))
        except Exception as ex:
            dit('   noms d entrees indisponibles : %s' % ex)
            noms_entrees = []
        try:
            types_entrees = list(MEL.get_material_expression_input_types(e))
        except Exception as ex:
            types_entrees = ['(types indisponibles : %s)' % ex]
        dit('   %s | entrees %s' % (decrire_expression(e), noms_entrees))
        dit('   types %s' % types_entrees)
        # LA ligne qui manquait : deux arguments (parent, expression)
        for appels in (lambda: MEL.get_inputs_for_material_expression(f, e),
                       lambda: MEL.get_inputs_for_material_expression(e, f)):
            try:
                entrees = appels()
            except Exception as ex:
                dit('   get_inputs_for_material_expression : echec (%s)' % ex)
                continue
            dit('   %d entrees lues' % len(entrees or []))
            for ent in entrees or []:
                champs = []
                for p in ('input_name', 'name', 'output_index', 'mask', 'mask_r', 'mask_g',
                          'mask_b', 'mask_a'):
                    try:
                        champs.append('%s=%s' % (p, ent.get_editor_property(p)))
                    except Exception:
                        pass
                src = None
                for p in ('output', 'expression'):
                    try:
                        src = ent.get_editor_property(p)
                        if src is not None:
                            break
                    except Exception:
                        pass
                dit('      %s <- %s' % (', '.join(champs) or '?', decrire_expression(src)))
            break
        # type declare du noeud lui-meme, s'il est expose sous un autre nom
        for p in ('if_type', 'material_expression_editor_x', 'material_expression_editor_y'):
            try:
                dit('   %s = %s' % (p, e.get_editor_property(p)))
            except Exception:
                pass

open(r'C:\dev\game\tools\unreal\entrees_if.txt', 'w', encoding='utf8').write(
    '\n'.join(LIGNES) + '\n')
print('[if2] LECTURE_ENTREES_IF_FINI', flush=True)
