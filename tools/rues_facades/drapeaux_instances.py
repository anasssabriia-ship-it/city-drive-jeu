# Matériaux importés du kit / des boutiques (/Game/Casa/Rue) : drapeau « utilisé avec des instances » (HISM), sinon
# le jeu cuit leur met le matériau par défaut (« missing usage flag InstancedStaticMeshes »). Commandlet :
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/rues_facades/drapeaux_instances.py
import unreal
biblio = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
n = 0; vus = set()
for chemin in biblio.list_assets('/Game/Casa/Rue', recursive=True, include_folder=False):
    a = unreal.load_asset(chemin.split('.')[0])
    m = a
    while isinstance(m, unreal.MaterialInstance): m = m.get_editor_property('parent')
    if not isinstance(m, unreal.Material) or m.get_path_name() in vus: continue
    vus.add(m.get_path_name())
    if m.get_editor_property('material_domain') != unreal.MaterialDomain.MD_SURFACE: continue
    if not m.get_editor_property('used_with_instanced_static_meshes'):
        m.set_editor_property('used_with_instanced_static_meshes', True)
        mel.recompile_material(m); biblio.save_loaded_asset(m, False); n += 1
unreal.log('[rue] drapeau instances posé sur %d matériaux (%d vus)' % (n, len(vus)))
