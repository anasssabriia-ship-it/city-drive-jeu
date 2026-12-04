"""Cree les 5 materiaux Niagara GPU proceduraux dans /Game/Casa/Effets/ puis appelle
unreal.CasaNiagaraBuilder.creer_effets_niagara() pour generer & compiler les 6 systemes Niagara Stateless."""
import unreal
from pathlib import Path

OUT = Path(r'C:\dev\game\gemini_results\niagara_vfx\niagara_build.txt')
OUT.parent.mkdir(parents=True, exist_ok=True)
log = []

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mfac = unreal.MaterialFactoryNew()

def make_sprite_mat(name, blend_mode, emissive_boost, opacity_scale, mode='radial', falloff=2.2):
    pkg_dir = '/Game/Casa/Effets'
    full = f'{pkg_dir}/{name}'
    if eal.does_asset_exist(full):
        eal.delete_asset(full)
    mat = at.create_asset(name, pkg_dir, unreal.Material, mfac)
    mat.set_editor_property('blend_mode', blend_mode)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('two_sided', True)
    try:
        mat.set_editor_property('used_with_niagara_sprites', True)
    except Exception:
        pass

    pcol = mel.create_material_expression(mat, unreal.MaterialExpressionParticleColor, -520, -120)
    boost = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -520, 40)
    boost.set_editor_property('r', float(emissive_boost))
    mul_em = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -260, -80)
    mel.connect_material_expressions(pcol, 'RGB', mul_em, 'A')
    mel.connect_material_expressions(boost, '', mul_em, 'B')

    # Masque procedural doux (zero texture externe = zero VRAM)
    tc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -920, 220)
    if mode == 'rain':
        # Fine goutte etiree : mask = (1 - abs(u*2-1))^3 * (1 - abs(v*2-1))
        mul2 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -780, 220)
        c2 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -920, 320)
        c2.set_editor_property('r', 2.0)
        mel.connect_material_expressions(tc, '', mul2, 'A')
        mel.connect_material_expressions(c2, '', mul2, 'B')
        sub1 = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -660, 220)
        c1 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -780, 320)
        c1.set_editor_property('r', 1.0)
        mel.connect_material_expressions(mul2, '', sub1, 'A')
        mel.connect_material_expressions(c1, '', sub1, 'B')
        ab = mel.create_material_expression(mat, unreal.MaterialExpressionAbs, -540, 220)
        mel.connect_material_expressions(sub1, '', ab, '')
        mx = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -420, 180)
        mx.set_editor_property('r', True); mx.set_editor_property('g', False); mx.set_editor_property('b', False); mx.set_editor_property('a', False)
        mel.connect_material_expressions(ab, '', mx, '')
        my = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -420, 280)
        my.set_editor_property('r', False); my.set_editor_property('g', True); my.set_editor_property('b', False); my.set_editor_property('a', False)
        mel.connect_material_expressions(ab, '', my, '')
        omx = mel.create_material_expression(mat, unreal.MaterialExpressionOneMinus, -300, 180)
        mel.connect_material_expressions(mx, '', omx, '')
        omy = mel.create_material_expression(mat, unreal.MaterialExpressionOneMinus, -300, 280)
        mel.connect_material_expressions(my, '', omy, '')
        pw = mel.create_material_expression(mat, unreal.MaterialExpressionPower, -180, 180)
        pw.set_editor_property('const_exponent', 3.0)
        mel.connect_material_expressions(omx, '', pw, 'Base')
        mask_node = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -60, 220)
        mel.connect_material_expressions(pw, '', mask_node, 'A')
        mel.connect_material_expressions(omy, '', mask_node, 'B')
    else:
        # Radial soft falloff : (1 - saturate(length(UV*2 - 1)))^falloff
        mul2 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -780, 220)
        c2 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -920, 320)
        c2.set_editor_property('r', 2.0)
        mel.connect_material_expressions(tc, '', mul2, 'A')
        mel.connect_material_expressions(c2, '', mul2, 'B')
        sub1 = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -660, 220)
        c1 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -780, 320)
        c1.set_editor_property('r', 1.0)
        mel.connect_material_expressions(mul2, '', sub1, 'A')
        mel.connect_material_expressions(c1, '', sub1, 'B')
        dot = mel.create_material_expression(mat, unreal.MaterialExpressionDotProduct, -540, 220)
        mel.connect_material_expressions(sub1, '', dot, 'A')
        mel.connect_material_expressions(sub1, '', dot, 'B')
        sq = mel.create_material_expression(mat, unreal.MaterialExpressionSquareRoot, -420, 220)
        mel.connect_material_expressions(dot, '', sq, '')
        sat = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, -320, 220)
        mel.connect_material_expressions(sq, '', sat, '')
        om = mel.create_material_expression(mat, unreal.MaterialExpressionOneMinus, -220, 220)
        mel.connect_material_expressions(sat, '', om, '')
        mask_node = mel.create_material_expression(mat, unreal.MaterialExpressionPower, -100, 220)
        mask_node.set_editor_property('const_exponent', float(falloff))
        mel.connect_material_expressions(om, '', mask_node, 'Base')

    # Opacity = mask * ParticleColor.A * opacity_scale
    mul_a = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 40, 140)
    mel.connect_material_expressions(mask_node, '', mul_a, 'A')
    mel.connect_material_expressions(pcol, 'A', mul_a, 'B')
    sc = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, 40, 260)
    sc.set_editor_property('r', float(opacity_scale))
    mul_op = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 180, 160)
    mel.connect_material_expressions(mul_a, '', mul_op, 'A')
    mel.connect_material_expressions(sc, '', mul_op, 'B')

    if blend_mode == unreal.BlendMode.BLEND_ADDITIVE:
        # Pour Additif : multiplier Emissive par le masque alpha pour des bords parfaitement propres
        mul_fin = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 280, -20)
        mel.connect_material_expressions(mul_em, '', mul_fin, 'A')
        mel.connect_material_expressions(mul_op, '', mul_fin, 'B')
        mel.connect_material_property(mul_fin, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        mel.connect_material_property(mul_em, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.connect_material_property(mul_op, '', unreal.MaterialProperty.MP_OPACITY)

    mel.recompile_material(mat)
    ok = eal.save_loaded_asset(mat, False)
    log.append(f'MAT {full} -> {ok}')

make_sprite_mat('M_Casa_Etincelle', unreal.BlendMode.BLEND_ADDITIVE, 22.0, 1.0, 'radial', 1.8)
make_sprite_mat('M_Casa_Flamme', unreal.BlendMode.BLEND_ADDITIVE, 28.0, 1.0, 'radial', 1.5)
make_sprite_mat('M_Casa_Echappement', unreal.BlendMode.BLEND_TRANSLUCENT, 0.85, 0.42, 'radial', 2.4)
make_sprite_mat('M_Casa_Poussiere', unreal.BlendMode.BLEND_TRANSLUCENT, 1.15, 0.55, 'radial', 2.8)
make_sprite_mat('M_Casa_Pluie', unreal.BlendMode.BLEND_TRANSLUCENT, 1.10, 0.52, 'rain', 3.0)

ok_sys = unreal.CasaNiagaraBuilder.creer_effets_niagara()
log.append(f'CREER_EFFETS_NIAGARA={ok_sys}')
if ok_sys:
    log.append('CREER_NIAGARA_OK')
OUT.write_text('\n'.join(log), encoding='utf8')
unreal.SystemLibrary.quit_editor()
