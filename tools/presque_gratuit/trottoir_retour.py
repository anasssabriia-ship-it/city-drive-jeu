import unreal, collections
from pathlib import Path
lib = unreal.EditorAssetLibrary; out = []
c = collections.Counter(); ex = {}
for p in lib.list_assets('/Game/Casa/Materiaux', recursive=False):
    a = unreal.load_asset(p)
    if isinstance(a, unreal.MaterialInstanceConstant) and a.get_name() not in ('M_8i8j9i', 'M_ihuu3v'):
        par = a.get_editor_property('parent')
        if par: c[par.get_path_name()] += 1; ex.setdefault(par.get_path_name(), a.get_name())
out.append(str(c.most_common(6)))
base = None
for path, n in c.most_common():
    par = unreal.load_asset(path)
    noms = [str(x) for x in unreal.MaterialEditingLibrary.get_vector_parameter_names(par)] if isinstance(par, unreal.Material) else []
    out.append('%s %d vecteurs %s' % (path, n, noms))
    if base is None and 'Tint' in noms: base = par
m = unreal.load_asset('/Game/Casa/Materiaux/M_8i8j9i')
if base:
    m.set_editor_property('parent', base); lib.save_loaded_asset(m, False); out.append('M_8i8j9i -> ' + base.get_path_name())
Path(r'C:\dev\game\tools\presque_gratuit\trottoir_retour.txt').write_text('\n'.join(out), encoding='utf8')
