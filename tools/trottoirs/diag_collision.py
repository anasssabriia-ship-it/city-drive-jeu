import unreal
from pathlib import Path
out = []
for p in ('/Game/Casa/Tuiles/SM_tile__1_0', '/Game/Casa/Tuiles/SM_tile__1__1', '/Game/Casa/Reperes/SM_elhank_station', '/Game/Casa/Tuiles/SM_tile_0_0'):
    sm = unreal.load_asset(p)
    if not sm: out.append('absent ' + p); continue
    bs = sm.get_editor_property('body_setup')
    out.append('%s simples=%d convexes=%d flag=%s' % (p, unreal.EditorStaticMeshLibrary.get_simple_collision_count(sm), unreal.EditorStaticMeshLibrary.get_convex_collision_count(sm), bs.get_editor_property('collision_trace_flag') if bs else None))
Path(r'C:\dev\game\tools\trottoirs\diag_collision.txt').write_text('\n'.join(out), encoding='utf8')
