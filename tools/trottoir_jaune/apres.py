# Après import des bordures jaunes (SM_bordures_jaunes_*) : matériau M_ihuu3v (maître M_Casa_Bordure) par nom d'emplacement,
# sans collision (comme les anciens dessus de bordure), et texture jaune unie réimportée.
import unreal
from pathlib import Path
lib = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); out = []
t = unreal.AssetImportTask(); t.filename = 'C:/dev/game/assets/trottoir_jaune/T_Bordure_JN_C.png'; t.destination_path = '/Game/Casa/Textures/Bordures'
t.destination_name = 'T_Bordure_JN_C'; t.automated = True; t.replace_existing = True; at.import_asset_tasks([t])
x = unreal.load_asset('/Game/Casa/Textures/Bordures/T_Bordure_JN_C'); x.set_editor_property('virtual_texture_streaming', False); lib.save_loaded_asset(x, False)
bord = unreal.load_asset('/Game/Casa/Materiaux/M_ihuu3v')
for a in lib.list_assets('/Game/Casa/Reperes', recursive=False, include_folder=False):
    nom = a.split('/')[-1].split('.')[0]
    if not nom.startswith('SM_bordures_jaunes_'): continue
    sm = unreal.load_asset(a.split('.')[0]); sl = sm.get_editor_property('static_materials')
    for i, s in enumerate(sl): s.set_editor_property('material_interface', bord); sl[i] = s
    sm.set_editor_property('static_materials', sl)
    bs = sm.get_editor_property('body_setup')
    if bs:
        bs.set_editor_property('agg_geom', unreal.KAggregateGeom()); bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        sm.set_editor_property('body_setup', bs)
    lib.save_loaded_asset(sm, False); out.append('ok ' + nom)
out.append('total %d' % len(out))
Path(r'C:\dev\game\tools\trottoir_jaune\apres.txt').write_text('\n'.join(out), encoding='utf8')
