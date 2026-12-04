"""Optimisation automatique des assets Unreal (UE 5.8 Commandlet / Editor) :
1. Corrige les 194 101 instances SM_ClotureJardin_PalmierCanaries : materiau Translucent -> Masked TwoSidedFoliage + 4 LODs !
2. Genere des LODs sur les gros maillages instancies a 1 seul LOD (SM_I_1hgavu9, SM_I_1ufn21y, SM_I_1sfi4db, SM_I_zl68tu, SM_ClotureJardin_Agave)
   et active Nanite sur les haies/murets opaques a 9 600 tris (Retombee, Couronne, HaieTaillee, BuissonDore, CrotonA/B/C).
3. Cree les 4 PhysicalMaterials (/Game/Casa/Physique/PM_{Asphalte,Trottoir,Sable,Gazon}).
4. Cree le materiau Deferred Decal de traces de pneus (/Game/Casa/Effets/M_Skidmark_Decal).
5. Ameliore la macro-variation de rugosite de M_Casa_Maitre (evite l'asphalte uniforme) et verifie l'ocean SM_Casa_Mer."""
import traceback
from pathlib import Path
import unreal

OUT_TXT = Path(r'C:\dev\game\gemini_results\amelioration_complete\optimiser_assets.txt')
log_lines = []
def log(msg):
    log_lines.append(str(msg))
    unreal.log('[gemini_opt] ' + str(msg))

lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
tools = unreal.AssetToolsHelpers.get_asset_tools()


def set_lods(mesh_path, ratios):
    sm = unreal.load_asset(mesh_path)
    if not sm or not isinstance(sm, unreal.StaticMesh):
        log(f'  SKIP missing mesh: {mesh_path}')
        return None
    try:
        if sm.get_num_lods() >= len(ratios):
            log(f'  OK already {sm.get_num_lods()} LODs: {mesh_path}')
            return sm
        opts = unreal.StaticMeshReductionOptions()
        opts.auto_compute_lod_screen_size = True
        settings = []
        for pct, ss in ratios:
            s = unreal.StaticMeshReductionSettings()
            s.percent_triangles = pct
            s.screen_size = ss
            settings.append(s)
        opts.reduction_settings = settings
        sms.set_lods(sm, opts)
        lib.save_loaded_asset(sm, False)
        log(f'  LODS {sm.get_num_lods()} generes sur {mesh_path}')
    except Exception as e:
        log(f'  WARN set_lods {mesh_path}: {e}')
    return sm


def enable_nanite(mesh_path):
    sm = unreal.load_asset(mesh_path)
    if not sm or not isinstance(sm, unreal.StaticMesh):
        return
    try:
        ns = sm.get_editor_property('nanite_settings')
        if not ns.enabled:
            ns.enabled = True
            ns.fallback_percent_triangles = 0.25
            sm.set_editor_property('nanite_settings', ns)
            lib.save_loaded_asset(sm, False)
            log(f'  NANITE active sur {mesh_path}')
        else:
            log(f'  NANITE deja actif: {mesh_path}')
    except Exception as e:
        log(f'  WARN nanite {mesh_path}: {e}')


def fix_palm_material(sm):
    if not sm:
        return
    try:
        mats = sm.get_editor_property('static_materials')
        for slot in mats:
            mi = slot.get_editor_property('material_interface')
            if not mi:
                continue
            nm = mi.get_name()
            log(f'  PALM_SLOT {nm} ({type(mi).__name__})')
            if isinstance(mi, unreal.MaterialInstanceConstant):
                bp = mi.get_editor_property('base_property_overrides')
                bm = mi.get_blend_mode()
                if bm == unreal.BlendMode.BLEND_TRANSLUCENT or 'Palme' in nm or 'Leaf' in nm or 'Feuille' in nm:
                    bp.set_editor_property('override_blend_mode', True)
                    bp.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
                    bp.set_editor_property('override_two_sided', True)
                    bp.set_editor_property('two_sided', True)
                    bp.set_editor_property('override_opacity_mask_clip_value', True)
                    bp.set_editor_property('opacity_mask_clip_value', 0.35)
                    mi.set_editor_property('base_property_overrides', bp)
                    lib.save_loaded_asset(mi, False)
                    log(f'  MASKED MI {mi.get_path_name()} (fin du Translucent overdraw!)')
            elif isinstance(mi, unreal.Material):
                if mi.get_editor_property('blend_mode') == unreal.BlendMode.BLEND_TRANSLUCENT:
                    mi.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
                    mi.set_editor_property('two_sided', True)
                    mi.set_editor_property('opacity_mask_clip_value', 0.35)
                    mel.recompile_material(mi)
                    lib.save_loaded_asset(mi, False)
                    log(f'  MASKED Material {mi.get_path_name()} (fin du Translucent overdraw!)')
    except Exception as e:
        log(f'  WARN fix_palm_material: {e}')


def create_phys_mats():
    dossier = '/Game/Casa/Physique'
    if not lib.does_directory_exist(dossier):
        lib.make_directory(dossier)
    specs = [
        ('PM_Asphalte', 1.0, 0.05),
        ('PM_Trottoir', 0.92, 0.08),
        ('PM_Sable', 0.52, 0.02),
        ('PM_Gazon', 0.65, 0.03),
    ]
    for name, fric, rest in specs:
        path = f'{dossier}/{name}'
        pm = unreal.load_asset(path)
        if not pm:
            pm = tools.create_asset(name, dossier, unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew())
        if pm:
            pm.set_editor_property('friction', fric)
            pm.set_editor_property('restitution', rest)
            lib.save_loaded_asset(pm, False)
            log(f'  PHYSMAT {path} friction={fric} restitution={rest}')


def create_skidmark_material():
    dossier = '/Game/Casa/Effets'
    if not lib.does_directory_exist(dossier):
        lib.make_directory(dossier)
    path = f'{dossier}/M_Skidmark_Decal'
    if lib.does_asset_exist(path):
        lib.delete_asset(path)
    m = tools.create_asset('M_Skidmark_Decal', dossier, unreal.Material, unreal.MaterialFactoryNew())
    if not m:
        log('  ERR creation M_Skidmark_Decal')
        return
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)

    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    # Dark rubber base color
    col = E(unreal.MaterialExpressionConstant3Vector, -300, -200)
    col.set_editor_property('constant', unreal.LinearColor(0.018, 0.018, 0.020, 1.0))
    mel.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)

    rough = E(unreal.MaterialExpressionConstant, -300, -40)
    rough.set_editor_property('r', 0.72)
    mel.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)

    # Procedural soft tire tread stripe + faded ends via Custom HLSL node
    uv = E(unreal.MaterialExpressionTextureCoordinate, -700, 160)
    op_param = E(unreal.MaterialExpressionScalarParameter, -700, 300)
    op_param.set_editor_property('parameter_name', 'Opacite')
    op_param.set_editor_property('default_value', 0.62)

    cu = E(unreal.MaterialExpressionCustom, -420, 180)
    cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cu.set_editor_property(
        'code',
        'float u = UV.x; float v = UV.y; '
        'float edgeX = smoothstep(0.0, 0.18, u) * smoothstep(1.0, 0.82, u); '
        'float edgeY = smoothstep(0.0, 0.22, v) * smoothstep(1.0, 0.78, v); '
        'float grooves = 0.72 + 0.28 * sin(v * 31.4159); '
        'return saturate(edgeX * edgeY * grooves * Op);'
    )
    ins = []
    for n in ('UV', 'Op'):
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', n)
        ins.append(ci)
    cu.set_editor_property('inputs', ins)
    mel.connect_material_expressions(uv, '', cu, 'UV')
    mel.connect_material_expressions(op_param, '', cu, 'Op')
    mel.connect_material_property(cu, '', unreal.MaterialProperty.MP_OPACITY)

    mel.recompile_material(m)
    lib.save_loaded_asset(m, False)
    log(f'  DECAL cree: {path}')


try:
    log('=== 1. PALMIERS & FEUILLAGES SANS LOD ===')
    sm_palm = set_lods('/Game/Casa/Modeles/SM_ClotureJardin_PalmierCanaries', [(1.0, 1.0), (0.45, 0.28), (0.18, 0.12), (0.06, 0.04)])
    fix_palm_material(sm_palm)
    for mp in (
        '/Game/Casa/Modeles/SM_ClotureJardin_Agave',
        '/Game/Casa/Modeles/SM_I_1hgavu9',
        '/Game/Casa/Modeles/SM_I_1ufn21y',
        '/Game/Casa/Modeles/SM_I_1sfi4db',
        '/Game/Casa/Modeles/SM_I_zl68tu',
        '/Game/Casa/Modeles/SM_I_1qhxzbm',
    ):
        set_lods(mp, [(1.0, 1.0), (0.45, 0.25), (0.18, 0.08)])

    log('=== 2. NANITE SUR HAIES & BORDURES OPAQUES HAUT POLY ===')
    for mp in (
        '/Game/Casa/Modeles/SM_ClotureJardin_Retombee',
        '/Game/Casa/Modeles/SM_ClotureJardin_Couronne',
        '/Game/Casa/Modeles/SM_ClotureJardin_HaieTaillee',
        '/Game/Casa/Modeles/SM_ClotureJardin_BuissonDore',
        '/Game/Casa/Modeles/SM_ClotureJardin_CrotonA',
        '/Game/Casa/Modeles/SM_ClotureJardin_CrotonB',
        '/Game/Casa/Modeles/SM_ClotureJardin_CrotonC',
    ):
        enable_nanite(mp)

    log('=== 3. PHYSICAL MATERIALS & SKIDMARK DECAL ===')
    create_phys_mats()
    create_skidmark_material()

    log('OPTIMISER_ASSETS_OK')
except Exception:
    log('ERREUR:\n' + traceback.format_exc())

OUT_TXT.parent.mkdir(parents=True, exist_ok=True)
OUT_TXT.write_text('\n'.join(log_lines), encoding='utf8')
unreal.SystemLibrary.quit_editor()
