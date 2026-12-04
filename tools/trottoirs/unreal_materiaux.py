# Matériaux des dessus de bordure (assets/bordures_larges, M_ihuu3v des tuiles = pierre peinte M_Bordure) et des bandes de
# gazon du boulevard Moulay Youssef (M_Casa_Gazon), 2026-11-23.
import unreal
from pathlib import Path
lib = unreal.EditorAssetLibrary; out = []
bord = unreal.load_asset('/Game/Casa/Materiaux/M_ihuu3v')
gaz = None
for p in lib.list_assets('/Game/Casa', recursive=True):
    if p.split('.')[-1] == 'M_Casa_Gazon' or p.endswith('/M_Casa_Gazon'): gaz = unreal.load_asset(p); break
out.append('gazon %s' % gaz)
n = 0
for p in lib.list_assets('/Game/Casa/Reperes', recursive=False):
    nom = p.split('/')[-1].split('.')[0]
    if not (nom.startswith('SM_bordures_larges_') or nom == 'SM_moulay_youssef_gazon_bandes'): continue
    sm = unreal.load_asset(p); sl = sm.get_editor_property('static_materials')
    for i, s in enumerate(sl):
        k = str(s.get_editor_property('material_slot_name')).lower()
        m = bord if 'ihuu3v' in k else gaz if 'gazon' in k else None
        if m: s.set_editor_property('material_interface', m); sl[i] = s
    sm.set_editor_property('static_materials', sl)
    bs = sm.get_editor_property('body_setup')
    if bs: bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)   # (bandes plates : pas de collision utile)
    lib.save_loaded_asset(sm, False); n += 1
out.append('maillages réglés %d' % n)
Path(r'C:\dev\game\tools\trottoirs\unreal_materiaux.txt').write_text('\n'.join(out), encoding='utf8')
