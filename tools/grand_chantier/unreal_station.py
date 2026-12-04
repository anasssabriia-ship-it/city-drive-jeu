# Station d'El Hank (2026-11-24, #3 : mur retracé, porte à barreaux de Godot) : réimport sur place de
# /Game/Casa/Reperes/SM_elhank_station (assets/elhank_station.glb), matériaux gardés par emplacement ; un emplacement
# revenu (st_bars...) reprend le matériau de son premier import (/Game/Casa/Reperes/_import/SM_elhank_station/<nom>).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_station.py
import unreal
from pathlib import Path
lib = unreal.EditorAssetLibrary; out = []
mesh = unreal.load_asset('/Game/Casa/Reperes/SM_elhank_station')
avant = {str(s_.material_slot_name): s_.material_interface for s_ in mesh.get_editor_property('static_materials')}
mesh.get_editor_property('asset_import_data').scripted_add_filename(r'C:\dev\game\assets\elhank_station.glb', 0, '')
p = unreal.ImportAssetParameters(); p.is_automated = True; p.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_sansmat_simple'))
ok = unreal.InterchangeManager.get_interchange_manager_scripted().reimport_asset(mesh, p)
sl = mesh.get_editor_property('static_materials'); manque = []
for i, s_ in enumerate(sl):
    n = str(s_.material_slot_name); b = n.rstrip('0123456789').rstrip('_.')
    mm = avant.get(n) or avant.get(b)
    for nom in (b, b + '1', b + '_Mat', 'M_' + b):                         # (le premier import : matériau, pas la texture)
        if mm: break
        x = unreal.load_asset('/Game/Casa/Reperes/_import/SM_elhank_station/' + nom)
        if isinstance(x, unreal.MaterialInterface): mm = x
    if mm: s_.set_editor_property('material_interface', mm); sl[i] = s_
    else: manque.append(n)
mesh.set_editor_property('static_materials', sl); lib.save_loaded_asset(mesh, False)
out.append('station réimportée %s emplacements %s sans matériau %s' % (ok, [str(x.material_slot_name) for x in sl], manque))
Path(r'C:\dev\game\tools\grand_chantier\unreal_station.txt').write_text('\n'.join(out), encoding='utf8')
