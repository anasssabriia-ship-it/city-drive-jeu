"""Ajoute le parametre Nuit a MPC_Casa_Meteo, cree M_Casa_FeuAvant, M_Casa_FeuArriere et M_Casa_SprayPluie,
puis appelle unreal.CasaNiagaraBuilder.creer_effets_niagara() pour compiler les 7 systemes Niagara."""
import unreal
from pathlib import Path

OUT = Path(r'C:\dev\game\gemini_results\sleeping_dogs_upgrades\assets_nuit_pluie.txt')
OUT.parent.mkdir(parents=True, exist_ok=True)
log = []

biblio = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mfac = unreal.MaterialFactoryNew()

# 1. Ajouter le scalaire Nuit a MPC_Casa_Meteo (en gardant Pluie)
mpc = unreal.load_asset('/Game/Casa/Effets/MPC_Casa_Meteo')
if mpc:
    p1 = unreal.CollectionScalarParameter()
    p1.set_editor_property('parameter_name', 'Pluie'); p1.set_editor_property('default_value', 0.0)
    p2 = unreal.CollectionScalarParameter()
    p2.set_editor_property('parameter_name', 'Nuit'); p2.set_editor_property('default_value', 0.0)
    mpc.set_editor_property('scalar_parameters', [p1, p2])
    ok_mpc = biblio.save_loaded_asset(mpc, False)
    log.append(f'MPC_Casa_Meteo (+Nuit) -> {ok_mpc}')

# 2. Materiaux HDR unlit pour feux avant / arriere du trafic nocturne
def make_emissive_mat(name, r, g, b, boost):
    full = f'/Game/Casa/Effets/{name}'
    if biblio.does_asset_exist(full):
        biblio.delete_asset(full)
    mat = at.create_asset(name, '/Game/Casa/Effets', unreal.Material, mfac)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property('constant', unreal.LinearColor(r * boost, g * boost, b * boost, 1.0))
    mel.connect_material_property(c, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    ok = biblio.save_loaded_asset(mat, False)
    log.append(f'MAT {full} -> {ok}')

make_emissive_mat('M_Casa_FeuAvant', 1.0, 0.95, 0.84, 28.0)
make_emissive_mat('M_Casa_FeuArriere', 1.0, 0.06, 0.02, 24.0)

# 3. Materiau sprite translucide doux pour gerbes d'eau derriere les roues sous la pluie
full_sp = '/Game/Casa/Effets/M_Casa_SprayPluie'
if biblio.does_asset_exist(full_sp):
    biblio.delete_asset(full_sp)
mat = at.create_asset('M_Casa_SprayPluie', '/Game/Casa/Effets', unreal.Material, mfac)
mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property('two_sided', True)
try:
    mat.set_editor_property('used_with_niagara_sprites', True)
except Exception:
    pass
pcol = mel.create_material_expression(mat, unreal.MaterialExpressionParticleColor, -520, -100)
tc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -900, 200)
mul2 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -760, 200)
c2 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -900, 300); c2.set_editor_property('r', 2.0)
mel.connect_material_expressions(tc, '', mul2, 'A'); mel.connect_material_expressions(c2, '', mul2, 'B')
sub1 = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -640, 200)
c1 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -760, 300); c1.set_editor_property('r', 1.0)
mel.connect_material_expressions(mul2, '', sub1, 'A'); mel.connect_material_expressions(c1, '', sub1, 'B')
dot = mel.create_material_expression(mat, unreal.MaterialExpressionDotProduct, -520, 200)
mel.connect_material_expressions(sub1, '', dot, 'A'); mel.connect_material_expressions(sub1, '', dot, 'B')
sq = mel.create_material_expression(mat, unreal.MaterialExpressionSquareRoot, -400, 200)
mel.connect_material_expressions(dot, '', sq, '')
sat = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, -300, 200)
mel.connect_material_expressions(sq, '', sat, '')
om = mel.create_material_expression(mat, unreal.MaterialExpressionOneMinus, -200, 200)
mel.connect_material_expressions(sat, '', om, '')
pw = mel.create_material_expression(mat, unreal.MaterialExpressionPower, -80, 200); pw.set_editor_property('const_exponent', 2.6)
mel.connect_material_expressions(om, '', pw, 'Base')
mul_a = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 60, 140)
mel.connect_material_expressions(pw, '', mul_a, 'A'); mel.connect_material_expressions(pcol, 'A', mul_a, 'B')
sc = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, 60, 260); sc.set_editor_property('r', 0.36)
mul_op = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 190, 160)
mel.connect_material_expressions(mul_a, '', mul_op, 'A'); mel.connect_material_expressions(sc, '', mul_op, 'B')
mel.connect_material_property(pcol, 'RGB', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.connect_material_property(mul_op, '', unreal.MaterialProperty.MP_OPACITY)
mel.recompile_material(mat)
ok_sp = biblio.save_loaded_asset(mat, False)
log.append(f'MAT {full_sp} -> {ok_sp}')

# 4. Generer/mettre a jour les 7 systemes Niagara (dont NS_Casa_SprayPluie)
ok_n = unreal.CasaNiagaraBuilder.creer_effets_niagara()
log.append(f'CREER_EFFETS_NIAGARA={ok_n}')
if ok_n and ok_sp:
    log.append('NUIT_PLUIE_OK')
OUT.write_text('\n'.join(log), encoding='utf8')
unreal.SystemLibrary.quit_editor()
