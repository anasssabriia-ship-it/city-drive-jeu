import unreal
for k in ('WaterBodyLake', 'WaterBodyOcean', 'WaterBodyRiver', 'WaterBody',
          'BuoyancyComponent', 'Pontoon', 'WaterZone', 'WaterSplineComponent'):
    print('[diag]', k, getattr(unreal, k, 'absent'))
print('[diag] buoyancy attrs', [x for x in dir(unreal) if 'buoy' in x.lower() or 'pontoon' in x.lower()])
unreal.SystemLibrary.quit_editor()
