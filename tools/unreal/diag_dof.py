import unreal
print('[dof] classes:', [x for x in dir(unreal) if 'DepthOfField' in x or x.startswith('DOF')])
s = unreal.PostProcessSettings()
print('[dof] props:', [p for p in dir(s) if 'depth_of_field' in p])
unreal.SystemLibrary.quit_editor()
