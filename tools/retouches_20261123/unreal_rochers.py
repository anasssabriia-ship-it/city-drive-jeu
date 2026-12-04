# Rochers de plage (2026-11-23) : tools/retouches_20261123/modeles/{Concarneau,Plage13}.glb -> /Game/Casa/Modeles/SM_Rocher_*
# (sans matériaux du GLB ; texture couleur importée dans /Game/Casa/ElHank, matériau usage instances), sans Nanite, sans
# collision, 3 LOD — comme tools/el_hank/unreal_rochers.py.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/retouches_20261123/unreal_rochers.py
import unreal, os
from pathlib import Path
E = unreal.MaterialEditingLibrary; lib = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
ICI = Path(r'C:\dev\game\tools\retouches_20261123\modeles'); D = '/Game/Casa/ElHank'; MOD = '/Game/Casa/Modeles'; out = []
MODELES = {'Concarneau': ('SM_Rocher_Concarneau', (0.92, 0.88, 0.84), 0.85), 'Plage13': ('SM_Rocher_Plage13', (0.95, 0.92, 0.88), 0.95),
           'Nordic': ('SM_Rocher_Nordic', (0.97, 0.94, 0.90), 0.85)}      # (+ relief Nordic_n.png s'il existe)
if os.environ.get('CASA_ROCHERS'): MODELES = {k: v for k, v in MODELES.items() if k in os.environ['CASA_ROCHERS'].split(',')}

def texture(f, nom):
    t = unreal.AssetImportTask(); t.filename = str(f); t.destination_path = D; t.destination_name = nom
    t.replace_existing = True; t.automated = True; t.save = True; tools.import_asset_tasks([t]); return unreal.load_asset(D + '/' + nom)

def materiau(nom, c, teinte, rugo, n=None):
    m = unreal.load_asset(D + '/' + nom) or tools.create_asset(nom, D, unreal.Material, unreal.MaterialFactoryNew())
    E.delete_all_material_expressions(m)
    t = E.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0); t.texture = c
    k = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 250); k.set_editor_property('constant', unreal.LinearColor(*teinte, 1))
    mu = E.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
    E.connect_material_expressions(t, 'RGB', mu, 'A'); E.connect_material_expressions(k, '', mu, 'B')
    E.connect_material_property(mu, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = E.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 300); r.r = rugo
    E.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    if n:
        tn = E.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 500); tn.texture = n
        tn.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        E.connect_material_property(tn, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    E.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); E.recompile_material(m); lib.save_loaded_asset(m, False)
    return m

mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
for nom, (cible, teinte, rugo) in MODELES.items():
    try:
        c = texture(ICI / ('%s_c.jpg' % nom), 'T_Rocher%s_c' % nom); n = None
        if (ICI / ('%s_n.png' % nom)).exists():
            n = texture(ICI / ('%s_n.png' % nom), 'T_Rocher%s_n' % nom)
            n.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); n.set_editor_property('srgb', False); lib.save_loaded_asset(n, False)
        mat = materiau('M_Rocher%s' % nom, c, teinte, rugo, n)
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
        for i, s in enumerate(slots): s.set_editor_property('material_interface', mat); slots[i] = s
        mesh.set_editor_property('static_materials', slots)
        ns = mesh.get_editor_property('nanite_settings'); ns.enabled = False; mesh.set_editor_property('nanite_settings', ns)
        bs = mesh.get_editor_property('body_setup')
        if bs:
            bs.set_editor_property('collision_reponse', unreal.BodyCollisionResponse.BODY_COLLISION_DISABLED)
            bs.set_editor_property('agg_geom', unreal.KAggregateGeom()); mesh.set_editor_property('body_setup', bs)
        opts = unreal.StaticMeshReductionOptions(); st = []
        for pct, scr in [(1., 1.), (.4, .12), (.15, .04)]:
            x = unreal.StaticMeshReductionSettings(); x.percent_triangles = pct; x.screen_size = scr; st.append(x)
        opts.reduction_settings = st; opts.auto_compute_lod_screen_size = False
        sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        if sub: sub.set_lods(mesh, opts)
        else: unreal.EditorStaticMeshLibrary.set_lods(mesh, opts)
        lib.save_loaded_asset(mesh, False); out.append('%s ok, %d emplacements, bornes %s' % (cible, len(slots), mesh.get_bounding_box()))
    except Exception as e:
        import traceback; out.append('%s ERREUR %s' % (cible, traceback.format_exc()))
Path(r'C:\dev\game\tools\retouches_20261123\unreal_rochers.txt').write_text('\n'.join(out), encoding='utf8')
