# Bordure abîmée (2026-11-27 midi, tools/trottoir_jaune/bordure_relief.py) : textures couleur (2 périodes = 2,58 m) + normales,
# maître M_Casa_Bordure refait (même graphe qu'unreal_trottoir.py + carte de normales ; u des bordures = m / 3).
import unreal, json
from pathlib import Path
lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); out = []
SRC = 'C:/dev/game/assets/trottoir_jaune/'; BD = '/Game/Casa/Textures/Bordures'
R = json.load(open(r'C:\dev\game\tools\trottoir_jaune\ronds_points.json')); X0, Z0, X1, Z1 = R['emprise']
def importer(nom, normale=False):
    t = unreal.AssetImportTask(); t.filename = SRC + nom + '.png'; t.destination_path = BD; t.destination_name = nom
    t.automated = True; t.replace_existing = True; at.import_asset_tasks([t])
    x = unreal.load_asset(BD + '/' + nom); x.set_editor_property('virtual_texture_streaming', False)
    if normale:
        x.set_editor_property('srgb', False); x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        x.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    else: x.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
    lib.save_loaded_asset(x, False); out.append('texture ' + nom); return x
jn = importer('T_Bordure_JN_C'); rb = importer('T_Bordure_RB_C'); nn = importer('T_Bordure_N', True)
mq = unreal.load_asset(BD + '/T_Bordure_Masque')
m = unreal.load_asset('/Game/Casa/Materiaux/M_Casa_Bordure'); mel.delete_all_material_expressions(m)
E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
uv = E(unreal.MaterialExpressionTextureCoordinate, -1400, 0); uv.set_editor_property('u_tiling', 3.0 / 2.58); uv.set_editor_property('v_tiling', 1.0)
def tex(t, nom, y, normale=False):
    s = E(unreal.MaterialExpressionTextureSampleParameter2D, -1000, y); s.set_editor_property('parameter_name', nom); s.texture = t
    if normale: s.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(uv, '', s, 'UVs'); return s
a = tex(jn, 'BandesJaunes', -200); b = tex(rb, 'BandesRondsPoints', 150); n = tex(nn, 'NormalesBordure', 900, True)
wp = E(unreal.MaterialExpressionWorldPosition, -1800, 500); cu = E(unreal.MaterialExpressionCustom, -1400, 500)
cu.set_editor_property('code', 'return float2((WP.x / 100.0 - (%f)) / %f, (WP.y / 100.0 - (%f)) / %f);' % (X0, X1 - X0, Z0, Z1 - Z0))
cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT2)
ci = unreal.CustomInput(); ci.set_editor_property('input_name', 'WP'); cu.set_editor_property('inputs', [ci]); mel.connect_material_expressions(wp, '', cu, 'WP')
ms = E(unreal.MaterialExpressionTextureSampleParameter2D, -1000, 500); ms.set_editor_property('parameter_name', 'MasqueRondsPoints'); ms.texture = mq
ms.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE); mel.connect_material_expressions(cu, '', ms, 'UVs')
lp = E(unreal.MaterialExpressionLinearInterpolate, -500, 0)
mel.connect_material_expressions(a, 'RGB', lp, 'A'); mel.connect_material_expressions(b, 'RGB', lp, 'B'); mel.connect_material_expressions(ms, 'R', lp, 'Alpha')
mel.connect_material_property(lp, '', unreal.MaterialProperty.MP_BASE_COLOR)
mel.connect_material_property(n, 'RGB', unreal.MaterialProperty.MP_NORMAL)
r = E(unreal.MaterialExpressionScalarParameter, -500, 300); r.set_editor_property('parameter_name', 'Roughness'); r.set_editor_property('default_value', 0.75)
mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(m); lib.save_loaded_asset(m, False); out.append('M_Casa_Bordure refait (normales)')
mi = unreal.load_asset('/Game/Casa/Materiaux/M_ihuu3v'); mel.update_material_instance(mi); lib.save_loaded_asset(mi, False)
Path(r'C:\dev\game\tools\trottoir_jaune\unreal_bordure_relief.txt').write_text('\n'.join(out), encoding='utf8')
