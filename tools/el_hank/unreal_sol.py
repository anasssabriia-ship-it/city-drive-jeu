# Sol du grand terrain d'El Hank (2026-11-21) : textures T_SolElHank_C / _N (sol_texture.py) -> M_SolElHank : la texture du
# scan à deux échelles (2,4 m et ~7,3 m tournée) mélangées pour casser la répétition, teinte brun-gris de l'image de
# l'utilisateur, normale ; attribué à /Game/Casa/Reperes/SM_el_hank_terrain (importé et posé par mur_foret/import_unreal.py).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/el_hank/unreal_sol.py
import unreal
from pathlib import Path
E = unreal.MaterialEditingLibrary; lib = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
ICI = Path(r'C:\dev\game\tools\el_hank'); D = '/Game/Casa/ElHank'; out = []
def texture(png, nom, normale=False):
    t = unreal.AssetImportTask(); t.filename = str(png); t.destination_path = D; t.destination_name = nom
    t.replace_existing = True; t.automated = True; t.save = True; tools.import_asset_tasks([t]); tx = unreal.load_asset(D + '/' + nom)
    if normale and tx:
        tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); tx.set_editor_property('srgb', False); lib.save_loaded_asset(tx, False)
    return tx
C = texture(ICI / 'T_SolElHank_C.png', 'T_SolElHank_C'); N = texture(ICI / 'T_SolElHank_N.png', 'T_SolElHank_N', True)
m = unreal.load_asset(D + '/M_SolElHank') or tools.create_asset('M_SolElHank', D, unreal.Material, unreal.MaterialFactoryNew())
E.delete_all_material_expressions(m)
uv = E.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -1200, 0)
uv2 = E.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -1200, 300); uv2.set_editor_property('u_tiling', 0.33); uv2.set_editor_property('v_tiling', 0.33)
rot = E.create_material_expression(m, unreal.MaterialExpressionRotator, -1000, 300); rot.set_editor_property('speed', 1.0)
ang = E.create_material_expression(m, unreal.MaterialExpressionConstant, -1200, 450); ang.r = 0.6
E.connect_material_expressions(ang, '', rot, 'Time')
E.connect_material_expressions(uv2, '', rot, 'Coordinate')
t1 = E.create_material_expression(m, unreal.MaterialExpressionTextureSample, -800, 0); t1.texture = C
t2 = E.create_material_expression(m, unreal.MaterialExpressionTextureSample, -800, 300); t2.texture = C
E.connect_material_expressions(uv, '', t1, 'UVs'); E.connect_material_expressions(rot, '', t2, 'UVs')
lp = E.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -500, 100)
a = E.create_material_expression(m, unreal.MaterialExpressionConstant, -700, 500); a.r = 0.45
E.connect_material_expressions(t1, 'RGB', lp, 'A'); E.connect_material_expressions(t2, 'RGB', lp, 'B'); E.connect_material_expressions(a, '', lp, 'Alpha')
k = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 350); k.set_editor_property('constant', unreal.LinearColor(0.23, 0.24, 0.27, 1))   # (essais trop clairs / beiges en jeu : 0,82/0,70/0,58, 0,42/0,36/0,30, 0,36/0,34/0,32)
mu = E.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 100)
E.connect_material_expressions(lp, '', mu, 'A'); E.connect_material_expressions(k, '', mu, 'B')
E.connect_material_property(mu, '', unreal.MaterialProperty.MP_BASE_COLOR)
tn = E.create_material_expression(m, unreal.MaterialExpressionTextureSample, -800, 650); tn.texture = N
tn.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
E.connect_material_expressions(uv, '', tn, 'UVs'); E.connect_material_property(tn, 'RGB', unreal.MaterialProperty.MP_NORMAL)
r = E.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 500); r.r = 0.95
E.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
E.recompile_material(m); lib.save_loaded_asset(m, False); out.append('M_SolElHank')
sm = unreal.load_asset('/Game/Casa/Reperes/SM_el_hank_terrain')
if sm:
    sl = sm.get_editor_property('static_materials')
    for i, s in enumerate(sl): s.set_editor_property('material_interface', m); sl[i] = s
    sm.set_editor_property('static_materials', sl); lib.save_loaded_asset(sm, False); out.append('SM_el_hank_terrain -> M_SolElHank')
else: out.append('SM_el_hank_terrain ABSENT')
Path(r'C:\dev\game\tools\el_hank\unreal_sol.txt').write_text('\n'.join(out), encoding='utf8')
