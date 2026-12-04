import unreal
L=[]
for n in ('SM_tile__6__3','SM_tile_0__3','SM_tile__5__2'):
    sm=unreal.load_asset('/Game/Casa/Tuiles/'+n); bs=sm.get_editor_property('body_setup')
    L.append(n)
    for p in ('collision_trace_flag','never_needs_cooked_collision_data','collision_reponse','physics_type','default_instance','consider_for_bounds','generate_mirrored_collision','double_sided_geometry'):
        try: L.append('  %s = %s' % (p, bs.get_editor_property(p)))
        except Exception as e: L.append('  %s ? %s' % (p, e))
    for p in ('lod_for_collision','allow_cpu_access','nanite_settings'):
        try:
            v=sm.get_editor_property(p); L.append('  sm.%s = %s' % (p, getattr(v,'enabled',v)))
        except Exception as e: L.append('  sm.%s ? %s' % (p, e))
    try: L.append('  sections collision: %s' % [unreal.EditorStaticMeshLibrary.get_lod_count(sm)])
    except Exception as e: pass
open(r'C:\dev\game\export_unreal\diag_bodysetup.txt','w').write('\n'.join(L))
