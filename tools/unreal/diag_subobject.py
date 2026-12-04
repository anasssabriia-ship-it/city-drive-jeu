import unreal
print('[diag] SubobjectDataBlueprintFunctionLibrary:',
      [x for x in dir(unreal.SubobjectDataBlueprintFunctionLibrary) if not x.startswith('_')])
print('[diag] SubobjectDataSubsystem:',
      [x for x in dir(unreal.SubobjectDataSubsystem) if not x.startswith('_')])
unreal.SystemLibrary.quit_editor()
