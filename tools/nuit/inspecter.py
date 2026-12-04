# Étape nuit (2026-12-01) : inspection des matériaux touchés (asphalte, caniveau, MPC météo, maître).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/nuit/inspecter.py
import unreal
out = []
def dit(*a): out.append(' '.join(str(x) for x in a))
mel = unreal.MaterialEditingLibrary

def graphe(chemin):
    M = unreal.load_asset(chemin)
    if not M: dit('ABSENT', chemin); return
    dit('=====', chemin, type(M).__name__)
    if isinstance(M, unreal.MaterialInstance):
        dit(' parent', M.get_editor_property('parent').get_path_name())
        for v in M.get_editor_property('scalar_parameter_values'): dit('  s', v.parameter_info.name, v.parameter_value)
        for v in M.get_editor_property('vector_parameter_values'): dit('  v', v.parameter_info.name, v.parameter_value)
        for v in M.get_editor_property('texture_parameter_values'): dit('  t', v.parameter_info.name, v.parameter_value.get_path_name() if v.parameter_value else None)
        return
    for p in ('blend_mode', 'shading_model', 'material_domain', 'two_sided'):
        try: dit(' ', p, M.get_editor_property(p))
        except Exception: pass
    for prop in ('MP_BASE_COLOR', 'MP_ROUGHNESS', 'MP_SPECULAR', 'MP_NORMAL', 'MP_EMISSIVE_COLOR', 'MP_METALLIC'):
        try:
            n = mel.get_material_property_input_node(M, getattr(unreal.MaterialProperty, prop))
            dit(' entree', prop, n.get_class().get_name() if n else None, n.get_name() if n else '')
            if n and n.get_class().get_name() == 'MaterialExpressionCustom':
                dit('   entrees', [i.get_editor_property('input_name') for i in n.get_editor_property('inputs')])
                dit(n.get_editor_property('code'))
                try:
                    for k, x in enumerate(mel.get_inputs_for_material_expression(M, n)):
                        dit('   <-', k, x.get_class().get_name() if x else None, (x.get_editor_property('parameter_name') if x and 'Parameter' in x.get_class().get_name() else ''))
                except Exception as ex: dit('   inputs err', ex)
        except Exception as e: dit(' entree', prop, 'err', e)
    return
    exprs = M.get_editor_property('editor_only').get_editor_property('expression_collection').get_editor_property('expressions')
    dit(' %d expressions' % len(exprs))
    for e in exprs:
        cn = e.get_class().get_name()
        if cn == 'MaterialExpressionCustom':
            dit(' CUSTOM', e.get_name(), [i.get_editor_property('input_name') for i in e.get_editor_property('inputs')])
            dit(e.get_editor_property('code'))
        elif 'Parameter' in cn:
            nom = ''
            for p in ('parameter_name',):
                try: nom = e.get_editor_property(p)
                except Exception: pass
            dv = ''
            try: dv = e.get_editor_property('default_value')
            except Exception: pass
            dit(' ', cn, nom, dv)
        else:
            dit(' ', cn, e.get_name())

for c in ('/Game/Casa/Materiaux/M_Casa_Asphalte', '/Game/Casa/Lumiere/M_Casa_Rendu'):
    try: graphe(c)
    except Exception as e: dit('ERR', c, e)
mpc = unreal.load_asset('/Game/Casa/Effets/MPC_Casa_Meteo')
for p in mpc.get_editor_property('scalar_parameters'): dit('MPC', p.get_editor_property('parameter_name'), p.get_editor_property('default_value'))
for p in mpc.get_editor_property('vector_parameters'): dit('MPCv', p.get_editor_property('parameter_name'), p.get_editor_property('default_value'))
# maître : seulement les entrées
M = unreal.load_asset('/Game/Casa/Materiaux/M_Casa_Maitre')
for prop in ('MP_BASE_COLOR', 'MP_ROUGHNESS', 'MP_EMISSIVE_COLOR'):
    n = mel.get_material_property_input_node(M, getattr(unreal.MaterialProperty, prop)); dit('maitre', prop, n.get_class().get_name() if n else None)
for p in mel.get_scalar_parameter_names(M): dit('maitre s', p)
# matériaux des bordures
for nom in ('SM_bordures_mr_bordures_0_0', 'SM_bordures_mr_bordures_1_1'):
    for ch in unreal.EditorAssetLibrary.list_assets('/Game/Casa/Reperes', recursive=False):
        if nom in ch:
            sm = unreal.load_asset(ch.split('.')[0])
            dit('SM', ch, [ (m.get_editor_property('material_slot_name'), m.get_editor_property('material_interface').get_path_name() if m.get_editor_property('material_interface') else None) for m in sm.get_editor_property('static_materials')])
            break
open(r'C:\dev\game\tools\nuit\inspecter.txt', 'w', encoding='utf8').write('\n'.join(str(x) for x in out))
