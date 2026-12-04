# (2026-12-01) vérification : matériaux de morocco_peau, parent de MI_Casa_PeauJoueur, textures
import unreal
out = []
def L(*a): out.append(' '.join(str(x) for x in a))
sk = unreal.load_asset('/Game/Casa/Personnage/MoroccoPeau/morocco_peau')
for m in sk.get_editor_property('materials'):
    mi = m.get_editor_property('material_interface'); L('slot', m.get_editor_property('material_slot_name'), mi.get_path_name() if mi else None)
mi = unreal.load_asset('/Game/Casa/Personnage/Peau/MI_Casa_PeauJoueur')
L('MI parent', mi.get_editor_property('parent').get_path_name() if mi.get_editor_property('parent') else None)
m = unreal.load_asset('/Game/Casa/Personnage/Peau/M_Casa_PeauJoueur')
L('M shading', m.get_editor_property('shading_model'), 'textures', unreal.MaterialEditingLibrary.get_texture_parameter_names(m))
L('Couleur', unreal.MaterialEditingLibrary.get_material_default_texture_parameter_value(m, 'Couleur'))
t = unreal.load_asset('/Game/Casa/Personnage/Peau/T_Morocco_Couleur'); L('tex', t.get_path_name(), t.blueprint_get_size_x())
L('refs morocco_peau', unreal.EditorAssetLibrary.find_package_referencers_for_asset('/Game/Casa/Personnage/Peau/MI_Casa_PeauJoueur'))
open(r'C:\dev\game\tools\personnage\verification.txt', 'w', encoding='utf8').write('\n'.join(out))
