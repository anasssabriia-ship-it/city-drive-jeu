# (2026-11-30) import de morocco_tissu.glb (morocco + t-shirt séparé, tools/tissu/separer_tshirt.py) sur le squelette
# de morocco (retargeters GASP / City Sample / combat inchangés), matériau d'origine sur les deux sections, puis tissu
# Chaos sur la section « tshirt » (C++ UCasaOutilsTissu.CreerTissu : poids peints, config coton, Physics Asset de morocco).
# L'ancien personnage reste intact (/Game/Casa/Personnage/Morocco/...) : jeu avec -CasaSansTissu.
#   UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=C:/dev/game/tools/tissu/unreal_tissu.py
import unreal, os, traceback
GLB = r'C:\dev\game\assets\characters\morocco\morocco_tissu.glb'
D = '/Game/Casa/Personnage/MoroccoTissu'
M = '/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/'
biblio = unreal.EditorAssetLibrary
LOG = open(r'C:\dev\game\tools\tissu\unreal_tissu.log', 'w', encoding='utf8')
def L(*a):
    m = ' '.join(str(x) for x in a); LOG.write(m + '\n'); LOG.flush(); unreal.log('[tissu] ' + m)
try:
    squel = unreal.load_asset(M + 'morocco_Skeleton'); pa = unreal.load_asset(M + 'morocco_PhysicsAsset')
    ancien = unreal.load_asset(M + 'morocco')
    L('squelette', squel, 'physique', pa)
    if biblio.does_directory_exist(D): biblio.delete_directory(D)
    p = unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset('P_tissu', '/Game/Casa/Pipelines', unreal.load_asset('/Interchange/Pipelines/DefaultAssetsPipeline')) \
        if not biblio.does_asset_exist('/Game/Casa/Pipelines/P_tissu') else unreal.load_asset('/Game/Casa/Pipelines/P_tissu')
    com = p.get_editor_property('common_skeletal_meshes_and_animations_properties')
    com.set_editor_property('skeleton', squel)
    mp = p.get_editor_property('mesh_pipeline')
    mp.set_editor_property('create_physics_asset', False)
    try: mp.set_editor_property('physics_asset', pa)
    except Exception as e: L('physics_asset pipeline', e)
    ap = p.get_editor_property('animation_pipeline'); ap.set_editor_property('import_animations', False)
    biblio.save_loaded_asset(p)
    pr = unreal.ImportAssetParameters(); pr.is_automated = True; pr.replace_existing = True
    pr.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_tissu'))
    objs = unreal.InterchangeManager.get_interchange_manager_scripted().import_asset(D, unreal.InterchangeManager.create_source_data(GLB), pr) or []
    L('importés', [o.get_path_name() for o in objs])
    sk = next((o for o in objs if isinstance(o, unreal.SkeletalMesh)), None)
    if not sk: raise RuntimeError('pas de maillage')
    if sk.get_path_name().split('.')[0] != D + '/morocco_tissu':
        biblio.rename_asset(sk.get_path_name().split('.')[0], D + '/morocco_tissu'); sk = unreal.load_asset(D + '/morocco_tissu')
    L('squelette du maillage', sk.get_editor_property('skeleton').get_path_name())
    sk.set_editor_property('physics_asset', pa)
    # matériau d'origine de morocco sur les deux sections ; « utilisé avec le tissu »
    mat0 = ancien.get_editor_property('materials')[0].get_editor_property('material_interface')
    base = mat0.get_base_material()
    if not base.get_editor_property('used_with_clothing'):
        base.set_editor_property('used_with_clothing', True); unreal.MaterialEditingLibrary.recompile_material(base); biblio.save_loaded_asset(base)
        L('used_with_clothing ->', base.get_path_name())
    ms = sk.get_editor_property('materials'); sec = -1
    for i in range(len(ms)):
        m = ms[i]; L('slot', i, m.get_editor_property('material_slot_name'))
        if 'tshirt' in str(m.get_editor_property('material_slot_name')).lower(): sec = i
        m.set_editor_property('material_interface', mat0); ms[i] = m
    sk.set_editor_property('materials', ms)
    # les matériaux importés en double ne servent plus
    for o in objs:
        if isinstance(o, (unreal.MaterialInterface, unreal.Texture)):
            try: biblio.delete_asset(o.get_path_name().split('.')[0])
            except Exception: pass
    L('section tshirt', sec)
    # (sans Physics Asset : ses capsules, bien plus grosses que le torse, gonflaient le maillot en ballon)
    r = unreal.CasaOutilsTissu.creer_tissu(sk, sec, None, 4.0, 0.5, 0.3, 14.0)   # (2026-12-02) manches presque fixes : libres de 2,5 cm, leur bord sortait dentelé en jeu
    L(r)
    biblio.save_loaded_asset(sk)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L('FINI')
except Exception:
    L('ERREUR', traceback.format_exc())
LOG.close()
