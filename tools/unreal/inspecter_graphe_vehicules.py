"""Inspection des noeuds fautifs des Material Function de vehicupes.

Le cook echoue avec :
  (Function VehicleImperfection) Missing Material Function
  (Function VehicleImperfection) (Node If) If input A must be a primitive type.
  (Function DynamicVehicleDamage|SafeNormalize) (Node If) If input A must be a primitive type.
On liste donc, pour chaque fonction, ses expressions : les noeuds If (avec le type de ce qui
alimente A/B/C/D), les appels de fonction au referenceur vide, et les entrees/sorties de
fonction. Rien n'est modifie — c'est la cartographie avant intervention.

Rapport : tools/unreal/inspection_graphe_vehicules.txt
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
    print('[graphe] ' + str(x))


def decrire_entree(expr, nom_entree):
    try:
        entree = expr.get_editor_property(nom_entree)
    except Exception:
        return '%s:<absent>' % nom_entree
    if entree is None:
        return '%s:<nul>' % nom_entree
    try:
        src = entree.get_editor_property('output')
    except Exception:
        return '%s:?' % nom_entree
    if src is None:
        return '%s:<non relie>' % nom_entree
    cls = src.get_class().get_name().replace('MaterialExpression', '')
    nom = ''
    for p in ('name', 'parameter_name', 'output_name'):
        try:
            v = src.get_editor_property(p)
            if v:
                nom = str(v)
                break
        except Exception:
            pass
    return '%s<-%s%s' % (nom_entree, cls, ('(%s)' % nom) if nom else '')


for titre, chemins in (('FONCTIONS', FICHES), ('BASES', BASES)):
    dit('==== %s ====' % titre)
    for nom, chemin in chemins.items():
        a = unreal.load_asset(chemin)
        if a is None:
            dit('%s : non charge (%s)' % (nom, chemin))
            continue
        try:
            if titre == 'FONCTIONS':
                exprs = mel.get_material_function_expressions(a)
            else:
                exprs = mel.get_material_expressions(a)
        except Exception as e:
            dit('%s : get_material_expressions a echoue (%s)' % (nom, e))
            continue
        classes = {}
        ifs, appels = [], []
        for e in exprs:
            c = e.get_class().get_name().replace('MaterialExpression', '')
            classes[c] = classes.get(c, 0) + 1
            if c == 'If':
                ifs.append(e)
            elif c in ('FunctionCallingExpression', 'FunctionInput', 'FunctionOutput'):
                appels.append(e)
        dit('-- %s : %d expressions' % (nom, len(exprs)))
        dit('   ' + ', '.join('%s x%d' % kv for kv in sorted(classes.items(), key=lambda kv: -kv[1])))
        for e in ifs:
            try:
                type_if = e.get_editor_property('if_type')
            except Exception:
                type_if = '?'
            sources = ' '.join(decrire_entree(e, p) for p in ('a', 'b', 'c', 'd'))
            dit('   If %-16s type=%s | %s' % (e.get_name(), type_if, sources))
        for e in appels:
            c = e.get_class().get_name().replace('MaterialExpression', '')
            if c == 'FunctionCallingExpression':
                try:
                    f = e.get_editor_property('function')
                except Exception:
                    f = None
                dit('   appel %-14s -> %s' % (e.get_name(),
                                              f.get_path_name() if f else 'FONCTION NULLE'))

open(r'C:\dev\game\tools\unreal\inspection_graphe_vehicules.txt', 'w',
     encoding='utf8').write('\n'.join(LIGNES) + '\n')
print('[graphe] INSPECTION_GRAPHE_FINI')
unreal.SystemLibrary.quit_editor()
