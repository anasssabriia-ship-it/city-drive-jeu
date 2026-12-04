# Post-import Unreal (2026-11-28) pour les lignes de routes retracées (Gemini) :
#   - applique M_r8jhh8 sur SM_marquages_gemini_marquages_quartiers_modifies et les m_*.glb retaillés ;
#   - désactive Nanite et toute collision (via tools/trottoirs/sans_collision.py + body_setup).
import unreal, runpy, traceback
from pathlib import Path

lib = unreal.EditorAssetLibrary
out = []
try:
    marq = unreal.load_asset('/Game/Casa/Materiaux/M_r8jhh8')
    urls = Path(r'C:\dev\game\gemini_results\lignes_routes\urls_import.txt').read_text(encoding='utf8').strip().split(',')
    import re
    nom_asset = lambda s: re.sub(r'[^A-Za-z0-9_]', '_', s)
    for url in urls:
        if not url: continue
        nom = 'SM_' + nom_asset(url.replace('assets/', '').replace('.glb', '').replace('/', '_'))
        sm = unreal.load_asset('/Game/Casa/Reperes/' + nom)
        if not sm:
            out.append('MANQUE: ' + nom)
            continue
        mats = sm.get_editor_property('static_materials')
        for i in range(len(mats)):
            s = mats[i]
            s.set_editor_property('material_interface', marq)
            mats[i] = s
        sm.set_editor_property('static_materials', mats)
        ns = sm.get_editor_property('nanite_settings')
        ns.enabled = False
        sm.set_editor_property('nanite_settings', ns)
        bs = sm.get_editor_property('body_setup')
        if bs:
            bs.set_editor_property('agg_geom', unreal.KAggregateGeom())
            bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
            bs.set_editor_property('collision_reponse', unreal.BodyCollisionResponse.BODY_COLLISION_DISABLED)
            sm.set_editor_property('body_setup', bs)
        lib.save_loaded_asset(sm, False)
        out.append('OK: ' + nom)
    runpy.run_path(r'C:\dev\game\tools\trottoirs\sans_collision.py')
    out.append('OK: sans_collision.py')
except Exception:
    out.append(traceback.format_exc())

Path(r'C:\dev\game\gemini_results\lignes_routes\unreal_apres.txt').write_text('\n'.join(out), encoding='utf8')
