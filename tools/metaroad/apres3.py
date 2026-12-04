# Après import des caniveaux (SM_bordures_mr_*) et des dessus de bordure nettoyés (SM_bordures_larges_*) :
# matériau des caniveaux par nom d'emplacement, sans collision, puis réglages habituels des bordures.
import unreal, runpy, traceback
from pathlib import Path
lib = unreal.EditorAssetLibrary; out = []
for a in lib.list_assets('/Game/Casa/Reperes', recursive=False, include_folder=False):
    nom = a.split('/')[-1].split('.')[0]
    if not nom.startswith('SM_bordures_mr_'): continue
    sm = unreal.load_asset(a.split('.')[0]); sl = sm.get_editor_property('static_materials')
    for i, s in enumerate(sl):
        base = str(s.get_editor_property('material_slot_name')).split('.')[0]; mi = unreal.load_asset('/Game/Casa/Materiaux/' + base)
        if mi: s.set_editor_property('material_interface', mi); sl[i] = s
    sm.set_editor_property('static_materials', sl)
    bs = sm.get_editor_property('body_setup')
    if bs:
        bs.set_editor_property('agg_geom', unreal.KAggregateGeom()); bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        sm.set_editor_property('body_setup', bs)
    lib.save_loaded_asset(sm, False); out.append('ok ' + nom)
for f in ('C:/dev/game/tools/trottoirs/unreal_materiaux.py', 'C:/dev/game/tools/trottoirs/sans_collision.py'):
    try: runpy.run_path(f, run_name='__main__'); out.append('ok ' + f)
    except Exception: out.append(f + '\n' + traceback.format_exc())
Path(r'C:\dev\game\tools\metaroad\apres3.txt').write_text('\n'.join(out), encoding='utf8')
