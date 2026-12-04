# Station d'El Hank (2026-11-23) : réimport sur place de /Game/Casa/Reperes/SM_elhank_station (assets/elhank_station.glb,
# porte pleine de tools/build_elhank_station.py), matériaux conservés par emplacement ; le nouvel emplacement st_portail
# reçoit M_St_Portail (bronze sombre du portail du Cabestan, assets/cabestan/gate_dark.jpg).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/el_hank_mur/unreal_station.py
import unreal
from pathlib import Path
import importlib.util as iu
s = iu.spec_from_file_location('pg', r'C:\dev\game\tools\presque_gratuit\unreal_outils.py'); pg = iu.module_from_spec(s); s.loader.exec_module(pg)
E, lib, X, C, op, materiau, fin, log = pg.E, pg.lib, pg.X, pg.C, pg.op, pg.materiau, pg.fin, pg.log
t = unreal.AssetImportTask(); t.filename = r'C:\dev\game\assets\cabestan\gate_dark.jpg'; t.destination_path = pg.D; t.destination_name = 'T_St_Portail'
t.replace_existing = True; t.automated = True; t.save = True; pg.tools.import_asset_tasks([t]); tx = unreal.load_asset(pg.D + '/T_St_Portail')
m = materiau('M_St_Portail'); tc = X(m, unreal.MaterialExpressionTextureCoordinate, -600, 0)
ts = X(m, unreal.MaterialExpressionTextureSample, -400, 0, texture=tx); E.connect_material_expressions(tc, '', ts, 'UVs')
E.connect_material_property(ts, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
E.connect_material_property(C(m, 0.6, -200, 150), '', unreal.MaterialProperty.MP_METALLIC); E.connect_material_property(C(m, 0.45, -200, 220), '', unreal.MaterialProperty.MP_ROUGHNESS); fin(m)
mesh = unreal.load_asset('/Game/Casa/Reperes/SM_elhank_station')
avant = {str(s_.material_slot_name): s_.material_interface for s_ in mesh.get_editor_property('static_materials')}
mesh.get_editor_property('asset_import_data').scripted_add_filename(r'C:\dev\game\assets\elhank_station.glb', 0, '')
p = unreal.ImportAssetParameters(); p.is_automated = True; p.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_sansmat_simple'))
ok = unreal.InterchangeManager.get_interchange_manager_scripted().reimport_asset(mesh, p)
sl = mesh.get_editor_property('static_materials'); manque = []
for i, s_ in enumerate(sl):
    n = str(s_.material_slot_name); b = n.rstrip('0123456789').rstrip('_.')
    mm = m if 'portail' in n else (avant.get(n) or avant.get(b))
    if mm: s_.set_editor_property('material_interface', mm); sl[i] = s_
    else: manque.append(n)
mesh.set_editor_property('static_materials', sl); lib.save_loaded_asset(mesh, False)
log('station réimportée', ok, 'emplacements', [str(x.material_slot_name) for x in sl], 'sans matériau', manque)
Path(r'C:\dev\game\tools\el_hank_mur\unreal_station.txt').write_text('\n'.join(pg.out), encoding='utf8')
