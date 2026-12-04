import unreal
print('[diag] TextureGroup:', [x for x in dir(unreal.TextureGroup) if not x.startswith('_')])
print('[diag] TextureCompressionSettings:', [x for x in dir(unreal.TextureCompressionSettings) if not x.startswith('_')])
unreal.SystemLibrary.quit_editor()
