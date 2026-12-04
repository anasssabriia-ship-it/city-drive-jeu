# Bugs nuit (2026-12-01) : lampadaires colonne (median_lamp) « sabre laser » la nuit.
# Le maillage n'a qu'un matériau : rendre tout le matériau émissif allumait tout le fût. On crée
# /Game/Casa/Lumiere/M_Casa_LampeTete = copie de M_Casa_Maitre dont l'émission est multipliée par un masque de hauteur
# locale : saturate((LocalPosition.Z - MasqueZ) / MasqueFondu). ACasaInstances (C++) en fait une instance dynamique pour
# median_lamp, recopie les paramètres du matériau d'origine et met MasqueZ au bas de la tête (≈ 91 % de la hauteur).
# Valeurs par défaut (MasqueZ = -1e6) : masque = 1 partout, comme le maître.
import unreal
SOURCE = '/Game/Casa/Materiaux/M_Casa_Maitre'
CIBLE = '/Game/Casa/Lumiere/M_Casa_LampeTete'
biblio = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
def log(*a): unreal.log('[lampe_tete] ' + ' '.join(str(x) for x in a))
if biblio.does_asset_exist(CIBLE): biblio.delete_asset(CIBLE)
m = biblio.duplicate_asset(SOURCE, CIBLE)
emis = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
log('noeud émissif', emis)
E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
pos = E(unreal.MaterialExpressionLocalPosition, -1100, 1400)
masque_b = E(unreal.MaterialExpressionComponentMask, -950, 1400)
masque_b.set_editor_property('r', False); masque_b.set_editor_property('g', False); masque_b.set_editor_property('b', True); masque_b.set_editor_property('a', False)
mel.connect_material_expressions(pos, '', masque_b, '')
pz = E(unreal.MaterialExpressionScalarParameter, -950, 1500); pz.set_editor_property('parameter_name', 'MasqueZ'); pz.set_editor_property('default_value', -1.0e6)
pf = E(unreal.MaterialExpressionScalarParameter, -950, 1600); pf.set_editor_property('parameter_name', 'MasqueFondu'); pf.set_editor_property('default_value', 10.0)
sub = E(unreal.MaterialExpressionSubtract, -800, 1450)
mel.connect_material_expressions(masque_b, '', sub, 'A'); mel.connect_material_expressions(pz, '', sub, 'B')
div = E(unreal.MaterialExpressionDivide, -650, 1450)
mel.connect_material_expressions(sub, '', div, 'A'); mel.connect_material_expressions(pf, '', div, 'B')
sat = E(unreal.MaterialExpressionSaturate, -500, 1450)
mel.connect_material_expressions(div, '', sat, '')
mul = E(unreal.MaterialExpressionMultiply, -100, 1100)
mel.connect_material_expressions(emis, '', mul, 'A'); mel.connect_material_expressions(sat, '', mul, 'B')
mel.connect_material_property(mul, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
m.set_editor_property('used_with_instanced_static_meshes', True)
m.set_editor_property('used_with_nanite', True)
mel.recompile_material(m)
biblio.save_loaded_asset(m)
log('OK', CIBLE)
