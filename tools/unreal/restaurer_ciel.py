# Restaure les valeurs d'origine de M_Casa_Ciel (celles de lumiere.py, sRGB->linéaire).
import unreal

mat = unreal.load_asset('/Game/Casa/Lumiere/M_Casa_Ciel')

def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)

noms = {
    'Zenith': lin('#1d5fbf'),
    'Horizon': lin('#9ec4e8'),
    'CouleurSoleil': lin('#fff2dc'),
}
for node in unreal.MaterialEditingLibrary.get_material_expressions(mat):
    if isinstance(node, unreal.MaterialExpressionVectorParameter):
        nom = str(node.get_editor_property('parameter_name'))
        if nom in noms:
            v = noms[nom]
            node.set_editor_property('default_value', unreal.LinearColor(v[0], v[1], v[2], 1.0))
            print('[ciel] restauré', nom, tuple(round(x, 4) for x in v))
unreal.MaterialEditingLibrary.recompile_material(mat)
unreal.EditorAssetLibrary.save_loaded_asset(mat)
print('[ciel] matériau sauvé')
unreal.SystemLibrary.quit_editor()
