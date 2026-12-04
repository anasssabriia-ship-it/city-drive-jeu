# Matériaux du tram (2026-11-24, « remets le tram comme avant, il n'y a pas de nom de station, il manque beaucoup de choses ») :
# le jeu construit les dessinait avec le matériau par défaut (journal : « fix material usage flag InstancedStaticMeshes »
# sur M_tram_vert / gris / ecran / M_ligne_T*) -> panneaux verts noirs, pastilles et écrans absents. Coche l'usage
# « instanced static meshes » sur tous les matériaux de /Game/Casa/Tram, recompile et enregistre.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/tram_usages.py
import unreal
lib = unreal.EditorAssetLibrary; out = []
for a in lib.list_assets('/Game/Casa/Tram', recursive=False, include_folder=False):
    m = unreal.load_asset(a.split('.')[0])
    if not isinstance(m, unreal.Material): continue
    avant = m.get_editor_property('used_with_instanced_static_meshes')
    m.set_editor_property('used_with_instanced_static_meshes', True)
    unreal.MaterialEditingLibrary.recompile_material(m); lib.save_loaded_asset(m, False)
    out.append('%s : %s -> True' % (m.get_name(), avant))
open(r'C:\dev\game\tools\unreal\tram_usages.txt', 'w', encoding='utf8').write('\n'.join(out))
