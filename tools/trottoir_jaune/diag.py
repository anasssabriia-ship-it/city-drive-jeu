import unreal
from pathlib import Path
lib = unreal.EditorAssetLibrary; out = []
k = 0
for p in lib.list_assets('/Game/Casa/Reperes', recursive=False, include_folder=False):
    nom = p.split('/')[-1].split('.')[0]
    if not (nom.startswith('SM_bordures_larges_') or nom.startswith('SM_bordures_mr_')): continue
    k += 1
    if k > 6 and not nom.startswith('SM_bordures_mr_'): continue
    sm = unreal.load_asset(p.split('.')[0])
    ns = sm.get_editor_property('nanite_settings')
    out.append('%s nanite=%s mats=%s' % (nom, ns.enabled, [str(s.material_interface.get_path_name()) if s.material_interface else None for s in sm.get_editor_property('static_materials')]))
    if nom.startswith('SM_bordures_mr_'): break
out.append('total %d' % k)
m = unreal.load_asset('/Game/Casa/Materiaux/M_Casa_Bordure')
out.append('nanite usage %s' % m.get_editor_property('used_with_nanite'))
Path(r'C:\dev\game\tools\trottoir_jaune\diag.txt').write_text('\n'.join(out), encoding='utf8')
