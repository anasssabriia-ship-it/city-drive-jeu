# Rochers d'El Hank (2026-11-21) : import de tools/el_hank/modeles/Rocher{Bloc,Dalle}.glb dans /Game/Casa/Modeles/SM_Rocher_*
# (sans matériaux du GLB), textures 1024 importées dans /Game/Casa/ElHank, matériaux refaits (couleur x teinte plus sombre
# comme les rochers de la côte sur l'image de l'utilisateur, normale pour la dalle), usage instances, LOD, sans collision.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/el_hank/unreal_rochers.py
import unreal, json
from pathlib import Path
E = unreal.MaterialEditingLibrary; lib = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
ICI = Path(r'C:\dev\game\tools\el_hank\modeles'); D = '/Game/Casa/ElHank'; MOD = '/Game/Casa/Modeles'; out = []
TEINTE = (0.62, 0.56, 0.52)

def texture(png, nom, normale=False):
    t = unreal.AssetImportTask(); t.filename = str(png); t.destination_path = D; t.destination_name = nom
    t.replace_existing = True; t.automated = True; t.save = True; tools.import_asset_tasks([t]); tx = unreal.load_asset(D + '/' + nom)
    if normale and tx:
        tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); tx.set_editor_property('srgb', False); lib.save_loaded_asset(tx, False)
    return tx

def materiau(nom, c, n=None):
    m = unreal.load_asset(D + '/' + nom) or tools.create_asset(nom, D, unreal.Material, unreal.MaterialFactoryNew())
    E.delete_all_material_expressions(m)
    t = E.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0); t.texture = c
    k = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 250); k.set_editor_property('constant', unreal.LinearColor(*TEINTE, 1))
    mu = E.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
    E.connect_material_expressions(t, 'RGB', mu, 'A'); E.connect_material_expressions(k, '', mu, 'B')
    E.connect_material_property(mu, '', unreal.MaterialProperty.MP_BASE_COLOR)
    if n:
        tn = E.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 450); tn.texture = n
        tn.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        E.connect_material_property(tn, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    r = E.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 300); r.r = .9
    E.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    E.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); E.recompile_material(m); lib.save_loaded_asset(m, False)
    return m

mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
for nom, cible in (('RocherBloc', 'SM_Rocher_Bloc'), ('RocherDalle', 'SM_Rocher_Dalle')):
    info = json.loads((ICI / (nom + '.json')).read_text())
    mats = {}
    for mname, roles in info['materiaux']:
        c = texture(ICI / ('%s_%s_c.png' % (nom, mname)), 'T_%s_%s_c' % (nom, mname))
        n = texture(ICI / ('%s_%s_n.png' % (nom, mname)), 'T_%s_%s_n' % (nom, mname), True) if 'n' in roles else None
        mats[mname] = materiau('M_%s_%s' % (nom, mname), c, n)
    chemin = MOD + '/' + cible; mesh = unreal.load_asset(chemin)
    p = unreal.ImportAssetParameters(); p.is_automated = True; p.destination_name = cible
    p.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_sansmat_simple'))
    if mesh: p.reimport_asset = mesh; p.reimport_source_index = 0
    objs = mgr.import_asset(MOD, mgr.create_source_data(str(ICI / (nom + '.glb'))), p)
    ms = [o for o in objs if isinstance(o, unreal.StaticMesh)]
    if len(ms) != 1: out.append('%s RATÉ %d' % (cible, len(ms))); continue
    mesh = ms[0]
    if mesh.get_path_name().split('.')[0] != chemin: lib.rename_asset(mesh.get_path_name(), chemin); mesh = unreal.load_asset(chemin)
    slots = mesh.get_editor_property('static_materials')
    for i, s in enumerate(slots):                                   # emplacements par nom de matériau du GLB
        nm = str(s.material_slot_name); m_ = mats.get(nm) or next((v for k, v in mats.items() if nm.startswith(k)), None) or list(mats.values())[0]
        s.set_editor_property('material_interface', m_); slots[i] = s
    out.append('%s emplacements %s' % (cible, [str(s.material_slot_name) for s in slots]))
    mesh.set_editor_property('static_materials', slots)
    ns = mesh.get_editor_property('nanite_settings'); ns.enabled = False; mesh.set_editor_property('nanite_settings', ns)
    bs = mesh.get_editor_property('body_setup'); bs.set_editor_property('collision_reponse', unreal.BodyCollisionResponse.BODY_COLLISION_DISABLED); mesh.set_editor_property('body_setup', bs)
    opts = unreal.StaticMeshReductionOptions(); st = []
    for pct, scr in [(1., 1.), (.4, .12), (.15, .04)]:
        x = unreal.StaticMeshReductionSettings(); x.percent_triangles = pct; x.screen_size = scr; st.append(x)
    opts.reduction_settings = st; opts.auto_compute_lod_screen_size = False
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if sub: sub.set_lods(mesh, opts)
    else: unreal.EditorStaticMeshLibrary.set_lods(mesh, opts)
    lib.save_loaded_asset(mesh, False); out.append('%s ok, %d emplacements, bornes %s' % (cible, len(slots), mesh.get_bounding_box()))
Path(r'C:\dev\game\tools\el_hank\unreal_rochers.txt').write_text('\n'.join(out), encoding='utf8')
