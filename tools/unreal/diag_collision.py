# Diagnostic des murs invisibles (2026-11-15) : meshes de la ville dont la collision n'est pas la géométrie elle-même
# (CTF_USE_COMPLEX_AS_SIMPLE), avec le nombre de formes simples (boîtes/convexes générées à l'import = murs invisibles).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/diag_collision.py
import unreal
reg = unreal.AssetRegistryHelpers.get_asset_registry(); lignes = []
for dossier in ('/Game/Casa/Tuiles', '/Game/Casa/Reperes', '/Game/Casa/ReperesTraites', '/Game/Casa/Modeles'):
    for a in reg.get_assets_by_path(dossier, True):
        if str(a.asset_class_path.asset_name) != 'StaticMesh': continue
        sm = a.get_asset(); bs = sm.get_editor_property('body_setup')
        if not bs: lignes.append('%s ; pas de body_setup' % a.package_name); continue
        f = bs.get_editor_property('collision_trace_flag')
        n = unreal.EditorStaticMeshLibrary.get_simple_collision_count(sm)
        nc = unreal.EditorStaticMeshLibrary.get_convex_collision_count(sm)
        if f != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE or n or nc:
            lignes.append('%s ; %s ; simples %d ; convexes %d' % (a.package_name, f, n, nc))
open(r'C:\dev\game\export_unreal\diag_collision.txt', 'w', encoding='utf8').write('\n'.join(lignes))
unreal.log('[diag] %d meshes suspects' % len(lignes))
