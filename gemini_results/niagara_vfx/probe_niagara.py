import unreal
from pathlib import Path

OUT = Path(r'C:\dev\game\gemini_results\niagara_vfx\probe_niagara.txt')
OUT.parent.mkdir(parents=True, exist_ok=True)
lines = []

# 1. List Niagara classes/libraries in unreal module
n_attrs = [a for a in dir(unreal) if 'Niagara' in a]
lines.append(f'Niagara attrs ({len(n_attrs)}): ' + ', '.join(n_attrs[:60]))
for cls_name in ['NiagaraSystem', 'NiagaraComponent', 'NiagaraSpriteRendererProperties', 'NiagaraMeshRendererProperties', 'NiagaraFunctionLibrary', 'NiagaraEditorLibrary', 'NiagaraScript', 'NiagaraEmitter']:
    cls = getattr(unreal, cls_name, None)
    if cls:
        methods = [m for m in dir(cls) if not m.startswith('_')]
        lines.append(f'\n--- {cls_name} ({len(methods)}) ---')
        lines.append(', '.join(methods[:80]))

# 2. Inspect existing templates & City Sample systems
paths = [
    '/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight.DirectionalBurstLightweight',
    '/Niagara/DefaultAssets/Templates/Systems/FountainLightweight.FountainLightweight',
    '/Niagara/DefaultAssets/Templates/Systems/MinimalLightweight.MinimalLightweight',
    '/Niagara/DefaultAssets/Templates/Emitters/HangingParticulates.HangingParticulates',
    '/Niagara/DefaultAssets/Templates/Emitters/BlowingParticles.BlowingParticles',
    '/Game/Effect/Niagara/Pyro/NS_CarHood_Smoke.NS_CarHood_Smoke',
    '/Game/Effect/Niagara/Pyro/NS_TireSmoke_Skid.NS_TireSmoke_Skid',
]
for p in paths:
    obj = unreal.load_object(None, p)
    lines.append(f'\nASSET {p} -> {type(obj).__name__ if obj else None}')
    if obj and isinstance(obj, unreal.NiagaraSystem):
        try:
            # Check exposed user parameters / properties
            for prop in ['warmup_time', 'warmup_tick_count', 'fixed_bounds', 'effect_type']:
                try:
                    lines.append(f'  {prop}={obj.get_editor_property(prop)}')
                except Exception:
                    pass
        except Exception as e:
            lines.append(f'  err: {e}')

OUT.write_text('\n'.join(lines), encoding='utf8')
unreal.SystemLibrary.quit_editor()
