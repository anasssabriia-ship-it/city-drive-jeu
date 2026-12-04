# (2026-11-15) Le robot de conduite touche le grillage (SM_grillage_foret_grillage_5) à ~4,5 m du grillage, le long
# de la route près du pont : tirs horizontaux de la route vers le grillage, à 0,7 m, pour voir où est la collision.
#   UnrealEditor.exe C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/unreal/diag_trace_grillage.py"
import unreal
lib = unreal.WorldPartitionBlueprintLibrary
garde = []
for d in lib.get_actor_descs():
    b = d.get_editor_property('bounds'); c = (b.min + b.max) * .5 if hasattr(b, 'min') else b.origin
    e = (b.max - b.min) * .5 if hasattr(b, 'min') else b.box_extent
    if abs(c.x + 596000) < e.x + 5000 and abs(c.y - 243750) < e.y + 5000: garde.append(d.guid)
lib.load_actors(garde)
monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
L = ['%d acteurs chargés' % len(garde)]
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if 'grillage' in a.get_actor_label():
        smc = a.get_component_by_class(unreal.StaticMeshComponent); sm = smc.static_mesh
        L.append('%s : %s collision %s, nanite %s' % (a.get_actor_label(), sm.get_name(), smc.get_collision_enabled(),
                 sm.get_editor_property('nanite_settings').enabled))
def tir(p0, p1):
    h = unreal.SystemLibrary.line_trace_single(monde, p0, p1, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    if not h: return 'rien'
    t = h.to_tuple(); p = t[4]
    return '%s / %s en (%.2f, %.2f, %.2f)' % (t[9].get_actor_label() if t[9] else '-', t[10].get_name() if t[10] else '-', p.x / 100, p.y / 100, p.z / 100)
for x in (-5975, -5960, -5945):
    for z in (2430, 2434, 2437.5, 2440, 2442, 2445):
        L.append('sol x %d z %.1f : %s' % (x, z, tir(unreal.Vector(x * 100, z * 100, 3000), unreal.Vector(x * 100, z * 100, -2000))))
    for hh in (30, 70, 120, 200, 400):
        L.append('x %d h %d 2420->2470 : %s' % (x, hh, tir(unreal.Vector(x * 100, 242000, hh), unreal.Vector(x * 100, 247000, hh))))
open(r'C:\dev\game\export_unreal\diag_trace_grillage.txt', 'w', encoding='utf8').write('\n'.join(L))
unreal.SystemLibrary.quit_editor()
