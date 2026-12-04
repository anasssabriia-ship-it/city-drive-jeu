# Ou sont les parametres du materiau de rendu (Chaud, Froid, MelangeLut, TailleLut) et ou le
# blendable s'insere dans la chaine (avant ou apres le tonemap) : cela decide du mode de cuisson
# de la LUT (index lineaire ou display).
import unreal

M = unreal.load_asset('/Game/Casa/Lumiere/M_Casa_Rendu')
print('[m] classe', M.get_class().get_name())
for p in ('blendable_location', 'game_blending', 'blend_mode', 'material_domain',
          'two_sided', 'used_with_post_process_material'):
    try:
        print('[m] %-34s %s' % (p, M.get_editor_property(p)))
    except Exception as e:
        print('[m] %-34s indisponible' % p)

# enumerer les expressions du graphe editeur
try:
    eo = M.get_editor_property('editor_only')
    coll = eo.get_editor_property('expression_collection')
    exprs = coll.get_editor_property('expressions')
    print('[m] %d expressions' % len(exprs))
    for e in exprs:
        cn = e.get_class().get_name()
        if cn in ('MaterialExpressionScalarParameter', 'MaterialExpressionVectorParameter'):
            try:
                nom = e.get_editor_property('name')
            except Exception:
                nom = '?'
            val = ''
            for prop in ('default_value', 'x', 'y', 'z', 'w'):
                try:
                    v = e.get_editor_property(prop)
                    if isinstance(v, (int, float)) or hasattr(v, 'r'):
                        val += ' %s=%s' % (prop, round(float(v), 4) if not hasattr(v, 'r')
                                           else (round(v.r, 3), round(v.g, 3), round(v.b, 3)))
                except Exception:
                    pass
            print('[m]   %-28s %-22s%s' % (cn, nom, val))
        elif cn == 'MaterialExpressionTextureObjectParameter' or cn == 'MaterialExpressionTextureSample':
            try:
                t = e.get_editor_property('texture')
                print('[m]   texture :', t.get_path_name() if t else None)
            except Exception as ex:
                print('[m]   texture indisponible', ex)
except Exception as ex:
    print('[m] editor_only indisponible :', ex)

T = unreal.load_asset('/Game/Casa/Lumiere/T_Casa_Lut')
if T:
    print('[t] T_Casa_Lut srgb=', T.get_editor_property('srgb'),
          'compression=', T.get_editor_property('compression_settings'))
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    a = reg.get_asset_by_object_path('/Game/Casa/Lumiere/T_Casa_Lut')
    try:
        tags = a.get_asset_data() if hasattr(a, 'get_asset_data') else None
    except Exception:
        tags = None
    print('[t] tags :', tags)
    for meth in ('get_editor_property',):
        for prop in ('source_size_x', 'source_size_y', 'size_x', 'size_y'):
            try:
                print('[t] %-14s %s' % (prop, getattr(T, meth)(prop)))
            except Exception:
                pass
unreal.SystemLibrary.quit_editor()
