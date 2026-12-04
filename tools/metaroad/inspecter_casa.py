import unreal
from pathlib import Path
out = []
for p in ('/Game/Casa/Materiaux/M_102865n', '/Game/Casa/Materiaux/M_Casa_Asphalte', '/Game/Casa/Materiaux/M_8i8j9i', '/Game/Casa/Materiaux/M_Casa_Maitre', '/Game/Casa/Materiaux/M_ihuu3v', '/Game/Casa/PresqueGratuit/M_Bordure'):
    o = unreal.load_asset(p); out.append('== %s %s' % (p, o.get_class().get_name()))
    if isinstance(o, unreal.MaterialInstance):
        out.append('  parent ' + o.get_editor_property('parent').get_path_name())
        for v in o.get_editor_property('scalar_parameter_values'): out.append('   s %s=%.4f' % (v.parameter_info.name, v.parameter_value))
        for v in o.get_editor_property('vector_parameter_values'): out.append('   v %s=%s' % (v.parameter_info.name, v.parameter_value))
        for v in o.get_editor_property('texture_parameter_values'): out.append('   t %s=%s' % (v.parameter_info.name, v.parameter_value.get_path_name() if v.parameter_value else None))
    if isinstance(o, unreal.Material):
        mel = unreal.MaterialEditingLibrary
        out.append('  scal ' + str(mel.get_scalar_parameter_names(o))); out.append('  tex ' + str(mel.get_texture_parameter_names(o))); out.append('  vec ' + str(mel.get_vector_parameter_names(o)))
for a in unreal.EditorAssetLibrary.list_assets('/Game/UnrealDrive_CitySample/Textures', recursive=True, include_folder=False):
    t = unreal.load_asset(a.split('.')[0])
    if isinstance(t, unreal.Texture2D): out.append('T %s %dx%d' % (a.split('.')[0].replace('/Game/UnrealDrive_CitySample/Textures/', ''), t.blueprint_get_size_x(), t.blueprint_get_size_y()))
Path(r'C:\dev\game\tools\metaroad\inspecter_casa.txt').write_text('\n'.join(out), encoding='utf8')
