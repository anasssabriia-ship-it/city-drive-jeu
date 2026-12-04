import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal
import import_ville as iv
iv.faire_niveau(); iv.tout_charger()
L=[]; vus=set()
for a in iv.acteurs.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor) or a.get_name() in vus: continue
    vus.add(a.get_name())
    o,e=a.get_actor_bounds(False)
    if abs(o.x+4000)<e.x and abs(o.y+6000)<e.y:
        sm=a.static_mesh_component.static_mesh
        L.append('%s | %s | %s | pos %s | rot %s | cache %s' % (a.get_actor_label(), a.get_name(), sm.get_path_name() if sm else None, [round(v) for v in (a.get_actor_location().x,a.get_actor_location().y,a.get_actor_location().z)], a.get_actor_rotation(), a.is_hidden_ed()))
open(r'C:\dev\game\export_unreal\diag_lieu.txt','w').write('\n'.join(L))
unreal.SystemLibrary.quit_editor()
