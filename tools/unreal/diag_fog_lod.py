import unreal

comp = unreal.ExponentialHeightFogComponent
print('[diag] fog props:', [p for p in dir(comp) if 'fog' in p.lower() or 'volum' in p.lower()])
print('[diag] lod subsystem:', [p for p in dir(unreal.StaticMeshEditorSubsystem) if 'lod' in p.lower()])
sm_cls = unreal.StaticMesh
print('[diag] static mesh lod props:', [p for p in dir(sm_cls) if 'lod' in p.lower()])
unreal.SystemLibrary.quit_editor()
