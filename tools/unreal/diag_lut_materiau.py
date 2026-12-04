# Diagnostic : format de T_Casa_Lut (taille, sRGB, compression) et contenu du noeud Custom
# de M_Casa_Rendu (le HLSL qui applique la LUT), pour cuire la LUT ajustee au bon endroit.
import unreal

reg = unreal.AssetRegistryHelpers.get_asset_registry()
for chemin in ('/Game/Casa/Lumiere/T_Casa_Lut', '/Game/Casa/PostProcess/T_LUT_GTA6'):
    a = reg.get_asset_by_object_path(chemin)
    if a is None:
        print('[lut] introuvable', chemin)
        continue
    tags = a.get_tag_data()
    print('[lut]', chemin)
    for cle in ('SizeX', 'SizeY', 'Srgb', 'Compression', 'LODGroup', 'TextureColorSpace',
                'FirstClassDependency'):
        if cle in tags:
            print('     %-18s %s' % (cle, tags[cle]))
    tex = unreal.load_asset(chemin)
    if tex:
        for p in ('srgb', 'compression_settings', 'lod_group', 'filter', 'address_x', 'address_y',
                  'b_not_filterable', 'mip_gen_settings'):
            try:
                print('     %-18s %s' % (p, tex.get_editor_property(p)))
            except Exception:
                pass

M = unreal.load_asset('/Game/Casa/Lumiere/M_Casa_Rendu')
print('[m] props materielle:', [p for p in dir(M) if 'editor_only' in p.lower() or p == 'expression'])
try:
    eo = M.get_editor_property('editor_only')
    exprs = eo.get_editor_property('expression_collection').get_editor_property('expressions')
    print('[m] %d expressions' % len(exprs))
    for e in exprs:
        cn = e.get_class().get_name()
        if cn == 'MaterialExpressionCustom':
            print('[m] CUSTOM code :\n' + e.get_editor_property('code'))
            for inp in e.get_editor_property('inputs') or []:
                print('    entree:', inp.get_editor_property('input_name'))
            print('    sorties:', [o.get_editor_property('output_name')
                                   for o in e.get_editor_property('outputs') or []])
        elif cn in ('MaterialExpressionScalarParameter', 'MaterialExpressionVectorParameter',
                    'MaterialExpressionTextureObjectParameter', 'MaterialExpressionTextureSample'):
            nom = ''
            try:
                nom = e.get_editor_property('name') or e.get_editor_property('parameter_name')
            except Exception:
                pass
            extra = ''
            for p in ('default_value', 'texture', 'x', 'y'):
                try:
                    v = e.get_editor_property(p)
                    if v is not None:
                        extra += ' %s=%s' % (p, getattr(v, 'get_path_name', lambda: v)()
                                             if hasattr(v, 'get_path_name') else v)
                except Exception:
                    pass
            print('[m] %-38s %s%s' % (cn, nom, extra))
except Exception as ex:
    print('[m] editor_only indisponible :', ex)

unreal.SystemLibrary.quit_editor()
