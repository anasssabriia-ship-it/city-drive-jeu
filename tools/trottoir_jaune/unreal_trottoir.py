# Trottoir du modèle de l'utilisateur (2026-11-27, tools/trottoir_jaune/textures.py -> assets/trottoir_jaune/) :
#   - textures MetaRoad remplacées aux mêmes noms (asphalte à la couleur d'avant + imperfections, bouche-trous, caniveau,
#     trottoir en béton du modèle) : les matériaux M_102865n, M_MR_Plaque, M_MR_Caniveau, M_8i8j9i les prennent tels quels.
#     Retour arrière : réimporter assets/metaroad/*.png (anciennes versions) aux mêmes noms.
#     Trottoirs roses des villas (M_PavesBriques) non touchés.
#   - bordures (M_ihuu3v : face verticale des tuiles + dessus assets/bordures_larges, villas comprises) : nouveau maître
#     M_Casa_Bordure : bandes peintes du modèle le long de la bordure (UV u des tuiles = m / 3 ; période 1,29 m),
#     jaune / noir, rouge / blanc sur les ronds-points (masque monde T_Bordure_Masque, tools/trottoir_jaune/ronds_points.py).
#     Ancien état de M_ihuu3v : tools/trottoir_jaune/sauvegarde_bordure.json.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/trottoir_jaune/unreal_trottoir.py
import unreal, json
from pathlib import Path
lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); out = []
SRC = 'C:/dev/game/assets/trottoir_jaune/'
R = json.load(open(r'C:\dev\game\tools\trottoir_jaune\ronds_points.json'))
X0, Z0, X1, Z1 = R['emprise']


def importer(nom, dossier, normale=False, masque=False):
    t = unreal.AssetImportTask(); t.filename = SRC + nom + '.png'; t.destination_path = dossier; t.destination_name = nom
    t.automated = True; t.replace_existing = True; t.save = False; at.import_asset_tasks([t])
    x = unreal.load_asset(dossier + '/' + nom); x.set_editor_property('virtual_texture_streaming', False)
    if normale:
        x.set_editor_property('srgb', False); x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        x.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    elif masque:
        x.set_editor_property('srgb', False); x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_GRAYSCALE)
        x.set_editor_property('filter', unreal.TextureFilter.TF_NEAREST)
    else: x.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
    lib.save_loaded_asset(x, False); out.append('texture ' + dossier + '/' + nom); return x


MR = '/Game/Casa/Textures/MetaRoad'
for n in ('T_MR_Asphalte_C', 'T_MR_Plaque_C', 'T_MR_Trottoir_C', 'T_MR_Caniveau_C'): importer(n, MR)
importer('T_MR_Trottoir_N', MR, normale=True)
BD = '/Game/Casa/Textures/Bordures'
jn = importer('T_Bordure_JN_C', BD); rb = importer('T_Bordure_RB_C', BD); mq = importer('T_Bordure_Masque', BD, masque=True)

# --- maître des bordures ---
CH = '/Game/Casa/Materiaux/M_Casa_Bordure'
if lib.does_asset_exist(CH): m = unreal.load_asset(CH); mel.delete_all_material_expressions(m)
else: m = at.create_asset('M_Casa_Bordure', '/Game/Casa/Materiaux', unreal.Material, unreal.MaterialFactoryNew())
E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
uv = E(unreal.MaterialExpressionTextureCoordinate, -1400, 0); uv.set_editor_property('u_tiling', 3.0 / 1.29); uv.set_editor_property('v_tiling', 1.0)
def tex(t, nom, y):
    s = E(unreal.MaterialExpressionTextureSampleParameter2D, -1000, y); s.set_editor_property('parameter_name', nom); s.texture = t
    mel.connect_material_expressions(uv, '', s, 'UVs'); return s
a = tex(jn, 'BandesJaunes', -200); b = tex(rb, 'BandesRondsPoints', 150)
wp = E(unreal.MaterialExpressionWorldPosition, -1800, 500)
cu = E(unreal.MaterialExpressionCustom, -1400, 500)
cu.set_editor_property('code', 'return float2((WP.x / 100.0 - (%f)) / %f, (WP.y / 100.0 - (%f)) / %f);' % (X0, X1 - X0, Z0, Z1 - Z0))
cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT2)
ci = unreal.CustomInput(); ci.set_editor_property('input_name', 'WP'); cu.set_editor_property('inputs', [ci])
mel.connect_material_expressions(wp, '', cu, 'WP')
ms = E(unreal.MaterialExpressionTextureSampleParameter2D, -1000, 500); ms.set_editor_property('parameter_name', 'MasqueRondsPoints'); ms.texture = mq
ms.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
mel.connect_material_expressions(cu, '', ms, 'UVs')
lp = E(unreal.MaterialExpressionLinearInterpolate, -500, 0)
mel.connect_material_expressions(a, 'RGB', lp, 'A'); mel.connect_material_expressions(b, 'RGB', lp, 'B'); mel.connect_material_expressions(ms, 'R', lp, 'Alpha')
mel.connect_material_property(lp, '', unreal.MaterialProperty.MP_BASE_COLOR)
r = E(unreal.MaterialExpressionScalarParameter, -500, 300); r.set_editor_property('parameter_name', 'Roughness'); r.set_editor_property('default_value', 0.7)
mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
for u in ('MATUSAGE_NANITE', 'MATUSAGE_INSTANCED_STATIC_MESHES', 'MATUSAGE_STATIC_LIGHTING'):
    try: mel.set_material_usage(m, getattr(unreal.MaterialUsage, u))
    except Exception as e: out.append('usage ' + u + ' : ' + str(e))
mel.recompile_material(m); lib.save_loaded_asset(m, False); out.append('maitre M_Casa_Bordure')

# --- M_ihuu3v -> M_Casa_Bordure ---
bord = unreal.load_asset('/Game/Casa/Materiaux/M_ihuu3v')
sv = Path(r'C:\dev\game\tools\trottoir_jaune\sauvegarde_bordure.json')
if not sv.exists():
    sv.write_text(json.dumps(dict(parent=bord.get_editor_property('parent').get_path_name(),
        tex={str(v.parameter_info.name): v.parameter_value.get_path_name() if v.parameter_value else None for v in bord.get_editor_property('texture_parameter_values')},
        vec={str(v.parameter_info.name): [v.parameter_value.r, v.parameter_value.g, v.parameter_value.b, v.parameter_value.a] for v in bord.get_editor_property('vector_parameter_values')},
        sca={str(v.parameter_info.name): v.parameter_value for v in bord.get_editor_property('scalar_parameter_values')}), indent=1))
bord.set_editor_property('parent', m)
mel.clear_all_material_instance_parameters(bord)
mel.update_material_instance(bord); lib.save_loaded_asset(bord, False); out.append('M_ihuu3v -> M_Casa_Bordure')
for p in ('/Game/Casa/Materiaux/M_102865n', '/Game/Casa/Materiaux/M_MR_Plaque', '/Game/Casa/Materiaux/M_8i8j9i', '/Game/Casa/Materiaux/M_MR_Caniveau'):
    mi = unreal.load_asset(p)
    if mi: mel.update_material_instance(mi); lib.save_loaded_asset(mi, False); out.append('maj ' + p)
Path(r'C:\dev\game\tools\trottoir_jaune\unreal_trottoir.txt').write_text('\n'.join(out), encoding='utf8')
# contrôle : paramètres d'échelle des trottoirs (la texture fait 3 m pour 1 UV)
t = unreal.load_asset('/Game/Casa/Materiaux/M_8i8j9i')
Path(r'C:\dev\game\tools\trottoir_jaune\unreal_trottoir.txt').write_text('\n'.join(out + ['M_8i8j9i ' + str(v.parameter_info.name) + ' = ' + str(v.parameter_value) for v in t.get_editor_property('scalar_parameter_values')] + ['parent ' + t.get_editor_property('parent').get_path_name()]), encoding='utf8')
