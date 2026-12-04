# (2026-11-15) Collision exacte FORCÉE sur une liste de meshes (CASA_MESHES, chemins séparés par des virgules) :
# posée juste après l'import Interchange (import_unreal.py), elle ne tenait pas sur les tuiles (trous en jeu).
# On repasse par la collision par défaut puis exacte, en commandlet séparé, et on reconstruit le mesh.
import os, unreal
for chemin in [c for c in os.environ.get('CASA_MESHES', '').split(',') if c]:
    sm = unreal.load_asset(chemin)
    if not sm: unreal.log_warning('[collision] absent ' + chemin); continue
    for f in (unreal.CollisionTraceFlag.CTF_USE_DEFAULT, unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE):
        bs = sm.get_editor_property('body_setup'); bs.set_editor_property('collision_trace_flag', f); sm.set_editor_property('body_setup', bs)
    sm.modify()
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
    print('[collision] forcée', chemin, sm.get_editor_property('body_setup').get_editor_property('collision_trace_flag'))
