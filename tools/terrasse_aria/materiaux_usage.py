# (éditeur) Matériaux du mobilier de la terrasse : drapeau « Used with Instanced Static Meshes » (+ Nanite). Sans lui, la
# version cuite n'a pas la variante de shader pour les instances (ACasaTerrasse) : chaises et tables en matériau par défaut
# (gris / damier). Journal : tools/terrasse_aria/materiaux_usage.txt ; ferme l'éditeur.
import unreal, traceback
L = []
try:
    lib = unreal.MaterialEditingLibrary
    L.append('usages : %s' % [n for n in dir(unreal.MaterialUsage) if n.isupper()])
    for p in unreal.EditorAssetLibrary.list_assets('/Game/Casa/TerrasseAria', recursive=True, include_folder=False):
        a = unreal.load_asset(p.split('.')[0])
        m = a.get_base_material() if isinstance(a, unreal.MaterialInstance) else a
        if not isinstance(m, unreal.Material): continue
        ch = []
        for prop in ('used_with_instanced_static_meshes', 'used_with_nanite'):
            try: m.set_editor_property(prop, True); ch.append(prop + '=' + str(m.get_editor_property(prop)))
            except Exception as e: ch.append(str(e))
        lib.recompile_material(m)
        unreal.EditorAssetLibrary.save_loaded_asset(m, False)
        L.append('%s %s' % (m.get_path_name(), ch))
except Exception:
    L.append(traceback.format_exc())
open(r'C:\dev\game\tools\terrasse_aria\materiaux_usage.txt', 'w', encoding='utf8').write('\n'.join(L))
unreal.SystemLibrary.quit_editor()
