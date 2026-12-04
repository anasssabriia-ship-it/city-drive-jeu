# Collision des meshes de la ville (2026-11-12) : l'import Interchange ne fait pas de formes simples, et en
# CTF_USE_DEFAULT le personnage tombe à travers le sol. On prend la géométrie elle-même comme collision
# (Use Complex As Simple) pour les tuiles et les repères. Commandlet :
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/collision_ville.py
# (2026-11-17) : politique en deux passes, pilotée par les formes simples générées à l'import (EditorStaticMeshLibrary).
#   - formes simples (ou convexes) disponibles -> CTF_USE_DEFAULT (collision simple : rapide, robuste) ;
#   - aucune forme simple -> CTF_USE_COMPLEX_AS_SIMPLE (la géométrie du mesh est la collision).
#   Avant : tout passait en complexe, y compris les tuiles qui en portaient déjà des simples -> traces coûteuses
#   sans bénéfice (les murs invisibles venaient du fallback Nanite, corrigé par collision_nanite.py).
import time
import unreal
reg = unreal.AssetRegistryHelpers.get_asset_registry()
biblio = unreal.EditorAssetLibrary
t0 = time.time(); n = 0; simples = 0; complexes = 0
for dossier in ('/Game/Casa/Tuiles', '/Game/Casa/Reperes', '/Game/Casa/ReperesTraites', '/Game/Casa/Modeles'):
    for a in reg.get_assets_by_path(dossier, True):
        if str(a.asset_class_path.asset_name) != 'StaticMesh': continue
        sm = a.get_asset(); bs = sm.get_editor_property('body_setup')
        if not bs:
            unreal.log('[casa] collision : %s : pas de body_setup' % a.package_name); continue
        f = bs.get_editor_property('collision_trace_flag')
        nsimp = unreal.EditorStaticMeshLibrary.get_simple_collision_count(sm)
        nconv = unreal.EditorStaticMeshLibrary.get_convex_collision_count(sm)
        cible = unreal.CollisionTraceFlag.CTF_USE_DEFAULT if (nsimp > 0 or nconv > 0) else unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        if f != cible:
            bs.set_editor_property('collision_trace_flag', cible)
            sm.set_editor_property('body_setup', bs)
            sm.modify()
            biblio.save_loaded_asset(sm, False)
            if cible == unreal.CollisionTraceFlag.CTF_USE_DEFAULT: simples += 1
            else: complexes += 1
        n += 1
        if n % 50 == 0: unreal.log('[casa] %5.0f s  %d meshes' % (time.time() - t0, n))
unreal.log('[casa] %5.0f s  collision : %d meshes, %d simples, %d complexes' % (time.time() - t0, n, simples, complexes))
