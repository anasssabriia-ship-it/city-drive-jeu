import unreal
from pathlib import Path

OUT = Path(r'C:\dev\game\gemini_results\niagara_vfx\inspect_stateless.txt')
lines = []

for path in [
    '/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight.DirectionalBurstLightweight',
    '/Niagara/DefaultAssets/Templates/Systems/FountainLightweight.FountainLightweight',
]:
    sys = unreal.load_object(None, path)
    lines.append(f'=== {path} ===')
    # Inspect all subobjects in this package
    pkg = sys.get_outer()
    subs = unreal.EditorAssetLibrary.find_package_referencers_for_asset(path) if False else []
    # Try getting properties directly
    for prop in ['emitter_handles', 'fixed_bounds', 'b_fixed_bounds']:
        try:
            v = sys.get_editor_property(prop)
            lines.append(f'  sys.{prop} = {v}')
        except Exception as e:
            lines.append(f'  sys.{prop} ERR: {e}')
    # Try finding StatelessEmitter subobjects via load_object / ObjectIterator? Let's check unreal.SystemLibrary or Subobject
    for attr in dir(unreal):
        if 'Stateless' in attr or 'NiagaraSystem' in attr or 'NiagaraEmitter' in attr:
            lines.append(f'  cls: {attr}')
    break

# Check if we can inspect subobjects of a duplicated DirectionalBurstLightweight
dup_path = '/Game/Casa/Effets/_TestProbe'
if unreal.EditorAssetLibrary.does_asset_exist(dup_path):
    unreal.EditorAssetLibrary.delete_asset(dup_path)
dup = unreal.EditorAssetLibrary.duplicate_asset('/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight', dup_path)
lines.append(f'DUP: {dup}')
if dup:
    # Try export_text to see exact internal structure & property names!
    try:
        txt = unreal.EditorAssetLibrary.export_text(dup_path)
        lines.append('EXPORT_TEXT len=' + str(len(txt)))
        lines.append(txt[:5000])
    except Exception as e:
        lines.append(f'export_text err: {e}')
    unreal.EditorAssetLibrary.delete_asset(dup_path)

OUT.write_text('\n'.join(lines), encoding='utf8')
unreal.SystemLibrary.quit_editor()
