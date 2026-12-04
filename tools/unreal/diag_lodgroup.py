import unreal
print('[diag] unreal lod attrs:', [x for x in dir(unreal) if 'lod' in x.lower()])
print('[diag] MeshLODGroup:', getattr(unreal, 'MeshLODGroup', 'absent'))
try:
    print('[diag] StaticMeshLODGroup:', unreal.StaticMeshLODGroup)
except Exception as e:
    print('[diag] StaticMeshLODGroup absent', e)
unreal.SystemLibrary.quit_editor()
