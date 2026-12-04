import unreal
out=[]
sm=unreal.load_asset('/Game/Casa/Reperes/SM_godot_mixte_med_light')
for s in sm.get_editor_property('static_materials'):
    m=s.material_interface; out.append('%s -> %s'%(s.material_slot_name, m.get_path_name() if m else None))
    if m:
        try:
            for p in unreal.MaterialEditingLibrary.get_used_textures(m): out.append('   tex '+p.get_path_name()+' %s'%p.get_editor_property('srgb'))
        except Exception as e: out.append('   '+str(e))
open(r'C:\dev\game\tools\grand_chantier\bouarfa.txt','w').write('\n'.join(out))
