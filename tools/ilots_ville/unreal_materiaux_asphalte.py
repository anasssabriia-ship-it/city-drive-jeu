# Îlots retirés (2026-11-24) : les SM_ilots_ville_asphalte_* (bouche-trous) reçoivent /Game/Casa/Materiaux/<emplacement>
# (M_102865n, asphalte des tuiles) ; sans ça ils gardaient le blanc par défaut de l'import (captures ilots_ville_20261124).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/ilots_ville/unreal_materiaux_asphalte.py
import unreal
from pathlib import Path
lib = unreal.EditorAssetLibrary; out = []
for a in lib.list_assets('/Game/Casa', recursive=True, include_folder=False):
    if not a.split('/')[-1].startswith('SM_ilots_ville_'): continue
    sm = unreal.load_asset(a.split('.')[0])
    if not isinstance(sm, unreal.StaticMesh): continue
    sl = sm.get_editor_property('static_materials')
    for i, s in enumerate(sl):
        base = str(s.get_editor_property('material_slot_name')).split('.')[0]; mi = unreal.load_asset('/Game/Casa/Materiaux/' + ('M_MR_Plaque' if base == 'M_102865n' else base))   # (MetaRoad : asphalte uni)
        if mi: s.set_editor_property('material_interface', mi); sl[i] = s
        else: out.append('absent ' + base + ' ' + a)
    sm.set_editor_property('static_materials', sl); lib.save_loaded_asset(sm, False); out.append('ok ' + a)
Path(r'C:\dev\game\tools\ilots_ville\unreal_materiaux_asphalte.txt').write_text('\n'.join(out), encoding='utf8')
