# Villas plus proches de la planche de référence (2026-11-20, Claude) :
#  1) trottoirs des villas : texture du scan de pavés de Codex (resultats_codex/ground_bricks_02_scan.glb), allégée
#     (tools/trottoir_villas/texture.py -> 1024 px couleur + normale) ; M_PavesBriques refait autour.
#  2) façades des maisons du catalogue (VillasCotieresCatalogue50/Imports/Vnn/mur_* et stuc_*) : seulement blanc, blanc cassé
#     ou beige. Les textures des palettes colorées sont réimportées depuis la texture de la palette blanche/beige.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/villas_reference/unreal_villas.py
import unreal
from pathlib import Path
lib = unreal.EditorAssetLibrary; edit = unreal.MaterialEditingLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
def log(*a): unreal.log('[villas_reference] ' + ' '.join(str(x) for x in a))

def importer(fichier, dossier, nom, normale=False):
    t = unreal.AssetImportTask(); t.filename = str(fichier); t.destination_path = dossier; t.destination_name = nom
    t.replace_existing = True; t.automated = True; t.save = False
    tools.import_asset_tasks([t]); tex = unreal.load_asset(dossier + '/' + nom)
    if normale:
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); tex.set_editor_property('srgb', False)
    lib.save_loaded_asset(tex, False); return tex

# 1) trottoir
T = Path(r'C:\dev\game\tools\trottoir_villas'); DOS = '/Game/Casa/ClotureVillasAffinage'
c = importer(T / 'T_PavesScan_C.png', DOS, 'T_PavesScan_C'); n = importer(T / 'T_PavesScan_N.png', DOS, 'T_PavesScan_N', True)
m = unreal.load_asset(DOS + '/M_PavesBriques')
edit.delete_all_material_expressions(m)
uv = edit.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
uv.set_editor_property('u_tiling', .75); uv.set_editor_property('v_tiling', .75)   # UV du maillage : 1 / 1,2 m -> carreau de 40 cm
tc = edit.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0); tc.texture = c
tn = edit.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 300); tn.texture = n
tn.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
edit.connect_material_expressions(uv, '', tc, 'UVs'); edit.connect_material_expressions(uv, '', tn, 'UVs')
k = edit.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, -250); k.set_editor_property('constant', unreal.LinearColor(1.12, .98, .92, 1))
mu = edit.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
edit.connect_material_expressions(tc, 'RGB', mu, 'A'); edit.connect_material_expressions(k, '', mu, 'B')
edit.connect_material_property(mu, '', unreal.MaterialProperty.MP_BASE_COLOR)
edit.connect_material_property(tn, 'RGB', unreal.MaterialProperty.MP_NORMAL)
r = edit.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200); r.r = .82
edit.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
edit.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
edit.recompile_material(m); lib.save_loaded_asset(m, False); log('M_PavesBriques refait (scan de pavés)')

# 2) façades : palettes colorées -> blanc cassé / ivoire / sable
SRC = Path(r'C:\dev\game\resultats_codex\catalogue_50_villas_cotieres\textures')
REMAP = {'Sauge': 'Blanc_casse', 'Gris_bleute': 'Ivoire', 'Bleu_brume': 'Blanc_casse', 'Rose_poudre': 'Sable',
         'Terracotta': 'Ivoire', 'Pierre': 'Blanc_casse'}
racine = '/Game/Casa/VillasCotieresCatalogue50/Imports'
for chemin in lib.list_assets(racine, recursive=True, include_folder=False):
    nom = chemin.rsplit('/', 1)[1].split('.')[0]
    for pre in ('mur_', 'stuc_'):
        if nom.startswith(pre) and nom[len(pre):] in REMAP:
            cible = SRC / f'{pre}{REMAP[nom[len(pre):]]}.jpg'
            importer(cible, chemin.rsplit('/', 1)[0], nom); log('façade', chemin, '<-', cible.name)
log('FIN')
