# Promenade Hassan II (2026-11-21) — partie Unreal (commandlet) :
#  1. matériaux : M_Role_gc_beton / gc_metal (garde-corps, via l'importeur des clôtures), M_Prom_Terre (soil.jpg),
#     M_St_Enduit / M_St_Chaperon / M_St_Vegetal (mur végétal d'El Hank) dans /Game/Casa/PromenadeHassan2 ;
#  2. réimport sur place de SM_promenade (assets/promenade.glb) et SM_elhank_station (assets/elhank_station.glb) sans
#     matériaux (pipeline P_sansmat_simple, comme integrer.py de Codex) ; emplacements remis par nom, nouveaux emplacements
#     -> nouveaux matériaux ; collision et Nanite conservés.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/promenade_hassan2/unreal.py
import unreal
from pathlib import Path
E = unreal.MaterialEditingLibrary; lib = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
D = '/Game/Casa/PromenadeHassan2'; DC = '/Game/Casa/ClotureVillasAffinage'; out = []

def texture(png, nom):
    t = unreal.AssetImportTask(); t.filename = str(png); t.destination_path = D; t.destination_name = nom
    t.replace_existing = True; t.automated = True; t.save = True; tools.import_asset_tasks([t]); return unreal.load_asset(D + '/' + nom)

def materiau(dossier, nom, couleur=None, tex=None, teinte=(1, 1, 1), rough=.85, metal=0., deux=False):
    m = unreal.load_asset(dossier + '/' + nom) or tools.create_asset(nom, dossier, unreal.Material, unreal.MaterialFactoryNew())
    E.delete_all_material_expressions(m)
    if tex:
        t = E.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0); t.texture = tex
        k = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 250); k.set_editor_property('constant', unreal.LinearColor(*teinte, 1))
        mu = E.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
        E.connect_material_expressions(t, 'RGB', mu, 'A'); E.connect_material_expressions(k, '', mu, 'B')
        E.connect_material_property(mu, '', unreal.MaterialProperty.MP_BASE_COLOR)
    else:
        k = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0); k.set_editor_property('constant', unreal.LinearColor(*couleur, 1))
        E.connect_material_property(k, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = E.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 300); r.r = rough
    E.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    if metal:
        mt = E.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 400); mt.r = metal
        E.connect_material_property(mt, '', unreal.MaterialProperty.MP_METALLIC)
    m.set_editor_property('two_sided', deux)
    E.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); E.recompile_material(m); lib.save_loaded_asset(m, False)
    out.append('matériau ' + nom); return m

A = Path(r'C:\dev\game\assets')
materiau(DC, 'M_Role_gc_beton', tex=texture(A / 'textures' / 'v2' / 'plaster.jpg', 'T_GC_Beton'), teinte=(.86, .76, .62), rough=.85, deux=True)
materiau(DC, 'M_Role_gc_metal', couleur=(.025, .028, .03), rough=.45, metal=.6, deux=True)
NOUV = {'prom_terre': materiau(D, 'M_Prom_Terre', tex=texture(A / 'textures' / 'soil' / 'soil.jpg', 'T_Prom_Terre'), teinte=(.78, .62, .52), rough=.95),
        'st_enduit': materiau(D, 'M_St_Enduit', tex=texture(A / 'cemetery_parts' / 'wall.png', 'T_St_Enduit'), rough=.9),
        'st_chaperon': materiau(D, 'M_St_Chaperon', tex=texture(A / 'cemetery_parts' / 'coping.png', 'T_St_Chaperon'), rough=.85),
        'st_vegetal': materiau(D, 'M_St_Vegetal', tex=texture(A / 'cascade_amenagement' / 'mur_vegetal.jpg', 'T_St_Vegetal'), rough=.95, deux=True)}

def reimporter(chemin, glb):
    mesh = unreal.load_asset(chemin)
    if not mesh: out.append('ABSENT ' + chemin); return
    avant = {str(s.material_slot_name): s.material_interface for s in mesh.get_editor_property('static_materials')}
    col = mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag'); nan = mesh.get_editor_property('nanite_settings').enabled
    src = mesh.get_editor_property('asset_import_data'); src.scripted_add_filename(glb, 0, '')
    p = unreal.ImportAssetParameters(); p.is_automated = True; p.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_sansmat_simple'))
    ok = unreal.InterchangeManager.get_interchange_manager_scripted().reimport_asset(mesh, p)
    slots = mesh.get_editor_property('static_materials'); manque = []
    for i, s in enumerate(slots):
        nom = str(s.material_slot_name); base = nom.rstrip('0123456789').rstrip('_.')
        m = avant.get(nom) or avant.get(base) or NOUV.get(nom) or NOUV.get(base)
        if m: s.set_editor_property('material_interface', m); slots[i] = s
        else: manque.append(nom)
    mesh.set_editor_property('static_materials', slots)
    ns = mesh.get_editor_property('nanite_settings'); ns.enabled = nan; mesh.set_editor_property('nanite_settings', ns)
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', col)
    lib.save_loaded_asset(mesh, False)
    out.append('%s réimporté=%s emplacements=%s manque=%s bornes=%s' % (chemin, ok, [str(s.material_slot_name) for s in slots], manque, mesh.get_bounding_box()))

# (2026-11-21) dallage beige rosé de l'image de l'utilisateur : teinte du matériau importé (réimport sans matériaux)
pave = unreal.load_asset('/Game/Casa/Reperes/_import/SM_promenade/prom_pave')
if isinstance(pave, unreal.MaterialInstanceConstant):
    noms = [str(x.parameter_info.name) for x in pave.get_editor_property('vector_parameter_values')]
    for n_ in (noms or ['BaseColorFactor', 'Base Color Factor', 'BaseColor']):
        if 'color' in n_.lower() or 'couleur' in n_.lower():
            E.set_material_instance_vector_parameter_value(pave, n_, unreal.LinearColor(1.0, 0.80, 0.72, 1))
    lib.save_loaded_asset(pave, False); out.append('prom_pave teinte : ' + str(noms))
else: out.append('prom_pave : ' + (pave.get_class().get_name() if pave else 'absent'))
# (le matériau importé prom_pave est un Material : remplacé par M_Prom_Pave = paving.jpg x beige rosé)
NOUV['prom_pave_force'] = materiau(D, 'M_Prom_Pave', tex=texture(A / 'textures' / 'v2' / 'paving.jpg', 'T_Prom_Pave'), teinte=(1.0, 0.80, 0.72), rough=.85)
reimporter('/Game/Casa/Reperes/SM_promenade', 'C:/dev/game/assets/promenade.glb')
_m = unreal.load_asset('/Game/Casa/Reperes/SM_promenade'); _s = _m.get_editor_property('static_materials')
for _i, _x in enumerate(_s):
    if str(_x.material_slot_name).startswith('prom_pave'): _x.set_editor_property('material_interface', NOUV['prom_pave_force']); _s[_i] = _x
_m.set_editor_property('static_materials', _s); lib.save_loaded_asset(_m, False); out.append('prom_pave -> M_Prom_Pave')
reimporter('/Game/Casa/Reperes/SM_elhank_station', 'C:/dev/game/assets/elhank_station.glb')
Path(r'C:\dev\game\tools\promenade_hassan2\unreal.txt').write_text('\n'.join(out), encoding='utf8')
