# Passe 2 (2026-11-20) : maisons beiges plus claires (mélange ivoire/sable), enduit des murets couleur sable de la planche.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/villas_reference/unreal_villas2.py
import unreal
from pathlib import Path
lib = unreal.EditorAssetLibrary; edit = unreal.MaterialEditingLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
ICI = Path(r'C:\dev\game\tools\villas_reference'); rapport = []
def importer(fichier, dossier, nom):
    t = unreal.AssetImportTask(); t.filename = str(fichier); t.destination_path = dossier; t.destination_name = nom
    t.replace_existing = True; t.automated = True; t.save = True; tools.import_asset_tasks([t])
I = '/Game/Casa/VillasCotieresCatalogue50/Imports/'
for v, pal in (('V07', 'Ocre_clair'), ('V08', 'Sable'), ('V09', 'Rose_poudre')):
    for p in ('mur_', 'stuc_'):
        if lib.does_asset_exist(I + v + '/' + p + pal): importer(ICI / (p + 'Beige_clair.jpg'), I + v, p + pal); rapport.append('beige ' + v + p + pal)
# matériaux des murets
for n in ('SM_ClotureJardin_MurBas', 'SM_ClotureJardin_PilierChapeau'):
    m = unreal.load_asset('/Game/Casa/Modeles/' + n)
    for s in m.get_editor_property('static_materials'): rapport.append(n + ' ' + str(s.material_slot_name) + ' ' + (s.material_interface.get_path_name() if s.material_interface else 'None'))
D = '/Game/Casa/ClotureVillasAffinage'; m = unreal.load_asset(D + '/M_EnduitSableClair'); tex = unreal.load_asset(I + 'V01/mur_Ivoire')
edit.delete_all_material_expressions(m)
t = edit.create_material_expression(m, unreal.MaterialExpressionTextureSample, -400, 0); t.texture = tex
c = edit.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 250); c.set_editor_property('constant', unreal.LinearColor(1.12, .86, .55, 1))
mu = edit.create_material_expression(m, unreal.MaterialExpressionMultiply, -200, 0)
edit.connect_material_expressions(t, 'RGB', mu, 'A'); edit.connect_material_expressions(c, '', mu, 'B')
edit.connect_material_property(mu, '', unreal.MaterialProperty.MP_BASE_COLOR)
r = edit.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200); r.r = .85
edit.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
edit.recompile_material(m); lib.save_loaded_asset(m, False); rapport.append('M_EnduitSableClair -> sable')
(ICI / 'unreal_villas2_rapport.txt').write_text('\n'.join(rapport), encoding='utf8')
