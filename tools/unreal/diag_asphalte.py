import unreal
mel=unreal.MaterialEditingLibrary; L=[]
mi=unreal.load_asset('/Game/Casa/Materiaux/M_102865n')
L.append('parent %s' % mi.get_editor_property('parent').get_path_name())
L.append('Tint %s NormalScale %s' % (mel.get_material_instance_vector_parameter_value(mi,'Tint'), mel.get_material_instance_scalar_parameter_value(mi,'NormalScale')))
for t in ('SM_tile_0__3','SM_tile__2__1','SM_tile__4__1'):
    sm=unreal.load_asset('/Game/Casa/Tuiles/'+t)
    if not sm: continue
    L.append(t+' '+str([str(s.get_editor_property('material_interface').get_name()) for s in sm.get_editor_property('static_materials') if 'roads' in str(s.get_editor_property('material_slot_name')).lower() or '102865' in str(s.get_editor_property('material_interface').get_name())]))
    L.append('  slots '+str([str(s.get_editor_property('material_slot_name')) for s in sm.get_editor_property('static_materials')][:12]))
open(r'C:\dev\game\export_unreal\diag_asphalte.txt','w').write('\n'.join(L))
