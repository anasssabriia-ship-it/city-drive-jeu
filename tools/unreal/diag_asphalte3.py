import unreal
L=[]
lib=unreal.WorldPartitionBlueprintLibrary
g=[d.guid for d in lib.get_actor_descs() if 'tile_0__1' in str(d.get_editor_property('label')) or 'tile__1__1' in str(d.get_editor_property('label'))]
lib.load_actors(g)
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    lab=a.get_actor_label()
    if lab in ('SM_tile_0__1','SM_tile__1__1'):
        c=a.get_component_by_class(unreal.StaticMeshComponent)
        ov=c.get_editor_property('override_materials')
        L.append('%s mesh %s ; surcharges %s' % (lab, c.static_mesh.get_name() if c.static_mesh else None, [m.get_name() if m else None for m in ov][:12]))
        L.append('  slot2 = %s' % (c.get_material(2).get_name() if c.get_material(2) else None))
L.append('hlod: %d' % len([d for d in lib.get_actor_descs() if 'HLOD' in str(d.get_editor_property('native_class'))]))
open(r'C:\dev\game\export_unreal\diag_asphalte3.txt','w').write('\n'.join(L))
unreal.SystemLibrary.quit_editor()
