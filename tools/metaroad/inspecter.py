# Pack Fab « MetaRoad : CitySample » (2026-11-24) : liste des matériaux du pack, parents, paramètres -> inspecter.txt
import unreal
from pathlib import Path
out = []
for a in unreal.EditorAssetLibrary.list_assets('/Game/UnrealDrive_CitySample', recursive=True, include_folder=False):
    o = unreal.load_asset(a.split('.')[0])
    if o is None: out.append('NON CHARGE ' + a); continue
    c = o.get_class().get_name()
    if isinstance(o, unreal.MaterialInstanceConstant):
        p = o.get_editor_property('parent'); out.append('MI %s parent=%s' % (a, p.get_path_name() if p else None))
        for v in o.get_editor_property('scalar_parameter_values'): out.append('   s %s=%.3f' % (v.parameter_info.name, v.parameter_value))
        for v in o.get_editor_property('texture_parameter_values'): out.append('   t %s=%s' % (v.parameter_info.name, v.parameter_value.get_path_name() if v.parameter_value else None))
    elif isinstance(o, unreal.Material): out.append('M %s' % a)
    elif isinstance(o, unreal.Texture2D): out.append('T %s %dx%d' % (a, o.blueprint_get_size_x(), o.blueprint_get_size_y()))
    else: out.append('%s %s' % (c, a))
for n in ('M_102865n', 'M_8i8j9i', 'M_ihuu3v'):
    o = unreal.load_asset('/Game/Casa/Materiaux/' + n); out.append('CASA %s %s %s' % (n, o.get_class().get_name() if o else None, o.get_editor_property('parent').get_path_name() if isinstance(o, unreal.MaterialInstance) else ''))
Path(r'C:\dev\game\tools\metaroad\inspecter.txt').write_text('\n'.join(out), encoding='utf8')
