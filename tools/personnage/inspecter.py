# (2026-12-01, étape personnage) inspection : touches GASP, matériaux / textures de morocco, retargeter, idles dispo.
import unreal, traceback
out = []
def L(*a): out.append(' '.join(str(x) for x in a))
B = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
try:
    imc = unreal.load_asset('/Game/Input/IMC_Sandbox')
    for m in imc.get_editor_property('mappings'):
        a = m.get_editor_property('action'); k = m.get_editor_property('key')
        L('map', a.get_name() if a else None, k.export_text() if hasattr(k,'export_text') else k, [t.get_class().get_name() for t in (m.get_editor_property('triggers') or [])])
except Exception: L(traceback.format_exc())
for sk in ('/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/morocco', '/Game/Casa/Personnage/MoroccoTissu/morocco_tissu'):
    try:
        s = unreal.load_asset(sk); L('==', sk)
        for i, m in enumerate(s.get_editor_property('materials')):
            mi = m.get_editor_property('material_interface')
            L(' slot', i, m.get_editor_property('material_slot_name'), mi.get_path_name() if mi else None, mi.get_class().get_name() if mi else None)
            if isinstance(mi, unreal.MaterialInstance):
                L('   parent', mi.get_editor_property('parent').get_path_name())
                for p in mi.get_editor_property('scalar_parameter_values'): L('   s', p.parameter_info.name, p.parameter_value)
                for p in mi.get_editor_property('vector_parameter_values'): L('   v', p.parameter_info.name, p.parameter_value)
                for p in mi.get_editor_property('texture_parameter_values'): L('   t', p.parameter_info.name, p.parameter_value.get_path_name() if p.parameter_value else None)
                for p in mi.get_editor_property('static_parameters').get_editor_property('static_switch_parameters') if hasattr(mi.get_editor_property('static_parameters'),'static_switch_parameters') else []: L('   sw', p.parameter_info.name, p.value)
        try:
            for li in range(1):
                bo = s.get_editor_property('lod_info')[0].get_editor_property('build_settings')
                L(' build', bo.export_text() if hasattr(bo,'export_text') else bo)
        except Exception as e: L(' build err', e)
        L(' lods', s.get_editor_property('lod_info').__len__())
    except Exception: L(traceback.format_exc())
try:
    base = unreal.load_asset('/InterchangeAssets/gltf/M_Default')
    L('M_Default', base, 'shading', base.get_editor_property('shading_model'), 'blend', base.get_editor_property('blend_mode'))
    L(' scalars', MEL.get_scalar_parameter_names(base)); L(' vectors', MEL.get_vector_parameter_names(base)); L(' textures', MEL.get_texture_parameter_names(base))
    L(' switches', MEL.get_static_switch_parameter_names(base))
except Exception: L(traceback.format_exc())
# textures du dossier morocco
for d in ('/Game/Casa/Personnage/Morocco', '/Game/Casa/Personnage/MoroccoTissu'):
    for p in B.list_assets(d, recursive=True):
        a = B.find_asset_data(p)
        L('asset', p, a.asset_class_path.asset_name)
        if str(a.asset_class_path.asset_name) == 'Texture2D':
            t = unreal.load_asset(p.split('.')[0])
            L('   srgb', t.get_editor_property('srgb'), 'flipg', t.get_editor_property('flip_green_channel'), 'comp', t.get_editor_property('compression_settings'), t.blueprint_get_size_x())
try:
    rt = unreal.load_asset('/Game/Casa/Personnage/RTG_UEFN_Morocco'); c = unreal.IKRetargeterController.get_controller(rt)
    n = c.get_num_retarget_ops(); L('RTG ops', n)
    for i in range(n):
        try: L('  op', i, c.get_retarget_op_by_index(i).get_class().get_name() if hasattr(c,'get_retarget_op_by_index') else '?')
        except Exception as e: L('  op', i, e)
    L(' methods', [m for m in dir(c) if not m.startswith('_')])
except Exception: L(traceback.format_exc())
# idles
ar = unreal.AssetRegistryHelpers.get_asset_registry()
f = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath('/Script/Engine', 'AnimSequence')], recursive_paths=True, package_paths=['/Game'])
n = 0
for a in ar.get_assets(f):
    nm = str(a.asset_name)
    if 'idle' in nm.lower():
        n += 1
        if n < 400: L('idle', a.package_name)
L('idles total', n)
open(r'C:\dev\game\tools\personnage\inspection.txt', 'w', encoding='utf8').write('\n'.join(out))
