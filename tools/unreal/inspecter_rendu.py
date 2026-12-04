# Inspecte M_Casa_Rendu : parameters, noeuds, et ce que fait le parametre MelangeLut.
import unreal

M = unreal.load_asset('/Game/Casa/Lumiere/M_Casa_Rendu')
print('[rendu]', M, M.get_class().get_name() if M else '')
if M:
    try:
        for p in M.get_editor_property('editor_parameter_groups') or []:
            for n in p.get_editor_property('params') or []:
                print('[rendu] parametre', n.get_editor_property('name'),
                      n.get_editor_property('type'), n.get_editor_property('expression'))
    except Exception as e:
        print('[rendu] groupes indisponibles', e)
    graphe = M.get_editor_property('editor_only') if hasattr(M, 'get_editor_property') else None
    for cls, nom in ((unreal.MaterialExpressionTextureSample, 'TextureSample'),
                     (unreal.MaterialExpressionFunctionCall, 'FunctionCall'),
                     (unreal.MaterialExpressionBlendMaterialAttributes, 'BlendAttributes'),
                     (unreal.MaterialExpressionCustom, 'Custom')):
        try:
            exprs = unreal.MaterialEditingLibrary.get_material_expressions(M, cls)
        except Exception as e:
            print('[rendu] %s indisponible (%s)' % (nom, e))
            continue
        for x in exprs:
            info = [nom]
            for prop in ('texture', 'parameter_name', 'function', 'description', 'code'):
                try:
                    v = x.get_editor_property(prop)
                    if v not in (None, '', unreal.Texture2D):
                        info.append('%s=%s' % (prop, getattr(v, 'get_path_name', lambda: v)()
                                               if hasattr(v, 'get_path_name') else str(v)[:60]))
                except Exception:
                    pass
            print('[rendu]  ', ' '.join(info))
    try:
        print('[rendu] blendable location =', M.get_editor_property('blend_locatiox')
              if False else M.get_editor_property('blend_location'))
    except Exception as e:
        print('[rendu] blend_location indisponible:', e)
    print('[rendu] master flag:', M.get_editor_property('material_domain'),
          M.get_editor_property('blend_mode'))
    try:
        print('[rendu] bUsedWithPostProcessMaterial :',
              M.get_editor_property('used_with_post_process_material'))
    except Exception as e:
        print('[rendu]', e)
unreal.SystemLibrary.quit_editor()
