# Mode P (2026-11-18) : couleurs Unreal + releve des seules ombres de la voiture et du personnage.
#
# M_Casa_Rendu remplace le tonemapper d'Unreal : pour retrouver les COULEURS D'UNREAL, le mode P
# le desactive (poids 0 dans le volume) et active ce materiau a la place. Celui-ci est
# BL_AFTER_TONEMAPPER : il recoit donc l'image finale d'Unreal et ne fait qu'ajouter un releve
# sur les pixels dont le Custom Stencil vaut 1 (caisse/portes/roues de la voiture du joueur,
# corps morocco et conducteur assis). Aucune teinte globale, aucune LUT, aucun vignettage.
#
# Le stencil necessite r.CustomDepth=3 (sinon le tampon de stencil n'existe pas et le
# SceneTexture PPI_CustomStencil renvoie 0 partout) : c'est pose dans DefaultEngine.ini et
# dans les -dpcvars de lancer_jeu.ps1.
#
# Lancement : UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=mode_p.py
# Ne PAS relancer lumiere.py : il reimporterait la LUT d'origine ecraserait l'etalonnage.
import os
import unreal

DOSSIER = '/Game/Casa/Lumiere'
mel = unreal.MaterialEditingLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()
biblio = unreal.EditorAssetLibrary


def log(*a):
    unreal.log('[mode_p] ' + ' '.join(str(x) for x in a))


chemin = DOSSIER + '/M_Casa_Ombres_P'
if biblio.does_asset_exist(chemin):
    biblio.delete_asset(chemin)
m = outils.create_asset('M_Casa_Ombres_P', DOSSIER, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('material_domain', unreal.MaterialDomain.MD_POST_PROCESS)
# UE 5.4+ a renomme BL_AfterTonemapping en BL_SceneColorAfterTonemapping.
position = getattr(unreal.BlendableLocation, 'BL_SCENE_COLOR_AFTER_TONEMAPPING', None)
if position is None:
    position = unreal.BlendableLocation.BL_AFTER_TONEMAPPING
m.set_editor_property('blendable_location', position)

CODE = '''
// c : image finale d'Unreal (aucun etalonnage GTA 6 ici)
float3 c = Scene;
// s : Custom Stencil. 1 = voiture du joueur / personnage, 0 = le reste de la scene.
float s = Stencil;
float masque = (s > 0.5 && s < 1.5) ? 1.0 : 0.0;
// Releve uniquement dans les ombres : les parties deja claires de la caisse et du visage
// ne bougent pas, ce qui evite le rendu « plastique » d'un ajout constant.
float l = dot(c, float3(0.2126, 0.7152, 0.0722));
float ombre = 1.0 - smoothstep(0.05, 0.40, l);
return saturate(c + masque * ombre * Teinte * Force);
'''

cu = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
cu.set_editor_property('code', CODE)
cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
noms = ['Scene', 'Stencil', 'Teinte', 'Force']
entrees = []
for n in noms:
    ci = unreal.CustomInput()
    ci.set_editor_property('input_name', n)
    entrees.append(ci)
cu.set_editor_property('inputs', entrees)

scene = mel.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -700, -200)
scene.set_editor_property('scene_texture_id', unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
mel.connect_material_expressions(scene, 'Color', cu, 'Scene')

stencil_id = getattr(unreal.SceneTextureId, 'PPI_CUSTOM_STENCIL', None)
if stencil_id is None:
    raise RuntimeError('PPI_CUSTOM_STENCIL absent de l enum SceneTextureId (UE < 5 ?)')
stencil = mel.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -700, -100)
stencil.set_editor_property('scene_texture_id', stencil_id)
mel.connect_material_expressions(stencil, 'Color', cu, 'Stencil')

teinte = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 0)
teinte.set_editor_property('parameter_name', 'Teinte')
teinte.set_editor_property('default_value', unreal.LinearColor(0.090, 0.085, 0.078, 1.0))
mel.connect_material_expressions(teinte, '', cu, 'Teinte')

force = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 100)
force.set_editor_property('parameter_name', 'Force')
force.set_editor_property('default_value', 1.0)
mel.connect_material_expressions(force, '', cu, 'Force')

mel.connect_material_property(cu, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(m)
biblio.save_loaded_asset(m)
log('cree :', chemin, '| stencil id', stencil_id)
