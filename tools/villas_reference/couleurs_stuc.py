# Couleurs constantes des matériaux stuc_blanc / enduit_sable des palettes du catalogue (V01..V33) :
# mode « lire » (par défaut) écrit couleurs_stuc.txt ; CASA_ECRIRE=1 remplace les couleurs vertes/bleues/roses par
# blanc cassé / ivoire / beige clair (copie des constantes des palettes V01 Ivoire, V03 Blanc cassé, V08 Sable).
import unreal, os
from pathlib import Path
E = unreal.MaterialEditingLibrary; I = '/Game/Casa/VillasCotieresCatalogue50/Imports/'
def noeud(m):
    n = E.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR); vus = []
    pile = [n]
    while pile:
        x = pile.pop()
        if x is None: continue
        vus.append(x)
        try: pile += list(E.get_inputs_for_material_expression(m, x))
        except Exception: pass
    return vus
out = []; consts = {}
for v in ['V%02d' % i for i in range(1, 51)]:
    for nom in ('stuc_blanc', 'enduit_sable'):
        m = unreal.load_asset(I + v + '/' + nom)
        if not m: continue
        for x in noeud(m):
            if isinstance(x, unreal.MaterialExpressionConstant3Vector):
                c = x.get_editor_property('constant'); consts[(v, nom)] = (m, x, c); out.append('%s %s %.3f %.3f %.3f' % (v, nom, c.r, c.g, c.b))
            elif isinstance(x, unreal.MaterialExpressionVectorParameter):
                c = x.get_editor_property('default_value'); consts[(v, nom)] = (m, x, c); out.append('%s %s PARAM %.3f %.3f %.3f' % (v, nom, c.r, c.g, c.b))
            elif isinstance(x, unreal.MaterialExpressionTextureObject): t = x.get_editor_property('texture'); out.append('%s %s TEX %s' % (v, nom, t.get_path_name() if t else None))
            elif isinstance(x, unreal.MaterialExpressionConstant): out.append('%s %s CONST %.3f' % (v, nom, x.get_editor_property('r')))
            else: out.append('%s %s %s' % (v, nom, x.get_class().get_name()))
if os.environ.get('CASA_ECRIRE'):
    REMAP = {'V02': 'V03', 'V04': 'V01', 'V05': 'V03', 'V06': 'V03', 'V10': 'V01', 'V31': 'V03', 'V33': 'V01', 'V07': 'beige', 'V08': 'beige', 'V09': 'beige'}
    for nom in ('stuc_blanc', 'enduit_sable'):
        if ('V01', nom) not in consts or ('V08', nom) not in consts: continue
        a = consts[('V01', nom)][2]; s = consts[('V08', nom)][2]
        beige = unreal.LinearColor(a.r * .55 + s.r * .45, a.g * .55 + s.g * .45, a.b * .55 + s.b * .45, 1)
        for v, cible in REMAP.items():
            if (v, nom) not in consts: continue
            m, x, _ = consts[(v, nom)]; c = beige if cible == 'beige' else consts[(cible, nom)][2]
            x.set_editor_property('constant' if isinstance(x, unreal.MaterialExpressionConstant3Vector) else 'default_value', unreal.LinearColor(c.r, c.g, c.b, 1))
            E.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m, False); out.append('ECRIT %s %s <- %s' % (v, nom, cible))
Path(r'C:\dev\game\tools\villas_reference\couleurs_stuc.txt').write_text('\n'.join(out), encoding='utf8')
