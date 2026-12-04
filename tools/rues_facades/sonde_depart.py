# Éditeur : acteurs autour du départ du joueur (-3750, -8800) -> tools/rues_facades/sonde_depart.txt
import unreal
ws = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wp = unreal.WorldPartitionBlueprintLibrary
try: wp.load_actors(wp.get_actor_descs and [] or [])
except Exception: pass
box = unreal.Box(unreal.Vector(-7000, -12000, -1000), unreal.Vector(-500, -5500, 2000))
try:
    descs = wp.get_intersecting_actor_descs(box)
    wp.load_actors([d.guid for d in descs])
except Exception as e: unreal.log('[sonde] load ' + str(e))
out = []
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    p = a.get_actor_location()
    if abs(p.x + 3750) < 3000 and abs(p.y + 8800) < 3000:
        ms = [c.get_editor_property('static_mesh').get_name() for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_editor_property('static_mesh')][:3]
        out.append('%s | %s | %s | %.0f %.0f %.0f | %s' % (a.get_actor_label(), a.get_class().get_name(), a.get_folder_path(), p.x, p.y, p.z, ms))
open(r'C:\dev\game\tools\rues_facades\sonde_depart.txt', 'w', encoding='utf8').write('\n'.join(sorted(out)))
unreal.SystemLibrary.quit_editor()
