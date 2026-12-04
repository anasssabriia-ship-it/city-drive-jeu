# Teinte le ciel M_Casa_Ciel en heure dorée (zénith bleu-violet, horizon rose-orangé).
import unreal

mat = unreal.load_asset('/Game/Casa/Lumiere/M_Casa_Ciel')
noms = {
    'Zenith': unreal.LinearColor(0.18, 0.28, 0.55, 1.0),
    'Horizon': unreal.LinearColor(1.0, 0.55, 0.35, 1.0),
    'CouleurSoleil': unreal.LinearColor(1.0, 0.65, 0.35, 1.0),
}
for node in unreal.MaterialEditingLibrary.get_material_expressions(mat):
    if isinstance(node, unreal.MaterialExpressionVectorParameter):
        nom = str(node.get_editor_property('parameter_name'))
        if nom in noms:
            node.set_editor_property('default_value', noms[nom])
            print('[ciel]', nom, 'ok')
unreal.MaterialEditingLibrary.recompile_material(mat)
unreal.EditorAssetLibrary.save_loaded_asset(mat)
print('[ciel] matériau sauvé')
unreal.SystemLibrary.quit_editor()
